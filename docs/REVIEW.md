# REVIEW.md — second-session review of the extended engine

**Reviewer:** a second Claude session (Anthropic), separate from the session that wrote the code. Same model family, so this review is by an AI, not a human, and is not fully independent of the author model. The author's own informal inspection (results checked, function definitions skimmed) is noted in the README and REPORT. Review date: 2026-11-30.

## What was checked, and the result

| Check | Result |
|---|---|
| Static scan of all code and scripts (network, subprocess, eval/exec, pickle, hidden files, non-ASCII, text addressed to an AI) | clean; only numpy, pandas, matplotlib; files are written only below the chosen results folder |
| `run_checks.sh` (regression at 1e-12 + test files) | passed |
| Equivalence fuzz: original engine vs extended engine on 70 random legacy configurations (all three architectures, laziness, exploit, churn, hosting, cooldown, genomes) | 748 outputs compared, **0 differences** |
| Diff of the extended engine against the original | 48 removed lines, all listed in `CHANGELOG.md` as behaviour-preserving |
| Partial from-scratch re-run of E3b | 19 cells (all with churn 0) identical to the shipped CSV (per-seed bisection values, means, advantage). The rest of E3b, E0b and the other experiments (full suite ≈ 2.4 h) were **not** re-run |
| Spot check of report tables against CSVs (E3b, E9, E12) and hand recomputation of the honeypot threshold `h*` | consistent |
| Mutation testing of the tests: 8 deliberately injected bugs | 7 caught; one survivor (super-manager replacement in the depth-3 tree was never asserted) |
| Fix for the survivor | `tests/test_depth3_replacement.py` added; it passes on the real engine and fails on the mutant |
| Independent reproduction of the S6 failure mode | a ring that fills whole subtrees (density 1.0) keeps detection ≈ 2% and ≈ 98 bad results per 1000 against in-subtree managers with re-checks 0.2 (advantage +0.09 at p = 0.0998); at density 0.8 the same setup is secure. The advantage turns negative at p ≈ 0.12 (see the addendum, which also shows the dependence on the manager deposit) |

Not covered: a line-by-line read of `experiments_v2.py`, statistical re-analysis, a literature review, a systematic human code review (the author's inspection was informal).

## Findings that bound the claims (also stated in the README)

1. **Equal budget does not mean few bad results.** In S1/S2 every architecture delivers 89.8–90.6 bad results per 1000 when a 10% ring cheats on every task. "Secure" means unprofitable for a rational ring.
2. **The headline verdict is narrower than it sounds.** It follows the pre-registered rule on S1–S3. The in-subtree stacks fail against the adaptive ring (S6), and strategic laziness raises the secure audit rate to ≈ 0.47 for every architecture unless honeypots are used.
3. **Whole-subtree capture defeats self-healing, but only raises the required audit rate in the default setting.** Re-hosting a captured manager picks a node inside the same subtree; if every node is in the ring the new host is also a ring node, so detection stays ≈ 2%. At the default manager deposit (D_m = 50) the ring is nevertheless deterred from p ≈ 0.12, because every replacement slashes the host's owner; E10 gives the same picture (worst-case p 0.120 vs 0.097 for hier_cross in-subtree, 0.112 vs 0.089 for sup_parent depth 2). The deterrent is the manager-host slash, not detection, and D_m was not swept (see the addendum). Hosting managers outside their own subtree is an untested design option.
4. **"Trusted managers" is a trusted-hardware assumption**, which the owner-adversary setting questions. The "audited managers" route needs no such assumption and is weaker against an adaptive ring.
5. **Genome inheritance is modelled on one link only** (manager → worker). Manager and super-manager genomes are drawn independently (`sm_genome`, `mgr_genome` in `colony_sim.py`). Inheritance through deeper levels is neither tested nor claimed.
6. **Known unreliable rows:** strategic-laziness results of `sup_*` stacks (REPORT L4).
7. **Ordering of the pre-registration** is documented in the development log but cannot be verified from this repository.

## Files reviewed (SHA-256)

```
colony_sim.py      8374a10d1cfb621fccfdb946b7a147bf5721d87484bdd7016f4b87ca6ad0fd1f
experiments_v2.py  d97012e50be746f8c4562d39c67689cc9344694912980b6325d0f848bb640fb2
```

## Changes made after the review

Documentation wording (process-specific references removed, terminology note), one docstring in `tests/test_invariants.py`, one new test file, packaging files (README, LICENSE, CITATION.cff, .zenodo.json, .gitignore). The wording about human review was updated afterwards to record the author's informal inspection. The engine and experiment code are byte-identical to the reviewed files.

## Addendum (2026-12-01): whole-subtree capture and the manager deposit

Reviewer's own sweep, not part of the main experiment CSVs (raw values in `results/review_dm_sweep.csv`, reproduce exactly with `python tools/review_dm_sweep.py`; mean over the 8 seeds, standard errors 0.001–0.011 for the advantage and ≤ 0.0003 for detection): `hier_cross`, in-subtree managers, ring fills whole subtrees (clustered, density 1.0), q = 1, re-check a = 0.2, N = 600, M = 20, 1000 rounds, 8 seeds (200–207), everything else default. Advantage is the ring's profit minus honest profit per round (secure when ≤ 0).

| D_m | p = 0.0998 | 0.11 | 0.12 | 0.13 | 0.16 |
|---|---|---|---|---|---|
| 50 (default) | +0.090 | +0.023 | −0.034 | −0.110 | −0.303 |
| 25 | +0.443 | +0.399 | +0.362 | +0.314 | +0.185 |
| 10 | +0.655 | +0.625 | +0.600 | +0.568 | +0.478 |

Detection stays between 0.018 and 0.029 in every cell and about 850–1170 managers are replaced per run, so the deterrent at D_m = 50 is the slash of the replaced managers' hosts, not detection of cheating. With a smaller manager deposit the ring stays profitable even at p = 0.16. Consequences for the claims: "defeats in-subtree managers" is only true at the equal-budget audit rate; the correct statement is that the required audit rate rises by about 20–25% (E10) at D_m = 50 and that the result depends on an unswept parameter. "Bad results per 1000" under S6 is conditional on the ring cheating, which a rational ring does only when it is profitable.
