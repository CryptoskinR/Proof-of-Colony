<div align="center">

```
██████╗ ██████╗  ██████╗  ██████╗ ███████╗     ██████╗ ███████╗
██╔══██╗██╔══██╗██╔═══██╗██╔═══██╗██╔════╝    ██╔═══██╗██╔════╝
██████╔╝██████╔╝██║   ██║██║   ██║█████╗      ██║   ██║█████╗
██╔═══╝ ██╔══██╗██║   ██║██║   ██║██╔══╝      ██║   ██║██╔══╝
██║     ██║  ██║╚██████╔╝╚██████╔╝██║         ╚██████╔╝██║
╚═╝     ╚═╝  ╚═╝ ╚═════╝  ╚═════╝ ╚═╝          ╚═════╝ ╚═╝

 ██████╗ ██████╗ ██╗      ██████╗ ███╗   ██╗██╗   ██╗
██╔════╝██╔═══██╗██║     ██╔═══██╗████╗  ██║╚██╗ ██╔╝
██║     ██║   ██║██║     ██║   ██║██╔██╗ ██║ ╚████╔╝
██║     ██║   ██║██║     ██║   ██║██║╚██╗██║  ╚██╔╝
╚██████╗╚██████╔╝███████╗╚██████╔╝██║ ╚████║   ██║
 ╚═════╝ ╚═════╝ ╚══════╝ ╚═════╝ ╚═╝  ╚═══╝   ╚═╝
```

**[ FLAT VS HIERARCHICAL SAMPLING VERIFICATION WHEN THE MACHINE OWNER IS THE ADVERSARY ]**

![Python](https://img.shields.io/badge/python-3.11_%7C_3.12-00FF41?style=flat-square&labelColor=0D0D0D&logo=python&logoColor=black)
![NumPy](https://img.shields.io/badge/numpy-simulation-00FF41?style=flat-square&labelColor=0D0D0D&logo=numpy&logoColor=black)
![pandas](https://img.shields.io/badge/pandas-csv_output-00FF41?style=flat-square&labelColor=0D0D0D&logo=pandas&logoColor=black)
![Matplotlib](https://img.shields.io/badge/matplotlib-figures-00FF41?style=flat-square&labelColor=0D0D0D)
![Release](https://img.shields.io/badge/release-v1.1.0-00FF41?style=flat-square&labelColor=0D0D0D)
![Status](https://img.shields.io/badge/status-toy_model-00FF41?style=flat-square&labelColor=0D0D0D)
![License](https://img.shields.io/badge/license-MIT-00FF41?style=flat-square&labelColor=0D0D0D)

[![DOI](https://img.shields.io/badge/DOI_all_versions-10.5281%2Fzenodo.24703639-00FF41?style=flat-square&labelColor=0D0D0D)](https://doi.org/10.5281/zenodo.24703639)
[![Preprint](https://img.shields.io/badge/preprint-10.5281%2Fzenodo.24798676-00FF41?style=flat-square&labelColor=0D0D0D)](https://doi.org/10.5281/zenodo.24798676)

</div>

---

## > SYSTEM_OVERVIEW

An agent-based Monte-Carlo model of a decentralized compute network in which **the owner of the machine is the adversary**, so trusted hardware and "replace the model" do not help.
Nodes are paid for work, cheating saves compute, and the network can only **sample-audit** results. The model asks when a hierarchical "colony" of supervisors can match flat sampling at equal security, and what breaks it.

```
[+] flat, peer-verifier (local / cross-subtree) and parent-supervision (depth 2 / depth 3) architectures
[+] v1.1: managers hosted outside their subtree, one sanction rule, genome lineage, acquired inheritable flaws
[+] owner-staked penalties: deposit slash, admission cooldown, ring capital, linkable or fresh identities
[+] colluding ring, clustered attackers, corrupt managers, adaptive attackers
[+] audit-the-auditor re-checks, manager rotation, trusted vs in-subtree manager hosting
[+] strategic (learning) verifier laziness and planted-fault honeypots
[+] genome diversity, inheritance, single-genome exploit, patch and recovery
[+] closed-form validation, pre-registered hypotheses, fixed seeds, CSV + PNG outputs
[+] numpy / pandas / matplotlib only; v1.0 runs on one core, the v1.1 runner uses up to 8
```

> ⚠️ **Toy model.** All quantities are abstract units (one honest task costs 1). Nothing is calibrated to a real network, and absolute audit rates are not recommendations. Read [SCOPE_AND_LIMITS](#-scope_and_limits) before quoting any result.

---

## > THE_COLONY

```
Workers        leaf agents, one per node; do the paid work
Managers       supervise the workers of their subtree (sample and audit their tasks)
Super-managers optional middle layer (tree depth 3)
Queen          central auditor: only re-executes deterministically and publishes a mismatch;
               never a judge, sanctions follow fixed rules
Penalties      fall on the node OWNER (deposit + cooldown), not on the agent
Genomes        agent software versions; diversity limits common-mode failure
```

In the simulation the Queen audits but does **not** issue genomes: genome issuance is an exogenous random process (in v1.1 the Queen also issues clean top-level replacements in the drift experiments). A k-of-n Queen committee and a permanent genome registry are protocol design and are not simulated.

---

## > KEY_FINDINGS

### v1.0 (10 seeds)

Three conditions were tested for "hierarchy matches flat security at lower coordination cost". Verdicts apply **in this model, under the assumptions in [`docs/ASSUMPTIONS.md`](docs/ASSUMPTIONS.md)**, at N=600, 30 workers per manager, R=1.3, D=10, 10% ring.

| Condition | Verdict | Evidence |
|---|---|---|
| 1. first-level verifier outside the audited subtree | supported | clustered ring, re-check 0.2: minimum secure audit rate 0.093 (cross) vs 0.167 (local) |
| 2. managers audited, or trusted | supported, with caveats | unaudited captured managers need p ≈ 0.56 and stay insecure in 4/10 seeds even at p = 1; with re-checks 0.090; trusted 0.089 |
| 3. genome diversity | supported for the **number** of genomes, not for the assignment policy | 4 genomes instead of 1 remove ≈ 362 bad results per 1000 after an exploit; inheritance vs random: no significant difference in bad results (in `hier_local`, blind-and-wrong exploit, inheritance does lower *detection*; see preprint v2) |

```
[!] "secure" = cheating is unprofitable for a rational ring, NOT "bad results are rare":
    at equal audit budget every architecture still delivers ~90 bad results per 1000
    when a 10% ring cheats on every task.
[!] cost savings exist only through ASSUMED coordination weights; hierarchy never reduces audit compute.
[!] a ring that fills whole subtrees keeps detection near 2% against in-subtree managers even with
    re-checks, so at the equal-budget audit rate (p ~ 0.10) it stays profitable (~98 bad per 1000 if it
    cheats); it is deterred only from p ~ 0.12 (E10: 0.097 -> 0.120), by slashing the hosts of replaced
    managers (manager deposit D_m = 50, not swept), not by detection (docs/REVIEW.md, addendum)
[!] "managers on trusted hardware" is a trusted-hardware assumption, which the owner-adversary
    setting itself calls into question; "audited managers" is the realistic route and is weaker.
[!] strategic laziness is the dominant threat: without honeypots every architecture needs p ~ 0.47;
    honeypots work above h* ~ 0.086 in this model.
[!] the original minimum secure audit rate 0.10 was a grid artefact (bisection: ~0.096), and results
    near it depend on the deposit D = 10 sitting close to break-even (swept in the sensitivity experiment).
```

Of 23 pre-registered hypotheses (20 hypothesis IDs, counting the sub-parts of H0b and H3b), 11 were supported, 11 refuted and 1 mixed; the full list with sources is in [`docs/HYPOTHESES.md`](docs/HYPOTHESES.md). Refuted ones include "genome inheritance makes local-verifier hierarchies worse" and "manager rotation repairs capture". Full tables: [`docs/REPORT.md`](docs/REPORT.md).

---

### v1.1.0 (30 seeds, pre-registered before implementation)

All v1.1 mechanisms are **off by default**; with defaults the engine reproduces v1.0.2 (regression tolerance 1e-12).

| Question | Verdict | Evidence |
|---|---|---|
| Does hosting managers outside their own subtree stop whole-subtree capture from depending on the manager deposit? | supported (H12c) | range of minimum secure audit rate over `D_m` ∈ {10..100}: 0.000 cross-hosted vs 0.27-0.29 in-subtree |
| Is cross hosting cheaper than flat auditing? | supported (H12d), in the two non-adaptive scenarios | cost per task 0.166 vs 0.226 (in-subtree: 0.131) |
| Does cross hosting hold against the adaptive ring? | **refuted** (H12b) | worst-case minimum audit rate 0.257 / 0.142, registered ceiling 0.100 |
| Does one sanction rule give a predictable laziness threshold? | supported (H13b, H13c) | h* simulated / formula: 0.094/0.082, 0.023/0.020, 0.004/0.000 |
| Does genome inheritance through all levels change post-exploit damage? | **inconclusive** (H14) | +6.5%, 95% CI [-10.9%, +23.8%] |
| Do acquired, inheritable flaws spread as hypothesised? | **uninformative** (H15a, b, d, e, f) | the base cell produced a drifted share of only 0.018 (registered floor 0.05) |

Tally of the 11 hypotheses: 4 supported, 1 refuted, 1 inconclusive, 5 uninformative. Two further `[sanity]` items (H12a, H13a) hold.

```
[!] H12b: a POST-HOC check (changes no verdict) shows the refutation rests on a ring that almost never cheats,
    with an advantage at noise level. Without a minimum effect size the registered criterion is fragile.
[!] the uniform sanction rule assumes the true cause of a failure is known (an oracle).
[!] drift results outside the registered verdicts are exploratory; all drift parameters are illustrative.
[!] with 30 seeds the v1.0 H10b verdict flips (premium 0.019 vs a 0.02 rule): treat it as NOT STABLE.
    Claims C1-C3 and the overall claim stay supported; hier_cross_tr no longer passes on its own.
```

Full tables: [`docs/REPORT_v1_1.md`](docs/REPORT_v1_1.md). Rules: [`docs/PREREG_v1_1.md`](docs/PREREG_v1_1.md) and [`docs/AMENDMENTS_v1_1.md`](docs/AMENDMENTS_v1_1.md).

---

## > SCOPE_AND_LIMITS

```
[!] deterministic tasks only; LLM non-determinism and fuzzy verification are out of scope
[!] v1.0 results: inheritance only on the manager -> worker link; v1.1 adds lineage through depth-3 trees (H14 inconclusive)
[!] v1.0 strategic-laziness rows of sup_* are unreliable (REPORT L4); v1.1 adds a consistent rule, which needs an oracle
[!] the v1.0 adaptive ring is chosen on the seeds used to report it; v1.1 adds an out-of-sample check
[!] acquired flaws are a boolean state; goal drift that only delays or abandons work is NOT modelled
[!] ERC-8004 / on-chain identity is not modelled (planned for v1.2)
[!] single scale (N=600) except the sensitivity experiment; some parameters are swept one at a time only
[!] no latency, side channels, TEE or cryptographic failures, no real-network data
[!] no systematic literature review: absence of prior work is not claimed
[!] reviewed by a second AI session; the author inspected the results and skimmed the function definitions;
    no human third-party code review has happened (docs/REVIEW.md, docs/REVIEW_v1_1.md)
```

---

## > REQUIREMENTS

| Component | Purpose |
|---|---|
| Python 3.11 or newer | v1.1 full run: 3.11 on Windows; re-runs and tests: 3.12 on Linux |
| numpy | vectorised simulation |
| pandas | CSV output and tables |
| matplotlib | figures |

> **Note:** `requirements_v1_1.txt` pins the versions used (numpy 2.5.4, or 2.4.6 on Python 3.11; pandas 3.0.6; matplotlib 3.11.2). The lower bounds in `requirements.txt` are untested.

---

## > INSTALLATION

```
# Linux / macOS
git clone https://github.com/CryptoskinR/Proof-of-Colony.git
cd Proof-of-Colony
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements_v1_1.txt

# Windows (PowerShell)
git clone https://github.com/CryptoskinR/Proof-of-Colony.git
cd Proof-of-Colony
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements_v1_1.txt
```

---

## > USAGE

```
# 1. tests (regressions against two frozen baselines + mechanism tests, under a few minutes)
bash run_checks.sh                          # Linux / macOS / Git Bash / WSL

# Windows PowerShell equivalent
Get-ChildItem tests\test_*.py | ForEach-Object { python $_.FullName; if ($LASTEXITCODE) { throw $_.Name } }

# 2. v1.1: quick check (meaningless numbers), then the full study (tests run first; resumable)
bash run_all_v1_1.sh --smoke                # Windows: .\run_windows.bat --smoke
bash run_all_v1_1.sh                        # Windows: .\run_windows.bat      (--workers 4 to use fewer cores)
python tools/check_results_v1_1.py          # completeness of results_v1_1/

# 3. v1.0 only
python colony_sim.py results e0             # closed-form validation of the flat scheme (~20 s)
bash run_all_v2.sh                          # the whole v1.0 study (about 2.4 hours on one core)
```

v1.1 experiments (logged full run: 32 tasks, 8 workers, 1.32 h on Windows):

| Id | Question |
|---|---|
| e13 | cross-subtree hosting: closed form, capture, adaptive ring, deposit range, cost |
| e14 | uniform sanction rule and strategic laziness |
| e15 | genome lineage through all levels |
| e16 | acquired inheritable flaws: spread, quarantine, registry, parameter grid |
| e17 | unfinished v1.0 items: untrusted auditor, targeted cheating, out-of-sample ring, one-at-a-time sweep |
| e18 | manager-deposit sweep |
| e19 | 30-seed replication of v1.0 headline experiments |

### v1.0 experiments

Experiments (wall time of the logged full run, single core):

| Id | Question | Time |
|---|---|---|
| e0 e1 e2 e3 e4 e5 | baseline model: flat closed form, damage and cooldown, verifier's dilemma, iso-security, monoculture, manager audit | 281 s |
| e0b | closed forms for hierarchical modes | 251 s |
| e0c | effect of the two quirk fixes | 239 s |
| e3b | minimum secure audit rate by bisection with confidence intervals | 93 s |
| e6 | genome policy, exploit modes, patch and recovery | 833 s |
| e7 | supervision tree: depth, hosting, re-checks, rotation | 316 s |
| e9 | strategic laziness and honeypots | 1298 s |
| e8 | linkable identities, ring capital, admission control | 431 s |
| e10 | adaptive attacker | 1322 s |
| e12 | integrated comparison under a threat suite | 1378 s |
| e11 | sensitivity to scale, reward, deposit, ring size, coordination weights | 2117 s |

---

## > REPRODUCIBILITY

```
[*] fixed seeds; golden_baseline.json and golden_v102.json freeze earlier outputs and the tests enforce them
[*] new randomness uses separate generators, drawn only when a feature is on
[*] v1.1: PREREG_v1_1.md was committed before the implementation (commits fa88c2a, revised 03a219f);
    later clarifications, including post-hoc ones, are dated in docs/AMENDMENTS_v1_1.md
[*] v1.1: the full run was on Windows / Python 3.11; sampled tasks re-run on Linux / Python 3.12 were identical
[*] v1.0: docs/PREREG.md was written before the extended experiments ran, according to the development log;
    the original git history is not part of this repository, so that ordering is documented, not timestamped
[*] .cache folders (local, git-ignored) let an interrupted run resume
```

---

## > DIRECTORY_LISTING

```
.
├── colony_sim.py              # engine (baseline + extended + v1.1 mechanisms) and E0-E5
├── experiments_v2.py          # experiments E0b ... E12 (v1.0)
├── experiments_v1_1.py        # experiments E13 ... E19 and verdicts (v1.1)
├── golden_baseline.json       # frozen outputs of the original engine
├── golden_v102.json           # frozen outputs of v1.0.2
├── tests/                     # regression + mechanism tests
├── tools/                     # checks, mutation test, post-hoc and review scripts
├── paper/                     # preprint v1.0: LaTeX source, figures, posted PDF
├── results/                   # v1.0 CSVs and figures
├── results_v1_1/              # v1.1 CSVs, figures, verdicts, run log, 30-seed replication
├── docs/
│   ├── REPORT.md / REPORT_v1_1.md        # results and limitations
│   ├── PREREG.md / PREREG_v1_1.md        # pre-registered hypotheses and rules
│   ├── AMENDMENTS_v1_1.md                # dated clarifications
│   ├── HYPOTHESES.md                     # all hypotheses and verdicts
│   ├── DESIGN.md · ASSUMPTIONS.md · CHANGELOG.md
│   ├── REVIEW.md / REVIEW_v1_1.md        # reviews
│   └── development_log.txt · run_all_v2.log
├── run_checks.sh · run_all_v2.sh
├── run_all_v1_1.py · run_all_v1_1.sh · run_windows.bat
├── requirements.txt · requirements_v1_1.txt
├── CITATION.cff · .zenodo.json
└── LICENSE
```

> File suffixes (`_v2`, `_v1_1`) name the experiment generation. The current release is v1.1.0.

---

## > AI_ASSISTANCE

```
[*] Idea, design decisions, direction and responsibility for all claims: the author.
[*] v1.0 engine, tests, documents and analysis: Claude Sonnet 5.5 (Anthropic), from written work packages;
    reviewed by a second Claude session (docs/REVIEW.md).
[*] v1.1 specification, pre-registration, implementation, tests and report: Claude Sonnet 5.6 (Anthropic).
[*] v1.1 reviews: DeepSeek V4.1 Flash (independent static review) and a separate Claude Sonnet 5.6 session
    (same model family, so not independent) -- docs/REVIEW_v1_1.md.
[*] Author: ran the v1.1 full experiments on their own machine. No human third-party code review has happened.
[*] Correctness evidence: closed-form validation, regression against frozen baselines, tests, mutation
    checks. These verify the implementation, not that the model reflects real networks.
```

---

## > PREPRINT

```
Nazemi, Mohammad M. (2026). Proof of Colony: Flat versus Hierarchical Sampling Verification
When the Machine Owner Is the Adversary (preprint v2.0). Zenodo.
https://doi.org/10.5281/zenodo.25584508      (all versions: 10.5281/zenodo.24798676)
```

Version 2 covers both the v1.0 study and v1.1.0, and cites code release v1.1.0 (`10.5281/zenodo.25584462`). Version 1 stays at `10.5281/zenodo.24798677`. LaTeX sources, figures and PDFs are in [`paper/`](paper/).

---

## > ARTICLES

[+] Hackernoon (Decentralize AI Hackathon): [`Proof of Colony | Who Checks the Compute When Cheating Is Cheap but Audits Aren't`](https://hackernoon.com/proof-of-colony-who-checks-the-compute-when-cheating-is-cheap-but-audits-arent)

[+] Medium (plain-English version): [`Proof of Colony: Who Checks the Checker? Cheating in Decentralized AI Compute in Plain English`](https://medium.com/@cryptoskinr/proof-of-colony-who-checks-the-checker-cheating-in-decentralized-ai-compute-in-plain-english-d7b6f6aab0bb)

[!] both articles describe v1.0.

[!] the articles are summaries for a general audience; the preprint and this repository are the reference.

---

## > CITE_THIS

See [`CITATION.cff`](CITATION.cff); GitHub shows a "Cite this repository" button. Each tagged release is archived on Zenodo with its own DOI. To cite the software without naming a version, use the all-versions DOI:

[`10.5281/zenodo.24703639`](https://doi.org/10.5281/zenodo.24703639)

Version DOIs: v1.0.0 [`10.5281/zenodo.24703640`](https://doi.org/10.5281/zenodo.24703640), v1.0.1 [`10.5281/zenodo.24768320`](https://doi.org/10.5281/zenodo.24768320), v1.0.2 [`10.5281/zenodo.24807458`](https://doi.org/10.5281/zenodo.24807458). v1.1.0 [`10.5281/zenodo.25584462`](https://doi.org/10.5281/zenodo.25584462).

```
Nazemi, Mohammad M. (2026). Proof of Colony: flat vs hierarchical sampling verification
(toy Monte-Carlo model) [Software]. Zenodo. https://doi.org/10.5281/zenodo.24703639
```

---

<div align="center">

**[ SAMPLE THE WORK, AUDIT THE AUDITORS ]**

<table align="center">
<tr>
<td>
 
```
[ FOLLOW THE WHITE RABBIT. ]
```

</td>
</tr>
</table>

MIT License · Mohammad M. Nazemi (Rumple Cryptoskin) · [ORCID](https://orcid.org/0000-0001-6718-915X) · [GitHub](https://github.com/CryptoskinR)

</div>
