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

![Python](https://img.shields.io/badge/python-3.12_tested-00FF41?style=flat-square&labelColor=0D0D0D&logo=python&logoColor=black)
![NumPy](https://img.shields.io/badge/numpy-simulation-00FF41?style=flat-square&labelColor=0D0D0D&logo=numpy&logoColor=black)
![pandas](https://img.shields.io/badge/pandas-csv_output-00FF41?style=flat-square&labelColor=0D0D0D&logo=pandas&logoColor=black)
![Matplotlib](https://img.shields.io/badge/matplotlib-figures-00FF41?style=flat-square&labelColor=0D0D0D)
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
[+] owner-staked penalties: deposit slash, admission cooldown, ring capital, linkable or fresh identities
[+] colluding ring, clustered attackers, corrupt managers, adaptive attackers
[+] audit-the-auditor re-checks, manager rotation, trusted vs in-subtree manager hosting
[+] strategic (learning) verifier laziness and planted-fault honeypots
[+] genome diversity, inheritance, single-genome exploit, patch and recovery
[+] closed-form validation, pre-registered hypotheses, fixed seeds, CSV + PNG outputs
[+] numpy / pandas / matplotlib only, single core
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

In the simulation the Queen audits but does **not** issue genomes: genome issuance is an exogenous random process. A k-of-n Queen committee and a permanent genome registry are protocol design and are not simulated.

---

## > KEY_FINDINGS

Three conditions were tested for "hierarchy matches flat security at lower coordination cost". Verdicts apply **in this model, under the assumptions in [`docs/ASSUMPTIONS.md`](docs/ASSUMPTIONS.md)**, at N=600, 30 workers per manager, R=1.3, D=10, 10% ring.

| Condition | Verdict | Evidence |
|---|---|---|
| 1. first-level verifier outside the audited subtree | supported | clustered ring, re-check 0.2: minimum secure audit rate 0.093 (cross) vs 0.167 (local) |
| 2. managers audited, or trusted | supported, with caveats | unaudited captured managers need p ≈ 0.56 and stay insecure in 4/10 seeds even at p = 1; with re-checks 0.090; trusted 0.089 |
| 3. genome diversity | supported for the **number** of genomes, not for the assignment policy | 4 genomes instead of 1 remove ≈ 362 bad results per 1000 after an exploit; inheritance vs random: no difference |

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

## > SCOPE_AND_LIMITS

```
[!] deterministic tasks only; LLM non-determinism and fuzzy verification are out of scope
[!] genome INHERITANCE is modelled only on the manager -> worker link; managers and super-managers
    receive genomes by independent issuance, so inheritance through deeper levels is NOT tested or claimed
[!] strategic managers in the supervision tree learn under a sanction rule that is not fully consistent
    with the penalties actually applied (REPORT L4): treat the strategic-laziness rows of sup_* as unreliable
[!] the adaptive ring is chosen from a small menu on the same seeds used to report it
[!] single scale (N=600) except the sensitivity experiment; several parameters are not swept (REPORT L2)
[!] no latency, side channels, TEE or cryptographic failures, no real-network data
[!] no systematic literature review: absence of prior work is not claimed
[!] reviewed by a second AI session; the author inspected the results and skimmed the function definitions;
    no systematic or independent third-party code review has happened (docs/REVIEW.md)
```

---

## > REQUIREMENTS

| Component | Purpose |
|---|---|
| Python 3.12 | developed and tested on 3.12 (3.10+ expected to work, untested) |
| numpy | vectorised simulation |
| pandas | CSV output and tables |
| matplotlib | figures |

> **Note:** versions used: numpy 2.5.4, pandas 3.0.6, matplotlib 3.11.2. The lower bounds in `requirements.txt` are untested.

---

## > INSTALLATION

```
# Linux / macOS
git clone https://github.com/CryptoskinR/Proof-of-Colony.git
cd proof-of-colony
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Windows (PowerShell)
git clone https://github.com/CryptoskinR/Proof-of-Colony.git
cd proof-of-colony
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## > USAGE

```
# 1. sanity checks (regression against frozen baseline + 47 tests, a few minutes)
bash run_checks.sh                          # Linux / macOS / Git Bash / WSL

# Windows PowerShell equivalent
python tests/test_regression.py
python tests/test_basic.py
Get-ChildItem tests/test_*.py | Where-Object { $_.Name -notin 'test_regression.py','test_basic.py' } | ForEach-Object { python $_.FullName }

# 2. one experiment (writes CSV + figures into the folder you name)
python colony_sim.py results e0             # closed-form validation of the flat scheme (~20 s)

# 3. the whole study (about 2.4 hours on one core)
bash run_all_v2.sh
```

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
[*] fixed seeds; reruns reproduce the shipped CSVs (a partial independent re-run of e3b, 19 cells, was identical)
[*] golden_baseline.json freezes the original engine's outputs: python tests/test_regression.py must pass
[*] new randomness uses a separate generator, so the original random stream is untouched
[*] docs/PREREG.md was written before the extended experiments ran, according to the development log;
    the original git history is not part of this repository, so this ordering is documented, not timestamped
[*] results/.cache (local, git-ignored) lets an interrupted run resume
```

---

## > DIRECTORY_LISTING

```
.
├── colony_sim.py              # engine (baseline + extended mechanisms) and E0-E5
├── experiments_v2.py          # extended experiments E0b ... E12
├── golden_baseline.json       # frozen outputs of the original engine
├── tests/                     # regression + mechanism tests
├── tools/                     # reviewer's D_m sweep script
├── paper/                     # preprint: LaTeX source, figures and the PDF as posted on Zenodo
├── results/                   # CSVs and figures of the full run (+ review_dm_sweep.csv)
├── docs/
│   ├── REPORT.md              # results, verdicts, limitations
│   ├── PREREG.md              # pre-registered hypotheses and decision rules
│   ├── HYPOTHESES.md          # the 23 hypotheses and their verdicts, with sources
│   ├── DESIGN.md              # mechanisms, equations, event order
│   ├── ASSUMPTIONS.md         # assumption register
│   ├── CHANGELOG.md           # changes to the original engine
│   ├── REVIEW.md              # second-session review
│   ├── development_log.txt    # commit log of the local development repository (not published)
│   └── run_all_v2.log         # log of the full run
├── run_checks.sh
├── run_all_v2.sh
├── requirements.txt
├── CITATION.cff
├── .zenodo.json
└── LICENSE
```

> File names keep the suffix `_v2` for the extended engine generation; the current release is v1.0.2.

---

## > AI_ASSISTANCE

```
[*] Idea, design decisions, direction and responsibility for all claims: the author.
[*] Engine, tests, documents and analysis: Claude (Claude Sonnet 5.5, Anthropic), working from a
    written specification of work packages.
[*] Review: a second Claude session (docs/REVIEW.md): equivalence fuzzing against the original engine,
    mutation testing, partial re-run, spot checks.
[*] Author: inspected the results and skimmed the function definitions; this was not a systematic code
    review, and no independent third-party review has happened.
[*] Correctness evidence: closed-form validation (E0, E0b), regression against the frozen baseline,
    and the test suite. These verify the implementation, not that the model reflects real networks.
```

---

## > PREPRINT

```
Nazemi, Mohammad M. (2026). Proof of Colony: Flat versus Hierarchical Sampling Verification
When the Machine Owner Is the Adversary (preprint v1.0). Zenodo.
https://doi.org/10.5281/zenodo.24798677      (all versions: 10.5281/zenodo.24798676)
```

The preprint describes the study, the three design conditions and the limitations. Its LaTeX source, the six figures and the PDF as posted are in [`paper/`](paper/). It cites code release v1.0.1 (`10.5281/zenodo.24768320`); the numbers in it come from `results/` and `docs/REPORT.md`.

---

## > ARTICLES

[+] Hackernoon (Decentralize AI Hackathon): [`Proof of Colony | Who Checks the Compute When Cheating Is Cheap but Audits Aren't`](https://hackernoon.com/proof-of-colony-who-checks-the-compute-when-cheating-is-cheap-but-audits-arent)

[+] Medium (plain-English version): [`Proof of Colony: Who Checks the Checker? Cheating in Decentralized AI Compute in Plain English`](https://medium.com/@cryptoskinr/proof-of-colony-who-checks-the-checker-cheating-in-decentralized-ai-compute-in-plain-english-d7b6f6aab0bb)

[!] the articles are summaries for a general audience; the preprint and this repository are the reference.

---

## > CITE_THIS

See [`CITATION.cff`](CITATION.cff); GitHub shows a "Cite this repository" button. Each tagged release is archived on Zenodo with its own DOI. To cite the software without naming a version, use the all-versions DOI:

[`10.5281/zenodo.24703639`](https://doi.org/10.5281/zenodo.24703639)

Version DOIs: v1.0.0 [`10.5281/zenodo.24703640`](https://doi.org/10.5281/zenodo.24703640), v1.0.1 [`10.5281/zenodo.24768320`](https://doi.org/10.5281/zenodo.24768320). The DOI of each later release is shown on its Zenodo record.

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
