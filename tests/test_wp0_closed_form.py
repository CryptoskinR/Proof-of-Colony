"""WP0: closed-form detection/advantage for hierarchical modes (closes quirk Q10), plus legacy_quirks equivalence."""
from dataclasses import replace

import numpy as np

from _common import run_all
from colony_sim import Params, simulate, theory_advantage, theory_detection

CASES = [
    ("hier_cross", "in_subtree", "spread", 0.5),
    ("hier_local", "in_subtree", "spread", 0.5),
    ("hier_cross", "trusted", "clustered", 0.8),
    ("hier_local", "trusted", "clustered", 0.5),
    ("sup_parent", "in_subtree", "clustered", 0.5),
    ("sup_parent", "trusted", "spread", 0.5),
]


def test_realised_closed_form_matches_simulation():
    """Given the realised placement/hosting the simulator must follow advantage = c_h - d (R + S) closely."""
    for arch, host, pl, dens in CASES:
        P = Params(arch=arch, mgr_host=host, placement=pl, density=dens, p=0.12, rounds=1200, diag=True)
        rs = [simulate(replace(P, seed=s)) for s in range(4)]
        sim = np.mean([r["advantage"] for r in rs])
        pred = np.mean([r["adv_pred_realised"] for r in rs])
        assert abs(sim - pred) < 0.04, (arch, host, pl, sim, pred)


def test_sup_parent_trusted_spread_detection_equals_p():
    """WP2 acceptance: depth 2, a1=0, trusted hosts, spread ring: d = p exactly (no ring verifier, no corrupt manager)."""
    P = Params(arch="sup_parent", mgr_host="trusted", p=0.10, rounds=1000, a1=0.0)
    d = np.mean([simulate(replace(P, seed=s))["detect"] for s in range(3)])
    assert abs(d - 0.10) < 0.006, d
    assert abs(theory_detection(P) - 0.10) < 1e-12


def test_expected_theory_is_hypergeometric_consistent():
    """theory_detection (expectation over placement) must equal the mean of the realised prediction over many placements."""
    P = Params(arch="hier_cross", mgr_host="in_subtree", placement="spread", p=0.1, rounds=2, diag=True)
    vals = [simulate(replace(P, seed=s))["d_pred_realised"] for s in range(150)]
    assert abs(np.mean(vals) - theory_detection(P)) < 4 * np.std(vals) / np.sqrt(len(vals)) + 1e-4


def test_legacy_quirks_false_identical_when_no_cooldown():
    """Q2/Q5 fixes only matter when nodes are cooling; with delay=0 the fixed engine must equal the legacy one exactly."""
    for arch in ["flat", "hier_local", "hier_cross"]:
        P = Params(arch=arch, rounds=300, a=0.2, placement="clustered", density=0.8, churn=0.03)
        a, b = simulate(P), simulate(replace(P, legacy_quirks=False))
        assert a == b, arch


def test_legacy_quirks_false_changes_something_with_cooldown():
    P = Params(arch="hier_cross", rounds=400, a=0.2, delay=30, p=0.1, D=5.0)
    a, b = simulate(P), simulate(replace(P, legacy_quirks=False))
    assert a != b


if __name__ == "__main__":
    run_all(globals())
