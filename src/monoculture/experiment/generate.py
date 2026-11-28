# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Study 2a: select questions, generate proposals in each condition,
structure them (blinding), and extract their methods."""
from __future__ import annotations
import json
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from ..config import sub_seed
from ..extract import normalise
from ..llm import get_llms, parse_json
from ..provenance import Run, data_path
from . import prompts as PR


def select_questions(cfg: dict) -> pd.DataFrame:
    ec = cfg["experiment"]
    w = pd.read_parquet(data_path("works.parquet"))
    e = pd.read_parquet(data_path("extractions.parquet"))
    d = w.merge(e, on="work_id")
    y = pd.to_datetime(d["publication_date"]).dt.year
    d = d[(y >= ec["question_source_years"][0]) & (y <= ec["question_source_years"][1])]
    d = d[d["research_question"].fillna("").str.len() > 20]
    d = d[d["methods_json"].map(lambda s: len(json.loads(s)) > 0)]
    # stratified by field, equal share per field as far as possible
    n = ec["n_questions"]
    fields = d["field"].dropna().unique()
    per = max(1, n // max(1, len(fields)))
    parts = [g.sample(min(per, len(g)), random_state=sub_seed(cfg["seed"], "q", f) % 2**31)
             for f, g in d.groupby("field")]
    q = pd.concat(parts)
    if len(q) < n:
        rest = d[~d["work_id"].isin(q["work_id"])]
        q = pd.concat([q, rest.sample(min(n - len(q), len(rest)), random_state=cfg["seed"] % 2**31)])
    return q.head(n)[["work_id", "field", "title", "abstract", "research_question", "methods_json"]]


def propose(llm, cond: str, question: str, ec: dict, seed: int) -> dict:
    task = PR.TASK.format(question=question)
    kw = dict(temperature=ec["temperature"], max_tokens=ec["max_tokens"], seed=seed, tag=f"gen:{cond}")
    if cond == "standard":
        msgs = [{"role": "system", "content": PR.STANDARD_SYSTEM}, {"role": "user", "content": task}]
        return {"first": None, "text": llm.chat(msgs, **kw)}
    if cond == "diversity_charter":
        msgs = [{"role": "system", "content": PR.DIVERSITY_CHARTER_SYSTEM}, {"role": "user", "content": task}]
        return {"first": None, "text": llm.chat(msgs, **kw)}
    if cond == "anti_monoculture":
        msgs = [{"role": "system", "content": PR.DIVERSITY_CHARTER_SYSTEM}, {"role": "user", "content": task}]
        first = llm.chat(msgs, **kw)
        msgs += [{"role": "assistant", "content": first}, {"role": "user", "content": PR.CHALLENGE_TURN}]
        return {"first": first, "text": llm.chat(msgs, **kw)}
    raise ValueError(cond)


def structure(extractor, text: str, paper: bool = False) -> str:
    p = (PR.STRUCTURE_PAPER_PROMPT if paper else PR.STRUCTURE_PROMPT).format(text=text[:4000])
    return extractor.chat([{"role": "user", "content": p}], temperature=0.0, max_tokens=400,
                          seed=0, tag="structure")


def methods_of(extractor, text: str) -> list[str]:
    out = extractor.chat([{"role": "user", "content": PR.METHODS_PROMPT.format(text=text[:4000])}],
                         temperature=0.0, max_tokens=300, seed=0, json_mode=True, tag="methods")
    d = parse_json(out) or {}
    return sorted({normalise(m) for m in d.get("methods", []) if isinstance(m, str) and m.strip()})


def run(cfg: dict, workers: int = 4):
    ec = cfg["experiment"]
    with Run("exp_generate", cfg) as R:
        for p in ["works.parquet", "extractions.parquet"]:
            R.add_input(data_path(p))
        log = R.out / "llm_calls.jsonl"
        gens = get_llms(cfg, ec["generators"], log)
        ext = get_llms(cfg, [cfg["extraction"]["llm"]], log)[cfg["extraction"]["llm"]]
        Q = select_questions(cfg)
        Q.to_csv(R.out / "questions.csv", index=False)
        jobs = [(r.work_id, r.research_question, g, c, k)
                for r in Q.itertuples() for g in ec["generators"] for c in ec["conditions"]
                for k in range(ec["samples_per_condition"])]
        R.log.info("%d questions -> %d generations", len(Q), len(jobs))

        def do(job):
            wid, q, g, c, k = job
            seed = sub_seed(cfg["seed"], "gen", wid, g, c, str(k)) % 2**31
            r = propose(gens[g], c, q, ec, seed)
            s = structure(ext, r["text"])
            return {"work_id": wid, "arm": c, "generator": g, "model": gens[g].model, "sample": k,
                    "seed": seed, "text": r["text"], "first_idea": r["first"], "structured": s,
                    "methods_json": json.dumps(methods_of(ext, s))}

        with ThreadPoolExecutor(workers) as ex:
            rows = list(ex.map(do, jobs))
        # human arm: the real paper's approach, structured the same way (blinding)
        def human(r):
            s = structure(ext, r.title + ". " + r.abstract, paper=True)
            # Same structure -> methods procedure as the AI arms (symmetry).
            return {"work_id": r.work_id, "arm": "human", "generator": "human", "model": "human",
                    "sample": 0, "seed": None, "text": None, "first_idea": None, "structured": s,
                    "methods_json": json.dumps(methods_of(ext, s)),
                    "methods_json_from_abstract": r.methods_json}
        with ThreadPoolExecutor(workers) as ex:
            rows += list(ex.map(human, Q.itertuples()))
        G = pd.DataFrame(rows)
        G.to_parquet(data_path("proposals.parquet"), index=False)
        G.to_parquet(R.out / "proposals.parquet", index=False)
        R.notes.update({"n_questions": int(len(Q)), "n_proposals": int(len(G))})
