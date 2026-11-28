# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""The Idea Diversity Index: an open, citable dataset.

For every field x half-year (all countries pooled) it reports the Vendi
score of an equal-size random sample of papers, with a bootstrap 95% CI,
plus the secondary metrics and the LLM-vocabulary rate. Indexed to
2018-2022 = 100 per field, so funders can read it like a price index:
"diversity in Neuroscience is at 94, i.e. 6% below its pre-ChatGPT level".

Output: data/index/idea_diversity_index.csv + DATA_CARD.md (+ SHA-256)."""
from __future__ import annotations
import copy

import numpy as np
import pandas as pd

from . import diversity as D
from .config import sub_seed
from .panel import marker_rate
from .periods import period_index
from .provenance import Run, data_path, sha256_file

CARD = """# Idea Diversity Index (v{version})

**What:** how spread out the research ideas in each scientific field are, every half-year from {first} to {last}, measured from {n_papers:,} arXiv + bioRxiv papers (OpenAlex metadata).

**Main column:** `index_vendi`, the Vendi score (effective number of distinct ideas in a random sample of {n} papers, from `{model}` embeddings of title + abstract), rescaled so each field's 2018 to 2022 average = 100. Below 100 means ideas in that field are more alike than before ChatGPT.

**Columns:** field, period, n_papers, vendi, vendi_lo, vendi_hi (bootstrap 95% CI), index_vendi, mean_pairwise_distance, topic_hill1, llm_marker_rate (LLM-style words per 1,000 words).

**Caveats:** descriptive, not causal (for causal estimates see the DiD study). Embedding diversity is a proxy for idea diversity. Coverage follows OpenAlex and favours English-language preprints.

**Creator:** {author}

**Provenance:** config SHA-256 `{cfg_hash}`; file SHA-256 in `SHA256.txt`. License: CC BY 4.0. Cite via CITATION.cff.
"""


def run(cfg: dict):
    with Run("index", cfg) as R:
        for p in ["works.parquet", "embeddings.npy"]:
            R.add_input(data_path(p))
        W = pd.read_parquet(data_path("works.parquet")).reset_index(drop=True)
        X = np.load(data_path("embeddings.npy"))
        W["mr"] = marker_rate(W["title"].fillna("") + " " + W["abstract"].fillna(""),
                              set(cfg["field_data"]["llm_dose"]["marker_words"]))
        n = cfg["field_data"]["sample_per_cell"]
        reps = max(20, cfg["diversity"]["n_bootstrap"] // 2)
        rows = []
        for (f, p), idx in W.groupby(["field", "period"]).indices.items():
            if len(idx) < cfg["field_data"]["min_cell_size"]:
                continue
            m = min(n, len(idx))
            rng = np.random.default_rng(sub_seed(cfg["seed"], "index", f, p))
            v, mpd, th = [], [], []
            for sub in D.subsampled(idx, m, reps, rng):
                v.append(D.vendi(X[sub]))
                mpd.append(D.mean_pairwise_distance(X[sub]))
                th.append(D.hill(W["topic"].fillna("NA").values[sub]))
            rows.append({"field": f, "period": p, "t": period_index(p), "n_papers": int(len(idx)),
                         "vendi": float(np.mean(v)), "vendi_lo": float(np.percentile(v, 2.5)),
                         "vendi_hi": float(np.percentile(v, 97.5)),
                         "mean_pairwise_distance": float(np.mean(mpd)), "topic_hill1": float(np.mean(th)),
                         "llm_marker_rate": float(W["mr"].values[idx].mean())})
        I = pd.DataFrame(rows).sort_values(["field", "t"])
        base = I[I["t"] < 2023].groupby("field")["vendi"].mean()
        I["index_vendi"] = 100 * I["vendi"] / I["field"].map(base)
        I = I.drop(columns="t")
        out = data_path("index", "idea_diversity_index.csv")
        I.to_csv(out, index=False)
        I.to_csv(R.out / "idea_diversity_index.csv", index=False)
        card = CARD.format(version="0.1", first=I["period"].min(), last=I["period"].max(),
                           n_papers=int(I["n_papers"].sum()), n=n, model=cfg["embedding"]["model"],
                           cfg_hash=sha256_file(R.dir / "config.yaml"),
                           author=(f"{cfg['author']['name']} (ORCID https://orcid.org/{cfg['author']['orcid']})"
                                   if cfg.get("author") else "see CITATION.cff"))
        (out.parent / "DATA_CARD.md").write_text(card)
        (out.parent / "SHA256.txt").write_text(f"{sha256_file(out)}  idea_diversity_index.csv\n")
        _plot(I, R.out)
        R.add_output(out)
        R.notes.update({"n_rows": int(len(I)), "n_fields": int(I["field"].nunique())})


def _plot(I, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 5))
    for f, d in I.groupby("field"):
        ax.plot(range(len(d)), d["index_vendi"].values, lw=1, alpha=0.7, label=f)
    ax.axhline(100, color="k", lw=0.7)
    per = I.drop_duplicates("period")["period"].tolist()
    ax.set_xticks(range(0, len(per), 2))
    ax.set_xticklabels(per[::2], rotation=45, fontsize=8)
    ax.set_ylabel("Idea Diversity Index (2018-22 = 100)")
    ax.set_title("Idea Diversity Index by field")
    if I["field"].nunique() <= 12:
        ax.legend(fontsize=7, ncol=2, frameon=False)
    fig.tight_layout()
    fig.savefig(out / "fig_index.png", dpi=150)
    plt.close(fig)
