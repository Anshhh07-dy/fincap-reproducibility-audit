# Project A — Mathematical & Forensic Audit of Pérignon et al. (2024)

**Status:** Exploratory / Audit Report (awaiting independent human verification of primary source tables and Internet Appendix C — see [`INDEPENDENT_VERIFICATION_PROTOCOL.md`](INDEPENDENT_VERIFICATION_PROTOCOL.md)).

## Distinct Research Question (RQ-A)
> *Are the aggregate test counts, execution-and-patching funnel decompositions, overconfidence statistics, econometric regression interpretations, and cross-study data-access denominators reported in Pérignon et al. (2024) (and summarized in the prior draft) mathematically self-consistent, uniquely identified from published aggregates, and properly interpreted?*

## Evidence Base (Strictly Separate from Project B)
- Published aggregate statistics from Pérignon et al. (2024), *The Review of Financial Studies*, 37(11), 3558–3593 (`doi:10.1093/rfs/hhae029`).
- Official `#fincap` data specification and FAQs (`https://fincap.academy/data_analysis.html`).
- **Explicitly excluded from evidence base:** Our synthetic SX5E dataset and 50-pipeline experiment (`Project B`). No synthetic pipeline score is used to estimate prevalence in `#fincap`.

## Key Artifacts
- Script: [`src/audit_1008_statistics.py`](../src/audit_1008_statistics.py)
- Outputs: [`results/statistical_audit_1008.json`](../results/statistical_audit_1008.json), [`logs/statistical_audit_1008.log`](../logs/statistical_audit_1008.log)
- Verification Checklist: [`docs/INDEPENDENT_VERIFICATION_PROTOCOL.md`](INDEPENDENT_VERIFICATION_PROTOCOL.md)
- Figure: [`figures/fig1_reconciliation_overconfidence.png`](../figures/fig1_reconciliation_overconfidence.png)

## Summary of Findings vs. Open Methodological Judgements
- **Deterministic checks:** Core funnel arithmetic (`407/1,008 = 40.4%` untouched exact; `+11.6 pp` manual-patching subsidy; `137/544 = 25.2%` crash-free silent drift), mean (`62.996`), sample SD (`44.2975`), conditional mean (`88.811`), 14 software language counts (`221` mentions, mean `1.3155`), and McNemar inversion (`c = 12`, `χ² = 52.1277`, Hasselblad–Hedges OR-based `d = 1.060`, Clopper–Pearson 95% CI `[0.723, 1.446]`) all verify arithmetically.
- **Identification & source-extraction gaps requiring human audit:**
  - `8` integer vectors satisfy the rounded headline moments alone; `(n50=25, n25=52)` requires direct confirmation from Table 2 / Figure 2 of the published paper.
  - Naive χ² (`p = 0.0992`) ignores team-level clustering across 168 teams (`6` tests/team).
  - Models 3–4 (`n = 906`, 151 teams) drop 17 teams (`10.1%`) with unobserved CPU time.
  - Software adoption is observational, multi-label, and has an insignificant joint 5-language Wald test (`p = 0.156–0.166`).
  - Herbert et al. (2023/2024) `122/274 = 44.5%` excluded *AEJ: Applied Economics* papers combine confidential, *no*, and *incomplete* data—not purely NDA licensing walls.
  - Scenario-based counterfactual recovery ranges (`74.8%–85.0%` data-accessible; `41.5%–60.4%` unconditional) are **theoretical sensitivity projections**, not empirical findings.
