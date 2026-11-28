# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
import copy
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from monoculture import diversity as D  # noqa: E402
from monoculture.config import load_config  # noqa: E402
from monoculture.experiment.analyze import holm, CorpusFreq  # noqa: E402
from monoculture.experiment.judge import krippendorff_alpha_interval  # noqa: E402
from monoculture.extract import normalise  # noqa: E402


def test_vendi_bounds():
    X = np.tile([[1.0, 0, 0]], (10, 1))
    assert abs(D.vendi(X) - 1) < 1e-6           # all identical -> 1 idea
    E = np.eye(5)
    assert abs(D.vendi(E) - 5) < 1e-6           # orthogonal -> n ideas


def test_mean_pairwise_distance():
    E = np.eye(4)
    assert abs(D.mean_pairwise_distance(E) - 1.0) < 1e-9
    X = np.tile([[0.6, 0.8]], (5, 1))
    assert abs(D.mean_pairwise_distance(X)) < 1e-9


def test_hill_and_rarefaction():
    assert abs(D.hill(["a", "b", "c", "d"]) - 4) < 1e-9
    assert abs(D.hill(["a"] * 9) - 1) < 1e-9
    labs = ["a"] * 50 + ["b"] * 50
    assert abs(D.rarefied_richness(labs, 1) - 1) < 1e-9
    assert D.rarefied_richness(labs, 10) > 1.99


def test_krippendorff():
    M = np.array([[1, 1], [3, 3], [5, 5.0]])
    assert abs(krippendorff_alpha_interval(M) - 1) < 1e-9


def test_holm():
    r = [{"p_two_sided": 0.01}, {"p_two_sided": 0.04}, {"p_two_sided": 0.03}]
    holm(r)
    assert abs(r[0]["p_holm"] - 0.03) < 1e-12
    assert abs(r[2]["p_holm"] - 0.06) < 1e-12
    assert abs(r[1]["p_holm"] - 0.06) < 1e-12


def test_normalise_and_fuzzy_freq():
    assert normalise("Convolutional Neural Networks (CNNs)") == "convolutional neural network"
    f = CorpusFreq({"convolutional neural network": 100})
    assert f.get("convolutional neural network model") == 100
    assert f.get("phylogenetic comparative method") == 0


def test_did_recovers_planted_effect_and_null():
    from monoculture import validate
    cfg = load_config()
    cfg = copy.deepcopy(cfg)
    cfg["diversity"]["n_bootstrap"] = 10
    _, eff = validate._one(cfg, 0.3, seed=3, n_fields=6)
    assert eff["beta_sd"] < 0 and eff["p_cluster"] < 0.05
    # Null: one simulated corpus can reject by chance (about 1 in 20; with yearly
    # periods seed 3 is such a case), so check several and allow at most one.
    # The full false-positive check is scripts/check_false_positives.py.
    nulls = [validate._one(cfg, 0.0, seed=s, n_fields=6)[1] for s in (1, 2, 3)]
    assert sum(r["p_cluster"] < 0.01 for r in nulls) <= 1
    assert abs(sum(r["beta_sd"] for r in nulls) / 3) < 0.5


def test_equivalence_verdicts():
    from monoculture.did import equivalence
    dc = {"sesoi_sd": 0.2, "alpha": 0.05}
    assert equivalence({"beta_sd": 0.01, "se": 0.03, "n_clusters": 24}, dc)["verdict"].startswith("equivalent")
    assert equivalence({"beta_sd": -0.5, "se": 0.1, "n_clusters": 24}, dc)["verdict"].startswith("effect")
    assert equivalence({"beta_sd": 0.05, "se": 0.2, "n_clusters": 24}, dc)["verdict"].startswith("inconclusive")


def test_blind_keeps_values_but_moves_them():
    import pandas as pd
    from monoculture.did import blind_cells
    P = pd.DataFrame({"field": list("aabbccdd"), "group": ["x"] * 8, "treated": [1, 1, 2, 2, 3, 3, 4, 4.0]})
    Q = blind_cells(P, seed=1)
    assert sorted(Q.groupby("field")["treated"].first()) == [1, 2, 3, 4]      # same values
    assert (Q.groupby("field")["treated"].nunique() == 1).all()             # constant within cell
    # reassigned (any single shuffle can be the identity, so check several seeds)
    assert any(not blind_cells(P, seed=s)["treated"].equals(P["treated"]) for s in range(5))


def test_split_sample_dose_and_diversity_use_different_papers():
    import numpy as np
    from monoculture import validate, panel as PANEL
    from monoculture.simulate import simulate
    cfg = copy.deepcopy(load_config())
    cfg["diversity"]["n_bootstrap"] = 10
    W, X, E = simulate(cfg, effect=0.0, seed=2, write=False, n_fields=2)
    W["_row"] = np.arange(len(W))
    g = PANEL.assign_groups(W, cfg)
    P, _ = PANEL.build(g, X[g["_row"].values], cfg, None)
    frac = cfg["field_data"]["llm_dose"]["split_sample_fraction"]
    assert ((P["n_dose"] - np.ceil(frac * P["n_cell"])).abs() <= 1).all()
    assert (P["n_used"] <= P["n_cell"] - P["n_dose"]).all()


def test_pin_stage_is_wired_and_digests_compare():
    # `make pin` must reach pin.run (v0.4.2 printed "unknown stage pin")
    import inspect
    from monoculture import __main__ as M, pin
    assert 's == "pin"' in inspect.getsource(M.main)
    cfg = load_config()
    pins = pin.load()
    assert pins.get("embedding", {}).get("model") == cfg["embedding"]["model"]
    for name, spec in cfg["llms"].items():
        e = pins["llms"][name]
        assert e["model"] == spec["model"] and e["digest"].startswith("sha256:")
