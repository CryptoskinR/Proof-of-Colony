"""WP4: strategic (endogenous) laziness, honeypots, fees."""
from dataclasses import replace

import numpy as np

from _common import run_all
from colony_sim import Params, simulate


def _eq(h, a, D=10.0, f=0.1, seeds=(0, 1), rounds=1200):
    P = Params(strategic_lazy=True, verifier_fee=1.0, p=0.10, f_att=f, a=a, h=h, D=D, rounds=rounds)
    return np.mean([simulate(replace(P, seed=s))["lazy_share_final"] for s in seeds])


def predicted_diligent(h, a, D=10.0, f=0.1, c_v=1.0):
    pi, rho = f, f
    return c_v <= D * (h + (1 - h) * pi * a * (1 - rho))


def test_laziness_collapses_without_honeypots():
    assert _eq(0.0, 0.2) > 0.9 and not predicted_diligent(0.0, 0.2)


def test_enough_honeypots_restore_diligence():
    assert _eq(0.15, 0.2) < 0.1 and predicted_diligent(0.15, 0.2)


def test_threshold_prediction_away_from_boundary():
    for h, a, D in [(0.0, 0.5, 10.0), (0.03, 0.2, 10.0), (0.2, 0.0, 10.0), (0.06, 0.2, 20.0), (0.02, 0.2, 5.0)]:
        lazy = _eq(h, a, D) > 0.5
        assert lazy == (not predicted_diligent(h, a, D)), (h, a, D, lazy)


def test_honeypot_accounting():
    r = simulate(Params(p=0.1, h=0.05, rounds=500, f_att=0.0))
    assert abs(r["hp_per_task"] / r["aud1_per_task"] - 0.05) < 0.01


def test_honeypots_slash_lazy_verifiers_only_when_they_approve():
    r_lazy = simulate(Params(p=0.1, h=0.2, lazy=1.0, rounds=300, f_att=0.0))
    r_dil = simulate(Params(p=0.1, h=0.2, lazy=0.0, rounds=300, f_att=0.0))
    assert r_lazy["rate_honest"] < r_dil["rate_honest"] - 0.01      # lazy approvals of planted tasks are slashed
    assert abs(r_dil["rate_honest"] - 0.3) < 1e-9                   # diligent verifiers are never slashed


def test_strategic_works_in_sup_parent_and_hier():
    for arch in ["hier_cross", "sup_parent"]:
        r = simulate(Params(arch=arch, strategic_lazy=True, a=0.2, a1=0.2, h=0.2, rounds=800))
        assert 0 <= r["lazy_share_final"] <= 1


if __name__ == "__main__":
    run_all(globals())
