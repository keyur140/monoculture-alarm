# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Stage 1c: extract research question, methods and datasets from abstracts.

Two backends:
* llm      structured extraction with an open-source model (default)
* lexicon  deterministic keyword matching (no LLM; lower recall, fully
           transparent). Used as a robustness check and fallback.

Method names are normalised (lower case, singular, stripped of
parentheses/acronyms) so "Convolutional Neural Networks (CNNs)" and
"convolutional neural network" count as one method.
"""
from __future__ import annotations
import json
import re
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from .llm import get_llms, parse_json
from .provenance import Run, data_path

EXTRACT_PROMPT = """You extract structured facts from a scientific abstract.
Return ONLY a JSON object with these keys:
  "research_question": one sentence stating the question the paper asks, WITHOUT naming the method used,
  "methods": list of the specific methods, models, algorithms or experimental techniques the paper USES (not ones it only mentions),
  "datasets": list of named datasets, cohorts, organisms or data sources used,
  "task": a short (2-5 word) name of the research task.
Use short canonical names (e.g. "random forest", "CRISPR-Cas9 knockout", "RNA-seq", "transformer").
Abstract:
\"\"\"{text}\"\"\""""

# Small transparent lexicon for the no-LLM fallback. Extend as needed.
LEXICON = [
    "transformer", "large language model", "bert", "gpt", "convolutional neural network",
    "recurrent neural network", "lstm", "graph neural network", "diffusion model",
    "variational autoencoder", "generative adversarial network", "reinforcement learning",
    "random forest", "gradient boosting", "xgboost", "support vector machine",
    "logistic regression", "linear regression", "bayesian", "markov chain monte carlo",
    "gaussian process", "k-means", "principal component analysis", "monte carlo",
    "finite element", "molecular dynamics", "density functional theory", "crispr",
    "rna-seq", "single-cell rna sequencing", "chip-seq", "mass spectrometry",
    "western blot", "flow cytometry", "mendelian randomization", "genome-wide association",
    "phylogenetic", "mouse model", "zebrafish", "organoid", "cryo-em", "x-ray crystallography",
    "fmri", "eeg", "randomized controlled trial", "cohort study", "meta-analysis",
    "difference-in-differences", "instrumental variable", "agent-based model",
    "contrastive learning", "self-supervised", "fine-tuning", "knowledge distillation",
    "attention mechanism", "federated learning", "transfer learning", "simulation",
    "survey", "case study", "qualitative interview",
]


def normalise(name: str) -> str:
    s = name.lower().strip()
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"[^a-z0-9\-+ ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    if s.endswith("ies"):
        s = s[:-3] + "y"
    elif s.endswith("s") and not s.endswith("ss") and len(s) > 4:
        s = s[:-1]
    return s


def lexicon_extract(text: str) -> dict:
    t = text.lower()
    methods = sorted({normalise(m) for m in LEXICON if m in t})
    return {"research_question": None, "methods": methods, "datasets": [], "task": None}


def llm_extract(llm, text: str) -> dict:
    out = llm.chat([{"role": "user", "content": EXTRACT_PROMPT.format(text=text[:4000])}],
                   temperature=0.0, max_tokens=500, seed=0, json_mode=True, tag="extract")
    d = parse_json(out) or {}
    return {"research_question": d.get("research_question"),
            "methods": sorted({normalise(m) for m in (d.get("methods") or []) if isinstance(m, str) and m.strip()}),
            "datasets": sorted({normalise(m) for m in (d.get("datasets") or []) if isinstance(m, str) and m.strip()}),
            "task": d.get("task"), "parse_ok": bool(d)}


def run(cfg: dict, workers: int = 4):
    ec = cfg["extraction"]
    with Run("extract", cfg) as R:
        src = data_path("works.parquet")
        R.add_input(src)
        df = pd.read_parquet(src)
        if len(df) > ec["max_papers"]:
            df = df.sample(ec["max_papers"], random_state=cfg["seed"])
        texts = (df["title"].fillna("") + ". " + df["abstract"].fillna("")).tolist()
        if ec["backend"] == "llm":
            llm = get_llms(cfg, [ec["llm"]], R.out / "llm_calls.jsonl")[ec["llm"]]
            with ThreadPoolExecutor(workers) as ex:
                res = list(ex.map(lambda t: llm_extract(llm, t), texts))
        else:
            res = [lexicon_extract(t) for t in texts]
        ex_df = pd.DataFrame(res)
        ex_df.insert(0, "work_id", df["work_id"].values)
        ex_df["methods_json"] = ex_df["methods"].map(json.dumps)
        ex_df["datasets_json"] = ex_df["datasets"].map(json.dumps)
        out = data_path("extractions.parquet")
        ex_df.drop(columns=["methods", "datasets"]).to_parquet(out, index=False)
        R.add_output(out)
        # Hand-validation sheet: YOU check these for accuracy (report in paper)
        val = ex_df.sample(min(ec["validation_sample"], len(ex_df)), random_state=1)
        val = val.merge(df[["work_id", "title", "abstract"]], on="work_id")
        val["correct_methods(y/n)"] = ""
        val["missed_methods"] = ""
        val[["work_id", "title", "abstract", "research_question", "methods_json",
             "datasets_json", "correct_methods(y/n)", "missed_methods"]].to_csv(
            R.out / "VALIDATE_ME_extraction_sample.csv", index=False)
        R.notes.update({"backend": ec["backend"], "n": int(len(ex_df)),
                        "parse_ok_rate": float(ex_df.get("parse_ok", pd.Series([True])).mean())})
