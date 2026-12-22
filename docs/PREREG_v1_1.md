# PREREG_v1_1.md — pre-registration for the v1.1.0 experiments

Author: Mohammad M. Nazemi. Drafted with AI assistance (Claude, Anthropic) on 2026-12-22, before any v1.1 code existed; revised
on 2026-12-23 after a read-through of the plan against the code, still before any v1.1 code or result.
Baseline: commit `e8eab4b6b38f5fa9945136908a6c11bee88ef367` of CryptoskinR/Proof-of-Colony (engine of v1.0.2).

**This file is frozen.** Do not edit it. Any change, clarification or deviation goes to `docs/AMENDMENTS_v1_1.md`,
dated, stating whether it was made before or after the affected results were seen.

## 0. What is already known (not predictions)
* v1.0: genome *assignment policy* had no measurable effect (H6a refuted).
* v1.0 reviewer sweep: with in-subtree managers and a whole-subtree ring, the ring is deterred at p≈0.12 for D_m=50
  and stays profitable up to p=0.16 for D_m=25 and 10.
* v1.0 S3 rows of `sup_*` stacks are unreliable (REPORT L4).

## 1. Conventions
Defaults, "secure", bisection and "differs" (> 2 combined SE, paired by seed) as in `docs/PREREG.md`, except:
* **Seeds:** `SEEDS30 = 0..29` for every cell cited by a hypothesis. Pilot/smoke seeds: `100..104` only.
* `hi = 1.0` for every bisection. A cell is *insecure* if ≥ 50% of seeds are censored.
* Items marked **[sanity]** follow largely from the model's structure. They get a verdict but are tallied separately
  from the hypotheses.
* Verdicts: **supported / refuted / mixed** (mixed only when a multi-part rule is partly met; the parts are listed).
* v1.1 mechanisms are off by default; defaults reproduce v1.0.2.

## 2. H12 — managers hosted outside their own subtree (`mgr_host="cross_subtree"`)
Coordination weight of the manager→worker audit under cross hosting is `k_host` (default = `k_cross` = 0.5).
* **H12a [sanity]:** `sup_parent` depth 2 and `hier_cross`, ring filling whole subtrees (density 1.0), a=a1=0.2, p=0.0998:
  detection ≥ 0.07. *Refuted if* < 0.07 for either.
* **H12b:** worst-case min secure p over the E10 menu is ≤ 0.100 and the adaptive premium ≤ 0.010 for both.
* **H12c:** for both `hier_cross` and `sup_parent` depth 2 (both must hold), over D_m ∈ {10, 25, 50, 100}, the range of min secure p (density 1.0) is ≤ 0.01 with cross hosting
  and ≥ 0.02 with in-subtree hosting.
  A censored cell counts as p=1.0 (a lower bound). The in-subtree half is already indicated for `hier_cross` (§0).
* **H12d:** `sup_parent` depth 2, cross hosting, k_host=0.5, κ=1: cost per task, each stack at its own min secure p, is below flat (S1, S2).

## 3. H13 — one sanction rule for strategic managers (`sanction_rule="uniform"`)
Rule: an exposed manager (CA/parent conflict or honeypot hit) is replaced; its operator is slashed `lam*D_m`
unless the cause is a bug (genome flaw or acquired drift) or hosting is trusted. Learners use exactly this amount.
Trusted managers do not learn.
A manager is slashed at most once per round; learners use (slashes applied) / (lazy audits) with S_v = lam*D_m,
for conflicts and honeypot hits alike. A manager that is ring-hosted and also flawed is slashed.
The rule reads the true cause of a failure from the simulator. This is an oracle assumption, to be listed in
ASSUMPTIONS.md.
Threshold: `h* = max(0, (c_v/S_v − πa(1−ρ)) / (1 − πa(1−ρ)))` with S_v = lam*D_m, mapped as in v1.0 E9
(a → a1 for `sup_parent`, π = ring fraction, ρ = 0 for `sup_parent` because the re-checker is the trusted Queen).
H13b and H13c use in-subtree hosting.
* **H13a [sanity]:** `sup_parent` depth 2, in-subtree, S3 setting, h=0.15: min secure p ≤ 0.11.
* **H13b:** for D_m ∈ {10, 25, 50}: |h*_sim − h*_pred| ≤ 0.02 in each case.
* **H13c:** for D_m=10, h=0: final lazy share of managers ≥ 0.9.

## 4. H14 — genome lineage through all levels (`lineage="chain"`, depth 3)
Queen → super-manager → manager → worker; each child copies its parent's genome with prob. 1−mu, else uniform.
Cell: depth 3, G=4, mu=0.05, p=0.10, a1=0.2, a2=0.5, 1200 rounds, exploit at 600, `blind_and_wrong` (`blind` reported
as secondary). "Issued" is the baseline behaviour (`genome_policy="random"`).
* **H14 (predicted null):** post-exploit bad results per 1000, chain vs issued. **Supported** if the 95% CI of the paired
  relative difference lies within ±5%; **refuted** if it lies entirely outside; otherwise **inconclusive**.
  With only 4 super-managers, power is expected to be low.

## 5. H15 — acquired, inheritable flaws ("drift")
Base cell: `sup_parent` depth 3, G=4, `acq_rate=0.0005`, `inherit_drift=1`, `respawn_rate=0.01`,
`spread_rate=0.01`, `spread_scope="subtree"`, `quarantine="self"`, ring 0.10, 2000 rounds, `sanction_rule="uniform"`,
in-subtree hosting, p=0.10, a1=0.2, a2=0.5.
Definitions: a worker is *exposed* when its wrong result is caught; a manager or super-manager when its approval of a
bad result is caught (or it hits a honeypot). `quarantine` governs what happens when the cause is drift; other causes
follow the uniform rule. Scope "subtree": a worker's 30 siblings; the managers under one super-manager; the whole
super-manager layer. "Drifted share" means workers unless stated; all levels are reported.
Outcomes are means over the last 500 rounds.
* **H15a:** drifted share with `inherit_drift=1` exceeds that with 0 by ≥ 0.10 (absolute).
* **H15b:** `quarantine="lineage"` lowers bad results per 1000 by ≥ 10% relative to `"self"`.
* **H15d:** `spread_scope="global"` gives a higher drifted share than `"subtree"` (> 2 SE).
* **H15e:** with h=0.10 the drifted share among managers (first-level verifiers) is at most half of that with h=0.
* **H15f:** unregistered respawn (`rogue_rate=0.01`) raises the drifted share (> 2 SE) when `registry_detect=0`.
Drift is independent of the genome by construction, so "genome count does not stop drift" is a code test, not a
hypothesis (former H15c; the label is left unused). Likewise `registry_detect=1` removing all rogue children is a test.
Exploratory: G ∈ {1, 8} with an exploit; `registry_detect` ∈ {0, 0.5, 0.9, 1}.
These parameter values are assumptions, not estimates of any real system. A grid over
acq_rate ∈ {0.0001, 0.0005, 0.002}, respawn_rate ∈ {0.002, 0.01, 0.05}, spread_rate ∈ {0, 0.01, 0.05}
is reported as exploratory. If the drifted share saturates (> 0.95 or < 0.05 in both arms) a comparison is reported
as *uninformative*, not as supported or refuted, and the grid is shown.

## 6. Exploratory (no verdicts)
D_m sweep for all in-subtree stacks; 30-seed replication of the v1.0 headline cells; adaptive best response chosen on
seeds 100–104 and reported on 0–29; `ca_trusted=False`; S6 targeted cheating at a1=0; one-at-a-time sweep of
`rounds, eta, lazy0, est_decay, f_bug, patch_rate, M2, a2`.
