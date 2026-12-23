# ASSUMPTIONS.md — assumption register

Columns: **ID**, assumption, **affects** (S = security results, C = cost results), **swept?** (where, if anywhere).
"Specified" = fixed by the work-package specification (not distributed with this repository); everything else was a modelling choice made during implementation.

## Engine / WP0
| ID | Assumption | Affects | Swept? |
|---|---|---|---|
| A-Q2 | `legacy_quirks=False`: a first-level verifier is redrawn (≤ 30 tries, `rng2`) until it is an *active* node (not cooling/pending/retired); if none is found the audit is skipped. Only the first-level verifier `v1` is redrawn; re-check verifiers `v2` stay uniform over all nodes as in the legacy engine. | S | E0c (delay 0/20/50) |
| A-Q5 | Exploit-bad managers: the replaced manager's *honest* host is NOT slashed (not the owner's fault; this is the legacy outcome made explicit). `legacy_quirks=False` additionally slashes a *negligent* (lazy) host in `sup_parent`. Sensitivity switch `exploit_mgr_slash` slashes the honest host too. In legacy peer architectures the ring "host" of a *trusted* manager is still slashed when a manager is replaced after an exploit (legacy quirk kept for `legacy_quirks=True`). | S (small) | E0c |
| A-V1 | **Verification duty is cost-neutral.** `advantage` excludes verifier fees and audit costs (both tracked in `vnet`, `fees_total`, `audit_cost_total`). Ring/lazy/compromised verifiers pay no `c_v`; only diligent audits pay `c_v`. Reason: otherwise ring free-riding on audit duty would shift the security boundary by ≈ `p·c_v` for reasons unrelated to cheating. | S | not swept |
| A-M1 | Min secure `p` = per-seed bisection of `advantage(p) ≤ 0` with common random numbers; `advantage` assumed non-increasing in `p` (checked in E3b, pooled grid, 2 SE rule). Seeds still insecure at `hi` are censored at `hi` and the cell is called insecure if ≥ 5/10 are censored. | S | E3b monotonicity |
| A-M2 | Expected-theory detection assumes the manager host is a single uniform draw per subtree for the whole run (no churn/rotation/replacement, `a=0`). The realised-conditional prediction is exact for the simulator's mechanism; the unconditional one carries host-draw variance. | S | E0b |
| A-N | Scale: `N=600, M=20, b=30`, 1000 rounds (1200/1500 where stated), `R=1.3, D=10, D_m=50, f_att=0.1, q=1`; `delay=0` except E0c/E8. Abstract units only. | S, C | E11 (N, R, D, f_att) |

## WP1 genomes
| ID | Assumption | Affects | Swept? |
|---|---|---|---|
| A-G1 | Worker genomes are issued once at t=0 per the policy; the subtree structure used for issuance exists for all architectures (also `flat`, where it only shapes genome correlation). | S | E6 |
| A-G2 | `diverse`: candidate genome as in `inherit`; if it equals the manager's genome it is re-drawn uniformly among the other genomes ⇒ the result is uniform over non-parent genomes for any `mu` (so `mu` is inert for `diverse`; run anyway). `cap_share<1`: sequential issuance in random order, cap `max(floor(s·b), ceil(b/G))`, `mu` ignored. `G=1`: no other genome exists, workers get the parent genome. | S | E6 |
| A-G3 | A manager replaced by the re-check layer gets a genome uniform over `G` (legacy draw), whatever the policy; if patching is already active the replacement is clean. | S | – |
| A-G4 | `blind_and_wrong`: only honest workers whose agent is compromised err (prob. `f_bug`); a wrong result that is caught is rejected (no reward) **but not slashed** (it is a bug, not cheating); ring verifiers and compromised verifiers/managers approve it; the verifier-at-fault rules of `a` apply to wrong results exactly as to cheats. `bad_per_1000` counts accepted wrong results. | S | E6 (mode), E12 |
| A-G5 | Patching: each compromised agent (worker, manager, super-manager) is replaced by a clean one w.p. `patch_rate` per round after `exploit_round+patch_delay`; no re-compromise. `patch_delay=100`, `patch_rate=0.1` in E6/E12. | S | E6 (patch on/off) |
| A-G6 | `recovery_time`: end of the first 50-round (or `trace_window`) window *entirely after* the exploit whose detection ≥ 0.9 × pre-exploit detection, counted from `exploit_round`; NaN if never. | S (metric) | – |

## WP2 supervision tree
| ID | Assumption | Affects | Swept? |
|---|---|---|---|
| A-T1 | `sup_parent` first-level auditor = the worker's manager; corrupt iff host is ring (`in_subtree`) or genome compromised; a manager hosted on the cheating node itself is ring-hosted and approves (no separate self-audit case arises). `trusted`: managers are never ring-hosted. | S | E7 |
| A-T2 | CA is a perfect re-executor (`ca_trusted=True`). `ca_trusted=False` (not used in the reported experiments) makes the CA verdict a ring verdict w.p. `A/N`. | S | not swept |
| A-T3 | Sanctions at depth 3: a super-manager conflict faults the manager only; a CA conflict after a super-manager approval faults the super-manager **and** the manager; `a_direct` conflicts fault the manager. Every at-fault auditor is replaced (new host in its group/subtree, new uniform genome); the host owner is slashed `lam·D_m` if ring-hosted (also if lazy-negligent under `legacy_quirks=False`). | S | E7 |
| A-T4 | Super-managers: `M2=4`, each supervises `M/M2=5` managers, hosted uniformly in their `N/M2` node group (`in_subtree`) or trusted; not rotated; lazy only via the exogenous `lazy` parameter; depth 3 uses `a2=0.5`, `a_direct=0` in E7/E10/E12. `a1=0` with depth 3 equals depth 2 (cell reused). | S, C | E7 (a1 only) |
| A-T5 | Rotation re-hosts every manager uniformly in its subtree every `rotation_period` rounds (all non-flat architectures); no effect with trusted hosting. | S | E7 (∞/200/50) |
| A-T6 | A manager's *host node* keeps its manager role while it is itself in cooldown as a worker (hosting is independent of the host's worker activity; same as legacy). | S | – |
| A-C1 | Cost weights `k_parent=0.1`, `k_l2=0.5`, `k_cross=0.5`, `k_local=0.1`, `k_flat=1.0`, CA re-check weight 1.0, κ ∈ {0…5}: **assumed, not derived**. Honeypot production costs `c_h` per planted task; verifier fees are transfers (not in cost). | C | E7, E11 (heat maps) |
| A-C2 | Total audit compute (equal-budget comparison) = `aud1 + aud_l2 + aud_ca` per task at 0.12 `c_v`; first-level `p` is calibrated per cell with pilot seeds 100–102; `a = a1 = 0.2` (`a2 = 0.5`) held fixed across stacks. | S, C | not swept |

## WP4 strategic laziness
| ID | Assumption | Affects | Swept? |
|---|---|---|---|
| A-S1 | Learning is a *population-level* replicator step on the lazy share `x` of honest first-level verifiers, driven by decayed class-level estimates of the lazy exposure frequency from realised outcomes; the payoff of diligence is `f_v−c_v`, of laziness `f_v−S_v·P̂`; the fee cancels; `eta=0.05`, `est_decay=0.99`, `x∈[0.001,0.999]`, `lazy0=0.5`. Ring and compromised verifiers do not choose. | S | grid over `h,a,S_v,ring`; `eta, decay, lazy0` not swept |
| A-S2 | A honeypot **replaces** a real audit assignment (so total audit compute is unchanged and real coverage is `(1−h)p`); it bypasses the manager gate; a verifier approves it iff it would approve a bad task (ring, lazy, compromised) and is then slashed `S_v=lam·D` — ring verifiers cannot tell planted tasks apart (`honeypot_hits_ring=True`). | S, C | not swept |
| A-S3 | Only first-level verifiers (peers / managers) are strategic; re-checkers (`v2`, super-managers, CA) are diligent except for the exogenous `lazy`. The analytic prediction uses `π = f_att·q`, `ρ = f_att`. | S | E9 |
| A-S4 | E9 uses `verifier_fee = c_v = 1` (participation constraint met), flat architecture, spread ring, `p=0.10`, `rounds=1500`; E9 `S_v` is varied through `D` (lam=1), so the cheater's own slash changes with it. | S | E9 |

## WP3 / WP5 / WP6 / WP7
| ID | Assumption | Affects | Swept? |
|---|---|---|---|
| A-L1 | Unlinkable re-entry applies to ring owners only (honest owners keep a linkable identity). A slash consumes `amount` from `ring_capital` (deposits are not modelled as locked capital); when exhausted all ring nodes retire. Admission is a token bucket per subtree (credit `r`/round, burst `max(1,r)`), also for `flat` (notional subtrees). `cooldown_growth`: delay = `round(delay·g^k)` after the k-th slashed round of the owner. | S | E8 |
| A-E1 | Targeted cheating is possible only against ring-hosted managers (ring knows its own hosting; exploit-bad managers are unknown to it); ignored for `flat`. | S | E10 |
| A-E2 | Adaptive ring chooses the menu strategy with the best mean advantage over the **same** 10 seeds used to report it (mild optimism for the ring, i.e. conservative for the defender); no knowledge of realised coin flips. For `flat` the menu is q only; for trusted hosting targeted strategies are skipped (advantage exactly 0). | S | E10 |
| A-E3 | Non-adaptive baseline for the premium: max over {spread, clustered 0.5, clustered 0.8} at `q=1`, untargeted, same bisection (tol 0.005, pooled seeds). | S | – |
| A-E4 | E12 scenarios: S1 spread; S2 clustered 0.8; S3 spread + strategic laziness (fee `c_v`, `lazy0=0.5`, 1500 rounds); S4 spread + exploit (`G=4, blind_and_wrong`, exploit at 600, patch from 700, 1200 rounds); S5 = S2 + the same exploit; S6 best response from the E10 menu chosen with pilot seeds 100–104 at the calibrated `p`. Genome policy only matters in S4/S5 (others run with `random`). Honeypot `h ∈ {0, 0.02}` applies in every scenario. | S, C | E12 |
| A-E5 | The `S6` min secure `p` is against the *chosen* best response only (lower bound of the true worst case; the full worst case is E10). | S | – |
| A-E6 | E11 cost-only factors (`k_*`, κ) are evaluated from the default-setting simulations (no re-simulation: they do not enter the dynamics). | C | E11 |

## v1.1 assumptions
* **Oracle cause (uniform sanction rule).** The rule reads from the simulator whether a failure was caused by a bug
  (genome flaw, drift), by the host owner, or by laziness. No real network has this knowledge; results under
  `sanction_rule="uniform"` are conditional on it.
* `k_host = 0.5`: coordination weight of the parent audit across subtrees. Not measured.
* Drift parameters (`acq_rate`, `respawn_rate`, `spread_rate`, `rogue_rate`, `registry_detect`) are illustrative.
  Drift is a boolean, independent of the genome; a quarantined replacement is always clean.
* Re-issue cost is unknown: results are reported with unit cost 0 and 1 per re-issued agent.
