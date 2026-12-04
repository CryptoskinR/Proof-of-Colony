# Preprint

**Proof of Colony: Flat versus Hierarchical Sampling Verification When the Machine Owner Is the Adversary** (preprint v1.0, December 2026)
Mohammad M. Nazemi, ORCID [0000-0001-6718-915X](https://orcid.org/0000-0001-6718-915X)

- Zenodo: [10.5281/zenodo.24798677](https://doi.org/10.5281/zenodo.24798677) (all versions: [10.5281/zenodo.24798676](https://doi.org/10.5281/zenodo.24798676))
- The posted PDF is `Nazemi_Proof-of-Colony_preprint_v1_0.pdf`; the LaTeX source is the `.tex` file next to it.
- `figures/` holds the six figures used in the paper. They are copies of the files in `../results/figures/` (`e3b_min_p`, `e7_min_p_heatmap`, `e6_exploit_recovery`, `e9_lazy_share_vs_h`, `e12_pareto`, `tree_design`), kept here so that the paper compiles on its own.
- Code release cited by the preprint: v1.0.1, [10.5281/zenodo.24768320](https://doi.org/10.5281/zenodo.24768320). Every number in the paper comes from the CSV files in `../results/` (or `../docs/REPORT.md`).

## Build

```
xelatex Nazemi_Proof-of-Colony_preprint_v1_0.tex
xelatex Nazemi_Proof-of-Colony_preprint_v1_0.tex   # second pass for references
```

Requires XeLaTeX with the packages `fontspec`, `booktabs`, `hyperref`, `titlesec`, `enumitem`, and the fonts Bitstream Charter and DejaVu Sans Mono (change the `\setmainfont` / `\setmonofont` lines in the `.tex` to use other fonts). The preprint was written with AI assistance (Claude, Anthropic); the disclosure is in the last section of the paper.
