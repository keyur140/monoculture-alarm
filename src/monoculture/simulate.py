# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Synthetic data with a KNOWN planted effect.

Used to (1) prove the pipeline recovers a true narrowing effect and returns
null when there is none, and (2) run a power analysis for the
preregistration. Writes works.parquet, embeddings.npy, extractions.parquet
into the current data dir (use MONO_DATA_DIR to keep it separate)."""
from __future__ import annotations
import json

import numpy as np
import pandas as pd

from .extract import LEXICON
from .periods import make_periods, period_of
from .provenance import data_path

FILLER = ("we study the problem of understanding complex systems using data and models "
          "results show improvements over baselines and new insights into mechanisms").split()


def simulate(cfg: dict, effect: float = 0.3, n_fields: int = 10, papers_per_cell: tuple = (250, 500),
             d: int = 64, seed: int = 0, write: bool = True, with_text: bool = True):
    """effect = share of post-period 'access' papers pulled toward the field's
    popular direction (0 = no narrowing)."""
    rng = np.random.default_rng(seed)
    fd = cfg["field_data"]
    periods = make_periods(fd["years"][0], fd["years"][1], fd["period"])
    t0 = pd.Timestamp(fd["treatment_start"])
    rows, X = [], []
    for f in range(n_fields):
        field = f"Field {f:02d}"
        centre = rng.normal(size=d)
        K = 30
        sub = centre + rng.normal(scale=1.2, size=(K, d))
        popular = sub[0]
        meth = rng.choice(len(LEXICON), size=K)
        for pi, (lab, s, e) in enumerate(periods):
            for grp in ["access", "restricted"]:
                n = rng.integers(*papers_per_cell)
                w = rng.dirichlet(np.ones(K) * 0.7)
                z = rng.choice(K, size=n, p=w)
                x = sub[z] + rng.normal(scale=1.0, size=(n, d)) + 0.02 * pi  # common drift
                dates = pd.to_datetime(rng.integers(pd.Timestamp(s).value, pd.Timestamp(e).value, n))
                post = dates >= t0
                if grp == "access" and effect > 0:
                    pull = post & (rng.random(n) < effect)
                    x[pull] = 0.3 * x[pull] + 0.7 * (popular + rng.normal(scale=0.6, size=(pull.sum(), d)))
                    z = np.where(pull, 0, z)
                X.append(x / np.linalg.norm(x, axis=1, keepdims=True))
                for i in range(n):
                    if grp == "access":
                        c = ["US"] if rng.random() < .6 else ["DE", "GB"]
                    else:
                        c = ["CN"] if rng.random() < .9 else ["RU"]
                    if rng.random() < 0.08:
                        c = ["CN", "US"]  # mixed team -> excluded
                    p_mark = 0.0
                    if post[i]:
                        p_mark = 0.35 if grp == "access" else 0.08
                    words = list(rng.choice(FILLER, 40))
                    m = LEXICON[meth[z[i]]]
                    if with_text:
                        words.insert(5, m)
                        if rng.random() < p_mark:
                            words.insert(10, "delve")
                    rows.append({"work_id": f"W{len(rows):08d}", "doi": None,
                                 "title": f"A study of topic {z[i]} in {field}",
                                 "abstract": " ".join(words), "publication_date": dates[i].date().isoformat(),
                                 "period": period_of(dates[i].date(), fd["period"]), "source_id": "SIM",
                                 "countries": c, "first_author_country": c[0], "n_authors": len(c),
                                 "topic": f"{field} topic {z[i]}", "subfield": f"{field} / sub {i % 3}", "field": field,
                                 "domain": None, "keywords": [], "language": "en", "query": "sim",
                                 "_method": m})
    W = pd.DataFrame(rows)
    X = np.vstack(X).astype(np.float32)
    E = pd.DataFrame({"work_id": W["work_id"],
                      "research_question": "How does " + W["title"].str.lower() + " work?",
                      "task": None, "parse_ok": True,
                      "methods_json": W["_method"].map(lambda m: json.dumps([m])),
                      "datasets_json": "[]"})
    W = W.drop(columns="_method")
    if write:
        W.to_parquet(data_path("works.parquet"), index=False)
        np.save(data_path("embeddings.npy"), X)
        E.to_parquet(data_path("extractions.parquet"), index=False)
    return W, X, E
