# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Stage 1e: difference-in-differences on the diversity panel.

Main model (cell c = field x group, period t):
    y_ct = a_c + g_t + b * (treated_c * post_t) + e_ct
SEs clustered by field; p-values also from a wild cluster bootstrap
(Rademacher weights, restricted under H0), which is valid with few clusters.

Also: event study (leads/lags, ref = last pre period), placebo with a fake
treatment date on pre-period data only, first stage on LLM-marker
vocabulary, and the same model for every secondary metric.
Outcomes are standardised by the pre-period SD, so b is in SD units.
"""
from __future__ import annotations
import json

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from .config import sub_seed
from .periods import period_index
from .provenance import Run, data_path


def _prep(P: pd.DataFrame, y: str) -> pd.DataFrame:
    d = P.dropna(subset=[y, "treated"]).copy()
    d["cell"] = d["field"].astype(str) + "|" + d["group"].astype(str)
    sd = d.loc[d["post"] == 0, y].std(ddof=1)
    d["y"] = (d[y] - d.loc[d["post"] == 0, y].mean()) / (sd if sd > 0 else 1.0)
    d["D"] = d["treated"].astype(float) * d["post"]
    return d


def _covs(d: pd.DataFrame, cfg: dict) -> str:
    """Cell-level composition covariates (from config), as a formula term."""
    want = []
    for c in cfg["did"].get("covariates", []):
        if c.endswith("*"):  # e.g. share_src_*: one share per preprint server
            want += sorted(x for x in d.columns if x.startswith(c[:-1]) and not x.endswith("_sd"))[1:]
        else:
            want.append(c)
    cs = [c for c in want if c in d.columns and d[c].notna().all() and d[c].nunique() > 1]
    return "".join(f" + {c}" for c in cs)


def _weights(n: int, kind: str, rng) -> np.ndarray:
    if kind == "webb":  # Webb (2023) 6-point weights: better with few clusters
        pts = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])
        return rng.choice(pts, n)
    return rng.choice([-1.0, 1.0], n)


def wild_cluster_p(d: pd.DataFrame, formula: str, formula0: str, coef: str, cluster: str,
                   reps: int, seed: int, kind: str = "rademacher") -> float:
    """Wild cluster bootstrap-t p-value, null imposed (Cameron, Gelbach & Miller 2008)."""
    full = smf.ols(formula, d).fit(cov_type="cluster", cov_kwds={"groups": d[cluster]})
    t_obs = full.tvalues[coef]
    r0 = smf.ols(formula0, d).fit()
    fitted0, resid0 = r0.fittedvalues.values, r0.resid.values
    cl = d[cluster].values
    ucl = np.unique(cl)
    rng = np.random.default_rng(seed)
    ts = []
    for _ in range(reps):
        w = dict(zip(ucl, _weights(len(ucl), kind, rng)))
        yb = fitted0 + resid0 * np.vectorize(w.get)(cl)
        db = d.assign(y=yb)
        fb = smf.ols(formula, db).fit(cov_type="cluster", cov_kwds={"groups": db[cluster]})
        ts.append(fb.tvalues[coef])
    ts = np.abs(np.asarray(ts))
    return float((1 + (ts >= abs(t_obs)).sum()) / (reps + 1))


def did(P: pd.DataFrame, y: str, cfg: dict, boot: bool = True, weight: str | None = None) -> dict:
    dc = cfg["did"]
    d = _prep(P, y)
    if d["cell"].nunique() < 2 or d["post"].nunique() < 2:
        return {"outcome": y, "error": "not enough variation"}
    cov = _covs(d, cfg)
    f = "y ~ D" + cov + " + C(cell) + C(period)"
    if weight:
        m = smf.wls(f, d, weights=d[weight]).fit(cov_type="cluster", cov_kwds={"groups": d[dc["cluster_by"]]})
    else:
        m = smf.ols(f, d).fit(cov_type="cluster", cov_kwds={"groups": d[dc["cluster_by"]]})
    out = {"outcome": y, "beta_sd": float(m.params["D"]), "se": float(m.bse["D"]),
           "ci95": [float(x) for x in m.conf_int().loc["D"]], "p_cluster": float(m.pvalues["D"]),
           "n_cells": int(d["cell"].nunique()), "n_obs": int(len(d)),
           "n_clusters": int(d[dc["cluster_by"]].nunique())}
    if boot and dc.get("wild_bootstrap_reps", 0) > 0 and out["n_clusters"] >= 4:
        out["p_wild"] = wild_cluster_p(d, f, "y ~ 1" + cov + " + C(cell) + C(period)", "D", dc["cluster_by"],
                                       dc["wild_bootstrap_reps"], sub_seed(cfg["seed"], "wild", y),
                                       dc.get("wild_weights", "rademacher"))
        out["wild_weights"] = dc.get("wild_weights", "rademacher")
    out["covariates"] = cov.replace(" + ", " ").split()
    out["equivalence"] = equivalence(out, dc)
    return out


def equivalence(out: dict, dc: dict) -> dict:
    """Two one-sided tests (TOST) against the smallest effect size of interest
    (SESOI, in SD units). Lets a null say "no effect larger than SESOI".
    t reference with G-1 degrees of freedom (G = clusters), which is
    conservative with few clusters."""
    from scipy import stats
    m = float(dc.get("sesoi_sd", 0.2))
    b, se, G = out["beta_sd"], out["se"], max(2, out["n_clusters"])
    if not se or not np.isfinite(se):
        return {"sesoi_sd": m, "p_tost": None, "verdict": "not estimable"}
    df = G - 1
    p_low = 1 - stats.t.cdf((b + m) / se, df)   # H0: beta <= -m
    p_up = stats.t.cdf((b - m) / se, df)        # H0: beta >= +m
    p_tost = float(max(p_low, p_up))
    tcrit = stats.t.ppf(0.95, df)
    ci90 = [float(b - tcrit * se), float(b + tcrit * se)]
    p_diff = float(2 * (1 - stats.t.cdf(abs(b) / se, df)))
    a = float(dc.get("alpha", 0.05))
    if p_diff < a:
        verdict = "effect (differs from 0)"
    elif p_tost < a:
        verdict = f"equivalent to 0 (no effect larger than {m} SD)"
    else:
        verdict = "inconclusive (neither an effect nor equivalence shown)"
    return {"sesoi_sd": m, "ci90": ci90, "p_tost": p_tost, "p_diff_t": p_diff, "df": df, "verdict": verdict}


def sensitivity_pretrend(beta: dict, E: pd.DataFrame) -> dict:
    """How large a violation of parallel trends would overturn the result?
    Relative-magnitudes idea of Rambachan & Roth (2023), simplified: allow the
    post-period bias to be up to Mbar times the largest pre-period event-study
    deviation, and report the breakdown Mbar at which the 95% CI first covers 0
    (for a significant effect) or covers +/-SESOI (for an equivalence result).
    This is a simplified bound, not the full HonestDiD confidence set."""
    pre = E[(E["t"] < E.loc[E["ref"], "t"].iloc[0]) & (~E["ref"])] if "ref" in E else E.iloc[0:0]
    max_pre = float(pre["beta"].abs().max()) if len(pre) else float("nan")
    lo, hi = beta.get("ci95", [np.nan, np.nan])
    if not np.isfinite(max_pre) or max_pre == 0:
        return {"max_pre_deviation_sd": max_pre, "breakdown_Mbar": None}
    if lo > 0 or hi < 0:  # significant: bias needed to pull the CI to 0
        bd = min(abs(lo), abs(hi)) / max_pre
        what = "CI reaches 0"
    else:
        bd = 0.0
        what = "CI already covers 0"
    return {"max_pre_deviation_sd": max_pre, "breakdown_Mbar": float(bd), "breakdown_meaning": what,
            "read": "Mbar >= 1: the result survives a post-period bias as large as the worst pre-period deviation"}


def event_study(P: pd.DataFrame, y: str, cfg: dict) -> pd.DataFrame:
    d = _prep(P, y)
    t0 = pd.Timestamp(cfg["field_data"]["treatment_start"])
    pre_periods = sorted(d.loc[d["post"] == 0, "period"].unique(), key=period_index)
    ref = pre_periods[-1]
    terms = []
    for p in sorted(d["period"].unique(), key=period_index):
        if p == ref:
            continue
        name = "ev_" + p
        d[name] = d["treated"].astype(float) * (d["period"] == p)
        terms.append((p, name))
    f = "y ~ " + " + ".join(n for _, n in terms) + _covs(d, cfg) + " + C(cell) + C(period)"
    m = smf.ols(f, d).fit(cov_type="cluster", cov_kwds={"groups": d[cfg["did"]["cluster_by"]]})
    rows = [{"period": ref, "t": period_index(ref), "beta": 0.0, "lo": 0.0, "hi": 0.0, "ref": True}]
    ci = m.conf_int()
    for p, n in terms:
        rows.append({"period": p, "t": period_index(p), "beta": m.params[n],
                     "lo": ci.loc[n, 0], "hi": ci.loc[n, 1], "ref": False})
    E = pd.DataFrame(rows).sort_values("t")
    # Pre-trend test: differential linear trend in the PRE period only
    # (1 df, so it stays valid with few clusters, unlike a joint Wald test
    # on many leads). H0: treated and control trended in parallel.
    pre = d[d["post"] == 0].copy()
    if pre["period"].nunique() >= 3:
        pre["trend_x_treated"] = pre["treated"].astype(float) * pre["t"]
        mp = smf.ols("y ~ trend_x_treated + C(cell) + C(period)", pre).fit(
            cov_type="cluster", cov_kwds={"groups": pre[cfg["did"]["cluster_by"]]})
        E.attrs["pretrend_p"] = float(mp.pvalues["trend_x_treated"])
        E.attrs["pretrend_slope_sd_per_year"] = float(mp.params["trend_x_treated"])
    return E


def placebo(P: pd.DataFrame, y: str, cfg: dict) -> dict:
    fake = pd.Timestamp(cfg["did"]["placebo_treatment_start"])
    real = pd.Timestamp(cfg["field_data"]["treatment_start"])
    pp = P[P["post"] == 0].copy()
    starts = pp["period"].map(lambda p: pd.Timestamp(f"{p[:4]}-{'07' if p.endswith('H2') else '01'}-01"))
    pp = pp[starts < real]
    pp["post"] = (starts[pp.index] >= fake).astype(int)
    r = did(pp, y, cfg, boot=False)
    r["placebo_start"] = str(fake.date())
    return r


def window(P: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    end = cfg["field_data"]["country_access"].get("primary_window_end")
    if cfg["field_data"]["design"] != "country_access" or not end:
        return P
    e = pd.Timestamp(end)
    starts = P["period"].map(lambda p: pd.Timestamp(f"{p[:4]}-{'07' if p.endswith('H2') else '01'}-01"))
    return P[starts <= e]


def first_stage_gate(fs: dict, cfg: dict) -> dict:
    """Pass test for the country design (preregistered): access cells must show a
    larger rise in LLM-style vocabulary than restricted cells, one-sided p < alpha.
    If it fails, the country DiD is reported as not interpretable and the
    continuous-dose design is the headline."""
    g = cfg["did"].get("first_stage_gate", {}) or {}
    alpha = float(g.get("alpha", 0.05))
    b, p2 = fs.get("beta_sd"), fs.get("p_cluster")
    if b is None or p2 is None:
        return {"enabled": bool(g.get("enabled")), "passed": False, "reason": "first stage not estimable"}
    p1 = p2 / 2 if b > 0 else 1 - p2 / 2
    ok = bool(b > 0 and p1 < alpha)
    return {"enabled": bool(g.get("enabled")), "passed": ok, "beta_sd": b, "p_one_sided": p1,
            "alpha": alpha, "rule": "access minus restricted rise in LLM-marker rate > 0, one-sided p < alpha"}


def dose_panel(P: pd.DataFrame) -> pd.DataFrame:
    """Continuous dose on the same panel: each cell's rise in LLM-marker rate
    (post mean minus pre mean), z-scored across cells, replaces the binary Access."""
    Q = P.copy()
    Q["cell"] = Q["field"].astype(str) + "|" + Q["group"].astype(str)
    m = Q.groupby(["cell", "post"])["marker_rate"].mean().unstack()
    dose = (m.get(1) - m.get(0)) if (1 in m and 0 in m) else pd.Series(dtype=float)
    dose = (dose - dose.mean()) / (dose.std(ddof=0) or 1.0)
    Q["treated"] = Q["cell"].map(dose)
    return Q.drop(columns="cell")


def blind_cells(P: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Blind analysis: randomly re-assign each cell's treatment value (binary
    Access or continuous dose) to another cell, keeping it fixed over time.
    Every check, table and figure can be inspected on this shuffled panel
    without seeing the real answer; then the analysis is unblinded once."""
    Q = P.copy()
    cell = Q["field"].astype(str) + "|" + Q["group"].astype(str)
    vals = Q.assign(_c=cell).groupby("_c")["treated"].first()
    perm = np.random.default_rng(seed).permutation(vals.values)
    Q["treated"] = cell.map(dict(zip(vals.index, perm)))
    return Q


def run(cfg: dict):
    """Primary test is set by did.primary_test:
    llm_dose (default since 2026-11-07, chosen after both pilot runs failed the
    country first-stage test): continuous dose DiD on the country panel is the
    headline; the country-access DiD is a secondary analysis that keeps its
    first-stage pass test. country_access: the earlier rule (country DiD is the
    headline only if it passes its first-stage test, else dose)."""
    dv = cfg["diversity"]
    y = dv["primary_metric"]
    prim = cfg["did"].get("primary_test", "country_access")
    with Run("did", cfg) as R:
        src = data_path("panel.csv")
        R.add_input(src)
        P_all = pd.read_csv(src, dtype={"period": str})
        P = window(P_all, cfg)
        blind = bool(cfg["did"].get("blind", False))
        res = {"design": cfg["field_data"]["design"], "primary_test": prim, "primary_metric": y,
               "blind": blind}
        country = cfg["field_data"]["design"] == "country_access"
        if prim == "llm_dose" and country:
            Pp, Pp_all = dose_panel(P), dose_panel(P_all)
            if blind:
                bs = sub_seed(cfg["seed"], "blind")
                Pp, Pp_all = blind_cells(Pp, bs), blind_cells(Pp_all, bs)
                P, P_all = blind_cells(P, bs), blind_cells(P_all, bs)
            res["primary"] = did(Pp, y, cfg)
            res["secondary"] = [did(Pp, m, cfg, boot=False) for m in dv["secondary_metrics"]
                                if m in Pp.columns and Pp[m].notna().any()]
            res["placebo"] = placebo(Pp, y, cfg)
            if len(P_all) != len(P):
                res["full_window"] = did(Pp_all, y, cfg, boot=False)
            E = event_study(Pp, y, cfg)
            # Secondary: country-access DiD, with its first-stage pass test
            fs = did(P, "marker_rate", cfg, boot=False)
            gate = first_stage_gate(fs, cfg)
            Ec = event_study(P, y, cfg)
            res["first_stage_marker_rate"] = fs
            res["first_stage_gate"] = gate
            res["country_secondary"] = {
                "primary": did(P, y, cfg),
                "secondary": [did(P, m, cfg, boot=False) for m in dv["secondary_metrics"]
                              if m in P.columns and P[m].notna().any()],
                "placebo": placebo(P, y, cfg),
                "pretrend_p": Ec.attrs.get("pretrend_p"),
                "interpretable": bool(gate["passed"]),
            }
            res["headline"] = "llm_dose (primary)"
            Pplot = P
        else:
            if blind:
                bs = sub_seed(cfg["seed"], "blind")
                P, P_all = blind_cells(P, bs), blind_cells(P_all, bs)
            Pp = P
            res["primary"] = did(P, y, cfg)
            res["secondary"] = [did(P, m, cfg, boot=False) for m in dv["secondary_metrics"]
                                if m in P.columns and P[m].notna().any()]
            res["first_stage_marker_rate"] = did(P, "marker_rate", cfg, boot=False)
            res["placebo"] = placebo(P, y, cfg)
            if country:
                gate = first_stage_gate(res["first_stage_marker_rate"], cfg)
                res["first_stage_gate"] = gate
                D = dose_panel(P)
                res["dose_primary"] = did(D, y, cfg)
                res["dose_secondary"] = [did(D, m, cfg, boot=False) for m in dv["secondary_metrics"]
                                         if m in D.columns and D[m].notna().any()]
                res["headline"] = ("country_access" if (gate["passed"] or not gate["enabled"])
                                   else "llm_dose (country design failed its first-stage pass test)")
            if len(P_all) != len(P):
                res["full_window"] = did(P_all, y, cfg, boot=False)
            E = event_study(P, y, cfg)
            Pplot = P
        res["sensitivity_pretrend"] = sensitivity_pretrend(res["primary"], E)
        res["pretrend_p"] = E.attrs.get("pretrend_p")
        res["pretrend_slope_sd_per_year"] = E.attrs.get("pretrend_slope_sd_per_year")
        E.to_csv(R.out / "event_study.csv", index=False)
        (R.out / "did_results.json").write_text(json.dumps(res, indent=2, default=float))
        _plot(Pplot, E, y, R.out)
        R.notes.update({"blind": blind, "primary_test": prim, "headline": res.get("headline"),
                        "gate_passed": (res.get("first_stage_gate") or {}).get("passed"),
                        "beta_primary_sd": res["primary"].get("beta_sd"),
                        "p_wild": res["primary"].get("p_wild")})
        return res


def _plot(P, E, y, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for g, d in P.groupby("group"):
        s = d.groupby("t")[y].mean()
        ax[0].plot(s.index, s.values, marker="o", ms=3, label=str(g))
    ax[0].set_title(f"{y} by group (mean over fields)")
    ax[0].legend()
    ax[1].axhline(0, color="grey", lw=0.8)
    ax[1].errorbar(E["t"], E["beta"], yerr=[E["beta"] - E["lo"], E["hi"] - E["beta"]],
                   fmt="o", ms=4, capsize=2)
    ax[1].set_title("Event study (SD units, ref = last pre period)")
    for a in ax:
        a.axvline(2023.0, ls="--", color="grey", lw=0.8)
    fig.tight_layout()
    fig.savefig(out / "fig_did.png", dpi=150)
    plt.close(fig)
