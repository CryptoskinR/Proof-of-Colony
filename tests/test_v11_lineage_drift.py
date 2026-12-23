"""(C) lineage="chain" and (D) acquired inheritable flaws. Only pilot seeds 100-104."""
from dataclasses import replace

import numpy as np

from _common import run_all
import colony_sim as C
from colony_sim import Params, child_genomes, descendants, simulate

L = Params(arch="sup_parent", tree_depth=3, a1=0.2, a2=0.5, G=4, rounds=300, seed=100)
D = replace(L, acq_rate=0.002, inherit_drift=1.0, respawn_rate=0.02, spread_rate=0.01, quarantine="self",
            sanction_rule="uniform", rounds=600)


def test_copy_frequency_matches_one_minus_mu():
    g = np.random.default_rng(100)
    par = g.integers(0, 4, 200000)
    for mu in (0.0, 0.05, 0.5):
        m = (child_genomes(par, 4, mu, g) == par).mean()
        assert abs(m - (1 - mu + mu / 4)) < 0.005, (mu, m)


def test_issued_equals_baseline_and_chain_changes_things():
    base = replace(L, exploit_round=100, exploit_mode="blind_and_wrong")
    assert simulate(base) == simulate(replace(base, lineage="issued"))
    assert simulate(base) != simulate(replace(base, lineage="chain"))


def test_chain_mu0_gives_one_genome_per_super_manager_tree():
    """mu=0 + exploit of genome 0: each of the 4 trees is all-bad or all-good, so compromised share is k/4."""
    for s in range(100, 105):
        r = simulate(replace(L, mu=0.0, lineage="chain", exploit_round=0, trace_window=300, seed=s))
        share = r["trace"]["genome_share"][0]
        assert abs(share * 4 - round(share * 4)) < 1e-9, (s, share)


def test_replaced_agents_inherit_from_their_current_parent():
    """Everyone is replaced every round, top-down, mu=0: after each round every tree carries one genome."""
    P = replace(L, mu=0.0, lineage="chain", respawn_rate=1.0, exploit_round=0, trace_window=1, rounds=40, f_att=0.0, p=0.0)
    for s in range(100, 103):
        share = simulate(replace(P, seed=s))["trace"]["genome_share"]
        assert np.allclose(share * 4, np.round(share * 4)), (s, share[:10])
    other = simulate(replace(P, lineage="issued"))["trace"]["genome_share"]
    assert not np.allclose(other * 4, np.round(other * 4))


def test_all_rates_zero_is_identical_to_baseline():
    base = replace(L, h=0.05)
    off = replace(base, acq_rate=0, respawn_rate=0, rogue_rate=0, spread_rate=0.5, quarantine="lineage",
                  inherit_drift=0.3, registry_detect=0.7)
    assert simulate(base) == simulate(off)


def test_determinism():
    P = replace(D, rogue_rate=0.01, trace_window=100, quarantine="lineage")
    a, b = simulate(P), simulate(P)
    ta, tb = a.pop("trace"), b.pop("trace")
    assert a == b and all(np.allclose(ta[k], tb[k], equal_nan=True) for k in ta)


def test_inherit_drift_extremes():
    P = replace(D, rounds=1500, quarantine="none", spread_rate=0.0)
    hi = simulate(P)["drift_w"]
    lo = simulate(replace(P, inherit_drift=0.0))["drift_w"]
    assert hi > lo + 0.05, (hi, lo)


def test_certain_acquisition_saturates_and_drifted_verifiers_approve_everything():
    r = simulate(replace(D, acq_rate=1.0, respawn_rate=0.0, quarantine="none", f_att=0.0))
    assert r["drift_w"] == r["drift_m"] == r["drift_s"] == 1.0
    assert abs(r["detect_final"] - 0.1 * 0.2 * 0.5) < 0.005 and r["bad_per_1000_final"] > 400   # only p*a1*a2 (Queen) is left


def test_drifted_peer_verifiers_approve_everything():
    for arch in ("flat", "hier_cross"):
        r = simulate(Params(arch=arch, a=0.3, p=0.3, acq_rate=1.0, rounds=100, final_window=50, seed=100))
        assert r["detect_final"] == 0.0, (arch, r["detect_final"])


def test_drifted_agents_are_never_slashed():
    r = simulate(replace(D, f_att=0.0, diag=True, h=0.1, acq_rate=0.01))
    assert r["mgr_replacements"] > 0
    assert r["mgr_slashed_n"] == 0 and abs(r["rate_honest"]) <= 0.3
    assert r["acct_profit_sum"] == r["acct_expected"] or abs(r["acct_profit_sum"] - r["acct_expected"]) < 1e-6 * abs(r["acct_expected"])


def test_spread_stays_in_scope():
    """One drifted worker: with subtree scope only its 30 siblings can catch it."""
    P = Params(arch="sup_parent", p=0.0, f_att=0.0, rounds=200, acq_rate=1e-9, spread_rate=1.0, seed=100,
               trace_window=200, final_window=1)
    orig = np.random.default_rng

    class Seed(np.random.Generator):
        calls = 0

        def random(self, *a, **k):
            Seed.calls += 1
            x = super().random(*a, **k)
            if Seed.calls == 1:
                x = x.copy()
                x[0] = -1.0                     # exactly worker 0 acquires drift in round 0
            return x

    def fake(seed=None):
        if seed == [100, 3]:
            return Seed(np.random.PCG64(seed))
        return orig(seed)

    res = {}
    for scope in ("subtree", "global"):
        Seed.calls = 0
        C.np.random.default_rng = fake
        try:
            res[scope] = simulate(replace(P, spread_scope=scope))["drift_w"]
        finally:
            C.np.random.default_rng = orig
    assert abs(res["subtree"] - 30 / 600) < 1e-12, res
    assert res["global"] > 0.9, res


def test_quarantine_reaches_exactly_the_descendants():
    m, w = descendants("m", [3], 30, 5, True)
    assert m.size == 0 and list(w) == list(range(90, 120))
    m, w = descendants("s", [2], 30, 5, True)
    assert list(m) == list(range(10, 15)) and list(w) == list(range(300, 450))


def test_quarantine_levels_order_reissue_and_drift():
    seeds = range(100, 103)
    r = {q: [simulate(replace(D, quarantine=q, seed=s, h=0.05)) for s in seeds] for q in ("none", "self", "lineage")}
    mean = lambda q, k: np.mean([x[k] for x in r[q]])
    assert mean("none", "reissued") < mean("self", "reissued") < mean("lineage", "reissued")
    assert mean("lineage", "drift_w") < mean("self", "drift_w") < mean("none", "drift_w")

def test_rogue_and_registry():
    base_p = replace(D, quarantine="none", respawn_rate=0.002, spread_rate=0.0, acq_rate=0.001)
    P = replace(base_p, rogue_rate=0.2)
    mean = lambda q: np.mean([simulate(replace(q, seed=s))["drift_w"] for s in range(100, 105)])
    assert mean(P) > mean(base_p)
    base, open_, closed = simulate(base_p), simulate(P), simulate(replace(P, registry_detect=1.0))
    assert open_["rogue_accepted"] > 0
    assert closed["rogue_spawned"] > 0 and closed["rogue_accepted"] == 0      # no rogue child survives
    for k in base:
        if not k.startswith("rogue"):
            assert base[k] == closed[k], k


def test_genome_count_does_not_stop_drift_without_an_exploit():
    """Former H15c, now a code test: drift is independent of the genome by construction."""
    a, b = simulate(replace(D, G=1))["drift_w"], simulate(replace(D, G=8))["drift_w"]
    assert abs(a - b) < 0.05, (a, b)


if __name__ == "__main__":
    run_all(globals())
