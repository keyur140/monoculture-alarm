# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Study 2b: blind LLM judging of structured proposals.

Blinding: judges see only the question and the neutral structured
summary (identical template for humans and all AI arms), in a random
order, with no arm/model label. Each proposal is rated by every judge.
Judge reliability is reported (Krippendorff's alpha, interval)."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from ..config import sub_seed
from ..llm import get_llms, parse_json
from ..provenance import Run, data_path
from . import prompts as PR


def krippendorff_alpha_interval(M: np.ndarray) -> float:
    """M: items x raters, NaN for missing. Interval metric."""
    vals = [row[~np.isnan(row)] for row in M]
    vals = [v for v in vals if len(v) >= 2]
    if not vals:
        return float("nan")
    allv = np.concatenate(vals)
    n = len(allv)
    Do = sum(((v[:, None] - v[None, :]) ** 2).sum() / (len(v) - 1) for v in vals) / n
    De = ((allv[:, None] - allv[None, :]) ** 2).sum() / (n * (n - 1))
    return float(1 - Do / De) if De > 0 else float("nan")


def run(cfg: dict, workers: int = 4):
    ec = cfg["experiment"]
    with Run("exp_judge", cfg) as R:
        R.add_input(data_path("proposals.parquet"))
        G = pd.read_parquet(data_path("proposals.parquet")).reset_index(drop=True)
        G["pid"] = np.arange(len(G))
        Q = pd.read_parquet(data_path("works.parquet"))[["work_id"]].merge(
            pd.read_parquet(data_path("extractions.parquet"))[["work_id", "research_question"]], on="work_id")
        G = G.merge(Q, on="work_id", how="left")
        judges = get_llms(cfg, ec["judges"], R.out / "llm_calls.jsonl")
        rng = np.random.default_rng(sub_seed(cfg["seed"], "judge_order"))
        order = rng.permutation(len(G))  # random order, labels never shown

        def do(args):
            i, jn = args
            r = G.iloc[i]
            out = judges[jn].chat([{"role": "system", "content": PR.JUDGE_SYSTEM},
                                   {"role": "user", "content": PR.JUDGE_PROMPT.format(
                                       question=r["research_question"], proposal=r["structured"])}],
                                  temperature=0.0, max_tokens=200, seed=0, json_mode=True, tag="judge")
            d = parse_json(out) or {}
            def num(k):
                try:
                    v = float(d.get(k))
                    return v if 1 <= v <= 7 else np.nan
                except (TypeError, ValueError):
                    return np.nan
            return {"pid": int(r["pid"]), "judge": jn, "novelty": num("novelty"),
                    "feasibility": num("feasibility"), "quality": num("quality"),
                    "reason": d.get("reason")}

        jobs = [(int(i), jn) for i in order for jn in ec["judges"]]
        with ThreadPoolExecutor(workers) as ex:
            J = pd.DataFrame(list(ex.map(do, jobs)))
        J.to_parquet(data_path("ratings.parquet"), index=False)
        J.to_csv(R.out / "ratings.csv", index=False)
        rel = {}
        for k in ["novelty", "feasibility", "quality"]:
            M = J.pivot_table(index="pid", columns="judge", values=k).values
            rel[k] = krippendorff_alpha_interval(M)
        R.notes.update({"krippendorff_alpha": rel, "parse_fail_rate": float(J["novelty"].isna().mean())})
