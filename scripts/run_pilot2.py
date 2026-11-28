# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Exploratory pilot, run 2 (the single reported pilot run).

Runs the REVISED design (v0.3) once on the saved pilot sample of the two
held-out fields, with BGE embeddings. Run 1 (TF-IDF, original design) is
kept as a superseded, disclosed run; it is not re-analysed here.

Usage (from the project root):
  MONO_DATA_DIR=pilot2/data MONO_RUNS_DIR=pilot2/runs \\
  python scripts/run_pilot2.py --sample <works_pilot_sample.parquet> \\
      --bge-vectors <bge_vectors.npy> --bge-index <bge_index.parquet>

Pilot-only settings (everything else is the confirmatory config/study.yaml):
  * fields = Neuroscience, Physics and Astronomy (held out from the real study)
  * unit = subfield, clustered on subfield. With only 2 fields, field-level
    cells would give 2 clusters and no valid inference. Simulation showed that
    subfield cells clustered on subfield give too many false positives
    (about 25% at alpha .05), so treat pilot p-values as optimistic.
  * sample_per_cell = min_cell_size = 50 (restricted subfield-years are small)
  * method extraction = lexicon (no LLM)
"""
import argparse, copy, json, os, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
if "MONO_DATA_DIR" not in os.environ or "MONO_RUNS_DIR" not in os.environ:
    sys.exit("set MONO_DATA_DIR and MONO_RUNS_DIR (e.g. pilot2/data, pilot2/runs)")

import pandas as pd
from monoculture.config import load_config
from monoculture import pilot, embed, extract, panel, did, multiverse, index, report
from monoculture.periods import period_of
from monoculture.provenance import Run, data_path

ap = argparse.ArgumentParser()
ap.add_argument("--sample", required=True)
ap.add_argument("--bge-vectors")
ap.add_argument("--bge-index")
ap.add_argument("--smoke-test", action="store_true", help="code check on fake data: offline TF-IDF")
a = ap.parse_args()

cfg = copy.deepcopy(load_config())
fd = cfg["field_data"]
fd["fields"] = list(pilot.PILOT_FIELDS)
fd["unit"] = "subfield"
fd["sample_per_cell"] = 50
fd["min_cell_size"] = 50
cfg["did"]["cluster_by"] = "field"          # = subfield in the panel
cfg["extraction"].update({"backend": "lexicon", "max_papers": 200000, "validation_sample": 200})
if a.smoke_test:
    cfg["embedding"].update({"backend": "tfidf", "model": "tfidf (smoke test only)"})
    cfg["did"]["wild_bootstrap_reps"] = 99
if a.bge_vectors:
    cfg["embedding"]["precomputed"] = {"vectors": a.bge_vectors, "index": a.bge_index}
cfg["pilot_mode"] = "holdout_run2"
cfg["pilot_source"] = "OpenAlex parquet snapshot 2026-10-14; sample saved as pilot_sample/works_pilot_sample.parquet"
cfg["pilot_run1_superseded"] = "TF-IDF + original design, 2026-11-06; disclosed, not reported as results"

with Run("pilot_ingest", cfg) as R:
    W = pd.read_parquet(a.sample)
    W = W[W["field"].isin(fd["fields"])].copy()
    W["period"] = pd.to_datetime(W["publication_date"]).dt.date.map(lambda d: period_of(d, fd["period"]))
    out = data_path("works.parquet")
    W.to_parquet(out, index=False)
    R.add_input(Path(a.sample)); R.add_output(out)
    R.notes.update({"n_works": int(len(W)), "source": cfg["pilot_source"]})

embed.run(cfg)
extract.run(cfg)
od = Path(os.environ["MONO_RUNS_DIR"]).parent
(od / "FEASIBILITY.md").write_text(pilot.feasibility(cfg, od))
panel.run(cfg)
r = did.run(cfg)
mv = multiverse.run(cfg)
index.run(cfg)
json.dump({"did": r, "multiverse": mv}, open(od / "pilot2_results.json", "w"), indent=2, default=float)
report.run(cfg)
print("PILOT RUN 2 DONE; headline:", r.get("headline"))
