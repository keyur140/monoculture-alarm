# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Stage 1c-bis: idea summaries.

AI editing changes how abstracts are WORDED. To measure the diversity of
IDEAS rather than wording, an open-source LLM rewrites each sampled abstract
into one neutral template (method, data, study design, core idea; no results,
no style). It is the same template Study 2 uses for blinding
(experiment/prompts.py STRUCTURE_PAPER_PROMPT), so both studies measure ideas
the same way. The summaries are embedded with the same model as the abstracts
and give the `vendi_idea` metric in the panel.

Cost control: only a seeded random sample of `summaries.per_cell` papers per
(field x country group x period) cell is summarised. Rows of
embeddings_idea.npy for other papers are NaN.
"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from .config import sub_seed
from .embed import embed_texts
from .experiment.prompts import STRUCTURE_PAPER_PROMPT
from .llm import get_llms
from .panel import assign_groups
from .provenance import Run, data_path

TEMPLATE_KEYS = ("Main method", "Data", "Study design", "Core idea")


def summarise_one(llm, text: str) -> tuple[str, bool]:
    out = llm.chat([{"role": "user", "content": STRUCTURE_PAPER_PROMPT.format(text=text[:4000])}],
                   temperature=0.0, max_tokens=300, seed=0, tag="idea_summary")
    out = (out or "").strip()
    ok = sum(k.lower() in out.lower() for k in TEMPLATE_KEYS) >= 3
    return out, ok


def pick(works: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Seeded sample of up to per_cell papers in every panel cell."""
    k = int(cfg["summaries"]["per_cell"])
    g = assign_groups(works, cfg)
    parts = []
    for (f, grp, p), d in g.groupby(["field", "group", "period"]):
        if len(d) < cfg["field_data"]["min_cell_size"]:
            continue
        rs = sub_seed(cfg["seed"], "summary", f, grp, p) % 2**31
        parts.append(d.sample(min(k, len(d)), random_state=rs))
    return pd.concat(parts) if parts else g.iloc[0:0]


def run(cfg: dict, workers: int = 8):
    sc = cfg["summaries"]
    with Run("summarize", cfg) as R:
        src = data_path("works.parquet")
        R.add_input(src)
        works = pd.read_parquet(src).reset_index(drop=True)
        works["_row"] = np.arange(len(works))
        sel = pick(works, cfg)
        texts = (sel["title"].fillna("") + ". " + sel["abstract"].fillna("")).tolist()
        llm = get_llms(cfg, [sc["llm"]], R.out / "llm_calls.jsonl")[sc["llm"]]
        with ThreadPoolExecutor(workers) as ex:
            res = list(ex.map(lambda t: summarise_one(llm, t), texts))
        S = pd.DataFrame({"work_id": sel["work_id"].values, "_row": sel["_row"].values,
                          "summary": [r[0] for r in res], "parse_ok": [r[1] for r in res]})
        S.drop(columns="_row").to_parquet(data_path("summaries.parquet"), index=False)
        good = S[S["parse_ok"]]
        Xi = np.full((len(works), 1), np.nan, dtype=np.float32)
        if len(good):
            E = embed_texts(good["summary"].tolist(), cfg["embedding"], R.log)
            Xi = np.full((len(works), E.shape[1]), np.nan, dtype=np.float32)
            Xi[good["_row"].values] = E
        np.save(data_path("embeddings_idea.npy"), Xi)
        S.sample(min(100, len(S)), random_state=1).merge(
            works[["work_id", "title", "abstract"]], on="work_id")[
            ["work_id", "title", "abstract", "summary", "parse_ok"]].to_csv(
            R.out / "CHECK_ME_idea_summaries.csv", index=False)
        R.add_output(data_path("summaries.parquet")); R.add_output(data_path("embeddings_idea.npy"))
        R.notes.update({"n_summarised": int(len(S)), "parse_ok_rate": float(S["parse_ok"].mean()) if len(S) else None,
                        "llm": sc["llm"], "per_cell": int(sc["per_cell"])})
