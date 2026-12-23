# REVIEW_v1_1.md — reviews of v1.1.0

No human third-party code review has happened.

## 1. External static review (before the full run)
Reviewer: DeepSeek V4.1 Flash 1214 (free tier, via OpenCode). It was given the code and the pre-registration, not results.

| Finding | Outcome |
|---|---|
| M1 super-manager slashes counted with manager slashes | counter comment clarified; learner count was already correct |
| M2 `min_secure_p` has no tolerance | recorded (AMENDMENTS 14); not changed |
| M3 fixed threshold of 10 seeds in E12 | fixed |
| M4 H15b detail text | fixed |
| M5 H12d with an insecure comparison cell | fixed (AMENDMENTS 13) |
| M6 cache hash omitted `experiments_v1_1.py` | fixed |
| M7 and minor items | tests added for the fixes; label and documentation changes |

## 2. Separate Claude Sonnet 5.6 session (same model family as the implementation; not independent)
* Before the run: patch applies to `e8eab4b`; `golden_v102.json` regenerated from the untouched baseline with equal values;
  tests and the mutation check (14/14 caught) pass; smoke pipeline completes.
* After the run: completeness check; `verdicts.csv` recomputed identically; ten tasks re-run from an empty cache with identical
  numbers (e13_closed, e13_h12a, e14_h13a, e14_h13b_10/25/50, e15_h14, e16_base, e16_explore, e17_s6); report numbers
  compared with the CSVs; claim rules applied to the 30-seed data; scan for secrets and personal paths.
* Not checked: every line of the engine; the remaining tasks were not re-run; no second machine for the 30-seed replication.
