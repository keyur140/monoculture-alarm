# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Multiverse / specification-curve analysis (Simonsohn et al. 2020;
Steegen et al. 2016).

A single DiD estimate depends on many defensible choices. Here we run the
model under EVERY combination of:
  outcome metric        6 diversity metrics
  country assignment    all authors | first author
  window                primary (to 2024) | full (to 2026)
  weighting             unweighted | weighted by cell size
  transition periods    keep | drop 2022H2 + 2023H1 (papers written
                        before ChatGPT but published after)
and report the full distribution of estimates. A robust finding is one
where most specifications agree in sign and many are significant; a
fragile one flips with small choices. The share of significant negative
estimates is compared with what is expected by chance."""
from __future__ import annotations
import copy
import itertools
import json

import numpy as np
import pandas as pd

from . import did as DID
from .config import sub_seed
from . import panel as PANEL
from .provenance import Run, data_path

METRICS = ["vendi", "mean_pairwise_distance", "dispersion", "cluster_entropy",
           "topic_hill1", "method_richness_rarefied"]
TRANSITION = {"2022H2", "2023H1", "2023"}  # "2023" when periods are years


def panels_by_assignment(cfg: dict, log=None, assignments=("all_authors", "first_author")) -> dict[str, pd.DataFrame]:
    works = pd.read_parquet(data_path("works.parquet"))
    X = np.load(data_path("embeddings.npy"))
    works["_row"] = np.arange(len(works))
    methods = None
    ex = data_path("extractions.parquet")
    if ex.exists():
        e = pd.read_parquet(ex)
        methods = dict(zip(e["work_id"], e["methods_json"].map(json.loads)))
    out = {}
    for a in assignments:
        c = copy.deepcopy(cfg)
        c["field_data"]["country_access"]["assignment"] = a
        g = PANEL.assign_groups(works, c)
        P, _ = PANEL.build(g, X[g["_row"].values], c, methods, log)
        out[a] = P
        if log:
            log.info("panel for assignment=%s: %d cells", a, len(P))
    return out


def country_list_robustness(cfg: dict, log=None) -> dict:
    """Preregistered robustness check: rebuild the panel with the wider
    restricted-country list (country_access.restricted_robustness) and rerun
    the primary dose test and the country DiD with its first-stage gate."""
    ca = cfg["field_data"].get("country_access", {})
    alt = ca.get("restricted_robustness")
    if not alt or cfg["field_data"].get("design") != "country_access":
        return {"skipped": True}
    c = copy.deepcopy(cfg)
    c["field_data"]["country_access"]["restricted"] = list(alt)
    P = panels_by_assignment(c, log, assignments=["all_authors"])["all_authors"]
    Q = DID.window(P, c)
    if cfg["did"].get("blind", False):
        Q = DID.blind_cells(Q, sub_seed(cfg["seed"], "blind"))
    y = cfg["diversity"]["primary_metric"]
    out = {"restricted": list(alt), "n_cells": int(len(Q)),
           "country_did": DID.did(Q, y, c, boot=False)}
    if "marker_rate" in Q:
        fs = DID.did(Q, "marker_rate", c, boot=False)
        out["first_stage_gate"] = DID.first_stage_gate(fs, c)
        out["dose"] = DID.did(DID.dose_panel(Q), y, c, boot=False)
    return out


def run_specs(panels: dict[str, pd.DataFrame], cfg: dict) -> pd.DataFrame:
    rows = []
    for (assign, P), metric, window, weight, trans in itertools.product(
            panels.items(), METRICS, ["primary", "full"], [None, "n_cell"], ["keep", "drop"]):
        if metric not in P or P[metric].isna().all():
            continue
        Q = DID.window(P, cfg) if window == "primary" else P
        if trans == "drop":
            Q = Q[~Q["period"].isin(TRANSITION)]
        if (cfg["did"].get("primary_test") == "llm_dose"
                and cfg["field_data"]["design"] == "country_access"):
            Q = DID.dose_panel(Q)  # the multiverse varies the PRIMARY (dose) test
        if cfg["did"].get("blind", False):
            Q = DID.blind_cells(Q, sub_seed(cfg["seed"], "blind"))
        r = DID.did(Q, metric, cfg, boot=False, weight=weight)
        if "beta_sd" not in r:
            continue
        rows.append({"assignment": assign, "metric": metric, "window": window,
                     "weighted": weight is not None, "transition": trans,
                     "beta_sd": r["beta_sd"], "lo": r["ci95"][0], "hi": r["ci95"][1],
                     "p": r["p_cluster"]})
    return pd.DataFrame(rows).sort_values("beta_sd").reset_index(drop=True)


def summarise(S: pd.DataFrame, alpha: float) -> dict:
    return {"n_specs": int(len(S)),
            "median_beta_sd": float(S["beta_sd"].median()),
            "share_negative": float((S["beta_sd"] < 0).mean()),
            "share_sig_negative": float(((S["beta_sd"] < 0) & (S["p"] < alpha)).mean()),
            "share_sig_positive": float(((S["beta_sd"] > 0) & (S["p"] < alpha)).mean()),
            "expected_by_chance_each_side": alpha / 2}


def plot(S: pd.DataFrame, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 7), sharex=True,
                               gridspec_kw={"height_ratios": [2, 1.4]})
    x = np.arange(len(S))
    sig = S["p"] < 0.05
    a.vlines(x, S["lo"], S["hi"], color="#bbb", lw=0.8)
    a.scatter(x[~sig], S["beta_sd"][~sig], s=10, color="#888", label="p ≥ .05")
    a.scatter(x[sig], S["beta_sd"][sig], s=12, color="#0f7a72", label="p < .05")
    a.axhline(0, color="k", lw=0.7)
    a.set_ylabel("DiD β (SD units)")
    a.set_title("Specification curve: every defensible analysis, sorted by estimate")
    a.legend(frameon=False)
    feats = [("metric", m) for m in METRICS] + [("assignment", "first_author"), ("window", "full"),
                                                ("weighted", True), ("transition", "drop")]
    for i, (col, val) in enumerate(feats):
        on = (S[col] == val).values
        b.scatter(x[on], np.full(on.sum(), i), s=6, color="#17222a")
    b.set_yticks(range(len(feats)))
    b.set_yticklabels([f"{c}={v}" for c, v in feats], fontsize=8)
    b.set_xlabel("specification (sorted)")
    fig.tight_layout()
    fig.savefig(out / "fig_spec_curve.png", dpi=150)
    plt.close(fig)


def run(cfg: dict):
    with Run("multiverse", cfg) as R:
        for p in ["works.parquet", "embeddings.npy"]:
            R.add_input(data_path(p))
        c = copy.deepcopy(cfg)
        c["diversity"]["n_bootstrap"] = min(c["diversity"]["n_bootstrap"], 50)
        panels = panels_by_assignment(c, R.log)
        S = run_specs(panels, cfg)
        S.to_csv(R.out / "spec_curve.csv", index=False)
        summ = summarise(S, cfg["did"]["alpha"])
        (R.out / "multiverse_summary.json").write_text(json.dumps(summ, indent=2))
        plot(S, R.out)
        R.notes.update(summ)
        rob = country_list_robustness(c, R.log)
        (R.out / "robustness_country_list.json").write_text(json.dumps(rob, indent=2, default=float))
        return summ
