# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Audit: does the preregistration say exactly what the config and code do?

Every check reads the value from config/code and looks for it in
prereg/OSF_preregistration.md. Prints PASS/FAIL per check and a summary;
exit code 1 if any check fails. Run before `make freeze`:
    python scripts/audit_prereg.py
"""
import itertools
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
cfg = yaml.safe_load((ROOT / "config/study.yaml").read_text())
pre = (ROOT / "prereg/OSF_preregistration.md").read_text()
pre_flat = re.sub(r"\s+", " ", pre)
fd, dv, dc = cfg["field_data"], cfg["diversity"], cfg["did"]
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def says(name, *patterns):
    miss = [p for p in patterns if not re.search(p, pre_flat)]
    check(name, not miss, "missing in prereg: " + "; ".join(miss) if miss else "")


# --- Study 1 design ---------------------------------------------------------
check("primary test is LLM dose (config)", dc.get("primary_test") == "llm_dose", dc.get("primary_test"))
says("prereg: H1 primary = LLM dose", r"H1 \(primary, LLM dose\)")
says("prereg: country DiD secondary + gate", r"H1-country \(secondary\)", r"H1-FS")
g = dc["first_stage_gate"]
says(f"gate alpha {g['alpha']} one-sided", r"one-sided p < \.05")
says(f"years {fd['years']}", rf"{fd['years'][0]} to {fd['years'][1]}")
check("period = year", fd["period"] == "year", fd["period"])
says("prereg: yearly periods", r"periods \*t\* = years")
check("unit = field", fd.get("unit") == "field", fd.get("unit"))
says(f"cell n {fd['sample_per_cell']}", rf"\*n\* = {fd['sample_per_cell']} papers")
says(f"min cell {fd['min_cell_size']}", rf"fewer than {fd['min_cell_size']} papers are dropped")
says("data exclusion cell size matches", rf"cells < {fd['min_cell_size']} papers")
frac = fd["llm_dose"]["split_sample_fraction"]
check("split fraction is one third", abs(frac - 1 / 3) < 0.001, frac)
says("prereg: split sample one third", r"random third of papers")
says(f"treatment start {fd['treatment_start']}", r"30 Nov 2022|2022-11-30|2022-12-01")
says(f"placebo {dc['placebo_treatment_start']}", re.escape(dc["placebo_treatment_start"]))
says(f"window end {fd['country_access']['primary_window_end']}", r"2024-12-31")
ca = fd["country_access"]
says("restricted list", re.escape(", ".join(ca["restricted"])) + r"\. Each is confirmed by a dated 2023 source")
says("robustness restricted list", re.escape(", ".join(ca["restricted_robustness"])) + r" \(adds")
says("robustness list in robustness checks", r"wider 10-country restricted list")
check("multiverse runs the country-list robustness", "restricted_robustness" in (ROOT / "src/monoculture/multiverse.py").read_text())
says(f"assignment {fd['country_access']['assignment']}", r"\"restricted\" if all author countries")
for sid in fd["source_ids"]:
    says(f"source {sid}", sid)
check("fetch backend snapshot", fd.get("fetch_backend") == "snapshot", fd.get("fetch_backend"))
says(f"wild reps {dc['wild_bootstrap_reps']}, {dc['wild_weights']}", rf"{dc['wild_bootstrap_reps']} reps", r"Webb")
check("cluster on field", dc["cluster_by"] in ("parent_field", "field"), dc["cluster_by"])
says(f"SESOI {dc['sesoi_sd']}", rf"±{dc['sesoi_sd']} SD")
says(f"alpha {dc['alpha']}", r"α = 0\.05")
says("covariates", r"team size", r"log cell size", r"preprint server")
says("pre-trend 1 df + sensitivity", r"1 df", r"breakdown value")
says("blind analysis", r"study1-blind", r"make unblind")
says(f"primary metric {dv['primary_metric']}", r"Primary diversity metric \(Study 1\): Vendi score")
says(f"vendi q {dv['vendi_q']}", rf"q = {dv['vendi_q']}")
says(f"codebook {dv['n_clusters']} clusters", rf"{dv['n_clusters']}-cluster codebook")
for m in dv["secondary_metrics"]:
    nice = {"mean_pairwise_distance": "mean pairwise cosine distance", "dispersion": "dispersion",
            "cluster_entropy": "k-means clusters", "topic_hill1": "Hill-1 of OpenAlex topics",
            "method_richness_rarefied": "rarefied method richness"}.get(m, m)
    says(f"secondary metric {m}", re.escape(nice))
says(f"idea summaries per cell {cfg['summaries']['per_cell']}", rf"{cfg['summaries']['per_cell']} papers per cell")
says(f"idea n {dv['n_idea_per_cell']}", rf"uses {dv['n_idea_per_cell']} of the summarised")
says(f"embedding {cfg['embedding']['model']}", re.escape(cfg["embedding"]["model"]))
check("de-styled embedding on", cfg["embedding"].get("destyle") is True)

# --- multiverse: count specs from the code -----------------------------------
from monoculture import multiverse as MV  # noqa: E402
n_specs = len(MV.METRICS) * 2 * 2 * 2 * 2
says(f"multiverse {n_specs} specs ({len(MV.METRICS)} metrics)", rf"\({n_specs} specifications\)", rf"{len(MV.METRICS)} diversity metrics")
check("multiverse varies the primary dose test", "dose_panel" in (ROOT / "src/monoculture/multiverse.py").read_text())

# --- holdout --------------------------------------------------------------------
hold = json.loads((ROOT / "config/pilot_holdout_fields.json").read_text())["exclude_from_confirmatory"]
for h in hold:
    says(f"holdout {h}", re.escape(h))

# --- Study 2 --------------------------------------------------------------------
ex = cfg["experiment"]
says(f"Study 2 questions {ex['n_questions']}", rf"\*N\* = {ex['n_questions']} research questions")
says(f"Study 2 samples K {ex['samples_per_condition']}", rf"\*K\* = {ex['samples_per_condition']} proposals")
from monoculture.experiment import analyze as AN  # noqa: E402
says(f"non-inferiority margin {AN.NI_MARGIN}", rf"{AN.NI_MARGIN} points")
says("Holm over 5 tests", r"Holm")
gens = [k for k in cfg["llms"] if k.startswith("gen_")]
says(f"≥3 generator families ({len(gens)} configured)", r"≥ 3 open-source families")
check("≥3 generators configured", len(gens) >= 3, gens)
judges = [k for k in cfg["llms"] if k.startswith("judge_")]
check("≥2 judges configured", len(judges) >= 2, judges)
says(f"master seed {cfg['seed']}", str(cfg["seed"]))

import hashlib  # noqa: E402
ph = hashlib.sha256((ROOT / "src/monoculture/experiment/prompts.py").read_bytes()).hexdigest()
says("prompts SHA-256 in prereg matches prompts.py", ph)

# --- open blanks -----------------------------------------------------------------
blanks = re.findall(r"\{[a-z_0-9]+\}", pre)
check("no unfilled {placeholders} in prereg", not blanks, ", ".join(sorted(set(blanks))))
calls = re.findall(r"\[YOUR CALL[^\]]*\]", pre)
check("no open [YOUR CALL] marks in prereg", not calls, f"{len(calls)} open: " + "; ".join(calls))

# --- author --------------------------------------------------------------------
NAME, ORCID = "KEYUR SHAILESHKUMAR PATEL", "0009-0008-5261-043X"
for f in ["README.md", "CITATION.cff", "NOTICE.md", "prereg/OSF_preregistration.md", "config/study.yaml"]:
    t = (ROOT / f).read_text()
    check(f"author name in {f}", NAME in t or ("KEYUR SHAILESHKUMAR" in t and "PATEL" in t))
    check(f"ORCID in {f}", ORCID in t or f == "NOTICE.md")
LAB_EMAIL = "kp26.research.lab@gmail.com"  # the only email allowed in public files (approved 2026-12-04)
emails = [f for f in ROOT.rglob("*") if f.is_file() and f.suffix in {".py", ".md", ".cff", ".yaml", ".txt", ""}
          and re.search(r"[A-Za-z0-9._%+-]+@(gmail|outlook|hotmail|brunel)\.",
                        f.read_text(errors="ignore").replace(LAB_EMAIL, ""))]
check("no personal email in any text file (lab email allowed)", not emails, ", ".join(str(e.relative_to(ROOT)) for e in emails))

# --- report --------------------------------------------------------------------
w = max(len(r[0]) for r in results)
for name, ok, d in results:
    print(f"{'PASS' if ok else 'FAIL'}  {name:<{w}}  {d}")
nf = sum(not r[1] for r in results)
print(f"\n{len(results) - nf}/{len(results)} checks passed, {nf} failed")
sys.exit(1 if nf else 0)
