# Pre-registered hypotheses and verdicts

**Counting rule.** `PREREG.md` defines 20 hypothesis IDs. H0b has three parts (H0b-1, H0b-2, H0b-3) and H3b has two (H3b-1, H3b-2), so there are **23 hypotheses/parts**. Verdict rules are in `PREREG.md`; the numbers behind each verdict are in `REPORT.md`.

**Tally: 11 supported, 11 refuted, 1 mixed.**

| # | ID | Experiment | Verdict | Where the evidence is |
|---|---|---|---|---|
| 1 | H0b-1 | E0b closed forms | supported | REPORT, E0b; `results/e0b_summary.csv` |
| 2 | H0b-2 | E0b closed forms | supported | REPORT, E0b; `results/e0b_summary.csv` |
| 3 | H0b-3 | E0b closed forms | supported | REPORT, E0b; `results/e0b_summary.csv` |
| 4 | H0c | E0c quirk fixes | supported | REPORT, E0c; `results/e0c_quirks.csv` |
| 5 | H3b-1 | E3b minimum secure p | supported | REPORT, E3b; `results/e3b_min_p.csv` |
| 6 | H3b-2 | E3b minimum secure p | supported | REPORT, E3b; `results/e3b_min_p.csv` |
| 7 | H6a | E6 genomes | refuted | `results/e6_verdicts.csv` |
| 8 | H6b | E6 genomes | supported | `results/e6_verdicts.csv` |
| 9 | H6c | E6 genomes | refuted | `results/e6_verdicts.csv` |
| 10 | H7a | E7 supervision tree | refuted | `results/e7_verdicts.csv` |
| 11 | H7b | E7 supervision tree | refuted | `results/e7_verdicts.csv` |
| 12 | H7c | E7 supervision tree | refuted | `results/e7_verdicts.csv` |
| 13 | H8a | E8 admission control | supported | `results/e8_verdicts.csv` |
| 14 | H8b | E8 admission control | refuted | `results/e8_verdicts.csv` |
| 15 | H8c | E8 admission control | refuted | `results/e8_verdicts.csv` |
| 16 | H9-val | E9 strategic laziness | supported | `results/e9_verdicts.csv` |
| 17 | H9a | E9 strategic laziness | supported | `results/e9_verdicts.csv` |
| 18 | H9b | E9 strategic laziness | refuted | `results/e9_verdicts.csv` |
| 19 | H9c | E9 strategic laziness | supported | `results/e9_verdicts.csv` |
| 20 | H10a | E10 adaptive attacker | refuted | `results/e10_verdicts.csv` |
| 21 | H10b | E10 adaptive attacker | refuted | `results/e10_verdicts.csv` |
| 22 | H11a | E11 sensitivity | refuted | `results/e11_claims.csv`; REPORT, E11 |
| 23 | H11b | E11 sensitivity | mixed | REPORT, E11 (the pre-registered rule has no mixed outcome; reported as mixed with numbers) |

**Why the verdict CSVs have more rows.** The five `results/e*_verdicts.csv` files hold 29 rows in total: 15 are hypothesis rows (H6a-c, H7a-c, H8a-c, H9-val, H9a-c, H10a-b), the other 14 are detail rows (9 `H6b-cell` rows, 3 `accept:` acceptance checks, 2 `H7a-extra` info rows). The remaining 8 hypotheses (H0b-1..3, H0c, H3b-1..2, H11a-b) are reported in `REPORT.md`, not in those files. 15 + 8 = 23.

The claim-level verdicts (conditions 1-3 and the overall claim, `results/claim_verdict.csv`) are separate from this list and are not counted in it.

## v1.1.0 (PREREG_v1_1.md; verdicts in `results_v1_1/verdicts.csv`)

| ID | Kind | Verdict |
|---|---|---|
| H12a | sanity | supported |
| H12b | hypothesis | refuted |
| H12c | hypothesis | supported |
| H12d | hypothesis | supported |
| H13a | sanity | supported |
| H13b | hypothesis | supported |
| H13c | hypothesis | supported |
| H14 | hypothesis | inconclusive |
| H15a | hypothesis | uninformative |
| H15b | hypothesis | uninformative |
| H15d | hypothesis | uninformative |
| H15e | hypothesis | uninformative |
| H15f | hypothesis | uninformative |

**Tally of hypotheses: 4 supported, 1 refuted, 1 inconclusive, 5 uninformative** (plus 2 sanity items, both supported).
The label H15c is unused: it was turned into a code test before implementation.
