"""Depth-3 supervision tree: super-managers that approve an exposed cheat must be replaced by the Queen (central auditor).

Added after an independent review found that `sm_replacements` was exercised by the experiments but never asserted
by a unit test (a mutation that disabled super-manager replacement went undetected).
"""
from dataclasses import replace

from _common import run_all
from colony_sim import Params, simulate

BASE = Params(arch="sup_parent", tree_depth=3, a1=0.4, a2=0.5, p=0.2, rounds=600,
              f_att=0.3, placement="clustered", density=0.8)
SEEDS = (1, 2, 3)


def _sm_total(P):
    return sum(simulate(replace(P, seed=s))["sm_replacements"] for s in SEEDS)


def test_ring_hosted_super_managers_are_replaced():
    assert _sm_total(BASE) > 0


def test_no_replacement_without_the_central_check_of_level_2():
    # only the Queen (a2) can expose a super-manager; with a2 = 0 nobody audits that layer
    assert _sm_total(replace(BASE, a2=0.0)) == 0


def test_no_replacement_when_no_super_manager_can_be_corrupt():
    assert _sm_total(replace(BASE, mgr_host="trusted")) == 0
    assert _sm_total(replace(BASE, f_att=0.0)) == 0


def test_replacements_are_reported_only_for_depth_3():
    r2 = simulate(replace(BASE, tree_depth=2, seed=1))
    assert r2.get("sm_replacements", 0) == 0


if __name__ == "__main__":
    run_all(globals())
