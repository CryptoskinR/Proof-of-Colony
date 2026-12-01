"""WP1: genome issuance, exploit semantics, patch/recovery."""
from dataclasses import replace

import numpy as np

from _common import run_all
from colony_sim import Params, _issue_genomes, simulate


def _issue(**kw):
    P = Params(G=kw.pop("G", 4), **kw)
    rng = np.random.default_rng(1)
    mg = np.random.default_rng(2).integers(0, P.G, P.M)
    return P, mg, _issue_genomes(P, mg, rng, P.N // P.M)


def test_inherit_shares():
    P, mg, vg = _issue(genome_policy="inherit", mu=0.05)
    match = (vg == np.repeat(mg, P.N // P.M)).mean()
    assert abs(match - (0.95 + 0.05 / 4)) < 0.03, match


def test_inherit_mu0_exact_and_mu1_like_random():
    P, mg, vg = _issue(genome_policy="inherit", mu=0.0)
    assert (vg == np.repeat(mg, P.N // P.M)).all()
    P, mg, vg = _issue(genome_policy="inherit", mu=1.0)
    assert abs((vg == np.repeat(mg, P.N // P.M)).mean() - 0.25) < 0.08      # = random assignment (4.5 SE)
    # SE of a share with N=600 is 0.0177; tolerance = 4.5 SE (4 comparisons)
    assert all(abs((vg == g).mean() - 0.25) < 0.08 for g in range(4))


def test_diverse_never_matches_parent_and_cap():
    P, mg, vg = _issue(genome_policy="diverse")
    assert (vg != np.repeat(mg, P.N // P.M)).all()
    P, mg, vg = _issue(genome_policy="diverse", cap_share=0.4, no_parent_match=True)
    b = P.N // P.M
    for s in range(P.M):
        cnt = np.bincount(vg[s * b:(s + 1) * b], minlength=4)
        assert cnt.max() <= int(0.4 * b), cnt
        assert cnt[mg[s]] == 0


def test_G1_exploit_blinds_everything_blind_mode():
    for pol in ["random", "inherit"]:
        for arch in ["flat", "hier_local", "hier_cross"]:
            r = simulate(Params(arch=arch, G=1, genome_policy=pol, exploit_round=100, rounds=300, a=0.2, p=0.15))
            assert r["detect_post"] == 0.0, (pol, arch)


def test_random_policy_reproduces_e4_style_numbers():
    """policy=random is the legacy path: identical to the explicit default."""
    P = Params(G=4, exploit_round=200, rounds=400, a=0.2, p=0.15, arch="hier_cross")
    assert simulate(P) == simulate(replace(P, genome_policy="random"))


def test_blind_and_wrong_adds_bad_results_and_patch_recovers():
    base = Params(arch="flat", G=2, exploit_round=300, rounds=900, a=0.2, p=0.15, exploit_mode="blind_and_wrong", trace_window=100)
    nopatch = simulate(base)
    patched = simulate(replace(base, patch_delay=50, patch_rate=0.2))
    blind = simulate(replace(base, exploit_mode="blind"))
    assert nopatch["bad_per_1000_post"] > blind["bad_per_1000_post"]
    assert patched["bad_per_1000_post"] < nopatch["bad_per_1000_post"]
    assert patched["trace"]["genome_share"][-1] < 0.01 < nopatch["trace"]["genome_share"][-1]
    assert np.isnan(nopatch["recovery_time"]) or nopatch["recovery_time"] >= patched["recovery_time"]


def test_trace_shapes():
    r = simulate(Params(rounds=250, trace_window=100, exploit_round=100, G=2))
    t = r["trace"]
    assert all(len(v) == 3 for v in t.values())
    assert abs(t["n_tasks"].sum() - 250 * 600) < 1e-6


if __name__ == "__main__":
    run_all(globals())
