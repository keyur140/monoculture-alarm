# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Stage 1d: build the field x group x period diversity panel.

Unit of analysis is a cell: (field, group, period). Each cell is
subsampled to the same n (`sample_per_cell`) many times; metrics are
averaged over subsamples, so cells of different size are comparable.
"""
from __future__ import annotations
import json
import re

import numpy as np
import pandas as pd
from sklearn.cluster import MiniBatchKMeans

from . import diversity as D
from .config import sub_seed
from .periods import period_index
from .provenance import Run, data_path

WORD = re.compile(r"[a-z]+")


def assign_groups(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    fd = cfg["field_data"]
    design = fd["design"]
    df = df.copy()
    # Fields used in an exploratory holdout pilot are excluded from the
    # confirmatory analysis (see config/pilot_holdout_fields.json).
    from .config import ROOT
    hold = ROOT / "config" / "pilot_holdout_fields.json"
    if hold.exists() and not cfg.get("pilot_mode"):
        excl = json.loads(hold.read_text())["exclude_from_confirmatory"]
        df = df[~df["field"].isin(excl)]
    if design == "country_access":
        ca = fd["country_access"]
        restricted = set(c.upper() for c in ca["restricted"])
        def grp(row):
            cs = row["countries"]
            if ca["assignment"] == "first_author":
                cs = [row["first_author_country"]] if row["first_author_country"] else []
            cs = [c for c in cs if c]
            if len(cs) == 0:
                return None
            inr = [c in restricted for c in cs]
            if all(inr):
                return "restricted"
            if not any(inr):
                return "access"
            return None  # mixed teams excluded from primary analysis
        df["countries"] = df["countries"].map(lambda x: list(x) if x is not None else [])
        df["group"] = df.apply(grp, axis=1)
        df["treated"] = (df["group"] == "access").astype(int)
    elif design == "field_early_late":
        fe = fd["field_early_late"]
        df["group"] = np.where(df["field"].isin(fe["early"]), "early",
                               np.where(df["field"].isin(fe["late"]), "late", None))
        df["treated"] = (df["group"] == "early").astype(int)
    elif design == "llm_dose":
        df["group"] = "all"
        df["treated"] = np.nan  # continuous dose added at cell level
    else:
        raise ValueError(design)
    df = df[df["group"].notna()]
    # Unit of analysis: OpenAlex field (26) or subfield (~250). Subfields give
    # many more clusters, which clustered inference needs. Holdout exclusion
    # above always uses the parent field.
    if fd.get("unit", "field") == "subfield":
        df = df[df["subfield"].notna()].copy()
        df["parent_field"] = df["field"]
        df["field"] = df["subfield"]
    return df


def marker_rate(texts: pd.Series, markers: set[str]) -> np.ndarray:
    """Marker words per 1,000 words (LLM-style vocabulary)."""
    out = []
    for t in texts.fillna(""):
        w = WORD.findall(t.lower())
        out.append(1000.0 * sum(x in markers for x in w) / max(1, len(w)))
    return np.asarray(out)


def build(df: pd.DataFrame, X: np.ndarray, cfg: dict, methods: pd.Series | None, log=None,
          extra: dict | None = None) -> pd.DataFrame:
    """extra: {"vendi_destyled": X2, "vendi_idea": X3, ...}: further embedding
    matrices (rows aligned with X); the Vendi score of each is added per cell."""
    fd, dv = cfg["field_data"], cfg["diversity"]
    t0 = pd.Timestamp(fd["treatment_start"])
    n, reps = fd["sample_per_cell"], dv["n_bootstrap"]
    df = df.reset_index(drop=True)
    df["t"] = df["period"].map(period_index)
    df["post"] = (pd.to_datetime(df["publication_date"]) >= t0).astype(int)
    df["marker_rate"] = marker_rate(df["title"].fillna("") + " " + df["abstract"].fillna(""),
                                    set(fd["llm_dose"]["marker_words"]))
    # Fixed cluster codebook from PRE-period papers only (no post-period leakage)
    pre = np.where(df["post"].values == 0)[0]
    k = min(dv["n_clusters"], max(2, len(pre) // 20))
    km = MiniBatchKMeans(k, random_state=sub_seed(cfg["seed"], "kmeans") % 2**31, n_init=3)
    km.fit(X[pre])
    df["cluster"] = km.predict(X)
    extra = extra or {}
    split = float(fd["llm_dose"].get("split_sample_fraction", 0) or 0)
    srcs = (df["source_id"].fillna("NA").value_counts().index[:8].tolist() if "source_id" in df else [])
    rows = []
    for (f, g, p), idx_all in df.groupby(["field", "group", "period"]).indices.items():
        if len(idx_all) < fd["min_cell_size"]:
            continue
        rng = np.random.default_rng(sub_seed(cfg["seed"], "cell", f, g, p))
        # Split sample: AI-use dose is measured on one random part of the cell
        # and diversity on the other, so the same papers never drive both.
        if split > 0:
            perm = rng.permutation(idx_all)
            k_d = max(1, int(np.ceil(split * len(perm))))
            idx_dose, idx = np.sort(perm[:k_d]), np.sort(perm[k_d:])
        else:
            idx_dose, idx = idx_all, idx_all
        m = min(n, len(idx))
        acc = {k_: [] for k_ in ["vendi", "mean_pairwise_distance", "dispersion",
                                 "cluster_entropy", "topic_hill1", "method_richness_rarefied", *extra]}
        full_rows = {k_: bool(np.isfinite(Xe[idx, 0]).all()) for k_, Xe in extra.items()}
        for k_, Xe in extra.items():
            if not full_rows[k_]:
                # e.g. idea summaries exist only for a seeded sample of papers per
                # cell: use the summarised papers of the diversity part, at a
                # fixed n of their own (diversity.n_idea_per_cell)
                fin = idx[np.isfinite(Xe[idx, 0])]
                ne = int(dv.get("n_idea_per_cell", 60))
                if len(fin) >= ne:
                    r2 = np.random.default_rng(sub_seed(cfg["seed"], "extra", k_, f, g, p))
                    for sub2 in D.subsampled(fin, ne, max(1, reps // 10), r2):
                        acc[k_].append(D.vendi(Xe[sub2], dv["vendi_q"]))
        for sub in D.subsampled(idx, m, max(1, reps // 10), rng):
            em = D.embedding_metrics(X[sub], dv["vendi_q"])
            for k_ in em:
                acc[k_].append(em[k_])
            for k_, Xe in extra.items():
                if full_rows[k_]:
                    acc[k_].append(D.vendi(Xe[sub], dv["vendi_q"]))
            acc["cluster_entropy"].append(D.cluster_entropy(df["cluster"].values[sub]))
            acc["topic_hill1"].append(D.hill(df["topic"].fillna("NA").values[sub]))
            if methods is not None:
                ms = [mm for i in sub for mm in methods.get(df["work_id"].iat[i], [])]
                if ms:
                    acc["method_richness_rarefied"].append(D.rarefied_richness(ms, min(len(ms), m)))
        row = {"field": f, "group": g, "period": p, "t": period_index(p),
               "parent_field": (df["parent_field"].values[idx][0] if "parent_field" in df else f),
               "n_cell": int(len(idx_all)), "n_used": int(m), "n_dose": int(len(idx_dose)),
               "post": int(df["post"].values[idx_all].mean() > 0.5),
               "treated": df["treated"].values[idx_all][0],
               "marker_rate": float(df["marker_rate"].values[idx_dose].mean()),
               # composition covariates (cell level)
               "mean_log_n_authors": float(np.nanmean(np.log1p(pd.to_numeric(df["n_authors"], errors="coerce").values[idx])))
               if "n_authors" in df else np.nan,
               "share_biorxiv": float(df["doi"].fillna("").str.contains("10.1101/").values[idx_all].mean())
               if "doi" in df else np.nan,
               "log_n_cell": float(np.log(len(idx_all)))}
        for j, sid in enumerate(srcs):  # source mix (one share per server)
            row[f"share_src_{j}"] = float((df["source_id"].fillna("NA").values[idx_all] == sid).mean())
        for k_, v in acc.items():
            row[k_] = float(np.mean(v)) if v else np.nan
            row[k_ + "_sd"] = float(np.std(v)) if len(v) > 1 else np.nan
        rows.append(row)
    P = pd.DataFrame(rows)
    if cfg["field_data"]["design"] == "llm_dose" and len(P):
        # dose = rise in LLM-marker vocabulary after treatment, per field (z-scored)
        d = P.groupby(["field", "post"])["marker_rate"].mean().unstack()
        dose = (d[1] - d[0])
        dose = (dose - dose.mean()) / dose.std(ddof=0)
        P["treated"] = P["field"].map(dose)
    return P, df


def run(cfg: dict):
    with Run("panel", cfg) as R:
        for p in ["works.parquet", "embeddings.npy"]:
            R.add_input(data_path(p))
        works = pd.read_parquet(data_path("works.parquet"))
        X = np.load(data_path("embeddings.npy"))
        works["_row"] = np.arange(len(works))
        methods = None
        ex = data_path("extractions.parquet")
        if ex.exists():
            R.add_input(ex)
            e = pd.read_parquet(ex)
            methods = dict(zip(e["work_id"], e["methods_json"].map(json.loads)))
        g = assign_groups(works, cfg)
        extra = {}
        for name, fn in [("vendi_destyled", "embeddings_destyled.npy"), ("vendi_idea", "embeddings_idea.npy")]:
            if data_path(fn).exists():
                R.add_input(data_path(fn))
                extra[name] = np.load(data_path(fn))[g["_row"].values]
        P, paper = build(g, X[g["_row"].values], cfg, methods, R.log, extra=extra)
        P.to_csv(R.out / "panel.csv", index=False)
        P.to_csv(data_path("panel.csv"), index=False)
        paper[["work_id", "field", "group", "period", "post", "treated", "marker_rate", "cluster"]].to_parquet(
            data_path("paper_level.parquet"), index=False)
        gc = g.groupby(["group"]).size().to_dict()
        R.notes.update({"n_cells": int(len(P)), "papers_by_group": {k: int(v) for k, v in gc.items()},
                        "excluded_mixed_or_unknown": int(len(works) - len(g))})
