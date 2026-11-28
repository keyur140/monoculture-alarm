# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Stage 1a (preferred): fetch works from a fixed, dated OpenAlex snapshot.

Why: the live OpenAlex API changes daily, so two runs of `fetch` a month
apart do not see the same papers. The parquet snapshot on S3 has a release
date. This stage records that date, saves the snapshot manifest and its
SHA-256, and lists every snapshot file it read, so anyone can check they
used the same release. OpenAlex data is CC0, so the extracted
works.parquet can be deposited (e.g. on OSF or Zenodo) for exact reuse
after the bucket moves on to a newer release.

Two passes, both by HTTP range requests (no download of the 800 GB dump):
  1. scan the small filter columns of every works file and keep rows whose
     primary source is one of the configured preprint servers and whose
     publication year is in range;
  2. read full records (title, abstract, authorships, topic ...) only for
     those rows.
Output has the same columns as fetch_openalex.py.
"""
from __future__ import annotations
import collections
import json
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from .periods import period_of
from .provenance import Run, data_path, sha256_file

BASE = "https://openalex.s3.amazonaws.com/"
MANIFEST = BASE + "data/parquet/manifest.json"
SCAN_COLS = ["id", "publication_year", "primary_location.source.id"]
FULL_COLS = ["id", "doi", "title", "publication_date", "language", "abstract_inverted_index",
             "authorships", "primary_topic", "primary_location.source.id", "keywords"]


def _http(url: str) -> str:
    return url.replace("s3://openalex/", BASE)


def _abstract(inv) -> str:
    if not inv:
        return ""
    try:
        d = json.loads(inv) if isinstance(inv, str) else inv
    except Exception:
        return ""
    pos = {}
    for w, ix in d.items():
        for i in ix:
            pos[i] = w
    return " ".join(pos[i] for i in sorted(pos))


def _retry(fn, tries=5):
    err = None
    for a in range(tries):
        try:
            return fn()
        except Exception as e:  # network hiccups on range requests
            err = e
            time.sleep(2 ** a)
    raise err


def scan_file(f: dict, source_ids: set, y0: int, y1: int) -> list[tuple]:
    import fsspec, pyarrow as pa, pyarrow.compute as pc, pyarrow.parquet as pq

    def go():
        hits = []
        with fsspec.filesystem("http").open(_http(f["url"]), "rb", block_size=4 * 2**20) as fh:
            pf = pq.ParquetFile(fh)
            for rg in range(pf.metadata.num_row_groups):
                T = pf.read_row_group(rg, columns=SCAN_COLS)
                pl = T.column("primary_location").combine_chunks()
                sid = pc.struct_field(pc.struct_field(pl, "source"), "id")
                yr = T.column("publication_year")
                keep = pc.and_(pc.is_in(sid, pa.array(sorted(source_ids))),
                               pc.and_(pc.greater_equal(yr, y0), pc.less_equal(yr, y1)))
                for i in pc.indices_nonzero(pc.fill_null(keep, False)).to_pylist():
                    hits.append((f["url"], rg, i))
        return hits
    return _retry(go)


def read_rows(key: tuple, rows: list[int], period_unit: str) -> list[dict]:
    import fsspec, pyarrow.parquet as pq
    url, rg = key

    def go():
        with fsspec.filesystem("http").open(_http(url), "rb", block_size=8 * 2**20) as fh:
            T = pq.ParquetFile(fh).read_row_group(rg, columns=FULL_COLS)
        out = []
        for w in T.take(sorted(rows)).to_pylist():
            countries, first = [], None
            for k, au in enumerate(w.get("authorships") or []):
                cs = au.get("countries") or []
                countries += cs
                if first is None and cs and (au.get("author_position") == "first" or k == 0):
                    first = cs[0]
            pt = w.get("primary_topic") or {}
            d = w.get("publication_date")
            out.append({
                "work_id": (w["id"] or "").rsplit("/", 1)[-1], "doi": w.get("doi"),
                "title": w.get("title") or "", "abstract": _abstract(w.get("abstract_inverted_index")),
                "publication_date": d.isoformat() if d else None,
                "source_id": (((w.get("primary_location") or {}).get("source") or {}).get("id") or "").rsplit("/", 1)[-1],
                "countries": sorted(set(countries)), "first_author_country": first,
                "n_authors": len(w.get("authorships") or []),
                "topic": pt.get("display_name"), "subfield": (pt.get("subfield") or {}).get("display_name"),
                "field": (pt.get("field") or {}).get("display_name"),
                "domain": (pt.get("domain") or {}).get("display_name"),
                "keywords": [k["display_name"] for k in (w.get("keywords") or [])],
                "language": w.get("language"), "query": "snapshot",
                "period": period_of(d, period_unit) if d else None})
        return out
    return _retry(go)


def run(cfg: dict, workers: int = 16):
    import requests
    fd = cfg["field_data"]
    sc = cfg.get("snapshot", {})
    with Run("fetch_snapshot", cfg) as R:
        man = requests.get(sc.get("manifest_url", MANIFEST), timeout=120)
        man.raise_for_status()
        mpath = R.out / "snapshot_manifest.json"
        mpath.write_bytes(man.content)
        m = man.json()
        want = sc.get("expected_release")
        if want and m.get("date") != want:
            raise RuntimeError(f"snapshot release is {m.get('date')}, config expects {want}. "
                               "Use the deposited works.parquet for that release, or log a deviation.")
        files = [e for e in m["entities"] if e["entity"] == "works"][0]["files"]
        if sc.get("file_indices"):  # for tests only
            files = [files[i] for i in sc["file_indices"]]
        ids = {s if s.startswith("https://") else "https://openalex.org/" + s for s in fd["source_ids"]}
        y0, y1 = fd["years"]
        R.log.info("snapshot %s: scanning %d works files for %d sources", m.get("date"), len(files), len(ids))
        t0 = time.time()
        with ThreadPoolExecutor(workers) as ex:
            hits = [h for hs in ex.map(lambda f: scan_file(f, ids, y0, y1), files) for h in hs]
        R.log.info("pass 1: %d matching works (%.0fs)", len(hits), time.time() - t0)
        groups = collections.defaultdict(list)
        for url, rg, i in hits:
            groups[(url, rg)].append(i)
        rows = []
        with ThreadPoolExecutor(workers) as ex:
            for part in ex.map(lambda kv: read_rows(kv[0], kv[1], fd["period"]), groups.items()):
                rows += part
        if not rows:
            raise RuntimeError("no matching works found in the snapshot; check source_ids and years")
        df = pd.DataFrame(rows).drop_duplicates("work_id")
        if fd.get("require_abstract", True):
            df = df[df["abstract"].str.len() > 50]
        df = df[df["language"].fillna("en") == "en"]
        out = data_path("works.parquet")
        df.to_parquet(out, index=False)
        R.add_output(out)
        pd.DataFrame(hits, columns=["file", "row_group", "row"]).to_parquet(R.out / "snapshot_rows.parquet", index=False)
        (R.out / "snapshot_files.json").write_text(json.dumps(
            [{"url": f["url"], "content_length": f["meta"].get("content_length"),
              "record_count": f["meta"].get("record_count")} for f in files], indent=1))
        R.notes.update({"snapshot_release": m.get("date"), "manifest_sha256": sha256_file(mpath),
                        "n_files": len(files), "n_matches": len(hits), "n_works": int(len(df)),
                        "by_source": {k: int(v) for k, v in df["source_id"].value_counts().items()},
                        "deposit": "Deposit data/works.parquet + this run folder (CC0 data) so the exact sample "
                                   "can be reused after OpenAlex replaces this release."})
