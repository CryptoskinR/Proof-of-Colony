"""Minimal sanity checks. Run:  python tests/test_basic.py   (or: pytest tests)"""
import os
import sys
from dataclasses import replace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from colony_sim import Params, simulate  # noqa: E402


def test_deterministic():
    P = Params(N=200, M=10, rounds=200, p=0.1, seed=7)
    assert simulate(P) == simulate(P)


def test_flat_matches_closed_form():
    """Flat scheme, a=0, no laziness, q=1: advantage = c_h - d (R + S), d = p (1 - ring share)."""
    base = Params(N=400, M=20, rounds=1500, f_att=0.05, arch="flat", a=0.0)
    for p, S in [(0.04, 6.0), (0.10, 6.0), (0.20, 12.0)]:
        sims = [simulate(replace(base, p=p, D=S, lam=1.0, seed=s))["advantage"] for s in (0, 1)]
        sim = sum(sims) / len(sims)
        share = (round(base.f_att * base.N) - 1) / (base.N - 1)
        theory = base.c_h - p * (1 - share) * (base.R + S)
        assert abs(sim - theory) < 0.15, (p, S, sim, theory)


def test_no_attackers_no_cheats():
    r = simulate(Params(N=200, M=10, rounds=100, f_att=0.0))
    assert r["bad_per_1000"] == 0.0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
