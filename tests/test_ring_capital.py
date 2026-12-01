"""WP3: linkability, ring capital, admission control, cooldown growth."""
from dataclasses import replace

import numpy as np

from _common import run_all
from colony_sim import Params, simulate

BASE = Params(p=0.15, D=5.0, rounds=600)


def test_defaults_are_legacy():
    assert simulate(BASE) == simulate(replace(BASE, linkable=True, cooldown_growth=1.0))


def test_cooldown_hurts_linkable_ring_but_not_unlinkable_H8a_mechanism():
    P = replace(BASE, delay=100)
    lk, ul = simulate(P), simulate(replace(P, linkable=False))
    assert ul["rate_attacker"] > lk["rate_attacker"] + 0.05
    assert abs(ul["rate_attacker"] - simulate(replace(BASE, linkable=False))["rate_attacker"]) < 1e-9   # delay irrelevant


def test_admission_rate_restores_part_of_the_deterrent_H8b_mechanism():
    ul = simulate(replace(BASE, linkable=False))
    lim = simulate(replace(BASE, linkable=False, admission_rate=0.5))
    assert lim["rate_attacker"] < ul["rate_attacker"]


def test_ring_capital_exhaustion_retires_ring():
    r = simulate(replace(BASE, ring_capital=500.0))
    assert r["ring_retired_round"] >= 0 and r["ring_retired_round"] < BASE.rounds
    assert np.isfinite(r["ring_roi"])


def test_cooldown_growth_increases_effective_delay():
    P = replace(BASE, delay=10)
    flat_g, grown = simulate(P), simulate(replace(P, cooldown_growth=2.0))
    assert grown["rate_attacker"] < flat_g["rate_attacker"]


if __name__ == "__main__":
    run_all(globals())
