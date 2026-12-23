# AMENDMENTS_v1_1.md — clarifications to PREREG_v1_1.md

PREREG SHA-256 in force: `aeceae01c0429d2100ac357bb816bbded1637cd4507f2f72b81fd848a32fb60d` (commit 03a219f).
It replaces the first version (`09b9259a1a3d7593f65d0d510342cab900b184e2c81a5a11b340f7c9a7a13dc8`), revised before any v1.1 code.

All items below are dated 2026-12-23 and were written **before any full-seed v1.1 result existed**. Pilot-seed smoke and
unit-test runs (seeds 100–104) had been seen; only item 9 was changed because of something seen there.

1. H14 does not name a sanction rule or hosting: legacy rule, in-subtree hosting (the defaults). Placement: spread.
2. H12b uses the v1.0 E10 menu; under cross hosting the "targeted" strategies are included. H12c bisects each seed, q=1.
3. H12d: a=a1=0.2; cost per task per seed at the stack's mean min secure p; "below" = paired mean difference < −2 SE in both S1 and S2.
4. Under `sanction_rule="uniform"` trusted managers do not learn; they use the exogenous `lazy_mgr` rate (default 0).
5. Uniform rule: a honeypot hit replaces the manager and costs `lam*D_m` (not the legacy `S_v`); super-managers follow the
   same rule, once per round; `exploit_mgr_slash` is ignored.
6. Agents re-issued after a sanction start without drift; their genome follows `lineage`.
7. Drift: each round acquisition and spread (from the state before the step) combine as 1−(1−acq)(1−spread·share); then
   respawn top-down (super-managers are issued clean by the Queen; at depth 2 managers' parent is the Queen); then rogue spawns.
   "global" spread scope means the whole layer. A respawn or lineage re-issue draws a new manager host without sanction.
   Drifted honest workers return a wrong result with probability `f_bug`. Drifted verifiers (peers or managers) are never
   slashed. A ring-hosted drifted manager is replaced and slashed even with `quarantine="none"`.
8. A rogue child rejected by the registry changes nothing (the old worker stays).
9. Worst-case searches treat an advantage ≤ 1e-9 as not profitable: a targeted ring that never cheats has advantage
   0 up to floating-point noise (1.1e-16 seen on pilot seeds), which would otherwise make every cell "insecure".
10. E19 re-runs the unchanged v1.0 experiment code with seeds 0..29, so it keeps the v1.0 bisection bounds (hi=0.5 in
    E3b and E9), not `hi=1.0`.
11. H13b: h* by bisection on h in [0, 0.5], tolerance 0.005, seed-mean final lazy share ≤ 0.5.
12. Exploratory settings (values of the one-at-a-time sweep, exploit round 1000 in the G ∈ {1,8} arms, S6 targeted menu)
    are those written in `experiments_v1_1.py`.

## Added 2026-12-23 after external code review, before any full-seed v1.1 result
13. H12d is **inconclusive** if `flat` or `sup2_cross` is insecure in either scenario: a censored min secure p is only a
    lower bound, so the costs would not be compared at equal security.
14. Known limitation of `min_secure_p` (not changed, to keep v1.0 comparability): it tests `advantage > 0` exactly, without
    the 1e-9 tolerance of item 9; it assumes advantage does not increase with p; a censored seed enters the mean as `hi`
    (so the mean is a lower bound).
15. Environment: on Python 3.11 numpy 2.4.6 is used (2.5.4 needs Python >= 3.12); pandas 3.0.6 and matplotlib 3.11.2 are
    the same. All tests, including the 1e-12 regressions, passed on Python 3.11.5 / numpy 2.4.6 (Linux).

## Added 2026-12-24, AFTER the full results were seen (post-hoc; no verdict changed)
16. H12b sensitivity analysis (targeted removed; advantage > 2 SE; best response selected on pilot seeds) and two
    diagnostics (D_m under cross hosting; S6 at a1=0), in `tools/posthoc_v1_1.py`. Exploratory only.
17. The v1.0 claim rules (C1–C3, overall) were applied to the 30-seed CSVs with `tools/claims30_v1_1.py`. Post-hoc; no
    v1.1 verdict is involved.
