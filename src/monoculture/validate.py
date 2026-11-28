# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Pipeline validation and power analysis on simulated data.

validate: planted effect must be detected (negative beta, small p) and the
          null simulation must not be (p > alpha), and the placebo must be null.
power:    rejection rate of the primary DiD test across simulated datasets
          for several effect sizes, at the configured sample sizes."""
from __future__ import annotations
import copy
import json

import numpy as np
import pandas as pd

from . import did as DID
from . import panel as PANEL
from .provenance import Run
from .simulate import simulate


def _one(cfg, effect, seed, boot=False, n_fields=10):
    W, X, E = simulate(cfg, effect=effect, seed=seed, write=False, n_fields=n_fields)
    methods = dict(zip(E["work_id"], E["methods_json"].map(json.loads)))
    W["_row"] = np.arange(len(W))
    g = PANEL.assign_groups(W, cfg)
    P, _ = PANEL.build(g, X[g["_row"].values], cfg, methods)
    P = DID.window(P, cfg)
    if cfg["did"].get("primary_test") == "llm_dose" and cfg["field_data"]["design"] == "country_access":
        P = DID.dose_panel(P)  # validate the PRIMARY (dose) test
    y = cfg["diversity"]["primary_metric"]
    return P, DID.did(P, y, cfg, boot=boot)


def run_validate(cfg: dict):
    cfg = copy.deepcopy(cfg)
    cfg["diversity"]["n_bootstrap"] = 50
    cfg["did"]["wild_bootstrap_reps"] = 199
    with Run("validate", cfg) as R:
        out = {}
        for name, eff in [("planted_effect_0.30", 0.30), ("null_effect_0", 0.0)]:
            P, r = _one(cfg, eff, seed=11, boot=True)
            E = DID.event_study(P, cfg["diversity"]["primary_metric"], cfg)
            r["pretrend_p"] = E.attrs.get("pretrend_p")
            r["placebo"] = DID.placebo(P, cfg["diversity"]["primary_metric"], cfg)
            r["first_stage_marker_rate"] = DID.did(P, "marker_rate", cfg, boot=False)
            out[name] = r
            E.to_csv(R.out / f"event_study_{name}.csv", index=False)
            if name.startswith("planted"):
                DID._plot(P, E, cfg["diversity"]["primary_metric"], R.out)
            R.log.info("%s: beta=%.3f p_wild=%s", name, r["beta_sd"], r.get("p_wild"))
        a = cfg["did"]["alpha"]
        checks = {
            "planted_effect_detected": out["planted_effect_0.30"]["beta_sd"] < 0
                                       and out["planted_effect_0.30"].get("p_wild", 1) < a,
            "null_not_rejected": out["null_effect_0"].get("p_wild", 0) >= a,
            "placebo_null_under_effect": out["planted_effect_0.30"]["placebo"]["p_cluster"] >= a,
            "pretrend_null_under_effect": (out["planted_effect_0.30"].get("pretrend_p") or 0) >= a,
            "first_stage_positive": out["planted_effect_0.30"]["first_stage_marker_rate"]["beta_sd"] > 0,
        }
        out["checks"] = checks
        out["all_checks_passed"] = all(checks.values())
        (R.out / "validation.json").write_text(json.dumps(out, indent=2, default=float))
        R.notes.update({"checks": checks})
        return out


def run_power(cfg: dict, effects=(0.0, 0.05, 0.10, 0.20), sims: int = 40, n_fields: int = 24):
    """n_fields = 24: the 26 OpenAlex fields minus the 2 pilot fields."""
    cfg = copy.deepcopy(cfg)
    cfg["diversity"]["n_bootstrap"] = 20
    with Run("power", cfg) as R:
        rows = []
        for eff in effects:
            for s in range(sims):
                _, r = _one(cfg, eff, seed=1000 + s, n_fields=n_fields)
                eq = r.get("equivalence") or {}
                rows.append({"effect": eff, "sim": s, "beta_sd": r["beta_sd"], "p": r["p_cluster"],
                             "p_tost": eq.get("p_tost")})
            R.log.info("effect %.2f done", eff)
        D = pd.DataFrame(rows)
        D.to_csv(R.out / "power_sims.csv", index=False)
        S = D.groupby("effect").agg(power=("p", lambda p: float((p < cfg["did"]["alpha"]).mean())),
                                    mean_beta_sd=("beta_sd", "mean"),
                                    share_equivalent=("p_tost", lambda p: float((p < cfg["did"]["alpha"]).mean()))
                                    ).reset_index()
        S.to_csv(R.out / "power_summary.csv", index=False)
        R.notes.update({"power": S.to_dict(orient="records"), "sims_per_effect": sims,
                        "n_fields": n_fields, "note": "effect = share of post-period treated papers pulled toward the field's most popular direction"})
        return S
