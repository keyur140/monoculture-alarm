# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Command line:  python -m monoculture <stage> [--config path]

Real study, in order:
  pin           record exact model versions (HF commit, Ollama digests) -> config/model_pins.json
  freeze        hash prereg + config + code (do this BEFORE fetch; upload to OSF)
  fetch         OpenAlex metadata for the configured preprint servers, from the
                dated parquet snapshot (default) or the live API
  embed         embeddings with the open-source model in config
  extract       methods/datasets/research questions via open-source LLM
  summarize     idea summaries (neutral template) for a seeded sample per cell
  panel         build field x group x period diversity panel
  did           difference-in-differences, event study, placebo (add --blind
                for the blind-analysis pass on shuffled treatment)
  multiverse    specification curve over every defensible analysis choice
  index         the open Idea Diversity Index dataset (field x half-year)
  exp-generate  Study 2 proposals (3 AI conditions + real papers)
  exp-judge     blind LLM judging
  exp-analyze   preregistered Study 2 tests
  report        HTML/Markdown report + SHA256SUMS
  all           every stage above in order (after freeze)
Checks:
  validate      simulated data with planted effect: pipeline must recover it
  power         power analysis for the preregistration
  pilot         small real-data pilot (feasibility; --mode holdout to see a result)
  demo          whole pipeline offline on simulated data + mock LLM
  prompts-hash  SHA-256 of the prompts file
"""
from __future__ import annotations
import argparse
import os
import sys

from .config import load_config, load_env


def main(argv=None):
    ap = argparse.ArgumentParser(prog="monoculture")
    ap.add_argument("stage")
    ap.add_argument("--config", default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--sims", type=int, default=40)
    ap.add_argument("--mode", default="feasibility")
    ap.add_argument("--blind", action="store_true", help="blind analysis: shuffle treatment across cells")
    a = ap.parse_args(argv)
    load_env()
    cfg = load_config(a.config)
    if a.blind:
        cfg["did"]["blind"] = True
    s = a.stage
    if s == "pin":
        from . import pin; pin.run(cfg)
    elif s == "freeze":
        from . import freeze; freeze.run(cfg)
    elif s == "fetch":
        if cfg["field_data"].get("fetch_backend", "api") == "snapshot":
            from . import fetch_snapshot; fetch_snapshot.run(cfg)
        else:
            from . import fetch_openalex; fetch_openalex.run(cfg)
    elif s == "embed":
        from . import embed; embed.run(cfg)
    elif s == "extract":
        from . import extract; extract.run(cfg, a.workers)
    elif s == "summarize":
        from . import summarize; summarize.run(cfg, max(a.workers, 4))
    elif s == "panel":
        from . import panel; panel.run(cfg)
    elif s == "did":
        from . import did; did.run(cfg)
    elif s == "multiverse":
        from . import multiverse; multiverse.run(cfg)
    elif s == "index":
        from . import index; index.run(cfg)
    elif s == "exp-generate":
        from .experiment import generate; generate.run(cfg, a.workers)
    elif s == "exp-judge":
        from .experiment import judge; judge.run(cfg, a.workers)
    elif s == "exp-analyze":
        from .experiment import analyze; analyze.run(cfg)
    elif s == "report":
        from . import report; report.run(cfg)
    elif s == "validate":
        from . import validate; validate.run_validate(cfg)
    elif s == "power":
        from . import validate; validate.run_power(cfg, sims=a.sims)
    elif s == "prompts-hash":
        from .config import ROOT
        from .provenance import sha256_file
        print(sha256_file(ROOT / "src/monoculture/experiment/prompts.py"))
    elif s == "all":
        for st in ["fetch", "embed", "extract", "summarize", "panel", "did", "multiverse", "index", "exp-generate", "exp-judge", "exp-analyze", "report"]:
            print(f"\n===== {st} =====")
            main([st] + (["--config", a.config] if a.config else []) + ["--workers", str(a.workers)])
    elif s == "pilot":
        from . import pilot; pilot.run(cfg, a.mode)
    elif s == "demo":
        run_demo(cfg, a.workers)
    else:
        ap.error(f"unknown stage {s}")


def run_demo(cfg, workers):
    """Offline end-to-end check: simulated corpus, mock LLM, tfidf embeddings.
    Writes to demo/ so it never touches real data."""
    import copy
    from .config import ROOT
    os.environ["LLM_A_BASE_URL"] = "mock://"
    os.environ.setdefault("LLM_A_API_KEY", "mock")
    # re-import provenance paths pointing at demo/
    os.environ["MONO_DATA_DIR"] = str(ROOT / "demo" / "data")
    os.environ["MONO_RUNS_DIR"] = str(ROOT / "demo" / "runs")
    import importlib
    from . import provenance
    importlib.reload(provenance)
    from . import (simulate, panel, did, report, validate, embed, extract, multiverse, index, summarize)
    from .experiment import generate, judge, analyze
    for m in (simulate, panel, did, report, validate, embed, extract, multiverse, index, summarize,
              generate, judge, analyze):
        importlib.reload(m)
    cfg = copy.deepcopy(cfg)
    cfg["embedding"]["backend"] = "tfidf"
    cfg["diversity"]["n_bootstrap"] = 30
    cfg["did"]["wild_bootstrap_reps"] = 199
    cfg["experiment"].update({"n_questions": 40, "samples_per_condition": 3})
    print("demo: simulating corpus with a planted narrowing effect ...")
    simulate.simulate(cfg, effect=0.25, seed=5, n_fields=8)
    cfg["extraction"]["max_papers"] = 3000
    extract.run(cfg, workers)
    cfg["summaries"]["per_cell"] = 40
    cfg["diversity"]["n_idea_per_cell"] = 20
    summarize.run(cfg, workers)
    panel.run(cfg)
    did.run(cfg)
    multiverse.run(cfg)
    index.run(cfg)
    validate.run_validate(cfg)
    generate.run(cfg, workers)
    judge.run(cfg, workers)
    analyze.run(cfg)
    report.run(cfg)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    main()
