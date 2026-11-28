# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Study 2c: preregistered analysis of the computational experiment.

Arms: human (real paper), standard, diversity_charter, anti_monoculture.
Unit of inference: the research question (proposals are nested in it).

Per-question outcomes (paired across arms):
  within_vendi        Vendi score of all proposals for the question in an arm
                      (models x samples). PRIMARY: "does everyone asking this
                      question get the same answer?"  (AI arms only)
  cross_model_sim     mean cosine similarity between proposals of DIFFERENT
                      models for the same question (convergence across vendors)
  rare_method_rate    share of proposed methods that are rare/unseen in the corpus
  human_recall        share of the real paper's methods that the arm proposed
  novelty/feasibility/quality   mean blind judge ratings
Pooled outcomes (Carlon-style):
  distinct_methods    distinct methods when each arm contributes one proposal
                      per question (equal n), bootstrap over draws
  never_appeared      share of all human-paper methods never proposed by the arm
Tests: paired t-test across questions + paired bootstrap CI; Holm correction
over the confirmatory family. Quality uses a non-inferiority margin.
"""
from __future__ import annotations
import itertools
import json

import numpy as np
import pandas as pd
from scipy import stats

from .. import diversity as D
from ..config import sub_seed
from ..embed import embed_texts
from ..provenance import Run, data_path

AI_ARMS = ["standard", "diversity_charter", "anti_monoculture"]
NI_MARGIN = 0.5  # non-inferiority margin for quality, on the 1-7 scale  # [YOUR CALL]


def _tok(s):
    return set(s.split())


def fuzzy_in(m: str, pool: set[str]) -> bool:
    if m in pool:
        return True
    tm = _tok(m)
    return any(len(tm & _tok(p)) / max(1, len(tm | _tok(p))) >= 0.5 for p in pool)


class CorpusFreq:
    """Corpus frequency of a method name, with fuzzy matching (token
    Jaccard >= 0.5) so that small wording differences ("CNN model" vs
    "convolutional neural network model") do not make a method look rare."""
    def __init__(self, counts: dict):
        self.counts = counts
        self.index: dict[str, set[str]] = {}
        for m in counts:
            for t in _tok(m):
                self.index.setdefault(t, set()).add(m)
        self._memo: dict[str, int] = {}

    def get(self, m: str, default=0) -> int:
        if m in self._memo:
            return self._memo[m]
        if m in self.counts:
            v = self.counts[m]
        else:
            tm = _tok(m)
            cands = set().union(*[self.index.get(t, set()) for t in tm]) if tm else set()
            v = max([self.counts[c] for c in cands
                     if len(tm & _tok(c)) / max(1, len(tm | _tok(c))) >= 0.5] or [default])
        self._memo[m] = v
        return v


def corpus_rarity(cfg: dict) -> tuple[CorpusFreq, float]:
    e = pd.read_parquet(data_path("extractions.parquet"))
    cnt = pd.Series([m for s in e["methods_json"] for m in json.loads(s)]).value_counts()
    thr = cnt.quantile(cfg["experiment"]["rare_method_quantile"]) if len(cnt) else 0
    return CorpusFreq(cnt.to_dict()), float(thr)


def per_question(G: pd.DataFrame, X: np.ndarray, freq: dict, thr: float) -> pd.DataFrame:
    rows = []
    for (wid, arm), idx in G.groupby(["work_id", "arm"]).indices.items():
        sub = G.iloc[idx]
        meth = [m for s in sub["methods_json"] for m in json.loads(s)]
        human = set(json.loads(G[(G["work_id"] == wid) & (G["arm"] == "human")]["methods_json"].iloc[0])) \
            if ((G["work_id"] == wid) & (G["arm"] == "human")).any() else set()
        r = {"work_id": wid, "arm": arm,
             "within_vendi": D.vendi(X[idx]) if len(idx) > 1 else np.nan,
             # leave-one-out for the human arm: the paper itself is in the corpus
             # counts, which would otherwise make its methods look less rare
             "rare_method_rate": np.mean([(freq.get(m, 0) - (1 if arm == "human" and freq.get(m, 0) > 0 else 0)) <= thr
                                          for m in meth]) if meth else np.nan,
             "human_recall": (np.mean([fuzzy_in(h, set(meth)) for h in human]) if (human and arm != "human") else np.nan),
             "n_methods": len(set(meth))}
        gens = sub["generator"].values
        sims = [float(X[i] @ X[j]) for a, b in itertools.combinations(range(len(idx)), 2)
                for i, j in [(idx[a], idx[b])] if gens[a] != gens[b]]
        r["cross_model_sim"] = float(np.mean(sims)) if sims else np.nan
        for k in ["novelty", "feasibility", "quality"]:
            r[k] = float(sub[k].mean()) if k in sub else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def paired(PQ: pd.DataFrame, y: str, a: str, b: str, rng, reps=2000) -> dict:
    w = PQ.pivot_table(index="work_id", columns="arm", values=y)
    if a not in w or b not in w:
        return {"outcome": y, "a": a, "b": b, "error": "missing arm"}
    d = (w[a] - w[b]).dropna().values
    if len(d) < 3:
        return {"outcome": y, "a": a, "b": b, "error": "too few questions"}
    t = stats.ttest_1samp(d, 0.0)
    bs = [rng.choice(d, len(d)).mean() for _ in range(reps)]
    return {"outcome": y, "a": a, "b": b, "diff_mean": float(d.mean()),
            "ci95_boot": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
            "cohens_dz": float(d.mean() / d.std(ddof=1)) if d.std(ddof=1) > 0 else np.nan,
            "p_two_sided": float(t.pvalue), "n_questions": int(len(d))}


def holm(results: list[dict]) -> None:
    ps = [(i, r["p_two_sided"]) for i, r in enumerate(results) if "p_two_sided" in r]
    m = len(ps)
    running = 0.0
    for rank, (i, p) in enumerate(sorted(ps, key=lambda x: x[1])):
        adj = min(1.0, max(running, (m - rank) * p))
        running = adj
        results[i]["p_holm"] = adj


def pooled(G: pd.DataFrame, X: np.ndarray, rng, reps=200) -> pd.DataFrame:
    """Each arm contributes one random proposal per question (equal n)."""
    human_all = {m for s in G[G["arm"] == "human"]["methods_json"] for m in json.loads(s)}
    out = []
    for arm, g in G.groupby("arm"):
        by_q = g.groupby("work_id").indices
        dm, vd, hl = [], [], []
        for _ in range(reps):
            pick = np.array([g.index[rng.choice(ix)] for ix in by_q.values()])
            meth = [m for s in G.loc[pick, "methods_json"] for m in json.loads(s)]
            dm.append(len(set(meth)))
            hl.append(D.hill(meth) if meth else np.nan)
            vd.append(D.vendi(X[pick]))
        arm_all = {m for s in g["methods_json"] for m in json.loads(s)}
        out.append({"arm": arm, "distinct_methods_mean": float(np.mean(dm)),
                    "distinct_methods_ci": [float(np.percentile(dm, 2.5)), float(np.percentile(dm, 97.5))],
                    "method_hill1": float(np.nanmean(hl)), "pooled_vendi": float(np.mean(vd)),
                    "distinct_methods_all_samples": len(arm_all),
                    "never_appeared_share_of_human_methods":
                        (float(np.mean([not fuzzy_in(h, arm_all) for h in human_all])) if arm != "human" else np.nan)})
    return pd.DataFrame(out)


def run(cfg: dict):
    with Run("exp_analyze", cfg) as R:
        for p in ["proposals.parquet", "ratings.parquet", "extractions.parquet"]:
            R.add_input(data_path(p))
        G = pd.read_parquet(data_path("proposals.parquet")).reset_index(drop=True)
        G["pid"] = np.arange(len(G))
        J = pd.read_parquet(data_path("ratings.parquet"))
        G = G.merge(J.groupby("pid")[["novelty", "feasibility", "quality"]].mean(),
                    left_on="pid", right_index=True, how="left")
        X = embed_texts(G["structured"].fillna("").tolist(), cfg["embedding"], R.log)
        freq, thr = corpus_rarity(cfg)
        PQ = per_question(G, X, freq, thr)
        PQ.to_csv(R.out / "per_question.csv", index=False)
        rng = np.random.default_rng(sub_seed(cfg["seed"], "exp_analyze"))
        # Confirmatory family (preregistered)
        conf = [paired(PQ, "within_vendi", "diversity_charter", "standard", rng),
                paired(PQ, "within_vendi", "anti_monoculture", "standard", rng),
                paired(PQ, "rare_method_rate", "standard", "human", rng),
                paired(PQ, "rare_method_rate", "diversity_charter", "standard", rng),
                paired(PQ, "rare_method_rate", "anti_monoculture", "standard", rng)]
        holm(conf)
        # Non-inferiority on quality: lower CI bound of (arm - standard) > -margin
        ni = []
        for arm in ["diversity_charter", "anti_monoculture"]:
            r = paired(PQ, "quality", arm, "standard", rng)
            if "ci95_boot" in r:
                r["non_inferior"] = bool(r["ci95_boot"][0] > -NI_MARGIN)
                r["margin"] = NI_MARGIN
            ni.append(r)
        expl = [paired(PQ, y, a, b, rng) for y in ["cross_model_sim", "human_recall", "novelty", "feasibility"]
                for a, b in [("diversity_charter", "standard"), ("anti_monoculture", "standard")]]
        expl += [paired(PQ, y, a, "human", rng) for y in ["novelty", "quality", "feasibility"] for a in AI_ARMS]
        P = pooled(G, X, rng)
        P.to_csv(R.out / "pooled.csv", index=False)
        arm_means = PQ.groupby("arm").mean(numeric_only=True)
        arm_means.to_csv(R.out / "arm_means.csv")
        res = {"confirmatory": conf, "non_inferiority_quality": ni, "exploratory": expl,
               "pooled": P.to_dict(orient="records"), "rare_threshold_count": thr}
        (R.out / "experiment_results.json").write_text(json.dumps(res, indent=2, default=float))
        _plot(PQ, P, R.out)
        R.notes.update({"n_questions": int(PQ["work_id"].nunique())})
        return res


def _plot(PQ, P, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    order = ["human"] + AI_ARMS
    fig, ax = plt.subplots(1, 3, figsize=(13, 4))
    for a, y in zip(ax[:2], ["within_vendi", "rare_method_rate"]):
        data = [PQ.loc[PQ["arm"] == k, y].dropna().values for k in order]
        a.boxplot(data, tick_labels=order, showfliers=False)
        a.set_title(y)
        a.tick_params(axis="x", rotation=20)
    p = P.set_index("arm").reindex(order)
    ax[2].bar(order, p["distinct_methods_mean"])
    ax[2].set_title("distinct methods (1 proposal / question)")
    ax[2].tick_params(axis="x", rotation=20)
    fig.tight_layout()
    fig.savefig(out / "fig_experiment.png", dpi=150)
    plt.close(fig)
