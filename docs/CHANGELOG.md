# CHANGELOG — edits to legacy (v1) code

Baseline = the original v1 `colony_sim.py` exactly as received (its outputs are frozen in `golden_baseline.json`). **Expected: additive only.** The honest account is below:
all behaviour changes are gated by new parameters whose defaults reproduce v1, and all new randomness uses a second generator
`rng2 = default_rng([seed, 1])` that is drawn from only when a v2 feature is on. Verified by: `tests/test_regression.py`
(8 golden configs, 1e-12) and by byte-identical CSVs of the legacy experiments E0, E1, E2, E4, E5 (and E3, see REPORT §2)
produced by the v1 file and the v2 file.

## Strictly additive
* `Params`: 37 new fields (23 legacy fields untouched) (all with legacy defaults; list in `DESIGN.md` §1). `arch` accepts the new value `sup_parent`.
* `simulate`: new state, new branches (`sup_parent`, honeypots, strategic laziness, genome issuance, patching, admission control,
  ring capital, rotation, targeted cheating, trace), new output keys. No output key removed or renamed.
* New module-level helpers: `pick_global/pick_local/pick_cross`, `_issue_genomes`, `_d_realised`, `cost_per_task_v2`, `run_seeds`,
  `mean_se`, `theory_detection`, `theory_advantage`, `min_secure_p`; new module `experiments_v2.py`; new tests; scripts.
* `COORD_W`: new key `"sup_parent": 0.1`.
* `main()`: new `e0b … e12` / `all2` dispatch (lazy import of `experiments_v2`). Legacy `e0 … e5` untouched.

## Edits to existing lines (behaviour-preserving refactors — please review)
| # | v1 code | v2 code | why / equivalence |
|---|---|---|---|
| 1 | `def glob(i): ... rng.integers(...)` (also `local`, `cross`) | thin wrappers `glob(i, g=rng)` calling module-level `pick_global/pick_local/pick_cross(i, g, ...)` | same arithmetic and same draws; the generator becomes an argument so the Q2 fix can redraw from `rng2`; module level makes "no node verifies itself" testable |
| 2 | `ok &= ver_genome[v] != 0` (inside `v_ok`) | `ok &= ~vcomp[v]` with `vcomp = (ver_genome == 0) & ~ver_patched` computed per round when exploited | identical while nothing is patched (default) |
| 3 | `bad \|= mgr_genome == 0` (in `mgr_bad`) | `bad \|= (mgr_genome == 0) & ~mgr_patched` | identical while nothing is patched |
| 4 | `cool[nodes] = P.delay` in `penalize` | same line when the WP3 features are off (`feat3 = False`); otherwise growth / unlinkable re-entry / ring capital | identical by default |
| 5 | `idx = np.nonzero(~cooling)[0]` | `inactive = cooling` (default) → same `idx`; `pending/retired` only added when WP3 on | identical by default |
| 6 | `c1 = audited & cheated & v_ok(v1, exploited) & gate` | `audited_real & cheated & vok & gate` with `vok = v_ok(...)` evaluated once; `audited_real = audited` unless honeypots (`h>0`) | same draws in the same order |
| 7 | re-check block: `conflict = sel[cheated[sel] & v_ok(v2, exploited)]` etc. | `v2ok = v_ok(v2, ...)` first, then `conflict = sel[(cheated[sel] \| wrong[sel]) & v2ok]`; manager replacement moved into `replace_agents()` | `wrong` is all-False in legacy; replacement draws (`rng.integers` host, then genome) and slash rule (`is_att[hosts]`) preserved for legacy archs |
| 8 | `profit[idx] += np.where(caught, 0.0, P.R) - cost` | `np.where(rej, 0.0, P.R)` with `rej = caught \| wcaught` | `wcaught` all-False in legacy |
| 9 | `"bad_per_1000": 1000 * tot["bad"] / tot["tasks"]` (and `_post`) | `1000 * (tot["bad"] + tot["badw"]) / tot["tasks"]` | `badw = 0` in legacy; required so wrong results count (WP1) |
| 10 | `avg()`: `keys = runs[0].keys()` | `keys = [k for k in ... if k != "trace"]` | `trace` is an array, not averageable |

## Known behaviour of legacy mode that is deliberately preserved
`legacy_quirks=True` keeps Q1–Q10 exactly (e.g. cooling nodes still act as verifiers, Q2; ring "hosts" of trusted managers are still
slashed when a manager is replaced after an exploit conflict, `replace_agents` with `legacy_quirks and not sup_parent`).
`legacy_quirks=False` fixes Q2 and applies the explicit Q5 rule (see `ASSUMPTIONS.md` A-Q5).
