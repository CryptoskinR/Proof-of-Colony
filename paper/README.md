# Preprint

**Proof of Colony: Flat versus Hierarchical Sampling Verification When the Machine Owner Is the Adversary**
Mohammad M. Nazemi, ORCID [0000-0001-6718-915X](https://orcid.org/0000-0001-6718-915X)

| Version | DOI | Files | Code release cited |
|---|---|---|---|
| 2.0 (v1.0 and v1.1.0 studies) | [10.5281/zenodo.25584508](https://doi.org/10.5281/zenodo.25584508) | `Nazemi_Proof-of-Colony_preprint_v2_0.{tex,pdf}`, `figures_v2/` | v1.1.0, [10.5281/zenodo.25584462](https://doi.org/10.5281/zenodo.25584462) |
| 1.0 | [10.5281/zenodo.24798677](https://doi.org/10.5281/zenodo.24798677) | `Nazemi_Proof-of-Colony_preprint_v1_0.{tex,pdf}`, `figures/` | v1.0.1, [10.5281/zenodo.24768320](https://doi.org/10.5281/zenodo.24768320) |

All versions: [10.5281/zenodo.24798676](https://doi.org/10.5281/zenodo.24798676).

The figure folders hold copies of result figures so that each version compiles on its own. In version 2, v1.0 numbers for
E3b, E6, E7, E9, E10 and E12 come from the 30-seed replication in `../results_v1_1/replication30_*/`; new results come
from `../results_v1_1/`; the rest come from `../results/`.

## Build

```
xelatex Nazemi_Proof-of-Colony_preprint_v2_0.tex
xelatex Nazemi_Proof-of-Colony_preprint_v2_0.tex   # second pass for references
```

Requires XeLaTeX with the packages `fontspec`, `booktabs`, `hyperref`, `titlesec`, `enumitem`, and the fonts Bitstream Charter and DejaVu Sans Mono (change the `\setmainfont` / `\setmonofont` lines in the `.tex` to use other fonts). The preprint was written with AI assistance (Claude, Anthropic); the disclosure is in the last section of the paper.
