# PREREG.md — pre-registration for the v2 experiments

Written **before any v2 experiment (E0b … E12) was executed**, according to the development log (the original git history is not
part of this repository, so this ordering is documented but not independently timestamped). Directional hypotheses may fail; a refuted hypothesis is reported as a result.

**Disclosure of exploratory runs.** While building the engine I ran a handful of single-seed *smoke tests* (not experiments, no
numbers tuned afterwards). They showed: (i) the closed form for the *realised* placement tracks the simulator within ~0.01 for
all architectures; (ii) strategic laziness collapses at `h ≤ 0.05` and recovers at `h = 0.1` for `a=0.2, S_v=10, ring 10%`
(consistent with the analytic threshold `h* ≈ 0.084`); (iii) under `inherit`, post-exploit detection of `hier_local` was *not*
lower than under `random` in one 4-seed look. I therefore expect H6a to fail; it is registered anyway. Everything below is fixed
now; later deviations are listed in `REPORT.md` §8.

## 0. Common conventions
* Defaults: `N=600, M=20 (b=30), R=1.3, c_h=c_v=1, D=10, lam=1, D_m=50, f_att=0.10, q=1`; `rounds=1000` unless stated
  (`1200` with an exploit at round 600).
* **Seeds.** `SEEDS10 = 0..9` for all headline numbers (mean ± standard error over seeds, 95% t-interval where stated).
  E0b uses `0..39`. Pilot calibration runs use seeds `100..102` (not in any reported statistic).
* **Secure** ⇔ ring advantage ≤ 0 (advantage = ring mean profit/round − honest mean profit/round; verifier fees and audit
  costs are *excluded* from profit, assumption V1). **Min secure p**: per-seed bisection of `advantage(p) ≤ 0`, tolerance 0.0025,
  common random numbers across `p`, bracket `[0.01, hi]`; a seed still insecure at `hi` is *censored* at `hi`; a cell is called
  *insecure* if ≥ 5 of 10 seeds are censored. `hi = 0.5` (E3b, E8, E9), `hi = 1.0` (E7, E10, E11, E12).
* "Differs" means a difference larger than 2 combined standard errors (paired by seed where the same seeds are used).
* Exogenous = parameters fixed by me/specification (R, D, f_att, q, placement, κ and all k-weights, `eta`, `lazy0`);
  endogenous = outcomes (detection, advantage, lazy share, replacements, min secure p).

## E0b — closed forms for hierarchical modes (WP0)
Setting: `a=0, lazy=0, q=1, churn=0, delay=0, exploit none`. Settings (≥ 40): arch ∈ {hier_local, hier_cross, sup_parent} ×
host ∈ {in_subtree, trusted} × placement ∈ {spread, clustered 0.5, clustered 0.8} × p ∈ {0.06, 0.12, 0.20} (54) + flat × 3 p
(+ the WP2 baseline sup_parent/trusted/spread). 40 seeds each, `rounds=1200`.
Predictions: (A) *expected* `advantage = c_h − d(R+S)` with `theory_detection` (expectation over placement and hosting);
(B) *realised* prediction from the realised placement/hosting of each run (`diag=True`).
* **H0b-1:** mean |sim − (B)| over settings ≤ 0.03. *Refuted if* > 0.03.
* **H0b-2:** mean |sim − (A)| ≤ 0.03 for settings with `trusted` hosting or `spread`+flat. For `in_subtree` hosting I predict
  (A) is *not* within 0.03 at 40 seeds in clustered settings because the manager's host is a single random draw per subtree;
  I will report z = err/SE. *Refuted if* the trusted/spread subset exceeds 0.03.
* **H0b-3 (WP2 baseline):** `sup_parent`, depth 2, `a1=0`, trusted, spread: detection = `p` within 0.006 at every `p`.
Q2/Q5 effect sizes (**E0c**): `legacy_quirks` True vs False on E5-type detection (clustered 0.8, churn 0.03, `a=0`/`0.2`,
`delay ∈ {0, 20, 50}`) and on E3-type min secure p (flat, hier_cross, hier_local; clustered 0.8; `delay ∈ {0,20}`), 10 seeds;
Q5 sensitivity `exploit_mgr_slash` on the E4 setting. **H0c:** effect is exactly 0 at `delay = 0`; non-zero but small
(≤ 0.02 in detection) for `delay > 0`. *Refuted if* any `delay=0` difference ≠ 0 or any detection difference > 0.02.

## E3b — E3 minimum secure p by bisection (WP0)
Base as legacy E3 (`rounds=1000, a=0.2`), the 4 labels × 3 scenarios × churn {0, 0.03}, 10 seeds, `hi=0.5`.
Report mean, SE, 95% CI, censoring, a monotonicity check (pooled advantage on a 12-point `p` grid; count of increases
> 2 SE) and a flag for cells whose CI contains 0.10.
* **H3b-1:** flat, hier_cross and hier_cross+trusted need `p ≈ 0.10` in all three scenarios (CI within 0.08–0.12).
* **H3b-2:** hier_local needs a clearly larger `p` than flat when clustered (CI lower bound > flat's upper bound).
*H3b-1 refuted if* any of those 3×3×2 CIs excludes [0.08, 0.12]; *H3b-2 refuted if* the intervals overlap in both clustered scenarios.

## E6 — genome policy, exploit modes, recovery (WP1)
Grid: arch ∈ {flat, hier_local, hier_cross} (in_subtree) × policy ∈ {random, inherit, diverse} × `G` ∈ {1,2,4,8} ×
`mu` ∈ {0, 0.05, 0.2} × mode ∈ {blind, blind_and_wrong} × ring ∈ {on (10% spread), off} × patch ∈ {never, `patch_delay=100`}.
`rounds=1200, exploit_round=600, p=0.15, a=0.2, trace_window=100`, 10 seeds. (`mu` is inert for `random` and — by the literal
definition of `diverse` — for `diverse`; they are run anyway to confirm.)
Metrics: `detect_bad_post`, `bad_per_1000_post`, per-window traces, `recovery_time`.
* **H6a:** with `G=4, mu=0.05`, ring on, blind, no patch, define Δ_arch = detect_bad_post(inherit) − detect_bad_post(random).
  Supported iff Δ_hier_local < 0 **and** Δ_hier_local < min(Δ_hier_cross, Δ_flat) by > 2 SE. *Refuted if* Δ_hier_local ≥ 0 or not
  smaller than the others.
* **H6b:** `diverse` recovers most of the random-assignment resilience: for every arch and `G ∈ {2,4,8}` (`mu=0.05`, ring on,
  blind) `detect_bad_post(diverse) ≥ 0.9 × detect_bad_post(random)`. *Refuted if* any arch/G is lower by > 2 SE of the ratio.
* **H6c:** at `G=4`, random, ring on, no patch the ordering of the three architectures by `bad_per_1000_post` differs between
  `blind` and `blind_and_wrong` (some pair swaps with a > 2 SE gap in both modes). *Refuted if* the ordering is identical.
* Mechanical expectations (acceptance): `G=1` ⇒ `detect_post = 0` (blind); patch ⇒ finite `recovery_time` for `G ≥ 2`.

## E7 — supervision tree (WP2)
Stacks: flat; hier_cross (v1 peer verifier); sup_parent depth 2; depth 3 (`M2=4, a2=0.5, a_direct=0`); each (except flat) with
host ∈ {in_subtree, trusted}. Scenarios: spread, clustered 0.5, clustered 0.8. `a1 ∈ {0, 0.05, 0.1, 0.2, 0.4}` (for flat and
hier_cross `a1` is the v1 re-check rate `a`); rotation ∈ {∞, 200, 50} for non-flat stacks. Min secure p (`hi=1.0`, 10 seeds)
and detection/cost at that p; cost vs κ ∈ {0, 0.5, 1, 2, 5} with the default weights (`k_parent=0.1, k_l2=0.5`).
* **H7a:** `sup_parent`, in_subtree, `a1=0`, clustered 0.8 is insecure at **every** `p ≤ 1.0` (≥ 5/10 seeds censored at 1.0).
  *Refuted if* the cell is secure at some `p ≤ 1`. (Prior: detection is bounded by `p(1−K/b)`, but advantage only needs
  `d(R+S) ≥ c_h`, so I expect a *finite but very large* `p ≈ 0.4–0.5`; the hypothesis as worded will probably be refuted.)
* **H7b:** (i) rotation 50 lowers the min secure p of in_subtree stacks relative to no rotation (> 2 SE) for `a1 ∈ {0, 0.05, 0.1}`
  in clustered 0.8; (ii) trusted hosting lowers it more than any rotation setting. *Refuted if* (i) fails (prior: rotation
  re-randomises the hosts but leaves the stationary captured share `K/b` unchanged when `a1=0`, so (i) likely fails).
* **H7c:** depth 3 vs depth 2 at equal `a1 ∈ {0.1, 0.2, 0.4}`, in_subtree and trusted, all scenarios: (i) CA (weight-1.0)
  re-check load per task is lower; (ii) κ=1 cost is lower in a majority of those 18 cells; (iii) min secure p within 0.02 or
  CIs overlap; (iv) super-manager replacements `sm_replacements > 0` in some in_subtree cell (new failure point). Supported iff
  (i)–(iv) all hold; *refuted* if (ii) or (iii) fails in a majority; otherwise inconclusive.
* **Acceptance:** `sup_parent`/trusted/spread/`a1=0` detection = `p` (H0b-3); `tests/` invariants; `figures/tree_design.png`.

## E9 — strategic laziness and honeypots (WP4)
Grid: `h ∈ {0, 0.01, 0.02, 0.05, 0.1}`, `a ∈ {0, 0.1, 0.2, 0.5}`, `S_v = D ∈ {5, 10, 20}` (`lam=1`), ring share ∈ {0.05, 0.1, 0.2},
flat, spread, `p=0.10`, `verifier_fee = c_v = 1`, `lazy0 = 0.5`, `eta = 0.05`, `est_decay = 0.99`, `rounds=1500`, 10 seeds.
Analytic prediction: `π = f_att·q`, `ρ = f_att` (ring share among re-checkers);
`P(exposed) = h + (1−h) π a (1−ρ)`; diligent iff `c_v ≤ S_v·P(exposed)`; threshold
`h* = (c_v/S_v − πa(1−ρ)) / (1 − πa(1−ρ))`. Simulated class = final lazy share > 0.5 (lazy) vs ≤ 0.5.
* **H9-val:** (a) classification accuracy ≥ 90% over all 180 cells *excluding* cells whose predicted margin
  `|S_v P(exposed) − c_v| / c_v < 0.1`, which I report separately; (b) in a fine bisection on `h` (tol 0.005) over the 36
  `(a, S_v, ring)` combos with `a>0` or `h*∈(0,1)`, median |h*_sim − h*_pred| ≤ 0.01. *Refuted if* either fails.
* **H9a:** `h=0, a=0.2, S_v=10, ring 0.1`: final lazy share > 0.9 and detection < 0.3 × the exogenous-`lazy=0` detection.
* **H9b:** (i) `h=0.05, S_v=10, a=0.2, ring 0.1` is diligent (lazy share < 0.1) — *prior: refuted, `h*≈0.084`*;
  (ii) `h*` scales like `c_v/S_v`: at `a=0.2`, ring 0.1 the simulated ratio `h*_sim(S_v=5)/h*_sim(S_v=20)` is within 25% of the
  predicted ratio (≈ 5.7). *Refuted if* the deviation exceeds 25%.
* **H9c:** min secure `p` (`hi=0.5`, flat, `a=0.2`, ring 0.1) with strategic laziness at `h=0` is > 2× the exogenous
  `lazy=0` value (≈ 0.10) or insecure at 0.5; with `h` above threshold it returns to within 0.02 of the exogenous value.
Cost: report `hp_per_task` and `cost_per_task_v2` incl. `c_h` per planted task.

## E8 — admission control / linkability / ring capital (WP3)  [P1]
Grid: scenario ∈ {spread, clustered 0.8}, `linkable ∈ {T,F}`, `K ∈ {500, 2000, ∞}`, `r ∈ {0.25, 1, 4, ∞}` (only with
`linkable=F`), `g ∈ {1, 1.5, 2}` (only with `linkable=T`), `delay ∈ {0, 25, 100}`, `D ∈ {5, 10, 20}`, `p=0.10, a=0.2,
rounds=1000`, 10 seeds. Metrics: ring advantage, `ring_roi`, `bad_per_capital`, ring retirement round.
* **H8a:** for `linkable=False` and `r=∞` the ring advantage does not depend on `delay` (all pairwise differences < 2 SE) and
  equals the `delay=0` linkable value (security boundary = deposit only).
* **H8b:** for `linkable=False` and clustered 0.8, a finite `r` lowers ring advantage vs `r=∞` by > 2 SE for `r ≤ 1`;
  no effect (within 2 SE) in the spread scenario (arrivals ≪ capacity).
* **H8c (extra):** finite `K` lowers the ring's mean advantage and `ring_roi` is decreasing in `D`.

## E10 — adaptive attacker (WP5)  [P1]
Menu (41): `q ∈ {0.05,0.1,0.25,0.5,1} × density ∈ {0.3,0.5,0.8,1.0} (clustered) × targeted ∈ {F,T}` + (`spread, q=1`).
Defences (a = a1 = 0.2; depth 3 with `a2=0.5`): flat; hier_cross in_subtree; hier_cross trusted; sup_d2 in_subtree;
sup_d2 trusted; sup_d3 in_subtree. Best response = strategy maximising the 10-seed *mean* advantage (no knowledge of realised
coin flips). `worst_case_min_p` = smallest `p` (bisection tol 0.005, `hi=1`) with max-over-menu mean advantage ≤ 0.
Non-adaptive baseline = max over {spread, clustered 0.5, clustered 0.8} at `q=1` of the min secure p (same bisection).
* **H10a:** vs sup_d2 in_subtree the best response is targeted cheating and the adaptive premium (worst-case − baseline) is
  ≥ 0.05 (or the defence is insecure). *Refuted if* the best response is untargeted or the premium < 0.05.
* **H10b:** vs hier_cross (in_subtree) the premium ≤ 0.02. *Refuted if* > 0.02.

## E11 — sensitivity (WP6)  [P1]
One factor at a time around the defaults (`a=0.2`): `N ∈ {300,600,1200,2400}` with `M=20` and with `b=30`; `R ∈ {1.1,1.3,1.6,2.0}`;
`D ∈ {5,10,20,40}`; `f_att ∈ {0.05,0.1,0.2,0.3}`; stacks flat, hier_local, hier_cross (in_subtree), hier_cross trusted, sup_d2 trusted
(clustered 0.8 and spread), min secure p with 10 seeds (`hi=1`). Cost-only factors (`k_cross ∈ 0.1…1.0`, `k_local ∈ 0.05…0.5`,
`k_parent ∈ 0.05…0.5`, `κ ∈ 0…5`) are evaluated analytically from the default-setting simulations (no new sims).
A conclusion "flips" when the architecture ranking by min secure p (differences > 2 SE) or by κ-cost changes. Headline robustness
claims: **H11a:** "hier_cross ≈ flat in min secure p" is robust to all security-factor sweeps (ranking never flips by > 2 SE
except through `D`/`R` extremes); **H11b:** "hier_cross cheaper than flat" is fragile with respect to `k_cross` and κ (the
(k_cross, κ) plane has a boundary inside the swept range). *Refuted if* the stated pattern is not observed.

## E12 — integrated comparison (WP7)
Stacks: flat; hier_cross ×{in_subtree, trusted}; sup_d2 ×{…}; sup_d3 ×{…}  (7) × `h ∈ {0, 0.02}` × genome policy ∈
{random, inherit, diverse} (`G=4`, only meaningful in S4/S5; S1/S2/S3/S6 are run once with `random`). `a = a1 = 0.2`
(`a2 = 0.5`). Scenarios (ring 10%): **S1** spread; **S2** clustered 0.8; **S3** spread + strategic laziness
(`lazy0=0.5`, fee=`c_v`); **S4** spread ring + exploit (`G=4`, `blind_and_wrong`, `exploit_round=600`, `patch_delay=100`,
`rounds=1200`); **S5** clustered 0.8 + same exploit; **S6** adaptive ring (E10 menu, best response chosen with seeds 100–104,
reported with seeds 0–9). Equal budget: first-level `p` calibrated per cell (pilot seeds 100–102, two multiplicative
iterations) so that total audit compute `aud1+aud_l2+aud2 = 0.12 ± 0.005 c_v` per task. Metrics (10 seeds, mean ± SE):
`bad_per_1000`, ring advantage, min secure `p` (bisection, CI), cost at κ ∈ {0, 0.5, 1, 2} (default weights).
Where the colony **wins / ties / loses** vs flat (per scenario): win = smaller `bad_per_1000` *or* equal and cheaper at κ=1 by
> 2 SE; lose = larger by > 2 SE; else tie.
Testable Claim, judged *in this model*:
* **Cond. 1** (verifier outside the subtree): supported iff hier_cross min-p ≤ hier_local min-p − 2 SE in S2 (E3b/E12).
* **Cond. 2** (managers audited or trusted): supported iff for in_subtree stacks `a1=0` is much worse (> 2 SE in min-p or
  insecure) than `a1 ≥ 0.2` or trusted in S2 (E7).
* **Cond. 3** (diversity): supported iff in S4/S5 `G=4` with `random` or `diverse` has lower `bad_per_1000_post` than `G=1`
  by > 2 SE (E6) *and* `inherit` is not better than `random` (E6/E12).
* **Overall claim** ("matches flat's security at lower coordination cost only if 1–3 hold"): supported iff, with 1–3 satisfied,
  a colony stack has min-p ≤ flat + 2 SE in S1, S2, S3 and strictly lower κ=1 cost; and violating any condition breaks
  security (S2 for 1–2, S4/S5 for 3). The verdict per part is *supported / refuted / inconclusive*.

## Not pre-registered (exploratory, will be labelled as such)
Any figure/slice not listed above (e.g. extra diagnostic plots, post-hoc cell inspections) is exploratory.
