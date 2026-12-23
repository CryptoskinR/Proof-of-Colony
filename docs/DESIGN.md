# DESIGN.md — mechanisms, state, event order (v2)

Units are abstract (one honest task costs 1). Nothing here is calibrated to a real network.

## 1. New parameters (all defaults = legacy)
| group | parameter (default) | meaning |
|---|---|---|
| WP0 | `legacy_quirks=True`, `trace_window=0`, `diag=False`, `exploit_mgr_slash=False` | Q2/Q5 switch; trace; closed-form diagnostics; Q5 sensitivity |
| WP1 | `genome_policy="random"`, `mu=0.05`, `no_parent_match=True`, `cap_share=1.0`, `exploit_mode="blind"`, `f_bug=0.5`, `patch_delay=inf`, `patch_rate=0.1` | genome issuance, exploit semantics, patching |
| WP2 | `arch="sup_parent"`, `tree_depth=2`, `M2=4`, `ca_trusted=True`, `lazy_mgr=-1` (=`lazy`), `a1=0`, `a2=0`, `a_direct=0`, `rotation_period=inf`, `k_parent=0.1`, `k_l2=0.5`, `k_local=0.1`, `k_cross=0.5`, `k_flat=1.0` | supervision tree and cost weights |
| WP4 | `verifier_fee=0`, `strategic_lazy=False`, `lazy0=0.5`, `eta=0.05`, `est_decay=0.99`, `h=0`, `honeypot_hits_ring=True` | fees, learning verifiers, honeypots |
| WP3 | `linkable=True`, `ring_capital=inf`, `admission_rate=inf`, `cooldown_growth=1` | identity linkability, capital, admission, growth |
| WP5 | `cheat_only_where_manager_corrupt=False` | targeted cheating |

New output keys: `detect_bad`, `detect_bad_post`, `bad_wrong_per_1000`, `aud_l2_per_task`, `hp_per_task`, `fees_per_task`, `sm_replacements`,
`recovery_time` (exploit runs), `trace` (if `trace_window>0`), `lazy_share_final` (strategic), `rate_*_vnet / vnet_sum / fees_total /
audit_cost_total` (fees or strategic), `ring_roi / bad_per_capital / ring_retired_round` (finite `ring_capital`), `d_pred_realised /
adv_pred_realised / acct_*` (`diag`).
`bad_per_1000` now counts ring cheats accepted **plus wrong results accepted**. `detect` stays cheat-only; `detect_bad` includes wrong results.

## 2. State variables
Per node (N): `is_att` (ring), `ver_genome` (genome of the node's agent, also used when the node verifies), `ver_patched`,
`cool` (cooldown rounds), `profit` (rewards − work cost − slashes), `vnet` (verifier-duty account: fees − diligent audit cost; *not* in `profit`),
`nslash` (slashes per owner), `pending` (waiting for admission), `retired`.
Per manager (M): `host` (node hosting it), `mgr_genome`, `mgr_patched`. Per super-manager (M2, depth 3): `sm_host`, `sm_genome`, `sm_patched`.
Scalars: `lz_x` (population lazy share, strategic), `lz_aud`, `lz_exp` (decayed lazy-audit and exposure counts), `ring_cap` (remaining capital),
`adm_credit[M]` (admission token bucket).

## 3. Per-round order of events (v2; legacy steps keep their order and their draws from `rng`)
1. `exploited = t >= exploit_round`; compromised mask `vcomp = (ver_genome==0) & ~ver_patched`.
2. Patching (if `t >= exploit_round + patch_delay`): each compromised agent (workers, managers, super-managers) is patched w.p. `patch_rate` (`rng2`).
3. Cooldown: `cooling = cool>0`; WP3: refill admission credits, admit pending identities (≤ credits per subtree, random order, `rng2`); `inactive = cooling | pending | retired`; `idx` = active nodes; `cool[cooling] -= 1`.
4. Cheating: `cheated = ring & (U < q)` (`rng`); targeted: `& ring_hosts_manager[subtree]`; `wrong = honest & compromised & (U < f_bug)` (blind_and_wrong, `rng2`).
5. Manager churn (`rng`, legacy) and rotation (`t % rotation_period == 0`: every manager re-hosted uniformly in its subtree, `rng2`).
6. Audit assignment `audited = U < p` (`rng`). Honeypots: `hp = audited & (U < h)`; `audited_real = audited & ~hp` (an assignment is *replaced* by a planted task).
7. **Peer architectures** (flat / hier_local / hier_cross): verifier `v1 = pick(idx)`; `legacy_quirks=False`: redraw `v1` among ACTIVE nodes (≤30 tries, else the audit is skipped). Gate = manager not bad. Detect `c1 = audited_real & (cheated|wrong) & v_ok(v1) & gate`.
   `v_ok(v)` = `~ring[v]` and not lazy (exogenous `rng`, or strategic: `U < lz_x`, `rng2`) and not compromised.
   Re-check w.p. `a` of approved audits by a global peer `v2`; conflict ⇒ task caught, `v1` slashed `lam·D` if the manager was fine, otherwise the manager is replaced (`replace_agents`).
8. **sup_parent**: the auditor is the worker's manager (`m = idx // b`), corrupt iff its host is ring (`in_subtree`) or its genome is compromised; lazy w.p. `lz_x`/`lazy_mgr`.
   Level-1 detection `audited_real & bad_task & ~corrupt & ~lazy`. Depth 2: approved audits are re-checked w.p. `a1` by the CA (perfect). Depth 3: re-checked w.p. `a1` by the
   super-manager (corrupt/lazy analogously); super-manager approvals re-checked w.p. `a2` by the CA; additionally approved level-1 audits are CA-sampled w.p. `a_direct`.
   A conflict at any level ⇒ cheating worker slashed (`caught`), every auditor that approved the bad task and was exposed is replaced (`replace_agents`).
9. Honeypot slashing: a verifier that would *approve* a planted known-bad task (`~v_ok`: ring, lazy, compromised) is slashed `S_v = lam·D` (ring too if `honeypot_hits_ring`).
10. Payoffs: `profit[idx] += R·(not rejected) − cost`, `cost = c_h` if honest-working else 0; cheaters caught are slashed `lam·D` (`penalize`).
11. Strategic update (if on): `lz_aud ← d·lz_aud + #lazy audits`, `lz_exp ← d·lz_exp + #exposed lazy audits`, `P̂ = lz_exp/lz_aud`,
    `lz_x ← clip(lz_x + eta·lz_x(1−lz_x)·(c_v − S_v·P̂)/c_v, 0.001, 0.999)`.
12. Ring capital: `ring_cap ← ring_cap − slashed amount` (ring owners); when ≤ 0 the ring retires.
13. Counters/trace. (Pre/post-exploit counters; windowed trace.)

## 4. Equations
* **Closed form (E0b).** `d = p · P(verifier honest) · P(manager not bad)` per cheat of a ring node `i` in a subtree with `K_s` ring nodes (`A` total, `b` nodes per subtree):
  flat `1−(A−1)/(N−1)`; hier_local `1−(K_s−1)/(b−1)`; hier_cross `1−(A−K_s)/(N−b)`; sup_parent `1`.
  `P(manager not bad) = 1 − K_s/b` for `in_subtree` hosting (host uniform in the subtree, drawn once; it may be node `i` itself) and `1` for `trusted`.
  Spread: `K_s = 1 + Y`, `Y ~ Hypergeometric(N−1, A−1, b−1)`. Clustered: `per = max(1, round(density·b))`, `ceil(A/per)` subtrees, all but the last hold `per` ring nodes.
  `advantage = c_h − d·(R + lam·D)` (assumes `a=0, lazy=0, q=1, delay=0, no churn`, ring members never verify-slashed).
* **Strategic laziness (E9).** diligent iff `c_v ≤ S_v·P_exposed`, `P_exposed = h + (1−h)·π·a·(1−ρ)`, `π = f_att·q`, `ρ = f_att`; threshold
  `h* = max(0, (c_v/S_v − πa(1−ρ)) / (1 − πa(1−ρ)))`. The simulator does *not* use this formula: verifiers learn from realised exposures only.
* **Cost.** `cost = c_v(aud1+aud_l2+aud_ca) + κ c_v(w_arch·aud1 + k_l2·aud_l2 + 1.0·aud_ca) + c_h·planted`. Fees are transfers and excluded.
* **Equal budget (E12).** `p` is solved per cell so that `aud1 + aud_l2 + aud_ca = 0.12 c_v` per task (3 pilot iterations, seeds 100–102).

## 5. Audit tree (see `results/figures/tree_design.png`)
workers → managers (level 1, hosted on a node of their subtree or on trusted hardware) → [super-managers, depth 3] → central auditor (CA = the Queen, trusted,
deterministic re-execution only). The first-level audit is done by the parent; each approved audit is audited by *its* parent with probability
`a1` (then `a2`); sanctions follow fixed rules; the owner of the node, not the agent, is penalised.

## 6. Exogenous vs endogenous
Exogenous (inputs): `R, D, lam, D_m, c_h, c_v, f_att, q, placement, density, p, a*, G, genome policy, κ, k-weights, eta, lazy0, f_bug, patch settings`.
Endogenous (outputs): detection, advantage, bad results, manager/super-manager replacements, lazy share (learned), recovery time, min secure p, costs.

## v1.1 mechanisms (all off by default)
* `mgr_host="cross_subtree"`: manager hosted uniformly outside its subtree; a super-manager outside its node group and never
  on the same node as one of its managers. Holds on initialisation, replacement, churn, rotation and respawn.
* `sanction_rule="uniform"`: one sanction per manager per round (conflicts and honeypot hits); learners update on
  slashes applied / lazy audits with `S_v = lam*D_m`.
* `lineage="chain"`: each child copies its parent's genome with probability 1−mu. The chain it describes (Queen →
  super-manager → manager → worker) applies to depth-3 `sup_parent` trees only; it is tested and reported only there.
  The code does not reject other configurations (there it copies a per-block genome to the workers): do not use it there.
* Drift: `acq_rate, inherit_drift, respawn_rate, spread_rate, spread_scope, quarantine, rogue_rate, registry_detect`.
  New random streams `default_rng([seed, 3|4|5|7])`; new output keys appear only when a feature is on.
