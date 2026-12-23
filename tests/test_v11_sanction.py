"""(B) sanction_rule="uniform". Only pilot seeds 100-104."""
from dataclasses import replace

from _common import run_all
from colony_sim import Params, simulate

S = Params(arch="sup_parent", sanction_rule="uniform", strategic_lazy=True, verifier_fee=1.0, a1=0.2, h=0.05,
           D_m=25.0, rounds=800, diag=True, seed=100)


def test_learners_assume_exactly_the_amount_applied():
    for kw in [dict(), dict(tree_depth=3, a2=0.5), dict(mgr_host="cross_subtree")]:
        r = simulate(replace(S, **kw))
        assert r["learner_exposed_n"] == r["mgr_slashed_honest_n"] > 0, (kw, r)
        assert r["learner_S"] == S.lam * S.D_m


def test_learning_really_uses_D_m():
    lo = simulate(replace(S, D_m=10.0, h=0.0, rounds=1500))["lazy_share_final"]
    hi = simulate(replace(S, D_m=100.0, h=0.0, rounds=1500))["lazy_share_final"]
    assert lo > 0.9 and hi < 0.2, (lo, hi)


def test_one_sanction_per_manager_per_round():
    r = simulate(replace(S, h=0.5, p=0.5, lazy0=0.999, eta=0.0, rounds=20))
    assert r["mgr_slashed_n"] <= 20 * S.M and r["mgr_replacements"] <= 20 * S.M
    assert r["mgr_slashed_n"] == r["mgr_replacements"]          # nothing here is a bug or trusted


def test_honeypot_hit_replaces_the_manager():
    P = replace(S, a1=0.0, strategic_lazy=False, lazy_mgr=0.5, h=0.2, f_att=0.0)
    assert simulate(P)["mgr_replacements"] > 0
    assert simulate(replace(P, sanction_rule="legacy"))["mgr_replacements"] == 0


def test_trusted_hosts_are_never_slashed_and_do_not_learn():
    P = replace(S, mgr_host="trusted", strategic_lazy=False, lazy_mgr=0.3, legacy_quirks=False, f_att=0.0)
    r = simulate(P)
    assert r["mgr_replacements"] > 0 and r["mgr_slashed_n"] == 0
    assert abs(r["rate_honest"] - 0.3) < 1e-9
    assert simulate(replace(S, mgr_host="trusted"))["lazy_share_final"] == S.lazy0


def test_known_legacy_issue_is_still_present_under_legacy_rule_only():
    P = Params(arch="sup_parent", mgr_host="trusted", lazy_mgr=0.3, legacy_quirks=False, a1=0.2, seed=100)
    assert simulate(P)["rate_honest"] < 0.29
    assert abs(simulate(replace(P, sanction_rule="uniform"))["rate_honest"] - 0.3) < 1e-9


def test_bugs_are_never_slashed():
    P = replace(S, strategic_lazy=False, h=0.1, f_att=0.0, G=1, exploit_round=0, rounds=200)
    r = simulate(P)
    assert r["mgr_replacements"] > 0 and r["mgr_slashed_n"] == 0


def test_accounting_identity_holds():
    for kw in [dict(), dict(tree_depth=3, a2=0.5, placement="clustered", density=0.8)]:
        r = simulate(replace(S, **kw))
        assert abs(r["acct_profit_sum"] - r["acct_expected"]) < 1e-6 * max(1.0, abs(r["acct_expected"]))


def test_threshold_closed_form_rho_zero():
    def lazy(h, D_m):
        P = replace(S, D_m=D_m, h=h, rounds=1500, diag=False)
        return sum(simulate(replace(P, seed=s))["lazy_share_final"] for s in (100, 101)) / 2
    k = 0.1 * 0.2
    hs = (1 / 10 - k) / (1 - k)                 # about 0.082
    assert lazy(hs - 0.04, 10.0) > 0.5 and lazy(hs + 0.04, 10.0) < 0.5


if __name__ == "__main__":
    run_all(globals())
