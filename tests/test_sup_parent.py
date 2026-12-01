"""WP2: supervision tree (manager = parent auditor), depth 2/3, central auditor, rotation, sanctions."""
from dataclasses import replace

import numpy as np

from _common import run_all
from colony_sim import Params, simulate


def test_captured_managers_bound_detection_H7a_mechanism():
    """a1=0, in_subtree: a ring-hosted manager approves everything -> detection <= p * P(manager honest)."""
    P = Params(arch="sup_parent", p=0.3, placement="clustered", density=0.8, rounds=600, diag=True)
    for s in range(3):
        r = simulate(replace(P, seed=s))
        assert r["detect"] <= 0.3 * 1.05
        assert abs(r["detect"] - r["d_pred_realised"]) < 0.02


def test_ca_recheck_catches_captured_managers_and_replaces_them():
    P = Params(arch="sup_parent", p=0.15, a1=0.5, placement="clustered", density=0.8, rounds=600)
    r0, r1 = simulate(replace(P, a1=0.0)), simulate(P)
    assert r1["detect"] > r0["detect"] + 0.02
    assert r1["mgr_replacements"] > 0 and r0["mgr_replacements"] == 0


def test_penalties_only_on_ring_hosts_and_cheaters():
    """with trusted hosting nobody is a corrupt manager: no manager replacement ever fires."""
    r = simulate(Params(arch="sup_parent", mgr_host="trusted", a1=0.5, rounds=300, placement="clustered", density=0.8))
    assert r["mgr_replacements"] == 0


def test_depth3_audit_chain_counts():
    P = Params(arch="sup_parent", tree_depth=3, a1=0.4, a2=0.5, p=0.2, rounds=500, f_att=0.0)
    r = simulate(P)
    # with no attackers every approved audit is re-checked: l2 audits = a1 * p ; CA audits = a2 * a1 * p
    assert abs(r["aud_l2_per_task"] - 0.4 * 0.2) < 0.004
    assert abs(r["aud2_per_task"] - 0.5 * 0.4 * 0.2) < 0.003


def test_depth3_corrupt_super_manager_is_a_new_failure_point():
    """In depth 3 a ring-hosted super-manager approves what the managers approved; only CA re-checks (a2) can expose it."""
    base = Params(arch="sup_parent", tree_depth=3, a1=0.4, p=0.15, placement="clustered", density=0.8, rounds=600, f_att=0.2)
    no_a2, with_a2 = simulate(base), simulate(replace(base, a2=0.5))
    assert with_a2["detect"] >= no_a2["detect"]
    assert with_a2["sm_replacements"] >= no_a2["sm_replacements"]


def test_rotation_changes_hosting_but_is_off_by_default():
    P = Params(arch="sup_parent", placement="clustered", density=0.8, rounds=400, p=0.1)
    assert simulate(P) != simulate(replace(P, rotation_period=20))
    assert simulate(P) == simulate(replace(P, rotation_period=float("inf")))


def test_targeted_cheating_only_in_ring_managed_subtrees():
    P = Params(arch="hier_cross", cheat_only_where_manager_corrupt=True, rounds=400, p=0.1)
    broad = simulate(replace(P, cheat_only_where_manager_corrupt=False))
    r = simulate(P)
    assert r["detect"] < broad["detect"]                 # cheating only under corrupt managers is detected less


if __name__ == "__main__":
    run_all(globals())
