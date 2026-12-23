"""(A) mgr_host="cross_subtree". Only pilot seeds 100-104."""
from dataclasses import replace

import numpy as np

from _common import run_all
from colony_sim import Params, cost_per_task_v2, pick_outside, simulate, theory_detection

X = Params(mgr_host="cross_subtree", diag=True, rounds=300, placement="clustered", density=1.0, p=0.15, seed=100)


def test_pick_outside_never_inside_and_covers_all_other_nodes():
    g = np.random.default_rng(100)
    ids = np.repeat(np.arange(20), 5000)
    h = pick_outside(ids, g, 30, 600)
    assert (h // 30 != ids).all() and h.min() >= 0 and h.max() < 600
    assert np.unique(h[ids == 7]).size == 570


def test_host_never_inside_own_subtree_on_every_rehosting_path():
    cases = [dict(arch="hier_cross", a=0.3, churn=0.1), dict(arch="hier_cross", a=0.3, rotation_period=20),
             dict(arch="sup_parent", a1=0.3, churn=0.1, rotation_period=30),
             dict(arch="sup_parent", tree_depth=3, a1=0.4, a2=0.5, churn=0.05),
             dict(arch="sup_parent", tree_depth=3, a1=0.4, a2=0.5, sanction_rule="uniform", h=0.05),
             dict(arch="sup_parent", tree_depth=3, a1=0.3, a2=0.5, acq_rate=0.002, respawn_rate=0.05,
                  quarantine="lineage", sanction_rule="uniform")]
    for kw in cases:
        r = simulate(replace(X, **kw))
        assert r["host_violations"] == 0, (kw, r["host_violations"])
        assert r["self_audit_violations"] == 0, (kw, r["self_audit_violations"])
    assert r["mgr_replacements"] > 0


def test_super_manager_never_shares_a_node_with_its_managers_even_after_many_rehostings():
    for s in range(100, 103):
        r = simulate(replace(X, seed=s, arch="sup_parent", tree_depth=3, a1=0.3, a2=0.5, respawn_rate=1.0, rounds=400))
        assert r["self_audit_violations"] == 0 and r["host_violations"] == 0, r["self_audit_violations"]


def test_realised_closed_form_within_0006_in_detection():
    for arch in ["hier_cross", "sup_parent"]:
        rs = [simulate(replace(X, arch=arch, rounds=1200, p=0.12, seed=s)) for s in range(100, 105)]
        err = abs(np.mean([r["detect"] for r in rs]) - np.mean([r["d_pred_realised"] for r in rs]))
        assert err < 0.006, (arch, err)


def test_expected_theory_matches_mean_realised():
    for arch in ["hier_cross", "sup_parent"]:
        P = replace(X, arch=arch, rounds=2, placement="spread")
        v = [simulate(replace(P, seed=s))["d_pred_realised"] for s in range(100, 105)]
        assert abs(np.mean(v) - theory_detection(P)) < 4 * np.std(v) / np.sqrt(len(v)) + 1e-4, (arch, np.mean(v), theory_detection(P))


def test_replacement_escapes_a_fully_captured_subtree():
    kw = dict(arch="sup_parent", a1=0.3, rounds=600, diag=False)
    seeds = range(100, 105)
    cross = np.mean([simulate(replace(X, seed=s, **kw))["detect"] for s in seeds])
    inside = np.mean([simulate(replace(X, seed=s, mgr_host="in_subtree", **kw))["detect"] for s in seeds])
    assert cross > 0.10 and inside < 0.06, (cross, inside)


def test_targeted_cheating_works_with_cross_hosting():
    P = replace(X, arch="hier_cross", placement="spread", a=0.2)
    t = [simulate(replace(P, seed=s, cheat_only_where_manager_corrupt=True))["bad_per_1000"] for s in range(100, 105)]
    b = [simulate(replace(P, seed=s))["bad_per_1000"] for s in range(100, 105)]
    assert 0 < sum(t) < sum(b), (t, b)


def test_cost_formula_uses_k_host_by_hand():
    res = dict(aud1_per_task=0.1, aud2_per_task=0.02, aud_l2_per_task=0.0, hp_per_task=0.0)
    P = Params(arch="sup_parent", mgr_host="cross_subtree", k_host=0.5)
    assert abs(cost_per_task_v2(res, P, 1.0) - (0.12 + 0.5 * 0.1 + 0.02)) < 1e-12
    assert abs(cost_per_task_v2(res, replace(P, mgr_host="in_subtree"), 1.0) - (0.12 + 0.1 * 0.1 + 0.02)) < 1e-12


if __name__ == "__main__":
    run_all(globals())
