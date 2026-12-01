"""Invariants shared by all mechanisms: no self-audit, accounting identity, honest nodes never penalised without fault,
determinism of every new feature, monotonicity in p, trusted+a=0+spread equals flat."""
from dataclasses import replace

import numpy as np

from _common import run_all
from colony_sim import Params, pick_cross, pick_global, pick_local, simulate


def test_no_node_verifies_itself():
    g = np.random.default_rng(0)
    N, M = 600, 20
    b = N // M
    i = np.tile(np.arange(N), 200)
    assert (pick_global(i, g, N) != i).all()
    assert (pick_local(i, g, b) != i).all()
    assert (pick_local(i, g, b) // b == i // b).all()          # local stays in the subtree
    assert (pick_cross(i, g, b, M) // b != i // b).all()        # cross leaves the subtree


FEATURE_CASES = {
    "inherit": dict(genome_policy="inherit", G=4, exploit_round=100, arch="hier_local"),
    "diverse": dict(genome_policy="diverse", G=4, exploit_round=100, arch="hier_cross"),
    "wrong": dict(exploit_mode="blind_and_wrong", G=2, exploit_round=100, patch_delay=50, arch="flat"),
    "sup2": dict(arch="sup_parent", a1=0.2, placement="clustered", density=0.8, rotation_period=50),
    "sup3": dict(arch="sup_parent", tree_depth=3, a1=0.2, a2=0.2, a_direct=0.05),
    "strategic": dict(strategic_lazy=True, h=0.05, verifier_fee=1.0, a=0.2),
    "unlinkable": dict(linkable=False, admission_rate=1, ring_capital=3000.0, delay=20, cooldown_growth=1.5, D=5.0),
    "targeted": dict(arch="hier_cross", cheat_only_where_manager_corrupt=True, placement="clustered", density=0.8),
    "quirks": dict(legacy_quirks=False, delay=20, arch="hier_local", a=0.2),
}


def test_determinism_of_every_new_feature():
    for name, kw in FEATURE_CASES.items():
        P = Params(rounds=200, seed=3, trace_window=50, **kw)
        r1, r2 = simulate(P), simulate(P)
        t1, t2 = r1.pop("trace"), r2.pop("trace")
        assert r1 == r2 or all((a == b) or (a != a and b != b) for a, b in zip(r1.values(), r2.values())), name
        for k in t1:
            assert np.allclose(t1[k], t2[k], equal_nan=True), (name, k)


def test_new_features_do_not_touch_legacy_stream():
    """Enabling a v2 feature that draws only from rng2 must not change the legacy placement (attackers count/host)."""
    base = Params(rounds=5, seed=11)
    r0 = simulate(base)
    r1 = simulate(replace(base, genome_policy="inherit", G=3))
    assert r0["attackers"] == r1["attackers"]


def test_accounting_identity():
    """sum(profit) = rewards - work costs - slashes (all architectures, all penalties)."""
    for arch, extra in [("flat", dict(a=0.2, lazy=0.2)), ("hier_cross", dict(a=0.2, churn=0.03)),
                        ("sup_parent", dict(a1=0.2, tree_depth=3, a2=0.2, lazy=0.2)),
                        ("flat", dict(strategic_lazy=True, h=0.05, a=0.2, delay=5))]:
        r = simulate(Params(arch=arch, rounds=400, diag=True, placement="clustered", density=0.8, **extra))
        assert abs(r["acct_profit_sum"] - r["acct_expected"]) < 1e-6 * max(1.0, abs(r["acct_expected"])), (arch, r)


def test_fee_conservation():
    """verifier fees are conserved: sum of verifier-duty accounts = fees paid - diligent audit costs."""
    r = simulate(Params(rounds=500, verifier_fee=0.7, strategic_lazy=True, h=0.05, a=0.2))
    assert abs(r["vnet_sum"] - (r["fees_total"] - r["audit_cost_total"])) < 1e-6


def test_honest_nodes_never_penalised_without_fault():
    """No lazy verifiers, no exploit, no honeypots: honest profit is exactly R - c_h for every architecture
    (penalties only fall on at-fault entities: cheaters, ring-hosted managers, ring verifiers)."""
    for arch, kw in [("flat", dict(a=0.3)), ("hier_local", dict(a=0.3, placement="clustered", density=0.8)),
                     ("hier_cross", dict(a=0.3, churn=0.03)), ("sup_parent", dict(a1=0.3, placement="clustered", density=0.8)),
                     ("sup_parent", dict(a1=0.3, tree_depth=3, a2=0.3, a_direct=0.1))]:
        r = simulate(Params(arch=arch, rounds=400, **kw))
        assert abs(r["rate_honest"] - (1.3 - 1.0)) < 1e-9, (arch, r["rate_honest"])


def test_no_attackers_no_bad_results_all_architectures():
    for arch in ["flat", "hier_local", "hier_cross", "sup_parent"]:
        r = simulate(Params(arch=arch, rounds=100, f_att=0.0, a1=0.2, a=0.2))
        assert r["bad_per_1000"] == 0.0, arch


def test_wrong_results_counted_in_bad_per_1000_without_attackers():
    r = simulate(Params(arch="flat", rounds=400, f_att=0.0, G=1, exploit_round=100, exploit_mode="blind_and_wrong", f_bug=0.5))
    assert r["bad_wrong_per_1000"] > 100 and r["bad_per_1000"] == r["bad_wrong_per_1000"]


def test_detection_monotone_in_p_and_advantage_nonincreasing():
    ps = [0.04, 0.08, 0.16, 0.32]
    for arch in ["flat", "hier_cross"]:
        det, adv = [], []
        for p in ps:
            rs = [simulate(Params(arch=arch, p=p, rounds=600, a=0.2, seed=s)) for s in range(3)]
            det.append(np.mean([r["detect"] for r in rs]))
            adv.append(np.mean([r["advantage"] for r in rs]))
        assert all(x < y + 0.01 for x, y in zip(det, det[1:])), (arch, det)
        assert all(x > y - 0.05 for x, y in zip(adv, adv[1:])), (arch, adv)


def test_trusted_a0_spread_equals_flat():
    """trusted hosting + a=0 + spread: hier_cross detection equals flat (same p) within sampling error (specification section 6).
    sup_parent is different BY DESIGN: its verifier is the trusted manager, so no ring peer can approve -> d = p exactly
    (>= flat, whose peers are ring members with probability (A-1)/(N-1))."""
    p = 0.10
    f = np.mean([simulate(Params(arch="flat", p=p, rounds=800, seed=s))["detect"] for s in range(4)])
    d = np.mean([simulate(Params(arch="hier_cross", mgr_host="trusted", p=p, rounds=800, seed=s))["detect"] for s in range(4)])
    assert abs(d - f) < 0.01, (d, f)
    sp = np.mean([simulate(Params(arch="sup_parent", mgr_host="trusted", p=p, rounds=800, seed=s))["detect"] for s in range(4)])
    assert abs(sp - p) < 0.006 and sp > f, (sp, f)


if __name__ == "__main__":
    run_all(globals())
