# Project A — Mathematical & Forensic Audit of Pérignon et al. (2024)

**Status:** Exploratory / Audit Report — core headline counts and patching text cross-checked via open-access *RFS* PDF search snippets; **full-document verification of Tables 3, 5, and 6, exit-survey cells, Internet Appendix C, and OSF execution reports (`https://osf.io/7zpgx/`) remains incomplete** (see [`INDEPENDENT_VERIFICATION_PROTOCOL.md`](INDEPENDENT_VERIFICATION_PROTOCOL.md)).

## Distinct Research Question (RQ-A)
> *Are the aggregate test counts, execution-and-patching funnel decompositions, overconfidence statistics, econometric regression interpretations, and cross-study data-access denominators reported in Pérignon et al. (2024) (and summarized in the prior draft) mathematically self-consistent, uniquely identified from published aggregates, and properly interpreted?*

## Reconciling the *RFS* Headline (`52.0%`) vs. Our Derived Untouched Baseline (`40.4%`)
```text
524/1,008 (52.0%) = 407 untouched (40.4%) + 117 verifier-patched (11.6%)
```
- **`524/1,008 (51.98% ≈ 52.0%)`** is the published *RFS* headline (`RRR`, Score `100`), **including** the `117` cases where the cascad verifier modified/patched code to make it run (from the `273`-result initial-issue subsample, `171` fixed → `117` exact `Score 100` + `54` partial `Scores 25–75`).
- **`407/1,008 (40.38% ≈ 40.4%)` is a *derived* figure — NOT the *RFS* headline result** — obtained via `524 − 117 = 407` (conditional on the published nesting that the `117` fixed fully reproducible results are a subset of the `524` `RRR` results).

## Evidence Base (Strictly Separate from Project B)
- Published aggregate statistics from Pérignon et al. (2024), *The Review of Financial Studies*, 37(11), 3558–3593 (`doi:10.1093/rfs/hhae029`).
- Official `#fincap` data specification and FAQs (`https://fincap.academy/data_analysis.html`).
- **Explicitly excluded from evidence base:** Our synthetic SX5E dataset and 50-pipeline experiment (`Project B`). No synthetic pipeline score is used to estimate prevalence in `#fincap`.

## Key Artifacts
- Script: [`src/audit_1008_statistics.py`](../src/audit_1008_statistics.py)
- Outputs: [`results/statistical_audit_1008.json`](../results/statistical_audit_1008.json), [`logs/statistical_audit_1008.log`](../logs/statistical_audit_1008.log)
- Verification Checklist: [`docs/INDEPENDENT_VERIFICATION_PROTOCOL.md`](INDEPENDENT_VERIFICATION_PROTOCOL.md)
- Figure: [`figures/fig1_reconciliation_overconfidence.png`](../figures/fig1_reconciliation_overconfidence.png)

## Summary of Verified Snippets vs. Open Verification Items & Methodological Judgements
- **Verified verbatim via open-access *RFS* PDF search snippets (`repository.ubn.ru.nl/.../312444.pdf`, `felixholzmeister.com/.../perignon_etal_2024.pdf`):** `"In 52% of the cases..."` / `52.0%` (`524`), score frequencies `"11.3%, 2.5%, and 5.2%"` (uniquely pinning `114`, `25`, `52`, leaving `293`), verifier code modification `"17.0% of the results"` (`171`), `"273 ... fixed for 171 results (62.6%) ... 117 of these cases (68.4%) eventually turned out to be fully reproducible; 54..."`, and top-5 languages (`Stata 29.2%`, `Python 29.2%`, `R 28.6%`, `SAS 22.0%`, `MATLAB 11.9%`).
- **Deterministic arithmetic checks (conditional on input counts):** Core funnel arithmetic (`407/1,008 = 40.4%` derived untouched exact; `+11.6 pp` manual-patching subsidy; `137/544 = 25.2%` crash-free silent drift), mean (`62.996`), sample SD (`44.2975`), conditional mean (`88.811`), 14 software language counts (`221` mentions, mean `1.3155`), and McNemar inversion (`c = 12`, `χ² = 52.1277`, Hasselblad–Hedges OR-based `d = 1.060`, Clopper–Pearson 95% CI `[0.723, 1.446]`).
- **Still incomplete (direct full-PDF download blocked in sandbox; attached PDF is an earlier draft):**
  - Full-document verification of **Tables 3, 5, and 6** regression estimates, standard errors, and sample sizes (`n = 906`, 151 teams).
  - Direct verification of **exit-survey cells** (`b = 82`, `d = 37`, `c = 12`, `χ² = 52.128`, `d = 1.060`).
  - Direct inspection of **Internet Appendix C** and the 168 **OSF execution reports** (`https://osf.io/7zpgx/`).
- **Methodological judgements requiring human scrutiny:**
  - From rounded headline moments alone (`mean = 63.0`, `SD = 44.3`, `52.0%`, `11.3%`, `7.6%`, `29.1%`), `8` integer vectors fit; the published snippet shares `"11.3%, 2.5%, and 5.2%"` resolve `(n50=25, n25=52)` once checked in Table 2 directly.
  - Naive χ² (`p = 0.0992`) ignores team-level clustering across 168 teams (`6` tests/team).
  - Models 3–4 (`n = 906`, 151 teams) drop 17 teams (`10.1%`) with unobserved CPU time.
  - Software adoption is observational, multi-label, and has an insignificant joint 5-language Wald test (`p = 0.156–0.166`).
  - Herbert et al. (2023/2024) `122/274 = 44.5%` excluded *AEJ: Applied Economics* papers combine confidential, *no*, and *incomplete* data—not purely NDA licensing walls.
  - Scenario-based counterfactual recovery ranges (`74.8%–85.0%` data-accessible; `41.5%–60.4%` unconditional) are **theoretical sensitivity projections**, not empirical findings.
