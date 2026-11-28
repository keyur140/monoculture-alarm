# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Pre-registration pilot on a small slice of REAL data (laptop, CPU only).

Two modes:
  feasibility  (default) checks that the study can work: data volume, abstract
               and country coverage, cell sizes, extraction hit rate. It does
               NOT compute any treated-vs-control diversity comparison, so the
               main hypothesis stays untested until after preregistration.
  holdout      also runs panel + DiD on the pilot fields. Those fields are then
               written to config as excluded from the confirmatory analysis.

Everything goes to pilot/ (data + runs), never to data/ or runs/.
Report: pilot/PILOT_REPORT.md  (disclose it in the preregistration).
"""
from __future__ import annotations
import copy
import json
import os
from pathlib import Path

PILOT_FIELDS = ["Neuroscience", "Physics and Astronomy"]


def pilot_cfg(cfg: dict, mode: str) -> dict:
    c = copy.deepcopy(cfg)
    fd = c["field_data"]
    fd["fields"] = PILOT_FIELDS
    fd["max_works_per_query"] = 600
    fd["sample_per_cell"] = 150
    fd["min_cell_size"] = 60
    c["embedding"].update({"backend": "sentence_transformers",
                           "model": "sentence-transformers/all-MiniLM-L6-v2", "batch_size": 64})
    c["extraction"].update({"backend": "lexicon", "max_papers": 100000, "validation_sample": 100})
    c["diversity"]["n_bootstrap"] = 30
    c["did"]["wild_bootstrap_reps"] = 199
    c["pilot_mode"] = mode
    return c


def feasibility(cfg: dict, out: Path) -> str:
    import pandas as pd
    from .provenance import data_path
    from .panel import assign_groups
    W = pd.read_parquet(data_path("works.parquet"))
    E = pd.read_parquet(data_path("extractions.parquet"))
    g = assign_groups(W, cfg)
    n = len(W)
    has_c = W["countries"].map(lambda x: len(x) > 0).mean()
    cells = g.groupby(["field", "group", "period"]).size().rename("n").reset_index()
    cells.to_csv(out / "cell_sizes.csv", index=False)
    small = (cells["n"] < cfg["field_data"]["min_cell_size"]).mean()
    hit = E["methods_json"].map(lambda s: len(json.loads(s)) > 0).mean()
    by_group = g["group"].value_counts().to_dict()
    lines = [
        "# Pilot report (feasibility, result hidden)", "",
        f"Fields: {', '.join(cfg['field_data']['fields'])}", "",
        "| Check | Value |", "|---|---|",
        f"| Papers fetched (English, with abstract) | {n:,} |",
        f"| Papers with author-country info | {has_c:.1%} |",
        f"| Papers in 'access' group | {by_group.get('access', 0):,} |",
        f"| Papers in 'restricted' group | {by_group.get('restricted', 0):,} |",
        f"| Excluded (mixed or unknown country) | {n - len(g):,} ({(n - len(g)) / max(n, 1):.1%}) |",
        f"| Cells ({cfg['field_data'].get('unit', 'field')} x group x {cfg['field_data']['period']}) | {len(cells)} |",
        f"| Cells below minimum size | {small:.1%} |",
        f"| Smallest cell / median cell | {cells['n'].min()} / {int(cells['n'].median())} |",
        f"| Lexicon method extraction hit rate | {hit:.1%} |",
        "",
        "No treated-vs-control diversity comparison was computed.",
        "Hand-check: runs/*_extract/outputs/VALIDATE_ME_extraction_sample.csv",
    ]
    return "\n".join(lines)


def run(cfg: dict, mode: str = "feasibility"):
    from .config import ROOT
    os.environ["MONO_DATA_DIR"] = str(ROOT / "pilot" / "data")
    os.environ["MONO_RUNS_DIR"] = str(ROOT / "pilot" / "runs")
    import importlib
    from . import provenance
    importlib.reload(provenance)
    from . import fetch_openalex, embed, extract, panel, did
    for m in (fetch_openalex, embed, extract, panel, did):
        importlib.reload(m)
    c = pilot_cfg(cfg, mode)
    fetch_openalex.run(c)
    embed.run(c)
    extract.run(c)
    out = ROOT / "pilot"
    rep = feasibility(c, out)
    if mode == "holdout":
        panel.run(c)
        res = did.run(c)
        rep += ("\n\n## Holdout DiD (exploratory, these fields are EXCLUDED from the confirmatory study)\n\n"
                f"Primary metric {res['primary']['outcome']}: beta = {res['primary'].get('beta_sd')}, "
                f"95% CI {res['primary'].get('ci95')}, p_wild = {res['primary'].get('p_wild')}\n")
        ex = ROOT / "config" / "pilot_holdout_fields.json"
        ex.write_text(json.dumps({"exclude_from_confirmatory": PILOT_FIELDS}, indent=2))
    (out / "PILOT_REPORT.md").write_text(rep + "\n")
    print(rep)
