# Where Workflow Engineering Stops: Separating a Mathematical Audit of Pérignon et al. (2024) from an Exploratory Reproducibility-Engineering Benchmark

**Version 2.1 (Reframed Manuscript — Two Distinct Projects, Independent Audit Checklist & Preregistered Next Phase)**
**Audit Date:** December 27, 2026 | **Environment:** Python 3.12.16, NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, PyArrow 27.0.0

> **Two Distinct Research Projects — Strictly Separated Evidence Bases:** This document deliberately separates two complementary but methodologically distinct projects that prior drafts blurred together:
>
> - **Project A (Mathematical & Forensic Audit — `docs/PROJECT_A_MATHEMATICAL_AUDIT.md`):** Evaluates internal arithmetic consistency, identification limits, and regression interpretations of Pérignon et al. (2024), *The Review of Financial Studies*, 37(11), 3558–3595. All *deterministic calculations* are separated from *interpretations requiring methodological judgement* and paired with an external audit checklist (`docs/INDEPENDENT_VERIFICATION_PROTOCOL.md`).
> - **Project B (Exploratory Engineering Benchmark — `docs/PROJECT_B_REPRODUCIBILITY_ENGINEERING.md`):** Investigates *which classes of computational failure* conventional workflow engineering (L1–L3) resolves inside a schema-matched synthetic SX5E benchmark (`192,000` rows, `50` pipelines, `250` runs). **Status: Retrospective / Exploratory (NOT preregistered).** A formal, SHA-256-sealed **Preregistration v1.0** (`preregistration/PREREGISTRATION_v1.0.md`) governs the *next* confirmatory, blinded, multi-fault experiment (not yet executed).
> - **Part III (Theoretical Projections & External Literature):** Scenario-based sensitivity projections strictly quarantined from empirical measurements.

---

## Abstract

Conventional reproducibility advice often treats non-reproducibility as a single engineering problem solvable by better scripts, lockfiles, and containers. Combining two distinct lines of evidence—**(Project A)** a 47-check mathematical audit of *Computational Reproducibility in Finance: Evidence from 1,000 Tests* (Pérignon et al., 2024, *The Review of Financial Studies*) and **(Project B)** an **exploratory** 50-pipeline controlled benchmark (`T01`–`T50`, `250` runs) on a byte-for-byte schema-matched synthetic EuroStoxx 50 (SX5E) dataset—supports a sharper, more defensible thesis: **conventional workflow engineering (Layers L1–L3) reliably eliminates accidental mechanical failures, while semantic coding errors and data-access restrictions remain fundamentally untouched and require qualitatively different interventions.**

In **Project A**, reconciling Pérignon et al.'s (2024) published aggregates confirms arithmetically that **40.4% (407 of 1,008)** reproduced exactly prior to manual verifier intervention, with **+11.6 percentage points (117 tests)** rescued via patching and **25.2% (137 of 544)** of initially crash-free runs silently diverging; overconfidence test `χ² = 52.128` uniquely recovers `c = 12` (`d_OR = 1.060`, exact Clopper–Pearson 95% CI `[0.723, 1.446]`). Crucially, we flag identification and judgement limits requiring independent human verification—most notably that **8 integer vectors** satisfy the rounded headline moments alone, naive χ² tests ignore team-level clustering, Models 3–4 (`n = 906`) condition on runnable code, software contrasts are observational and multi-label, and *AEJ: Applied Economics*' `44.5%` exclusion rate mixes confidential, missing, and incomplete data.

In **Project B (exploratory, non-preregistered pilot)**, layered mechanical workflow engineering (L1–L3: parameterized DAGs, pinned environments/deterministic execution, schema contracts, and partitioned typed columnar streaming) resolved **100%** of injected mechanical failures—documentation (`10/10`), software/version (`9/9`), compute/memory (`7/7`), and schema/whitespace (`6/6`)—lifting exact-match rates from `8.3%` to `75.0%` on the original 12 pipelines (`1/12 → 9/12`) and `12.0%` to `76.0%` across all 50 pipelines (`6/50 → 38/50`), while cutting peak Python traced RAM by `88.5%–99.2%` and latency by `4.7×–55.2×` (`0.00e+00` drift). **Crucially, the central finding is where L1–L3 stops—not an oracle post-L4 percentage:** all **9 injected semantic coding bugs** (`T09`, `T11`, `T44`–`T50`) execute cleanly with `exit_code = 0` inside L1–L3 (*making buggy code reproducibly buggy*), and all **3 proprietary/external-data blockers** (`T12`, `T42`, `T43`) remain unresolvable by software engineering alone. A **non-oracle, blinded, multi-fault confirmatory experiment** is now preregistered (`preregistration/PREREGISTRATION_v1.0.md`) prior to execution.

---

## Revision Log (v2.0 → v2.1)

1. **Reframed core contribution (stopped leading with `94%`):** Replaced the headline emphasis on the oracle-L4 ceiling (`47/50 = 94.0%`, which is tautological by construction once injected semantic bugs are patched with the gold-standard estimator) with the defensible mechanism boundary: *mechanical workflow engineering resolves accidental fragility, whereas semantic errors require adversarial review/testing and data-access walls require institutional/enclave/cryptographic mechanisms.*
2. **Separated Project A and Project B:** Created standalone charters (`docs/PROJECT_A_MATHEMATICAL_AUDIT.md`, `docs/PROJECT_B_REPRODUCIBILITY_ENGINEERING.md`) with distinct research questions, evidence bases, and non-conflated claims.
3. **Separated deterministic calculations from methodological judgements:** Added explicit classification plus an external human-auditor checklist (`docs/INDEPENDENT_VERIFICATION_PROTOCOL.md`) covering source extraction, score-vector non-uniqueness, team-level clustering, effect-size definitions, and regression selection.
4. **Added formal Preregistration v1.0 (unexecuted):** Marked the completed 50-pipeline run (`eda35d6`) as **exploratory/pilot** and froze a SHA-256-hashed preregistration (`preregistration/PREREGISTRATION_v1.0.md`) defining blinded semantic review, multi-fault interactions, OS RSS + `tracemalloc` dual memory measurement, Cochran's Q / Holm–Bonferroni McNemar testing, and prevalence-reweighted Monte Carlo sensitivity prior to running the next experiment.
5. **Prior v2.0 fixes retained:** Cleaned all leaked markup (`[span_*]`, `visual_element_1`, raw LaTeX), fixed `pandas 3.1.2` `datetime64[us]` silent unit break, added Hive-partitioned Parquet benchmarks, Limitations, and AI Assistance Disclosure.

---

## Project A: Mathematical & Forensic Audit of Pérignon et al. (2024)

**Research Question A (RQ-A):** *Are the published aggregate statistics, execution/patching funnel counts, overconfidence tests, econometric interpretations, and external denominators in Pérignon et al. (2024) internally consistent, uniquely identified, and properly interpreted?*

All calculations below are reproduced by [`src/audit_1008_statistics.py`](../src/audit_1008_statistics.py) (`47` programmatic checks; outputs in `results/statistical_audit_1008.json` and `logs/statistical_audit_1008.log`). **Human verification note:** An independent researcher should audit all source extractions and methodological assumptions directly against the primary PDF and Internet Appendix C using [`docs/INDEPENDENT_VERIFICATION_PROTOCOL.md`](../docs/INDEPENDENT_VERIFICATION_PROTOCOL.md).

### 1.1 Data Provenance and Directly Verified `#fincap` Schema Hazards

Direct inspection of the official `#fincap` specification (`https://fincap.academy/data_analysis.html`) verifies all four raw ingestion hazards plus one critical rule affecting external-data pipelines:

- **Prose vs. Header Column Mismatch:** The prose codebook describes `BUY_SELL`, whereas the published December 2018 sample header prints `BUY_SELL_ID`.
- **Asymmetric Delimiter Whitespace:** Every data row inserts a leading space after each semicolon (`2018-12-03 08:00:06.400; 201812; S; 2; 3229; N; A; F`), and every header column *except* `ACCOUNT_ROLE` carries a leading space (`AGGRESSOR_FLAG;ACCOUNT_ROLE; EXEC_TYPE_ID`).
- **10 ms Timestamp Truncation & Regime Break:** `DATETIME` records tens of milliseconds (final digit always `0`); matching buyer/seller legs can diverge by milliseconds due to matching-engine vs. clearing-house timestamping (switched on **November 29, 2018**, per `#fincap` FAQ #7).
- **`AGGRESSOR_FLAG` Structural Break:** Recorded starting **November 2009**; pre-break observations are blank.
- **External Data Prohibition (`#fincap` FAQ #2):** Teams were explicitly prohibited from adding external datasets (e.g., daily settlement prices). Thus, pipeline `T12` (Bloomberg settlement file) violates both licensing boundaries *and* study rules.

### 1.2 Exact Reconciliation of the 1,008 Empirical Tests

Across `168 × 6 = 1,008` tests, the reconstructed integer score vector `(Score 100: 524, Score 75: 114, Score 50: 25, Score 25: 52, Score 0: 293)` reproduces every reported aggregate moment:

| Metric | Prior Manuscript | Independently Computed | Status / Audit Note |
|---|---:|---:|---|
| Total tests (`168 × 6`) | 1,008 | 1,008 | **Verified** |
| RRR (Score 100) | 524 (51.98% / 52.0%) | 524 (51.9841%) | **Verified** |
| RR (Score 75, ≤10% diff) | 114 (11.31%) | 114 (11.3095%) | **Verified** |
| R (Score 50, one >10% diff) | 25 (2.48%) | 25 (2.4802%) | **Verified** (see uniqueness caveat below) |
| D (Score 25, several >10% diffs) | 52 (5.16%) | 52 (5.1587%) | **Verified** (see uniqueness caveat below) |
| DD (Score 0, no output) | 293 (29.07% / 29.1%) | 293 (29.0675%) | **Verified** |
| Generated output (Score > 0) | 715 (70.93%) | 715 (70.9325%) | **Verified** |
| Partial discrepancy (Scores 25–75) | 191 (18.9%) | 191 (18.9484%) | **Verified** (`11.3% + 7.6% = 18.9%`) |
| Overall mean score | 63.0 (62.996) | 62.996032 | **Verified** (`63,500 / 1,008`) |
| Overall sample SD (`ddof=1`) | 44.3 (44.298) | 44.297473 (pop: 44.275495) | **Verified** (note: `44.298` is a `0.0005` rounding slip) |
| Overall median score | 100.0 | 100.0 | **Verified** (`524 / 1,008 > 0.50`) |
| Conditional mean (Score > 0) | 88.8 (88.811) | 88.811189 (SD: 21.7169) | **Verified** (`63,500 / 715`) |
| Patched recovery (of 273 code issues) | 171 (16.96% / 62.6%) | 171 / 1,008 = 16.9643%; 171 / 273 = 62.6374% | **Verified** |
| Smooth initial runs | 544 (53.97% vs 53.9%) | 544 / 1,008 = 53.9683% | **Verified** (`0.07 pp` from subtracting rounded `70.9% - 17.0%`) |
| Initial execution failures | 464 (46.03% vs 46.1%) | 464 / 1,008 = 46.0317% | **Verified** (`0.07 pp` rounding artifact) |
| Untouched exact matches | 407 (40.4%) | 407 / 1,008 = 40.3770% | **Verified** (`524 - 117 = 407`) |
| Manual patching headline subsidy | +11.6 pp | +11.6071 pp | **Verified** (`117 / 1,008`) |
| Silent drift in crash-free runs | 137 (25.2% of 544) | 137 / 544 = 25.1838% (13.5913% of all) | **Verified** |
| Smooth vs. patched exact-match χ² | `χ² = 2.718, p = 0.0992` | Pearson (no Yates): `χ² = 2.7179, p = 0.0992`; Yates: `2.4011, p = 0.1213`; Fisher: `p = 0.1128` | **Verified** (uncorrected Pearson) |
| 18 sign/significance reversals | 9.4% / 2.5% / 1.8% | `18/191 = 9.42%`, `18/715 = 2.52%`, `18/1008 = 1.79%` | **Verified** |
| Score-0 split (code vs. structural) | 102 (34.8%) / 191 (65.2%) | `102/293 = 34.81%` / `191/293 = 65.19%` | **Verified** |
| Software languages (14 total) | Sum = 221, mean = 1.32 | Sum = 221, mean = 1.3155, 0 mismatches | **Verified** |

**Flagged Uniqueness Correction (Check #24):** The prior draft asserted that the aggregate headline numbers map to a *unique* integer vector `(524, 114, 25, 52, 293)`. Our exhaustive grid search demonstrates that **8 integer vectors** simultaneously match the rounded headline shares (`52.0%`, `11.3%`, `7.6%`, `29.1%`), mean `63.0`, and SD `44.3` (e.g., `(524, 113, 26, 52, 293)` gives mean `62.971`, SD `44.298`). The specific split `(n50 = 25, n25 = 52)` is uniquely identified *only* when the separate R (`2.5%`) and D (`5.2%`) shares from the source paper are enforced.

### 1.3 Overconfidence Survey & Formula Disambiguation (`n = 166` Teams)

Across the 166 teams responding to the exit survey (2 non-respondents), `119 (71.69%)` failed to reproduce perfectly across all six questions and `47 (28.31%)` succeeded study-wide. Among the 119 non-reproducible teams, `82 (68.91%; 49.40% of 166)` expected exact reproducibility (`b = 82`) while `37 (31.09%; 22.29% of 166)` anticipated discrepancies (`d = 37`). Solving McNemar's uncorrected statistic `(b − c)² / (b + c) = 52.128` uniquely recovers **`c = 12` (7.23%)** (`χ² = 52.1277, p = 5.20 × 10⁻¹³`; exact binomial `p = 5.62 × 10⁻¹⁴`; continuity-corrected `χ² = 50.6489`), leaving **`a = 35` (21.08%)** accurately confident teams.

**Important Effect-Size Formula Disclosure (Checks #28–29):** The prior draft printed `Cohen's d = 1.060, 95% CI [0.723, 1.446]` without stating the formula. Our recalculation proves this **exact** value comes from the **Hasselblad–Hedges log-odds conversion of the McNemar odds ratio**:

`OR = b / c = 82 / 12 = 6.8333`  
`d_OR = ln(OR) × √3 / π = 1.0596 → 1.060`  
Exact **Clopper–Pearson** 95% CI on `p = 82 / 94` transformed via `(√3 / π) × ln(p / (1 − p))`: **`[0.723, 1.446]`** *(exact to three decimals; Woolf Wald CI is `[0.726, 1.394]`)*.

By comparison, conventional paired/binary effect sizes on the same `2×2` table are smaller: paired standardized mean difference `d_z = 0.675`, pooled binary Cohen's `d = 0.927`, and arcsine Cohen's `h = 0.871`. Future reporting should state the `d_OR` formula explicitly to avoid confusion.

![Figure 1: Forensic Reconciliation and Overconfidence Matrix](../figures/fig1_reconciliation_overconfidence.png)

*Figure 1. (A) Forensic reconciliation of the 1,008 empirical tests in Pérignon et al. (2024), distinguishing the 52.0% post-patch headline from the 40.4% untouched exact-match baseline and the 137 crash-free silent drifts. (B) Recovered 2×2 researcher overconfidence matrix across the 166 exit-survey respondents.*

### 1.4 Econometric Regression Interpretation Audit

Re-checking the interpretation of Pérignon et al.'s (2024) Models 1–4 highlights three essential caveats that must accompany any substantive claim:

1. **Sample Selection in Models 3–4 (`n = 906`, 151 teams):** Exactly `17 teams (102 tests, 10.1% of the sample)` whose code failed too quickly to record CPU time are dropped from Models 3–4. Because observability of CPU time is itself downstream of initial code executability, codetermined regression coefficients (`-23.5 pp` tail penalty, `-4.5 pp` code complexity, `+4.6 pp` README quality, `+1.9 pp` peer rating) should be interpreted as *conditional on runnable code* rather than unconditional causal effects.
2. **Non-Causal, Multi-Label Software Contrasts:** Software adoption is observational (not randomized), and the omnibus 5-language Wald test is statistically insignificant (`χ²(5) = 7.828–8.003, p = 0.156–0.166`). Moreover, because teams use multiple languages simultaneously (`221` mentions across `168` teams, mean `1.3155`), each language dummy captures the marginal contrast vs. *not using that language*—not vs. a single omitted reference category. Pairwise SAS contrasts (`vs. Stata p = 0.011/0.010; vs. R p = 0.056/0.031`) cannot be read as pure software-architecture effects independently of institutional/user selection.
3. **Omitted Table Entry & Denominator Clarification:** Python's `+1.4 pp (p = 0.88)` appears in prose in the prior draft without appearing in the summary Models 1–2 table. In external literature comparisons, **Herbert et al. (2023/2024)** excluded `122 of 274 (44.53%)` *AEJ: Applied Economics* papers due to **confidential data, *no* data, and *incomplete* data combined**—so equating `44.5%` purely with "proprietary licensing barriers" overstates the NDA share. Similarly, in **Fišar et al. (2024)** (*Management Science*), `~68%` (`30.5% + 37% = 67.5%`, `n = 419`) combines *fully* and *largely* reproduced articles (full reproduction alone is `30.5%` overall and `24%` in the 124-paper finance subsample).

---

## Project B: Exploratory Reproducibility-Engineering Benchmark (50-Pipeline Pilot)

**Research Question B (RQ-B):** *Within a controlled, schema-matched synthetic microstructure benchmark, which classes of computational failure are resolved by conventional layered workflow engineering (L1–L3), and which classes resist mechanical engineering entirely—requiring fundamentally different interventions?*

**Status Notice:** The 50-pipeline run below (`T01`–`T50`, `250` runs, commit `eda35d6`) is **retrospective and exploratory** (not preregistered). Its results inform our formal **confirmatory Preregistration v1.0** (`preregistration/PREREGISTRATION_v1.0.md`, unexecuted). All measurements are produced by `python3 run_all.py` (7 DAG stages, `7/7 pytest` passing); full execution logs reside in `logs/experiment_execution.log` and `logs/storage_benchmark.log`.

### 2.1 Synthetic Benchmark Dataset & Gold-Standard Reference Estimates

`src/generate_synthetic_sx5e.py` generates **12 annual December files (`SX5E_200712.csv.gz`–`SX5E_201812.csv.gz`)**, totaling **192,000 trade-leg rows** (8,000 matched trades / 16,000 legs per year, master seed `20241101`). Byte-for-byte schema fidelity is asserted automatically by `pytest`:

- Exact raw header: `DATETIME; EXPIRATION; BUY_SELL_ID; TRADE_SIZE; MATCH_PRICE; AGGRESSOR_FLAG;ACCOUNT_ROLE; EXEC_TYPE_ID`
- Exact 2018-12 sample row: `2018-12-03 08:00:39.400; 201812; B; 5; 3185.1; Y; A; F`
- 10 ms granularity (`ts_ms % 10 == 0`), 20% burst-matching ties, 25% 10 ms buyer–seller offsets, EUR 10 contract multiplier, blank `AGGRESSOR_FLAG` in `2007–2008` and `Y/N` from `2009-12` onward.

*(Note: Because the prior manuscript's synthetic generator code was not attached, our independent generator uses its own documented seed and DGP. All 50 pipelines are scored strictly against the deterministic gold-standard reference estimates below, using a `≤ 10⁻⁶` relative tolerance on both β and SE for Score 100.)*

| Hypothesis | Operational Estimator (Annualized % Change) | Reference β (%/yr) | Reference SE | Reference t-stat |
|---|---|---:|---:|---:|
| **H1** | Daily 1-min return `1 - |AR(1)|`, buyer legs (OLS SE) | +1.9988 | 0.1179 | +16.95 |
| **H1_BOOT** | Same H1 estimator, 300-draw bootstrap SE (`seed=42`) | +1.9988 | 0.1397 | +14.31 |
| **H2** | 5-min forward realized spread (bps), aggressive trades (2009–2018) | -4.9876 | 0.3265 | -15.28 |
| **H3** | Agency (`A`) share of daily total contract volume (2007–2018) | +5.1592 | 0.2356 | +21.90 |
| **H4** | 5-min forward realized spread (bps), aggressive client orders (2009–2018) | -4.9980 | 0.4940 | -10.12 |
| **H5** | Client share with `AGGRESSOR_FLAG == 'Y'` (2009–2018) | +2.6629 | 0.1034 | +25.75 |
| **H6** | Daily client mark-to-EOD relative GTR (bps, EUR 10 mult., 2007–2018) | -19.8449 | 8.9261 | -2.22 |

### 2.2 Live Discovery: Silent `pandas 3.1.2` `datetime64[us]` Breaking Change

During the initial build of our rebuilt experiment harness under `pandas 3.1.2`, calling `pd.to_datetime(...).astype("int64") // 1_000_000` silently returned **seconds** instead of **milliseconds**, because pandas 3.x switched default parsed datetime precision from `datetime64[ns]` to `datetime64[us]`. Without crashing (`exit_code = 0`), clean controls for `H1`, `H2`, and `H4` (`T01`, `T13`, `T15`) silently collapsed to `beta = 0.0000, SE = 0.0000` (`Score 25`) at Layers L0–L2—yet jumped to `Score 100` at L3 when reading pre-typed `.npz` partitions. Explicit `.astype("datetime64[ns]")` normalization resolved the silent drift across both pandas 2.x and 3.x, providing a concrete, unplanned demonstration of why version lockfiles (`L2`) and schema-validated typed storage (`L3`) are indispensable in empirical finance.

### 2.3 Layered Remediation Results: Original 12, Extended 38, and All 50 Pipelines

We executed **50 distinct pipelines (`T01`–`T50`) across 5 layers (`L0`–`L4`, 250 total runs)**:

- **Original 12 (`T01`–`T12`):** Reproducing all 12 scenarios from the original manuscript (1 clean control + 11 defects).
- **Extended 38 (`T13`–`T50`):** 5 additional clean controls (one per remaining hypothesis `H2`–`H6`) + 33 additional empirically grounded defects across all five canonical failure classes (total composition: **6 clean controls, 10 incomplete documentation, 9 software/version & non-determinism, 7 compute/memory, 6 mechanical schema defects, 3 irreducible NDA/external-data blockers, and 9 semantic coding bugs**).

| Subset | Layer | Exact Match (Score 100) | Silent Drift (Exit 0, Score 25–75) | Crashes (Exit 1, Score 0) | Mean Score | SD Score | Median Time (ms) | Median Peak RAM (MB) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Original 12** | L0 (Frozen) | 1/12 (8.3%) | 4 | 7 | 22.9 | 34.5 | 23.2 | 0.902 |
| **Original 12** | L1 (DAG/Docs) | 4/12 (33.3%) | 4 | 4 | 47.9 | 44.5 | 191.8 | 1.201 |
| **Original 12** | L2 (Env/Sort) | 6/12 (50.0%) | 3 | 3 | 58.3 | 45.6 | 2255.9 | 1.579 |
| **Original 12** | L3 (Schema/Col) | 9/12 (75.0%) | 2 | 1 | 81.2 | 35.6 | 160.6 | 1.204 |
| **Original 12** | L4 (Oracle check*) | 11/12 (91.7%) | 0 | 1 | 91.7 | 28.9 | 161.8 | 1.204 |
| **Extended 38** | L0 (Frozen) | 5/38 (13.2%) | 15 | 18 | 30.3 | 37.3 | 139.4 | 1.136 |
| **Extended 38** | L1 (DAG/Docs) | 12/38 (31.6%) | 13 | 13 | 45.4 | 43.4 | 191.5 | 1.209 |
| **Extended 38** | L2 (Env/Sort) | 19/38 (50.0%) | 9 | 10 | 55.9 | 45.6 | 3339.2 | 1.950 |
| **Extended 38** | L3 (Schema/Col) | 29/38 (76.3%) | 7 | 2 | 80.9 | 35.1 | 168.9 | 1.207 |
| **Extended 38** | L4 (Oracle check*) | 36/38 (94.7%) | 0 | 2 | 94.7 | 22.6 | 169.1 | 1.204 |
| **All 50** | **L0 (Frozen)** | **6/50 (12.0%)** | **19** | **25** | **28.5** | **36.4** | **70.0** | **1.066** |
| **All 50** | **L1 (DAG/Docs)** | **16/50 (32.0%)** | **17** | **17** | **46.0** | **43.3** | **191.5** | **1.208** |
| **All 50** | **L2 (Env/Sort)** | **25/50 (50.0%)** | **12** | **13** | **56.5** | **45.1** | **3330.9** | **1.949** |
| **All 50** | **L3 (Schema/Col)** | **38/50 (76.0%)** | **9** | **3** | **81.0** | **34.8** | **168.6** | **1.206** |
| **All 50** | **L4 (Oracle check*)** | **47/50 (94.0%)** | **0** | **3** | **94.0** | **24.0** | **169.1** | **1.204** |

*\*Oracle-check note:* In this exploratory pilot, `L4` replaces known injected semantic bugs with the clean estimator. Consequently, the `47/50 (94.0%)` figure is **mechanically tautological by construction**—it is **not** a headline finding or a real-world reproducibility forecast. The substantive result is the **L3 boundary**: *mechanical engineering clears every mechanical fault class while leaving all 9 semantic bugs executing cleanly with `exit_code = 0` and all 3 data-access blockers crashing.* Testing realistic *blinded* semantic bug detection is deferred to **Preregistration v1.0** (`preregistration/PREREGISTRATION_v1.0.md`).

![Figure 2: Layered Remediation Across All 50 Pipelines](../figures/fig2_layered_remediation_50.png)

*Figure 2. (A) Exact-match rates (`Score 100`) across Layers L0–L4 for the original 12, extended 38, and combined 50 pipelines. The dashed red boundary separates mechanical workflow engineering (L1–L3) from semantic code repair (L4, oracle check in pilot). (B) Outcome decomposition across all 50 pipelines, showing that 9 semantic bugs persist cleanly with exit code `0` through L3 and 3 NDA/external-data blockers remain irreducible across all layers.*

**Defensible Core Takeaway (Failure-Class Boundary):**

- **What conventional workflow engineering (L1–L3) reliably resolves:** `100%` of injected documentation (`10/10`), software/version & non-determinism (`9/9`), compute/memory (`7/7`), and mechanical schema/whitespace (`6/6`) defects (`32/32` mechanical failures)—matching the original 12-pipeline pattern (`1/12 → 9/12`) and scaling cleanly to `50` pipelines (`6/50 → 38/50`).
- **What conventional workflow engineering *cannot* resolve:** **(a) Semantic coding bugs**—all **`9` (`T09`, `T11`, `T44`–`T50`)** pass L1–L3 with `exit_code = 0`, faithfully producing wrong numbers on every run (`4` reversing signs or significance: `T11`, `T48`, `T49`, `T50`; plus `T40` prior to L3 schema validation); and **(b) Data-access / licensing walls**—all **`3` (`T12`, `T42`, `T43`)** remain blocked regardless of scripting, containerization, or columnar storage. Closing these two gaps requires **qualitatively different interventions**: adversarial domain-aware review/unit testing for semantic errors, and enclave/pseudo-data/cryptographic access protocols for restricted data.

### 2.4 Head-to-Head Storage & Streaming Benchmarks (192,000 Rows, 3 Timed Trials Each)

Raw disk footprint comparisons (`dataset_manifest.json`):

- **Raw gzipped CSV (`.csv.gz`, 12 files):** `1,371.4 KB` (`1.40 MB`)
- **Typed partitioned `.npz` (12 files):** `735.0 KB` (**`-46.4%` smaller** than raw `.csv.gz`)
- **Hive-partitioned Parquet (`zstd`, 12 files):** `1,015.2 KB` (**`-26.0%` smaller** than raw `.csv.gz`)
- **Indexed unpartitioned SQLite:** `17.97 MB` (**`+1,179.6%` larger** than raw `.csv.gz`)



| Hypothesis | Storage / Ingestion Mode | Median Time (ms) | Mean Time (ms) | Peak Python RAM (MB) | Max abs(Δβ) | Max abs(ΔSE) |
|---|---|---:|---:|---:|---:|---:|
| H1 | `gzip_csv_full` | 3808.90 | 3912.70 | 13.832 | 0.00e+00 | 0.00e+00 |
| H1 | `npz_partitioned_stream` | 327.15 | 319.82 | 1.231 | 0.00e+00 | 0.00e+00 |
| H1 | `parquet_partitioned_stream` | 285.57 | 307.29 | 0.235 | 0.00e+00 | 0.00e+00 |
| H3 | `gzip_csv_full` | 3756.72 | 3807.51 | 13.831 | 0.00e+00 | 0.00e+00 |
| H3 | `sqlite_full_scan` | 780.20 | 857.25 | 34.150 | 0.00e+00 | 0.00e+00 |
| H3 | `npz_partitioned_stream` | 102.75 | 102.29 | 1.214 | 0.00e+00 | 0.00e+00 |
| H3 | `parquet_partitioned_stream` | 68.11 | 72.07 | 0.107 | 0.00e+00 | 0.00e+00 |
| H4 | `gzip_csv_full` | 3577.14 | 3859.92 | 11.528 | 0.00e+00 | 0.00e+00 |
| H4 | `sqlite_indexed_stream` | 3021.46 | 3023.63 | 5.269 | 0.00e+00 | 0.00e+00 |
| H4 | `npz_partitioned_stream` | 176.13 | 177.07 | 1.207 | 0.00e+00 | 0.00e+00 |
| H4 | `parquet_partitioned_stream` | 765.04 | 826.06 | 1.330 | 0.00e+00 | 0.00e+00 |


**Comparisons vs. Full Gzip CSV Load (Median of 3 Trials, `0.00e+00` Max Numerical Diff):**

- **H1 (Market Efficiency):** `.npz` **`11.64×` faster, `91.1%` RAM cut**; Parquet **`13.34×` faster, `98.3%` RAM cut**.
- **H3 (Client Volume Share):** `.npz` **`36.56×` faster, `91.22%` RAM cut**; Parquet **`55.16×` faster, `99.23%` RAM cut**. *(Crucially, unpartitioned SQLite full-table scan **increased** peak Python RAM by **2.47×** over gzip CSV: `34.15 MB` vs. `13.83 MB`, confirming the prior manuscript's finding that materializing SQLite queries into pandas duplicates memory buffers!)*
- **H4 (Client Realized Spread):** `.npz` **`20.31×` faster, `89.53%` RAM cut**; Parquet **`4.68×` faster, `88.46%` RAM cut**; indexed partitioned SQLite stream executes in `3,021.46 ms` at `5.27 MB` (rescuing `T07` from quadratic OOM to exact match `Score 100`).

*(Measurement Note: Baseline gzip-CSV Python-heap `tracemalloc` peaks (`11.5–13.8 MB`) are lower than the prior draft's `64.9–75.3 MB` because `pandas 3.1.2` uses Arrow/C-backed buffers outside Python's `tracemalloc` heap. Even under this stricter baseline, Parquet cuts H3 traced RAM by **99.23%** and H1 by **98.30%**.)*

![Figure 3: Storage and Streaming Benchmarks](../figures/fig3_storage_benchmarks.png)

*Figure 3. Measured head-to-head execution latency (A), peak Python traced memory via `tracemalloc` (B), and on-disk storage footprint (C) across 192,000 synthetic SX5E trade-leg rows.*

### 2.5 Complete 50-Pipeline Experimental Matrix (`T01`–`T50`)

| ID | Group | Hyp. | Failure Class | L0 Exit / Err | L0 Score | L1 | L2 | L3 | L4 | L0 Δβ (%) | Conseq. | Mechanism |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|:---:|---|
| T01 | Orig. | H1 | Clean Control | 0 (OK) | 100 | 100 | 100 | 100 | 100 | 0.00% | No | Parameterized, deterministic H1 baseline (OLS SE) |
| T02 | Orig. | H1_BOOT | Incomplete Doc | 1 (FileNotFoundError) | 0 | 100 | 100 | 100 | 100 | — | No | Hardcoded Windows path (C:\\Users\\...) + unpinned bootstrap RNG seed |
| T03 | Orig. | H2 | Data / Schema | 1 (KeyError) | 0 | 0 | 0 | 100 | 100 | — | No | Prose-vs-header mismatch (BUY_SELL vs BUY_SELL_ID) + CSV whitespace |
| T04 | Orig. | H2 | Software / Version | 1 (AttributeError) | 0 | 0 | 100 | 100 | 100 | — | No | Deprecated pandas 1.x DataFrame.append() API failing in pandas 2+/3+ |
| T05 | Orig. | H3 | Incomplete Doc | 1 (FileNotFoundError) | 0 | 100 | 100 | 100 | 100 | — | No | Missing master script / reads unbuilt intermediate CSV |
| T06 | Orig. | H3 | Data / Schema | 0 (OK) | 25 | 25 | 25 | 100 | 100 | 161.88% | No | Silent CSV whitespace bug: ACCOUNT_ROLE == 'A' misses ' A' (epsilon fallback) |
| T07 | Orig. | H4 | Compute / Memory | 1 (MemoryError) | 0 | 0 | 0 | 100 | 100 | — | No | Naive O(N^2) Cartesian timestamp join (trips 100 MB memory guard) |
| T08 | Orig. | H4 | Software / Version | 0 (OK) | 75 | 75 | 100 | 100 | 100 | 0.33% | No | Silent non-deterministic tie-breaking across identical 10ms timestamps |
| T09 | Orig. | H5 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 284.37% | No | Silent semantic omission: fails to filter pre-Nov 2009 blank AGGRESSOR_FLAG |
| T10 | Orig. | H5 | Incomplete Doc | 1 (FileNotFoundError) | 0 | 100 | 100 | 100 | 100 | — | No | Hardcoded macOS path (/Users/phd_student/...) + unpinned RNG seed |
| T11 | Orig. | H6 | Coding Bug | 0 (OK) | 50 | 50 | 50 | 50 | 100 | 200.00% | Yes | Silent semantic inversion: +1 Seller / -1 Buyer in P&L formula (exact sign flip) |
| T12 | Orig. | H6 | Data / Licensing | 1 (PermissionError) | 0 | 0 | 0 | 0 | 0 | — | No | Irreducible NDA/FAQ-#2 blocker: requires external licensed Bloomberg settlement file |
| T13 | Ext. | H2 | Clean Control | 0 (OK) | 100 | 100 | 100 | 100 | 100 | 0.00% | No | Parameterized, deterministic H2 realized-spread baseline |
| T14 | Ext. | H3 | Clean Control | 0 (OK) | 100 | 100 | 100 | 100 | 100 | 0.00% | No | Parameterized, deterministic H3 client volume share baseline |
| T15 | Ext. | H4 | Clean Control | 0 (OK) | 100 | 100 | 100 | 100 | 100 | 0.00% | No | Parameterized, deterministic H4 client realized-spread baseline |
| T16 | Ext. | H5 | Clean Control | 0 (OK) | 100 | 100 | 100 | 100 | 100 | 0.00% | No | Parameterized, deterministic H5 client market-order share baseline |
| T17 | Ext. | H6 | Clean Control | 0 (OK) | 100 | 100 | 100 | 100 | 100 | 0.00% | No | Parameterized, deterministic H6 client relative GTR baseline |
| T18 | Ext. | H1 | Incomplete Doc | 1 (FileNotFoundError) | 0 | 100 | 100 | 100 | 100 | — | No | Windows backslash relative path (data\\raw\\...) failing on POSIX |
| T19 | Ext. | H2 | Incomplete Doc | 1 (FileNotFoundError) | 0 | 100 | 100 | 100 | 100 | — | No | Wrong uncompressed filename extension (.csv instead of .csv.gz) |
| T20 | Ext. | H3 | Incomplete Doc | 1 (KeyError) | 0 | 100 | 100 | 100 | 100 | — | No | Wrong delimiter assumption (comma ',' instead of semicolon ';') |
| T21 | Ext. | H1_BOOT | Incomplete Doc | 0 (OK) | 75 | 100 | 100 | 100 | 100 | 0.00% | No | Unpinned global NumPy RNG in bootstrap resampling (silent run-to-run SE drift) |
| T22 | Ext. | H5 | Incomplete Doc | 1 (FileNotFoundError) | 0 | 100 | 100 | 100 | 100 | — | No | Writes intermediate table into non-existent subdirectory without mkdir |
| T23 | Ext. | H6 | Incomplete Doc | 1 (FileNotFoundError) | 0 | 100 | 100 | 100 | 100 | — | No | Assumes wrong working directory (../data/raw relative to missing scripts/) |
| T24 | Ext. | H1 | Incomplete Doc | 0 (OK) | 50 | 100 | 100 | 100 | 100 | 0.06% | No | Manual transcription rounding slip (truncating beta & SE to 1 decimal place) |
| T25 | Ext. | H1 | Software / Version | 1 (AttributeError) | 0 | 0 | 100 | 100 | 100 | — | No | Removed np.float / np.int type alias in NumPy 2.x (AttributeError) |
| T26 | Ext. | H2 | Software / Version | 1 (AttributeError) | 0 | 0 | 100 | 100 | 100 | — | No | Deprecated DataFrame.iteritems() removed in pandas 2+/3+ (AttributeError) |
| T27 | Ext. | H3 | Software / Version | 0 (OK) | 75 | 75 | 100 | 100 | 100 | 0.00% | No | Silent population ddof=0 vs sample ddof=2 OLS residual variance mismatch |
| T28 | Ext. | H4 | Software / Version | 0 (OK) | 75 | 75 | 100 | 100 | 100 | 3.19% | No | Unstable quicksort on duplicate 10ms keys with buyer/seller ties (silent drift) |
| T29 | Ext. | H1_BOOT | Software / Version | 0 (OK) | 75 | 75 | 100 | 100 | 100 | 0.00% | No | Unsorted Python set() / hash-order dependence before bootstrap draw |
| T30 | Ext. | H6 | Software / Version | 1 (TypeError) | 0 | 0 | 100 | 100 | 100 | — | No | Deprecated Series.fillna(method='ffill') removed in pandas 3.x (TypeError) |
| T31 | Ext. | H1 | Software / Version | 0 (OK) | 75 | 75 | 100 | 100 | 100 | 0.01% | No | Silent float32 downcast in log-return & OLS accumulation (numerical drift) |
| T32 | Ext. | H2 | Compute / Memory | 1 (TimeoutError) | 0 | 0 | 0 | 100 | 100 | — | No | Quadratic nested-loop forward-price lookup (trips compute-step guard) |
| T33 | Ext. | H3 | Compute / Memory | 1 (MemoryError) | 0 | 0 | 0 | 100 | 100 | — | No | Materializes redundant full-history dict copies (trips 100 MB memory guard) |
| T34 | Ext. | H1_BOOT | Compute / Memory | 1 (TimeoutError) | 0 | 0 | 0 | 100 | 100 | — | No | Re-parses all raw .csv.gz files inside bootstrap loop (trips I/O budget guard) |
| T35 | Ext. | H6 | Compute / Memory | 1 (MemoryError) | 0 | 0 | 0 | 100 | 100 | — | No | Naive cross-join of buyer/seller legs for daily EOD mark-to-market (MemoryError) |
| T36 | Ext. | H1 | Compute / Memory | 1 (MemoryError) | 0 | 0 | 0 | 100 | 100 | — | No | Repeated string-object DataFrame concatenation (trips 100 MB memory guard) |
| T37 | Ext. | H4 | Compute / Memory | 1 (TimeoutError) | 0 | 0 | 0 | 100 | 100 | — | No | Unindexed Python linear scan per client trade for 5-min quote (compute guard) |
| T38 | Ext. | H1 | Data / Schema | 1 (KeyError) | 0 | 0 | 0 | 100 | 100 | — | No | Unstripped leading-space header (' MATCH_PRICE' vs 'MATCH_PRICE') |
| T39 | Ext. | H2 | Data / Schema | 1 (KeyError) | 0 | 0 | 0 | 100 | 100 | — | No | Splits header on '; ' instead of ';', merging AGGRESSOR_FLAG;ACCOUNT_ROLE |
| T40 | Ext. | H4 | Data / Schema | 0 (OK) | 25 | 25 | 25 | 100 | 100 | 463.78% | Yes | Silent unstripped ' Y' filter in AGGRESSOR_FLAG (epsilon fallback drift) |
| T41 | Ext. | H5 | Data / Schema | 0 (OK) | 25 | 25 | 25 | 100 | 100 | 49.59% | No | String vs int EXPIRATION mismatch (' 201812' != 201812) dropping valid rows |
| T42 | Ext. | H3 | Data / Licensing | 1 (PermissionError) | 0 | 0 | 0 | 0 | 0 | — | No | Irreducible NDA blocker: requires proprietary Eurex order-book depth snapshot |
| T43 | Ext. | H4 | Data / Licensing | 1 (PermissionError) | 0 | 0 | 0 | 0 | 0 | — | No | Irreducible NDA blocker: requires licensed Refinitiv/TAQ quote-revision feed |
| T44 | Ext. | H1 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 25.19% | No | Wrong return horizon: uses 5-min AR(1) instead of 1-min AR(1) efficiency |
| T45 | Ext. | H2 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 29.45% | No | Computes realized half-spread instead of full spread (missing factor of 2) |
| T46 | Ext. | H3 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 14.75% | No | Computes client share of trade COUNT instead of CONTRACT VOLUME (unweighted) |
| T47 | Ext. | H4 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 10.60% | No | Filters ACCOUNT_ROLE == 'P' (non-MM principal) instead of 'A' (client agency) |
| T48 | Ext. | H5 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 180.52% | Yes | Inverts market-order flag: filters AGGRESSOR_FLAG == 'N' instead of 'Y' |
| T49 | Ext. | H6 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 23.98% | Yes | Omits EUR 10 contract multiplier and uses median scaling error in P&L |
| T50 | Ext. | H6 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 59.91% | Yes | Double-counts both buyer and seller legs (fails to deduplicate buyer-leg P&L) |

---

## Part III: Theoretical Projections & External Literature Context

> **Important Epistemological Distinction:** Nothing in Part III is a direct empirical measurement from our synthetic benchmark or a re-execution of the 168 private `#fincap` scripts. These numbers are **scenario-based counterfactual projections** anchored to Pérignon et al.'s (2024) published score strata and external literature benchmarks.

### 3.1 Counterfactual L1–L3 Recovery Calibration (`n = 484` Non-Exact Tests)

| Post-Patch Failure Stratum (`n = 484`) | Dominant Empirical Mechanisms | Assumed L1–L3 Recovery Range | Recoverable Tests (Above 524) | Residual Gap (L4 / Irreducible) |
|---|---|---:|---:|---:|
| **Score 75 (`114` tests)** | Unpinned RNG seeds, sorting ties, package drift, rounding slips | 60%–85% | `+68` to `+97` (`68.4–96.9`) | `17` to `46` |
| **Scores 25 & 50 (`77` tests; 18 conseq.)** | Semantic bugs, wrong script versions, schema/whitespace bugs | 20%–40% | `+15` to `+31` (`15.4–30.8`) | `46` to `62` |
| **Score 0 (`293` tests: 102 code + 191 other)** | Missing DAGs, envs, schema, OOM *vs.* omitted scripts / GUI / proprietary tools | 50%–70% | `+146` to `+205` (`146.5–205.1`) | `88` to `147` |
| **Cumulative Data-Accessible Projection** | Starting from `407` (40.4%) untouched → `524` (52.0%) post-patch | **Lift: `+230` to `+333`** *(unrounded: `230.3–332.8`)* | **`754–857 / 1,008` (`74.8%–85.0%`)** | **`151–254 / 1,008` (`15.0%–25.2%`)** |

*Audit Disclosure on Rounding & Optimism:* `293 × 0.50 = 146.5` (half-to-even rounds to `146`, yielding a rounded-component sum of `+229` / `753`), whereas the unrounded sum `68.4 + 15.4 + 146.5 = 230.3` rounds to `+230` / `754` (prior draft rounded `146.5` up to `147`). More substantively, applying a `50%–70%` mechanical recovery range to *all* `293` Score-0 tests—including the `191` non-patchable structural blockers (omitted scripts, Excel/GUI workflows, proprietary OneTick/EViews/GAUSS)—should be treated as an **upper-bound scenario**, not a guaranteed empirical outcome.

### 3.2 Proprietary Data-Wall Scaling (Unconditional Ceiling)

Scaling the projected data-accessible ceiling (`74.7%–85.0%`) by `(1 − excluded data share)`:

- Under a **29.0%** proprietary data-wall share (*Management Science* post-2019 restricted articles): **`53.0%–60.4%`** unconditional exact reproducibility.
- Under a **44.5%** excluded-data share (*AEJ: Applied Economics*, `122/274`—**caveat:** combines confidential, *no data*, and *incomplete* data, not solely NDA walls!): **`41.5%–47.2%`**.

![Figure 4: Empirical Baselines vs Theoretical Projections](../figures/fig4_projections_datawall.png)

*Figure 4. Explicit visual separation between directly verified `#fincap` baselines (above dashed line) and scenario-based theoretical projections under alternative data-wall assumptions (below dashed line).*

### 3.3 Institutional Reform Context & Verification Status of External Citations

Top finance journals have enacted mandatory verification policies between 2024 and 2026: *The Journal of Finance* (April 1, 2024), *The Review of Financial Studies* (October 1, 2025, DCAS v1.0 & Social Science Data Editors README v1.1), *Journal of Financial Economics* (mandatory pseudo-datasets), alongside *Management Science* (May 2019) and AEA Journals (Cornell LDI + `cascad`). Emerging architectural responses include containerized validation servers inside secure enclaves (CASD, SANE, FSRDC), third-party certification agencies (`cascad`), and cryptographic replication certification (`Ready → Certify → Check`).

> **Citation Verification Transparency:** In this audit session, `Pérignon et al. (2024)` snippets and `https://fincap.academy/data_analysis.html` were verified directly, including embedded citations to `Herbert et al. (2023/2024)` and `Fišar et al. (2024)`. Secondary citations carried over from the prior draft—including preliminary 2026 working papers (Schwartz, Andrews & Shapiro; King et al.; Pérignon, Scheuch & Vilhuber; Yu; Miske et al.; Xu & Yang; IZA DP 17645; Reiss et al.)—were **not independently retrieved in full text** during this audit and are retained strictly as contextual literature references, not verified primary evidence.

---

## Part IV: Limitations and AI Assistance Disclosure

### 4.1 Limitations

1. **No Access to Proprietary Microdata or Private Team Scripts:** Direct third-party re-execution of the 168 `#fincap` packages remains legally blocked by the Deutsche Börse NDA (one-year deletion mandate) and participant anonymity guarantees. Our benchmark validates *failure mechanisms and remediation architectures*, not the exact prevalence distribution of the original 168 scripts.
2. **Factorial Diagnostic Design & Oracle-L4 Tautology (Not a Prevalence Sample):** The 50 pipelines (`T01`–`T50`) are purposefully stratified across failure classes and hypotheses, and the pilot `L4` step simply replaces known injected semantic bugs with the oracle estimator. Headline percentages (`12.0% → 76.0%` at L3, `94.0%` oracle check) are **not** unconditional empirical reproducibility rates or realistic real-world expectations; the defensible contribution is *which classes fail at L3*, not the post-L4 total.
3. **Retrospective / Non-Preregistered Pilot Status:** Project B's 50-pipeline suite was designed and executed prior to formal preregistration. Confirmatory testing of failure-class boundaries, multi-fault interactions, and blinded semantic review is deferred to **Preregistration v1.0** (`preregistration/PREREGISTRATION_v1.0.md`).
4. **Single-Language Python Implementation:** All 50 pipelines run in Python 3.12 (`numpy`, `pandas`, `scipy`, `pyarrow`, `sqlite3`). Although defects mirror cross-language hazards (e.g., Stata `sort` instability, R/MATLAB package churn), multi-language chaining (`mean 1.32`, `max 5` languages in `#fincap`) introduces additional inter-process serialization risks not exercised here.
5. **Synthetic Dataset Scale (192,000 vs. 720,000,000 Rows):** While byte-for-byte schema-matched, the benchmark represents `~0.027%` of the full 720M-row Eurex archive. Memory guards (`100 MB`) and operation guards (`50M ops`) substitute safely for multi-hour OOM crashes that would occur at production scale.
6. **Memory Measurement Allocator Scope:** Python's `tracemalloc` tracks allocations through Python's memory allocator and undercounts external C/Arrow native allocations relative to OS resident set size (RSS). *(Preregistration v1.0 mandates dual `tracemalloc` + OS RSS measurement.)*
7. **Scenario-Based Counterfactual Assumptions & Unverified Secondary Citations:** Stratum recovery rates (`60%–85%`, `20%–40%`, `50%–70%`) in Part III are illustrative judgmental ranges rather than empirically estimated treatment effects.

### 4.2 Preregistered Confirmatory Study (Not Yet Executed)

Prior to running any next experiment, **Preregistration v1.0** ([`preregistration/PREREGISTRATION_v1.0.md`](../preregistration/PREREGISTRATION_v1.0.md), SHA-256 sealed in `preregistration/preregistration_hash.sha256`, Git tag `prereg-v1.0`) specifies in advance:

- **Sampling frame (`N = 120` pipelines, `1.2M` synthetic rows):** Single-fault, **multi-fault (mechanical + semantic)**, and clean-control strata across `H1`–`H6` with a fresh unrevealed seed.
- **Blinded interventions:** Replaces oracle `L4` with blinded semantic review (`L4-Blind`) and an optional human-supervised LLM arm (`L4-AI`) scored for both recall and false-positive rate.
- **Statistical analysis plan:** Omnibus Cochran's Q + Holm–Bonferroni-adjusted paired exact McNemar tests, Wilson score 95% CIs, dual `tracemalloc` + OS RSS bootstrap ratios, and Monte Carlo prevalence reweighting across external empirical failure priors.

### 4.3 AI Assistance Disclosure

In compliance with emerging transparency standards (DCAS v1.0, *RFS*, *JoF*, *JFE*, and *Nature* editorial guidelines), an AI coding and research assistant (**Antigravity / Gemini**) was used extensively during this audit and manuscript revision to:

- write and execute the independent Python statistical audit script (`src/audit_1008_statistics.py`);
- write and execute the synthetic SX5E dataset generator (`src/generate_synthetic_sx5e.py`), gold-standard estimators (`src/estimators.py`), 50-pipeline test suite (`src/pipelines/`), storage benchmarks (`src/benchmark_storage.py`), automated `pytest` checks (`tests/test_reproducibility.py`), and figure generator (`src/generate_figures.py`);
- diagnose and fix the live `pandas 3.1.2` `datetime64[us]` silent unit-conversion bug;
- draft and programmatically assemble the revised Markdown/PDF manuscript (`src/generate_manuscript.py`, `src/build_manuscript_pdf.py`) and repository scaffolding (`README.md`, `Dockerfile`, `requirements.txt`, `environment.yml`).

**Verification & Responsibility:** Every numerical claim in Parts I and II was verified by deterministic code execution in Python 3.12 with preserved logs, checksums, and unit tests. No synthetic experiment result was fabricated or manually edited. A human author/reviewer remains responsible for reviewing all interpretations, external citations (especially 2025–2026 working papers not directly retrieved), and final publication decisions.

---

## Code, Data, and Reproduction Availability

All scripts, pinned dependency specifications (`requirements.txt`, `environment.yml`, `Dockerfile`), the deterministic synthetic dataset generator (`seed=20241101`), preserved execution logs (`logs/`), JSON/CSV outputs (`results/`), generated figures (`figures/`), and automated tests (`tests/`) are packaged inside the accompanying repository and executable end-to-end via a single command:

```bash
python3 run_all.py
```

---

## Primary Verified References

1. Pérignon, C., Akmansoy, O., Hurlin, C., Dreber, A., Holzmeister, F., Huber, J., Johannesson, M., Kirchler, M., Menkveld, A. J., Razen, M., & Weitzel, U. (2024). *Computational Reproducibility in Finance: Evidence from 1,000 Tests.* **The Review of Financial Studies**, 37(11), 3558–3595. https://doi.org/10.1093/rfs/hhae029
2. `#fincap` Project Coordinators. *Data & Analysis Specification and FAQs.* https://fincap.academy/data_analysis.html (accessed and verified December 27, 2026).
3. Menkveld, A. J., Dreber, A., Holzmeister, F., Huber, J., Johannesson, M., Kirchler, M., et al. (2024). *Nonstandard Errors.* **The Journal of Finance**, 79(3), 2339–2390.
4. Fišar, M., Greiner, B., Huber, C., Katok, E., & Ozkes, A. I. (2024). *Reproducibility in Management Science.* **Management Science**, 70(3), 1343–1356. *(As cited in Pérignon et al., 2024.)*
5. Herbert, S. J., Kingi, H., Stanchi, F., & Vilhuber, L. (2023/2024). *The Reproducibility of Economics Research: A Case Study.* *(As cited in Pérignon et al., 2024.)*
6. Contextual 2024–2026 secondary literature cited in the prior draft (not independently retrieved in full text here): Reiss et al. (2026, *Nature Human Behaviour*); Vilhuber (2025, *Harvard Data Science Review*); Colliard, Hurlin, & Pérignon (2023/2024); King et al. (2026, arXiv:2611.09214); Pérignon, Scheuch, Vilhuber et al. (2026, arXiv:2607.24372); Yu (2026, arXiv:2611.25184); Schwartz, Andrews, & Shapiro (2026, NBER w35782); IZA DP 17645 (2025); Miske et al. (2026, *Nature*).
