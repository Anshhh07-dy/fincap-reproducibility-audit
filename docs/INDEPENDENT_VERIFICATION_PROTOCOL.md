# Independent Researcher Verification Protocol

**Purpose:** Enable a qualified independent researcher—with **zero reliance** on this repository's prose or AI-assisted scripts—to audit every source extraction, mathematical assumption, and interpretive judgement in **Project A (Mathematical Audit of Pérignon et al., 2024)**.

---

## 1. Strict Separation: Deterministic Calculations vs. Methodological Judgements

| Item | Type | Audit Status | What Requires Human Verification |
|---|---|---|---|
| `168 × 6 = 1,008` test count | Deterministic arithmetic | Exact | Confirm exact sample size in Pérignon et al. (2024) main text & Table 1 |
| Mean `62.996` / SD `44.2975` / cond. mean `88.811` given vector `(524, 114, 25, 52, 293)` | Deterministic arithmetic | Exact | Confirm whether published paper reports `44.3` (sample `ddof=1` vs. population `ddof=0`; both round to `44.3`) |
| **Non-uniqueness of `(n50=25, n25=52)`** | **Identification / source extraction** | **UNRESOLVED WITHOUT RAW TABLE** | **Critical:** Eight integer vectors match rounded headline shares (`52.0%`, `11.3%`, `7.6%`, `29.1%`), mean `63.0`, and SD `44.3`. An independent researcher must inspect Pérignon et al. (2024) Table 2 / Figure 2 / exact decimal shares to verify whether `(n50=25, n25=52)` is explicitly printed or inferred. |
| `544 = 715 − 171`, `464 = 1,008 − 544`, `407 = 524 − 117`, `137 = 544 − 407` | Deterministic arithmetic (conditional on independence of published totals) | Exact arithmetic; **requires source check** | Verify from full text of Pérignon et al. (2024) that `171` patched runs are strictly a subset of `715` generated outputs AND that `117` patched Score-100 runs are strictly counted inside the `524` total Score-100 outcomes. Check whether any single test belongs to overlapping categories! |
| Smooth (`407/544`) vs. patched (`117/171`) `χ² = 2.7179, p = 0.0992` | Statistical test choice | **Methodological judgement** | Uncorrected Pearson χ² gives `p = 0.0992`; Yates continuity-corrected gives `p = 0.1213`; Fisher exact gives `p = 0.1128`. Furthermore, **tests are clustered within 168 teams (`6` tests per team)**—so naive independence-based χ²/Fisher tests understate standard errors and *overstate* precision. An independent researcher should test sensitivity under team-level clustering! |
| `c = 12` recovered from McNemar `χ² = 52.128` (`b = 82`) | Algebraic inversion | Exact (conditional on uncorrected McNemar) | Verify whether Pérignon et al. (2024) (or the prior draft) report uncorrected `(b − c)²/(b + c)` or continuity-corrected `(|b − c| − 1)²/(b + c)`. Under continuity correction, `χ² = 50.6489` for `c = 12` (does *not* equal `52.128`). Also verify `b = 82`, `d = 37`, and `n = 166` directly in the published exit-survey table. |
| `Cohen's d = 1.060, 95% CI [0.723, 1.446]` | Effect-size definition | **Methodological judgement** | Exactly matches Hasselblad–Hedges OR conversion `ln(82/12)·√3/π = 1.0596` with Clopper–Pearson exact CI `[0.723, 1.446]`. Paired `d_z = 0.675`, pooled binary `d = 0.927`, and arcsine `h = 0.871` are substantively smaller. Reporting must justify why an OR-converted `d` is used on paired survey data. |
| `n = 906` (`151` teams) in Models 3–4 | Regression specification | **Methodological judgement** | 17 teams (`102` tests, `10.1%`) with unobserved CPU time are dropped. Verify from Pérignon et al. (2024) Table 7 / regression footnotes the exact exclusion rule and assess selection/collider bias. |
| Software language contrasts (SAS vs. Stata/R; Python `+1.4 pp`) | Regression interpretation | **Methodological judgement** | Verify exact omitted/multi-label coding (`221` uses across `168` teams). Omnibus 5-language Wald test is insignificant (`p = 0.156–0.166`), and software choice is non-randomized—pairwise contrasts are descriptive associations, not causal language effects. |
| `122/274 (44.5%)` in Herbert et al. (2023/2024) | Source extraction / denominator classification | **Corrected in v2.0** | Confirm directly in Herbert et al. (2023/2024) how many of the `122` excluded *AEJ: Applied Economics* papers are strictly NDA/confidential vs. missing/no data vs. incomplete data. |
| `~68%` (`30.5% + 37%`) in Fišar et al. (2024) | Source extraction / outcome pooling | **Requires source check** | Confirm directly in Fišar et al. (2024) whether `68%` pools *fully* + *largely* reproduced, and confirm exact `29.0%` restricted-data denominator. |
| Counterfactual strata recovery (`60%–85%`, `20%–40%`, `50%–70%`) | Expert judgement / scenario modeling | **NOT empirically verified** | Treat strictly as illustrative sensitivity scenarios. In particular, verify whether applying `50%–70%` to all `293` Score-0 tests (including `191` non-patchable structural blockers) is defensible or should be bounded to the `102` code-issue Score-0 tests only. |

---

## 2. Source-Extraction Checklist for an Independent Human Auditor

An external verifier should obtain the **full primary texts** (not secondary snippets or AI summaries) and check each cell below:

1. **Pérignon et al. (2024), *The Review of Financial Studies*, 37(11), 3558–3593 (`doi:10.1093/rfs/hhae029`):**
   - [ ] Exact counts/percentages in **Tables 1–3** for `RRR`, `RR`, `R`, `D`, `DD` (especially `R = 25` vs. `D = 52`).
   - [ ] Exact wording and denominator for the `171` patched runs, `273` code-issue subsample, `117` patched exact matches, `102` unfixable code issues, and `18` sign/significance reversals.
   - [ ] Exact wording of the `#fincap` exit-survey table (`n = 166`, `82` overconfident, `37` accurately pessimistic, perceived difficulty `94.6% / 5.4% / 0.0%`).
   - [ ] Exact coefficients, standard errors, reference categories, and sample sizes in **Models 1–4** (confirming Python's estimate and why 17 teams are dropped in Models 3–4).
   - [ ] **Internet Appendix C (Table C1)** 20-category error typology and **external-validity audit** (`818` items, `32` papers, Round 1 vs. Round 2).
   - [ ] Check whether the **pre-analysis plan** (`osf.io/bn7wx/`) vs. published binary logit affects substantive conclusions.
2. **Official `#fincap` Specification (`https://fincap.academy/data_analysis.html`):**
   - [x] Verified directly in this session: `BUY_SELL` prose vs. `BUY_SELL_ID` header, asymmetric leading spaces (`AGGRESSOR_FLAG;ACCOUNT_ROLE; EXEC_TYPE_ID`), 10 ms granularity, Nov 29, 2018 timestamp switch (FAQ #7), Nov 2009 `AGGRESSOR_FLAG` break, external-data ban (FAQ #2).
3. **Menkveld et al. (2024), *The Journal of Finance* (Companion `#fincap` paper):**
   - [ ] Confirm exact specification of the `25.0%` reduction in Nonstandard Errors per 1-SD increase in computational reproducibility.
4. **2024–2026 External / Working Papers (metadata verified for `arXiv:2611.25184` only; others NOT retrieved in full text in this audit):**
   - [ ] Retrieve and verify primary PDFs before citing any specific number from: Schwartz, Andrews & Shapiro (2026, NBER w35782); King et al. (2026, arXiv:2611.09214); Pérignon, Scheuch & Vilhuber et al. (2026, arXiv:2607.24372); Gao & Xiao (2026, arXiv:2611.25184, *An AI-Powered Multiverse Analysis of Empirical Finance Research: Evidence from Reused Natural Experiments* — previously misattributed to "Yu"); Miske et al. (2026, *Nature*); IZA DP 17645 (2025); Reiss et al. (2026, *Nature Human Behaviour*); Vilhuber (2025, *HDSR*); Colliard, Hurlin & Pérignon (2023/2024).

---

## 3. Recommended Sensitivity Re-Analyses for Project A

1. **Cluster-robust inference:** Replace the naive Pearson χ² comparing smooth (`407/544`) vs. patched (`117/171`) runs with a **team-clustered** variance estimate (since `168` teams contribute `6` correlated outcomes each, intra-cluster correlation `φ = 0.545–0.780` dramatically inflates standard errors!).
2. **Bounding Score-0 recovery scenarios:** Compute counterfactual ceilings under three distinct assumptions—*(a) conservative* (`0%` mechanical recovery on the `191` non-patchable blockers), *(b) moderate*, and *(c) prior-draft upper bound* (`50%–70%` across all `293` Score-0 tests).
3. **Bounds over all 8 compatible score vectors:** Confirm whether overall mean, SD, conditional mean, and downstream proportions change across the 8 integer vectors consistent with rounded published moments.
