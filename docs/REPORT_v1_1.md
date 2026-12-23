# Proof of Colony v1.1.0 — results

Pre-registration: `PREREG_v1_1.md` (SHA-256 `aeceae01…fb60d`). Clarifications: `AMENDMENTS_v1_1.md`.
Implementation and report drafted with Claude Sonnet 5.6 (Anthropic); the author is responsible for all claims.
All numbers are model outputs under stated assumptions, not measurements of a real network.

## 1. Run
* Full run 2026-12-23: Windows 10, Python 3.11.5, numpy 2.4.6, pandas 3.0.6, 8 workers, 32/32 tasks, 1.32 h.
* Code hashes in `results_v1_1/run_log.txt` match the delivered sources. All 14 test files passed.
* Eight tasks were re-run from an empty cache on Linux, Python 3.12, numpy 2.5.4: every number identical.
* A separate review session re-ran ten tasks from an empty cache and recomputed `verdicts.csv` from the CSVs: identical.
* Realised closed form (a=0): largest error in detection 0.0008 (target 0.006).

## 2. Verdicts
| H | kind | verdict | numbers |
|---|---|---|---|
| H12a | sanity | supported | detection 0.0993 (`sup_parent`), 0.0955 (`hier_cross`) at p=0.0998 |
| H12b | hypothesis | **refuted** | worst-case min p / premium: 0.257 / +0.168 and 0.142 / +0.046 (see §3) |
| H12c | hypothesis | supported | range of min p over D_m: cross 0.000 / 0.000; in-subtree 0.267 / 0.292 |
| H12d | hypothesis | supported | cost per task 0.166 vs flat 0.226 (difference −0.059, SE 0.0002) in S1 and S2 |
| H13a | sanity | supported | min p 0.105 at h=0.15 |
| H13b | hypothesis | supported | h* sim/pred: 0.094/0.082, 0.023/0.020, 0.004/0.000 for D_m 10, 25, 50 |
| H13c | hypothesis | supported | final lazy share 0.999 at D_m=10, h=0 |
| H14 | hypothesis | inconclusive | chain − issued, relative: +6.5%, 95% CI [−10.9%, +23.8%] |
| H15a | hypothesis | uninformative | drifted workers 0.018 vs 0.015 |
| H15b | hypothesis | uninformative | bad/1000 95.6 → 94.9 |
| H15d | hypothesis | uninformative | 0.0189 (global) vs 0.0178 |
| H15e | hypothesis | uninformative | drifted managers 0.0025 (h=0.1) vs 0.0078 |
| H15f | hypothesis | uninformative | 0.0182 vs 0.0178 |

H15 is uninformative by the registered saturation rule (both arms below 0.05). It is neither support nor refutation,
including where the numeric condition happens to hold (H15d, H15e).

## 3. H12b: sensitivity (POST-HOC, changes no verdict)
`tools/posthoc_v1_1.py` → `results_v1_1/posthoc_h12b.csv`.

| criterion | `sup2_cross` min p | `hier_cross` min p |
|---|---|---|
| registered (mean advantage > 0) | 0.257 | 0.142 |
| targeted strategies removed | 0.093 | 0.097 |
| advantage > 2 SE | 0.093 | 0.097 |
| best response selected on pilot seeds | 0.089 | **0.135** |

The registered result rests on "targeted" strategies that almost never cheat under cross hosting; at the crossing the ring's
advantage is 6e-6 ± 9e-6 (`sup_parent`) and 5e-5 ± 8e-5 (`hier_cross`), against an honest rate of 0.30.
Selecting on pilot seeds removes this for `sup_parent` but not for `hier_cross`, where another targeted strategy with a
noise-level advantage is chosen. So the registered criterion has no minimum effect size and is fragile here.

## 4. Findings behind H12 and H13
**Capture (min secure p, spread of D_m, `sup2_in`)**

| ring placement | D_m=0 | 10 | 25 | 50 | 100 | 200 |
|---|---|---|---|---|---|---|
| spread | 0.090 | 0.090 | 0.090 | 0.090 | 0.089 | 0.089 |
| clustered 0.8 | 0.090 | 0.090 | 0.090 | 0.090 | 0.089 | 0.088 |
| whole subtrees (1.0) | 0.444 | 0.319 | 0.191 | 0.103 | 0.053 | 0.027 |

D_m matters almost only under full capture. Under cross hosting it has no measurable effect: only 2/30 seeds ever replace a
manager, and moving D_m 10 → 100 shifts advantage by 0.0001, below the bisection resolution (post-hoc check).
Cross hosting costs 0.166 per task against 0.131 in-subtree (+27%) and 0.226 flat (−26%).

**Sanction rule (S3 setting, min secure p, exploratory)**

| stack | rule | h=0 | h=0.05 | h=0.15 |
|---|---|---|---|---|
| sup2_in | legacy / uniform | 0.287 / 0.273 | 0.290 / 0.094 | 0.106 / 0.105 |
| sup2_cross | legacy / uniform | 0.306 / 0.246 | 0.311 / 0.095 | 0.105 / 0.105 |
| sup3_in | legacy / uniform | 0.286 / 0.244 | 0.290 / 0.095 | 0.106 / 0.105 |
| sup2_tr | legacy / uniform | 0.423 / 0.090 | 0.417 / 0.094 | 0.106 / 0.105 |

The `sup2_tr` uniform row follows from the assumption that trusted managers do not learn (diligent), not from the rule's strength.

**S6 at a1=0:** targeted cheating in captured subtrees is never detected (advantage 1.0, 100 bad per 1000) even at p=1.

## 5. H14
`blind_and_wrong`: 190.5 (issued) vs 202.7 (chain) bad per 1000 after the exploit; `blind`: 90.1 vs 90.1.
Only 4 super-managers head the trees, so power is low, as pre-registered.

## 6. Drift (exploratory)
| quarantine | drifted workers | drifted managers | bad/1000 | agents re-issued |
|---|---|---|---|---|
| none | 0.375 | 0.197 | 249 | 52 |
| self | 0.018 | 0.008 | 96 | 738 |
| lineage | 0.015 | 0.008 | 95 | 1817 |

With an exploit at round 1000: G=1 gives 557 bad/1000 and G=8 gives 145.
Grid (27 cells; a comparison counts only if not saturated):

| comparison | uninformative | condition holds | does not hold |
|---|---|---|---|
| H15a | 17 | 0 | 10 |
| H15b | 17 | 4 | 6 |
| H15d | 15 | 8 | 4 |
| H15e | 27 | 0 | 0 |
| H15f | 17 | 0 | 10 |

Highest drifted worker share in the base arm: 0.30 (acq 0.002, respawn 0.002, spread 0.05).
In the 10 informative cells of H15a, inheritance never raised the drifted share by the registered 0.10. This is exploratory:
it gives no support, within this grid, to inheritance being a large driver of drift when `quarantine="self"`.
H15e is classified on the manager share, which stays below 0.05 in all 27 cells.

## 7. Other exploratory items
* `ca_trusted=False`: min p changes by at most 0.0001.
* `rounds` 500–2000 and M2 ∈ {2,4,5}: changes ≤ 0.001. `a2` 0 → 1: 0.0913 → 0.0896.
* `eta`, `lazy0`: large effect on flat (0.32–0.51), almost none on `sup2_in` (0.094–0.096).
* Post-exploit bad/1000 rises with `f_bug` (93 → 123) and falls with faster patching (115 → 106).
* Out-of-sample best response (non-cross defences): 0.089–0.116, close to the in-sample values.

## 8. 30-seed replication of v1.0 (code unchanged, seeds 0..29)
| item | 10 seeds | 30 seeds |
|---|---|---|
| H10b premium (rule ≤ 0.02) | 0.023, **refuted** | 0.019, **supported** |
| H10a premium | 0.023, refuted | 0.015, refuted |
| H7a min p, `sup2_in`, clustered 0.8, a1=0 | 0.562 (4/10 censored) | 0.604 (12/30) |
| E12 win / lose cells (of 120) | 110 / 10 | 105 / 15 |

H6, H7 and H9 verdicts are unchanged. H10b flips on a margin of 0.001, below the bisection tolerance 0.005: report it as
**not stable**, not as newly confirmed. Five E12 `hier_cross` cells in S4 move from "win" to "lose" (+0.02 to +0.12 bad/1000).

**Claims (post-hoc, unchanged v1.0 rules on the 30-seed CSVs;** `tools/claims30_v1_1.py` → `claim_verdicts_30seeds.csv`**).**
C1, C2, C3 and the overall claim remain supported. One change in the detail: `hier_cross_tr` passed with 10 seeds and
fails with 30 (S3, strategic laziness without honeypots: minimum p 0.471 vs a limit of 0.470, flat 0.468); the other five
hierarchical stacks still pass.

## 9. Limitations
* Uniform sanction rule assumes an oracle for the cause of a failure.
* `min_secure_p` and the worst-case search have no minimum effect size (AMENDMENTS 9, 14; §3).
* Drift parameters are illustrative; drift is independent of the genome by construction.
* E19 keeps the v1.0 bisection bounds. `lineage="chain"` is meant for depth-3 trees only.
* Windows runs and Linux re-runs cover one machine each.
