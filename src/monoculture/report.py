# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Build the final report from the latest successful run of every stage.

Outputs reports/<stamp>/:
  report.html     standalone (figures embedded), for reading / sharing
  report.md       same content as Markdown
  SHA256SUMS.txt  hash of every data file and run output (verify with
                  `sha256sum -c SHA256SUMS.txt` from the project root)
  manifests.json  all stage manifests used
"""
from __future__ import annotations
import base64
import datetime as dt
import html
import json
from pathlib import Path

from .config import ROOT
from .provenance import DATA, RUNS, sha256_file


def latest_runs() -> dict[str, Path]:
    led = RUNS / "LEDGER.jsonl"
    out = {}
    if not led.exists():
        return out
    for line in led.read_text().splitlines():
        r = json.loads(line)
        if r["status"] == "ok":
            out[r["stage"]] = RUNS / r["run_id"]
    return out


def _img(p: Path) -> str:
    if not p.exists():
        return ""
    b = base64.b64encode(p.read_bytes()).decode()
    return f'<img src="data:image/png;base64,{b}" style="max-width:100%">'


def _fmt(x, nd=3):
    if isinstance(x, float):
        return f"{x:.{nd}g}" if abs(x) < 1e-3 and x != 0 else f"{x:.{nd}f}"
    if isinstance(x, list):
        return "[" + ", ".join(_fmt(v, nd) for v in x) + "]"
    return html.escape(str(x))


def _table(rows: list[dict], cols: list[str]) -> str:
    h = "<tr>" + "".join(f"<th>{c}</th>" for c in cols) + "</tr>"
    b = "".join("<tr>" + "".join(f"<td>{_fmt(r.get(c, ''))}</td>" for c in cols) + "</tr>" for r in rows)
    return f"<table>{h}{b}</table>"


def _md_table(rows, cols):
    s = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    for r in rows:
        s += "| " + " | ".join(str(_fmt(r.get(c, ""))) for c in cols) + " |\n"
    return s


CSS = """body{font-family:system-ui,sans-serif;max-width:980px;margin:2rem auto;padding:0 16px;
line-height:1.5;color:#1d1d1f;background:#fff}table{border-collapse:collapse;margin:.6rem 0 1.2rem;
font-size:.85rem;display:block;overflow-x:auto}td,th{border:1px solid #ddd;padding:4px 8px;text-align:left}
th{background:#f4f4f6}code{background:#f4f4f6;padding:1px 4px;border-radius:3px}
.warn{background:#fff6e5;border-left:4px solid #e0a000;padding:.6rem 1rem}
@media (prefers-color-scheme: dark){body{background:#151516;color:#eee}th{background:#26262a}
td,th{border-color:#333}code{background:#26262a}.warn{background:#2c2410}}"""


def run(cfg: dict):
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    pilot = bool(cfg.get("pilot_mode"))
    out = (RUNS.parent / "reports" / stamp) if pilot else (ROOT / "reports" / stamp)
    out.mkdir(parents=True, exist_ok=True)
    L = latest_runs()
    H, M = [], []
    demo = "demo" in RUNS.parts
    H.append(f"<h1>Monoculture Alarm: results report</h1><p>Generated {stamp} UTC. "
             f"Design: <code>{cfg['field_data']['design']}</code>, primary metric "
             f"<code>{cfg['diversity']['primary_metric']}</code>.</p>")
    M.append(f"# Monoculture Alarm: results report\n\nGenerated {stamp} UTC.\n")
    au = cfg.get("author") or {}
    if au:
        orc = au.get("orcid", "")
        affs = "; ".join(au.get("affiliations", []))
        H.append(f"<p><b>Author:</b> {html.escape(au.get('name',''))} "
                 f"(<a href='https://orcid.org/{orc}'>ORCID {orc}</a>). {html.escape(affs)}.<br>"
                 f"<i>{html.escape(au.get('note',''))}</i></p>")
        M.append(f"**Author:** {au.get('name','')} (ORCID https://orcid.org/{orc}). {affs}.\n\n_{au.get('note','')}_\n")
    if "did" in L and json.loads((L["did"] / "outputs" / "did_results.json").read_text()).get("blind"):
        H.append('<p class="warn">BLINDED ANALYSIS: treatment values were shuffled across cells. '
                 'Numbers below check the pipeline only; they are NOT the result.</p>')
        M.append("> **BLINDED ANALYSIS**: treatment shuffled across cells. Not the result.\n")
    if pilot:
        H.append('<p class="warn">EXPLORATORY PILOT (before preregistration). Fields used here are '
                 'EXCLUDED from the confirmatory study. Not a confirmatory result.</p>')
        M.append("> **EXPLORATORY PILOT** (before preregistration). Pilot fields are excluded from the confirmatory study. Not a confirmatory result.\n")
    if demo:
        H.append('<p class="warn">DEMO RUN: simulated data and/or mock LLM. Numbers below test the '
                 'pipeline only and have no scientific meaning.</p>')
        M.append("> **DEMO RUN**: simulated data / mock LLM. Not scientific results.\n")

    if "validate" in L:
        v = json.loads((L["validate"] / "outputs" / "validation.json").read_text())
        H.append("<h2>0. Pipeline validation (simulated data, planted effect)</h2>")
        H.append(_table([{"check": k, "passed": val} for k, val in v["checks"].items()], ["check", "passed"]))
        rows = [{"scenario": k, **{kk: v[k].get(kk) for kk in ["beta_sd", "p_cluster", "p_wild", "pretrend_p"]}}
                for k in v if k.startswith(("planted", "null"))]
        H.append(_table(rows, ["scenario", "beta_sd", "p_cluster", "p_wild", "pretrend_p"]))
        H.append(_img(L["validate"] / "outputs" / "fig_did.png"))
        M.append("## 0. Pipeline validation\n\n" + _md_table(
            [{"check": k, "passed": val} for k, val in v["checks"].items()], ["check", "passed"]))
    if "power" in L:
        import pandas as pd
        S = pd.read_csv(L["power"] / "outputs" / "power_summary.csv").to_dict(orient="records")
        H.append("<h2>Power analysis (simulated)</h2>" + _table(S, ["effect", "power", "mean_beta_sd"]))
        M.append("## Power analysis\n\n" + _md_table(S, ["effect", "power", "mean_beta_sd"]))

    if "did" in L:
        r = json.loads((L["did"] / "outputs" / "did_results.json").read_text())
        H.append("<h2>1. Field data: difference-in-differences</h2>")
        H.append("<p>Negative beta = diversity fell more in the treated group after ChatGPT (in SD units of the pre-period outcome).</p>")
        dose_first = r.get("primary_test") == "llm_dose" and "country_secondary" in r
        if dose_first:
            H.append("<p>Primary test: <b>LLM-dose DiD</b> (beta per SD of a cell's rise in LLM-style "
                     "vocabulary). The country-access DiD is a secondary analysis.</p>")
            rows = [dict(label="PRIMARY (dose)", **r["primary"])] + \
                   [dict(label="secondary (dose)", **x) for x in r["secondary"]] + \
                   [dict(label="placebo (fake date, dose)", **r["placebo"])]
            if "full_window" in r:
                rows.append(dict(label="full window (incl. 2025+, dose)", **r["full_window"]))
            c = r["country_secondary"]
            rows += [dict(label="country first stage (LLM vocabulary)", **r["first_stage_marker_rate"]),
                     dict(label="COUNTRY DiD (secondary)", **c["primary"])] + \
                    [dict(label="country secondary", **x) for x in c["secondary"]] + \
                    [dict(label="country placebo", **c["placebo"])]
        else:
            rows = [dict(label="PRIMARY", **r["primary"])] + [dict(label="secondary", **x) for x in r["secondary"]] + \
                   [dict(label="first stage (LLM vocabulary)", **r["first_stage_marker_rate"]),
                    dict(label="placebo (fake date)", **r["placebo"])]
            if "full_window" in r:
                rows.append(dict(label="full window (incl. 2025+)", **r["full_window"]))
            if "dose_primary" in r:
                rows.append(dict(label="DOSE design (fallback headline)", **r["dose_primary"]))
                rows += [dict(label="dose secondary", **x) for x in r.get("dose_secondary", [])]
        g = r.get("first_stage_gate")
        gate_md = ""
        if g:
            verdict = "PASSED" if g.get("passed") else "FAILED"
            txt = (f"{'Country-design first-stage' if dose_first else 'First-stage'} pass test: <b>{verdict}</b> (beta = "
                   f"{_fmt(g.get('beta_sd'))}, one-sided p = {_fmt(g.get('p_one_sided'))}). "
                   + (f"The country DiD is {'interpretable' if g.get('passed') else '<b>not interpretable</b> as an AI effect'}. "
                      if dose_first else "")
                   + f"Headline analysis: <b>{html.escape(str(r.get('headline')))}</b>.")
            H.append(f"<p class='warn'>{txt}</p>" if not g.get("passed") else f"<p>{txt}</p>")
            gate_md = "**" + txt.replace("<b>", "").replace("</b>", "") + "**\n\n"
        cols = ["label", "outcome", "beta_sd", "ci95", "p_cluster", "p_wild", "n_cells", "n_clusters"]
        H.append(_table(rows, cols))
        H.append(f"<p>Pre-trend test (differential linear trend before treatment): p = {_fmt(r.get('pretrend_p'))}"
                 + (f"; country DiD: p = {_fmt(r['country_secondary'].get('pretrend_p'))}" if dose_first else "")
                 + "</p>")
        eq = (r["primary"] or {}).get("equivalence") or {}
        sens = r.get("sensitivity_pretrend") or {}
        if eq:
            etxt = (f"Equivalence test (TOST, smallest effect of interest ±{eq.get('sesoi_sd')} SD): "
                    f"90% CI {_fmt(eq.get('ci90'))}, p = {_fmt(eq.get('p_tost'))}. "
                    f"Verdict on the primary test: <b>{html.escape(str(eq.get('verdict')))}</b>.")
            H.append(f"<p>{etxt}</p>")
            M.append(etxt.replace("<b>", "**").replace("</b>", "**") + "\n")
        if sens.get("breakdown_Mbar") is not None:
            stxt = (f"Parallel-trends sensitivity (relative magnitudes, simplified): largest pre-period deviation "
                    f"{_fmt(sens.get('max_pre_deviation_sd'))} SD; breakdown M = {_fmt(sens.get('breakdown_Mbar'))} "
                    f"({html.escape(str(sens.get('breakdown_meaning')))}). M ≥ 1 means the result survives a "
                    f"post-period bias as large as the worst pre-period deviation.")
            H.append(f"<p>{stxt}</p>")
            M.append(stxt + "\n")
        H.append(_img(L["did"] / "outputs" / "fig_did.png"))
        M.append("## 1. Field data DiD\n\n" + gate_md + _md_table(rows, cols) + f"\nPre-trend p = {r.get('pretrend_p')}\n")
    if "multiverse" in L:
        m = json.loads((L["multiverse"] / "outputs" / "multiverse_summary.json").read_text())
        H.append("<h3>Multiverse (specification curve)</h3>")
        H.append(_table([m], ["n_specs", "median_beta_sd", "share_negative", "share_sig_negative",
                              "share_sig_positive", "expected_by_chance_each_side"]))
        H.append(_img(L["multiverse"] / "outputs" / "fig_spec_curve.png"))
        M.append("### Multiverse\n\n" + _md_table([m], list(m.keys())))
    if "index" in L:
        H.append("<h2>Idea Diversity Index (open dataset)</h2><p>Field-level index, 2018 to 2022 = 100. "
                 "File: <code>data/index/idea_diversity_index.csv</code> with DATA_CARD.md.</p>")
        H.append(_img(L["index"] / "outputs" / "fig_index.png"))
    if "exp_analyze" in L:
        r = json.loads((L["exp_analyze"] / "outputs" / "experiment_results.json").read_text())
        H.append("<h2>2. Computational experiment</h2><h3>Confirmatory tests (Holm-corrected)</h3>")
        cols = ["outcome", "a", "b", "diff_mean", "ci95_boot", "cohens_dz", "p_two_sided", "p_holm", "n_questions"]
        H.append(_table(r["confirmatory"], cols))
        H.append("<h3>Quality non-inferiority</h3>" + _table(r["non_inferiority_quality"],
                 ["a", "b", "diff_mean", "ci95_boot", "margin", "non_inferior"]))
        pc = ["arm", "distinct_methods_mean", "distinct_methods_ci", "method_hill1", "pooled_vendi",
              "distinct_methods_all_samples", "never_appeared_share_of_human_methods"]
        H.append("<h3>Pooled method diversity (Carlon-style)</h3>" + _table(r["pooled"], pc))
        H.append("<h3>Exploratory</h3>" + _table(r["exploratory"], cols[:-2] + ["n_questions"]))
        H.append(_img(L["exp_analyze"] / "outputs" / "fig_experiment.png"))
        if "exp_judge" in L:
            jm = json.loads((L["exp_judge"] / "manifest.json").read_text())["notes"]
            H.append(f"<p>Judge reliability (Krippendorff alpha): {_fmt(jm.get('krippendorff_alpha'))}; "
                     f"parse failures: {_fmt(jm.get('parse_fail_rate'))}</p>")
        M.append("## 2. Experiment\n\n" + _md_table(r["confirmatory"], cols) + "\n" + _md_table(r["pooled"], pc))

    # provenance
    manifests = {s: json.loads((p / "manifest.json").read_text()) for s, p in L.items()}
    (out / "manifests.json").write_text(json.dumps(manifests, indent=2))
    H.append("<h2>Provenance</h2>")
    H.append(_table([{"stage": s, "run_id": m["run_id"], "config_sha256": m["config_sha256"][:16] + "...",
                      "code_sha256": m["code_sha256"][:16] + "...", "duration_s": m["duration_s"]}
                     for s, m in manifests.items()], ["stage", "run_id", "config_sha256", "code_sha256", "duration_s"]))
    freeze = ROOT / "prereg" / "FREEZE.json"
    if freeze.exists():
        f = json.loads(freeze.read_text())
        cur = sha256_file(ROOT / "config" / "study.yaml")
        same = cur == f["files"].get("config/study.yaml")
        H.append(f"<p>Preregistration freeze from {f['frozen_utc']}: config "
                 f"{'MATCHES' if same else '<b>DIFFERS FROM</b>'} the frozen version.</p>")
        M.append(f"\nPreregistration freeze {f['frozen_utc']}: config {'matches' if same else 'DIFFERS'}.\n")
    lines = []
    for base in [DATA, RUNS]:
        if base.exists():
            for p in sorted(base.rglob("*")):
                if p.is_file() and "llm_cache" not in p.parts and "raw" not in p.parts:
                    rel = p.relative_to(ROOT) if p.is_relative_to(ROOT) else p
                    lines.append(f"{sha256_file(p)}  {rel}")
    (out / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n")
    H.append(f"<p>{len(lines)} files hashed in <code>SHA256SUMS.txt</code>.</p>")
    page = f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Monoculture Alarm report</title><style>{CSS}</style></head><body>{''.join(H)}</body></html>"
    (out / "report.html").write_text(page)
    (out / "report.md").write_text("\n".join(M))
    print(f"report written to {out}")
    return out
