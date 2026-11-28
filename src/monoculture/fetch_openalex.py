# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Stage 1a: fetch paper metadata from OpenAlex (arXiv + bioRxiv).

Design:
* For every (field x period x country-group) we draw a seeded random sample
  with OpenAlex's `sample` + `seed` parameters (reproducible, unbiased).
* Country group "restricted" uses an author-country filter; the "open" group
  is sampled from all remaining works and then filtered locally.
* Every raw API page is saved gzipped with its SHA-256, so the exact data
  used can be audited and re-hashed later.
"""
from __future__ import annotations
import gzip
import json
import os
import time
from pathlib import Path

import pandas as pd
import requests

from .config import sub_seed
from .periods import make_periods, period_of
from .provenance import Run, data_path, sha256_text

API = "https://api.openalex.org"
SELECT = ("id,doi,title,publication_date,abstract_inverted_index,authorships,"
          "primary_location,primary_topic,keywords,language,type")


class OpenAlex:
    def __init__(self, log, min_interval: float = 0.15):
        self.s = requests.Session()
        self.email = os.environ.get("OPENALEX_EMAIL")
        self.key = os.environ.get("OPENALEX_API_KEY")
        self.log = log
        self.min_interval = min_interval
        self._last = 0.0
        self.raw_dir = data_path("raw", "openalex", "x").parent

    def get(self, path: str, params: dict) -> dict:
        params = dict(params)
        if self.email:
            params["mailto"] = self.email
        if self.key:
            params["api_key"] = self.key
        cache_key = sha256_text(path + json.dumps({k: v for k, v in params.items()
                                                   if k not in ("mailto", "api_key")}, sort_keys=True))
        cache = self.raw_dir / f"{cache_key}.json.gz"
        if cache.exists():
            with gzip.open(cache, "rt") as f:
                return json.load(f)
        for attempt in range(6):
            wait = self.min_interval - (time.time() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.time()
            try:
                r = self.s.get(API + path, params=params, timeout=60)
                if r.status_code == 200:
                    data = r.json()
                    with gzip.open(cache, "wt") as f:
                        json.dump(data, f)
                    return data
                if r.status_code in (429, 500, 502, 503, 504):
                    time.sleep(2 ** attempt)
                    continue
                r.raise_for_status()
            except requests.RequestException as e:
                self.log.warning("request error %s (attempt %d)", e, attempt)
                time.sleep(2 ** attempt)
        raise RuntimeError(f"OpenAlex request failed: {path} {params}")


def resolve_sources(oa: OpenAlex, names: list[str]) -> dict[str, str]:
    out = {}
    for n in names:
        res = oa.get("/sources", {"search": n, "per-page": 10})["results"]
        res = [r for r in res if n.lower() in (r.get("display_name") or "").lower()]
        if not res:
            raise RuntimeError(f"source {n} not found in OpenAlex")
        best = max(res, key=lambda r: r.get("works_count", 0))
        out[n] = best["id"].rsplit("/", 1)[-1]
        oa.log.info("source %s -> %s (%s, %s works)", n, out[n], best["display_name"], best.get("works_count"))
    return out


def list_fields(oa: OpenAlex) -> dict[str, str]:
    res = oa.get("/fields", {"per-page": 200})["results"]
    return {r["display_name"]: r["id"].rsplit("/", 1)[-1] for r in res}


def abstract_from_index(inv: dict | None) -> str:
    if not inv:
        return ""
    pos = {}
    for word, idx in inv.items():
        for i in idx:
            pos[i] = word
    return " ".join(pos[i] for i in sorted(pos))


def flatten(w: dict, unit: str) -> dict:
    countries, first_country = [], None
    for k, a in enumerate(w.get("authorships") or []):
        cs = a.get("countries") or []
        countries.extend(cs)
        if k == 0 and cs:
            first_country = cs[0]
    pt = w.get("primary_topic") or {}
    date = pd.to_datetime(w.get("publication_date"), errors="coerce")
    return {
        "work_id": (w.get("id") or "").rsplit("/", 1)[-1],
        "doi": w.get("doi"),
        "title": w.get("title") or "",
        "abstract": abstract_from_index(w.get("abstract_inverted_index")),
        "publication_date": None if pd.isna(date) else date.date().isoformat(),
        "period": None if pd.isna(date) else period_of(date.date(), unit),
        "source_id": (((w.get("primary_location") or {}).get("source") or {}).get("id") or "").rsplit("/", 1)[-1],
        "countries": sorted(set(countries)),
        "first_author_country": first_country,
        "n_authors": len(w.get("authorships") or []),
        "topic": (pt.get("display_name")),
        "subfield": ((pt.get("subfield") or {}).get("display_name")),
        "field": ((pt.get("field") or {}).get("display_name")),
        "domain": ((pt.get("domain") or {}).get("display_name")),
        "keywords": [k.get("display_name") for k in (w.get("keywords") or [])],
        "language": w.get("language"),
    }


def sample_query(oa: OpenAlex, filt: str, n: int, seed: int) -> list[dict]:
    """Seeded random sample of up to n works matching a filter."""
    out, page = [], 1
    while len(out) < n:
        per = min(200, n - len(out))
        data = oa.get("/works", {"filter": filt, "sample": n, "seed": seed,
                                 "per-page": 200, "page": page, "select": SELECT})
        res = data.get("results", [])
        out.extend(res)
        if len(res) < 200:
            break
        page += 1
    return out[:n]


def all_query(oa: OpenAlex, filt: str) -> list[dict]:
    """Every work matching a filter (cursor paging, no cap)."""
    out, cursor = [], "*"
    while cursor:
        data = oa.get("/works", {"filter": filt, "per-page": 200, "cursor": cursor, "select": SELECT})
        res = data.get("results", [])
        out.extend(res)
        cursor = (data.get("meta") or {}).get("next_cursor") if res else None
    return out


def run(cfg: dict):
    fd = cfg["field_data"]
    with Run("fetch", cfg) as R:
        oa = OpenAlex(R.log)
        if fd.get("source_ids"):  # pinned OpenAlex source IDs (preferred)
            src = {i: i.rsplit("/", 1)[-1] for i in fd["source_ids"]}
        else:
            src = resolve_sources(oa, fd["sources"])
        fields = list_fields(oa)
        if fd["fields"]:
            fields = {k: v for k, v in fields.items() if k in fd["fields"]}
        periods = make_periods(fd["years"][0], fd["years"][1], fd["period"])
        restricted = [c.upper() for c in fd["country_access"]["restricted"]]
        src_f = "primary_location.source.id:" + "|".join(src.values())
        abs_f = ",has_abstract:true" if fd["require_abstract"] else ""
        rows, counts = [], []
        n = fd["max_works_per_query"]
        for fname, fid in fields.items():
            for lab, s, e in periods:
                base = (f"{src_f},primary_topic.field.id:{fid},"
                        f"from_publication_date:{s},to_publication_date:{e}{abs_f}")
                queries = {"restricted": base + ",authorships.countries:" + "|".join(c.lower() for c in restricted),
                           "general": base}
                if n == 0:  # no cap: the general query already holds every work
                    queries = {"all": base}
                for qname, filt in queries.items():
                    seed = sub_seed(cfg["seed"], "fetch", fname, lab, qname) % 100000
                    works = all_query(oa, filt) if n == 0 else sample_query(oa, filt, n, seed)
                    counts.append({"field": fname, "period": lab, "query": qname, "n": len(works)})
                    for w in works:
                        r = flatten(w, fd["period"])
                        r["query"] = qname
                        rows.append(r)
                R.log.info("field %-45s done (%d rows so far)", fname, len(rows))
        df = pd.DataFrame(rows).drop_duplicates("work_id")
        df = df[df["language"].fillna("en") == "en"]
        out = data_path("works.parquet")
        df.to_parquet(out, index=False)
        pd.DataFrame(counts).to_csv(R.out / "query_counts.csv", index=False)
        df.head(50).to_csv(R.out / "works_preview.csv", index=False)
        (R.out / "sources.json").write_text(json.dumps(src, indent=2))
        R.add_output(out)
        R.notes.update({"n_works": int(len(df)), "sources": src, "n_fields": len(fields),
                        "periods": [p[0] for p in periods]})
