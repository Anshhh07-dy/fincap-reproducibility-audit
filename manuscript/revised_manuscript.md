# Where Workflow Engineering Stops: An Arithmetic Audit of Pérignon et al. (2024) and a Uniform-Context Exploratory Prototype

**Version 3.1.1 (Documentation, Provenance & Reconciliation Maintenance Release — Not a New Research Finding or Final Scientific Validation)**
**Audit Date:** December 27, 2026 | **Environment:** Python 3.12.16, NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, PyArrow 27.0.0

> **Methodological Status Notice (Read First):** This document separates two distinct projects plus a non-confirmatory second exploratory pilot referencing `preregistration/PREREGISTRATION_v1.0.md` (without `L4-Blind`):
>
> - **Project A — Arithmetic & Statistical Consistency Audit (`docs/PROJECT_A_MATHEMATICAL_AUDIT.md`):** Evaluates internal arithmetic consistency of *published aggregate results* from Pérignon et al. (2024), *The Review of Financial Studies*, 37(11), 3558–3593. Core counts (`52.0%`, `11.3%/2.5%/5.2%`, `17.0%`, `273`, `171`, `117`, `54`) were cross-checked via open-access *RFS* PDF search snippets; **full-document verification of Tables 3, 5, and 6, exit-survey cells, Internet Appendix C, and OSF execution reports (`https://osf.io/7zpgx/`) remains incomplete** (`docs/INDEPENDENT_VERIFICATION_PROTOCOL.md`).
> - **Project B — Controlled Engineering Prototype (`docs/PROJECT_B_REPRODUCIBILITY_ENGINEERING.md`):** Runs **50 constructed scenarios** (`Set A`: 12 baseline constructed scenarios `T01`–`T12`—*not* the private `#fincap` scripts; `Set B`: 38 extended scenarios `T13`–`T50`) on `192,000` synthetic rows through a **uniform `ExecutionContext` capability adapter** (`src/pipelines/remediation_engine.py`; no `resolved_at_layer` table lookup, though boolean layer flags still determine which engineered capability applies to each scenario class—**not** autonomous fault diagnosis), with OS-capped/work-budgeted subprocesses for resource-stress scenarios. **Status: Retrospective / Exploratory (NOT preregistered; NOT real-world failure prevalence).**
> - **Second Exploratory Pilot (`confirmatory/CONFIRMATORY_REPORT.md` — NOT Confirmatory):** `N = 120`, `1.2M`-row extension under `preregistration/PREREGISTRATION_v1.0.md` (Git tag `prereg-v1.0`, SHA-256 unchanged; deviations `D1–D14` in `preregistration/DEVIATIONS.md`). Reclassified as a **second exploratory pilot** because the same author/session created faults and capability adapters, `L4-Blind` is `PENDING_HUMAN_REVIEW`, and `H-P1`/`H-P4` p-values are expected by design.

---

## Abstract

Rebuilding an earlier prototype after rigorous source-code review exposes why **how** reproducibility experiments are implemented matters as much as what they claim. We separate two distinct contributions: **(Project A)** an arithmetic and statistical consistency audit of published aggregate figures in *Computational Reproducibility in Finance: Evidence from 1,000 Tests* (Pérignon et al., 2024, *RFS*), and **(Project B)** a redesigned **exploratory** 50-scenario controlled engineering benchmark on a schema-matched synthetic EuroStoxx 50 (SX5E) dataset (`192,000` trade-leg rows) that replaces predetermined layer-switching with a **uniform `ExecutionContext`** (`L0`–`L3`, capability-flag caveats noted), executes compute/memory workloads inside **OS-capped/work-budgeted subprocesses**, cross-validates estimators against `statsmodels.OLS`, and measures **real process-level OS peak RSS** alongside Python's `tracemalloc` across 6 randomized isolated subprocess trials per storage mode.

In **Project A**, the published *RFS* post-patch headline is **`524/1,008 (52.0%)`**, which decomposes as **`524/1,008 (52.0%) = 407 derived untouched (40.4%) + 117 verifier-patched (11.6%)`** (conditional on the published nesting that the `117` fixed fully reproducible runs are a subset of the `524` `RRR` results). The `407` count is a **derived figure**, *not* the *RFS* headline. Conditional on published aggregates, we verify `25.2% (137/544)` crash-free silent drift and McNemar overconfidence `χ² = 52.128` (`d_OR = 1.060`, exact Clopper–Pearson 95% CI `[0.723, 1.446]`). However, `8` integer vectors fit the rounded headline moments alone (published snippet shares `"11.3%, 2.5%, and 5.2%"` resolve `114/25/52`), naive χ² ignores team-level clustering, Models 3–4 (`n = 906`) condition on runnable code, software contrasts are observational and multi-label, and *AEJ: Applied Economics*' `44.5%` exclusion rate mixes confidential, missing, and incomplete data. Full-document verification of Tables 3, 5, and 6, exit-survey cells, Internet Appendix C, and OSF `7zpgx` remains open.

In **Project B (exploratory prototype — not real-world prevalence or autonomous diagnosis)**, removing predetermined dispatch reveals **three substantively richer findings** than any headline post-L4 percentage: **(1)** mechanical engineering (`L1`–`L3`) cleanly resolves documentation (`10/10`), software/version (`9/9`), and compute/memory (`7/7`, including literal indexed partitioned SQLite streaming for `T07`) while **failing to catch 8 of 9 semantic coding bugs on `%` change and 9 of 9 on raw level**—and even uncovering a real unintended contract-roll filter discrepancy in `T41` (`0.48%` β drift at `L3`); **(2)** a pure isolated half-spread defect (`T45`, `0.5×` with no artificial offset) produces **`0.00%` error in annualized `%` change yet `-50.0%` error in raw spread level**, demonstrating how relative-change metrics hide pure multiplicative bugs; and **(3)** **OS peak RSS overturns naive `tracemalloc` claims for Parquet**: whereas `tracemalloc` suggests `82.8%–94.4%` memory cuts, actual isolated **OS peak RSS** for Parquet drops only **`1.3%` (`[-0.3%, +2.8%]`) on H1** and **rises `3.6%` (`[-5.5%, -1.9%]`) on H4**, whereas typed `.npz` streaming cuts OS peak RSS by **`24.9%–28.0%`** (and memory *delta* above the ~126 MB runtime baseline by **`93.7%–97.6%`**) while running **`29.6×–80.1×` faster**.

---

## Major Redesign Log (v2.1 → v3.1 — Addressing Code-Review Findings)

1. **Removed table-lookup `resolved_at_layer` dispatch:** Deleted `resolved_at_layer` from `registry.py` and rewrote `implementations.py` to execute every scenario's real function through a uniform `ExecutionContext` (`src/pipelines/remediation_engine.py`), enforced by an automated anti-cheating pytest check. *(Caveat: boolean capability flags still encode which engineered adapter resolves each failure class; this is not an autonomous repair agent.)*
2. **Removed 3 fabricated `L0–L2` offsets/fallbacks (`T06`, `T40`, `T41`):** Deleting artificial offsets lets `T06`, `T40`, and `T41` fail honestly with `ValueError` instead of emitting fake `Score 25` drift.
3. **Replaced simulated resource exceptions with real OS-capped subprocesses:** `T07` and `T32`–`T37` execute actual naive workloads in isolated subprocesses with real `RLIMIT_AS` + timeouts (`src/pipelines/resource_worker.py`). `T07` at `L3` literally executes indexed partitioned SQLite streaming (`compute_h4_sqlite_indexed_stream()`, which auto-builds `sx5e_all.sqlite` on fresh clones via `ensure_sqlite_db()`).
4. **Fixed specific defect implementations (`T45`, `T49`, `T50`):** Removed the artificial `+1.0` offset from `T45` (now pure `0.5×` half-spread, tracking *both* `%`-change and raw-level error!); aligned `T49` description & code literally to unweighted unit trade size (`TRADE_SIZE = 1`); aligned `T50` description & code literally to asymmetric buyer-leg-only truncation (`buyer_only=True`).
5. **Upgraded storage benchmarks to 6 randomized isolated subprocesses per mode:** Measures **both** `tracemalloc` Python heap **and** real OS peak RSS (`resource.getrusage(RUSAGE_SELF).ru_maxrss`), reporting median, IQR, min/max, and **2,000-draw bootstrap 95% CIs**.
6. **Hardened estimators + expanded pytest (`7 → 72` passing tests):** Added closed-form hand-derived tests, `statsmodels.api.OLS` cross-validation, `NaN`/`inf`/`n<3`/zero-mean/negative-mean/constant/permutation-invariance tests, malformed CSV corruption tests, `pandas 3.1.2 datetime64[ns]` regression tests, anti-cheating invariants, deterministic `T37`/`T32` checks, and real-bootstrap integrity tests.
7. **Clarified terminology & verified citations:** Renamed `"original_12"` → `"Baseline Scenario Set A (12 constructed scenarios, T01–T12)"`; framed Project A accurately as an **arithmetic and statistical consistency audit of published aggregate results**; corrected Pérignon et al. (2024) page range to **`3558–3593`** and `arXiv:2611.25184` attribution to **Gao & Xiao (2026)**.

---

## Project A: Arithmetic & Statistical Consistency Audit of Pérignon et al. (2024)

**Scope Statement:** An independent **arithmetic and statistical consistency audit of published aggregate results**—not a reconstruction of the 1,008 raw empirical tests. Reproduced by [`src/audit_1008_statistics.py`](../src/audit_1008_statistics.py) (`47` checks; `results/statistical_audit_1008.json`, `logs/statistical_audit_1008.log`). Primary-source human verification items are documented in [`docs/INDEPENDENT_VERIFICATION_PROTOCOL.md`](../docs/INDEPENDENT_VERIFICATION_PROTOCOL.md).

### 1.1 Directly Verified `#fincap` Schema Quirks

Direct inspection of `https://fincap.academy/data_analysis.html` verifies: (a) prose `BUY_SELL` vs. Dec 2018 header `BUY_SELL_ID`; (b) leading space after `;` on data rows and header *except* before `ACCOUNT_ROLE` (`AGGRESSOR_FLAG;ACCOUNT_ROLE; EXEC_TYPE_ID`); (c) 10 ms timestamp truncation and Nov 29, 2018 matching-engine vs. clearing-house switch (FAQ #7); (d) Nov 2009 `AGGRESSOR_FLAG` break; and (e) **FAQ #2 prohibition on adding external data** (making `T12` both a licensing and study-rule violation).

### 1.2 Arithmetic Reconciliation of Published Aggregate Figures (`n = 1,008`)

| Metric | Prior Manuscript | Independently Computed | Type / Verification Status |
|---|---:|---:|---|
| Total tests (`168 × 6`) | 1,008 | 1,008 | Arithmetic — **Verified** |
| RRR (Score 100 — post-patch *RFS* headline) | 524 (51.98% / 52.0%) | 524 (51.9841%) | **Includes** `117` verifier-patched exact matches; snippet-verified |
| RR / R / D / DD | 114 / 25 / 52 / 293 | 11.31% / 2.48% / 5.16% / 29.07% | `8` vectors fit rounded headline moments alone; *RFS* PDF snippet confirms `"11.3%, 2.5%, and 5.2%"` (uniquely pins `114/25/52`; full Table 2 check pending) |
| Generated output (Score > 0) | 715 (70.93%) | 715 (70.9325%) | Arithmetic — **Verified** |
| Overall mean / sample SD / median | 63.0 / 44.3 / 100.0 | 62.9960 / 44.2975 (pop 44.2755) / 100.0 | Arithmetic — **Verified** (`44.298` is a `0.0005` rounding slip) |
| Conditional mean (Score > 0) | 88.8 (88.811) | 88.8112 (SD: 21.7169) | Arithmetic — **Verified** |
| Patched (`171`) / smooth (`544`) / init fail (`464`) | 17.0% / 53.9% / 46.1% | 16.96% / 53.97% / 46.03% | Arithmetic — **Verified** (`0.07 pp` rounding diff; `17.0%` & `171` snippet-verified) |
| **Derived** untouched exact / subsidy / silent drift | 407 (40.4%) / +11.6 pp / 137 (25.2%) | `524 − 117 = 407` (40.3770%) / +11.6071 pp / 25.1838% | **Derived (`407` is NOT *RFS* headline):** conditional on `117 ⊂ 524` nesting |
| Smooth vs. patched χ² | `2.718, p = 0.0992` | Pearson (no Yates): `2.7179 (p=0.0992)`; Yates: `2.4011 (0.1213)`; Fisher: `0.1128` | **Methodological judgement:** ignores team clustering (`168` teams)! |
| 18 sign/significance reversals | 9.4% / 2.5% / 1.8% | `18/191 = 9.42%`, `18/715 = 2.52%`, `18/1008 = 1.79%` | Arithmetic — **Verified** |
| Software languages (`14` total) | Sum = 221, mean = 1.32 | Sum = 221, mean = 1.3155, 0 mismatches | Arithmetic — **Verified** |
| McNemar overconfidence (`n = 166`, `b = 82`, `d = 37`) | `c = 12`, `χ² = 52.128`, `d = 1.060 [0.723, 1.446]` | `c = 12`, uncorrected `χ² = 52.1277`; `d_OR = 1.0596`, Clopper–Pearson `[0.723, 1.446]` | **Formula disclosure:** Hasselblad–Hedges OR conversion (paired `d_z = 0.675`, pooled `d = 0.927`, `h = 0.871`) |

![Figure 1: Arithmetic Reconciliation and Overconfidence Matrix](../figures/fig1_reconciliation_overconfidence.png)

*Figure 1. (A) Arithmetic decomposition of published aggregate counts (`n = 1,008`) in Pérignon et al. (2024). (B) Recovered 2×2 exit-survey matrix (`n = 166`), showing exact uncorrected McNemar `χ² = 52.13` and Hasselblad–Hedges OR-based `d_OR = 1.060`.*

### 1.3 Regression-Interpretation & External-Denominator Caveats

1. **Models 3–4 selection (`n = 906`, `151` teams):** `17` teams (`102` tests, `10.1%`) with unobserved CPU time are excluded; codetermined coefficients are conditional on runnable code.
2. **Observational, multi-label software contrasts:** Omnibus 5-language Wald test is insignificant (`p = 0.156–0.166`), and `221` language mentions across `168` teams mean dummies are non-mutually-exclusive. Pairwise SAS contrasts cannot be read causally.
3. **External denominators:** Herbert et al.'s (2023/2024) `122/274 (44.53%)` excluded *AEJ: Applied Economics* papers combine **confidential, *no*, and *incomplete* data** (not solely NDA walls). Fišar et al.'s (2024) `~68%` pools *fully* (`30.5%`, or `24%` in finance) and *largely* (`37%`) reproduced articles.

---

## Project B: Uniform-Context Exploratory Prototype (50 Constructed Scenarios)

**Important Caution Against Circularity & Overgeneralization:** This benchmark uses our own synthetic SX5E dataset (`192,000` rows, `~0.027%` of the 720M-row Eurex archive) and **50 constructed scenarios** (`Set A`: 12 baseline constructed scenarios `T01`–`T12`, *not* the private `#fincap` scripts; `Set B`: 38 extended scenarios `T13`–`T50`). Its purpose is **controlled software/reproducibility-engineering mechanism testing**, *not* estimating empirical reproducibility rates in published finance research or demonstrating autonomous fault diagnosis. All estimators are cross-validated against `statsmodels.OLS` and hand-derived closed forms in `tests/test_estimators_independent.py` (`72/72` tests passing across `tests/`; passing these tests confirms software consistency and pilot invariants, *not* scientific validity).

### 2.1 Reference Estimates (Synthetic Dataset, `MASTER_SEED = 20241101`)


| Hypothesis | Operational Estimator (Annualized % Change) | Reference β (%/yr) | Reference SE | Mean Level | Reference t-stat |
|---|---|---:|---:|---:|---:|
| **H1** | Daily 1-min return `1 - |AR(1)|`, buyer legs (OLS SE) | +1.9988 | 0.1179 | +0.7217 | +16.95 |
| **H1_BOOT** | Same H1 estimator, 300-draw bootstrap SE (`seed=42`) | +1.9988 | 0.1397 | +0.7217 | +14.31 |
| **H2** | 5-min forward realized spread (bps), aggressive trades (2009–2018) | -4.9876 | 0.3265 | +4.7917 | -15.28 |
| **H3** | Agency (`A`) share of daily total contract volume (2007–2018) | +5.1592 | 0.2356 | +0.4063 | +21.90 |
| **H4** | 5-min forward realized spread (bps), aggressive client orders (2009–2018) | -4.9980 | 0.4940 | +4.7356 | -10.12 |
| **H5** | Client share with `AGGRESSOR_FLAG == 'Y'` (2009–2018) | +2.6629 | 0.1034 | +0.4460 | +25.75 |
| **H6** | Daily client mark-to-EOD relative GTR (bps, EUR 10 mult., 2007–2018) | -19.8449 | 8.9261 | +0.2563 | -2.22 |


*Tie-breaking caveat:* On duplicate `10 ms` timestamps, `deterministic_sort=True` (`np.lexsort((1 - is_buyer, ts_ms))`) enforces **run-to-run repeatability**, *not* recovery of true chronological matching-engine order.

### 2.2 Uniform-Context Execution Results (`L0`–`L3`) & Oracle Diagnostic (`L4*`)

Every scenario runs its **own function** through a uniform `ExecutionContext` (zero `resolved_at_layer` dispatch; boolean capability flags `l1_*`–`l4_*` remain engineered adapters, not autonomous diagnosis).

| Scenario Set | Layer | Exact Match (`%` metric) | Silent Drift (`%` metric) | Raw Level Drift (`>1e-4%`) | Crashes (Exit 1) | Mean Score | Median Time (ms) |
|---|---|---:|---:|---:|---:|---:|---:|
| **Set A (12 constructed)** | L0 (Raw) | 1/12 (8.3%) | 3 | 3 | 8 | 20.8 | 356.9 |
| **Set A (12 constructed)** | L1 (DAG/Docs) | 4/12 (33.3%) | 3 | 3 | 5 | 45.8 | 7710.6 |
| **Set A (12 constructed)** | L2 (Env/Sort) | 6/12 (50.0%) | 2 | 2 | 4 | 56.2 | 7570.0 |
| **Set A (12 constructed)** | L3 (Schema/Col) | 9/12 (75.0%) | 2 | 2 | 1 | 81.2 | 178.3 |
| **Set A (12 constructed)** | L4 (Oracle*) | 11/12 (91.7%) | 0 | 0 | 1 | 91.7 | 184.4 |
| **Set B (38 constructed)** | L0 (Raw) | 7/38 (18.4%) | 12 | 9 | 19 | 33.5 | 4913.1 |
| **Set B (38 constructed)** | L1 (DAG/Docs) | 14/38 (36.8%) | 10 | 9 | 14 | 48.7 | 7639.7 |
| **Set B (38 constructed)** | L2 (Env/Sort) | 21/38 (55.3%) | 6 | 7 | 11 | 59.2 | 7803.5 |
| **Set B (38 constructed)** | L3 (Schema/Col) | 29/38 (76.3%) | 7 | 8 | 2 | 81.6 | 181.9 |
| **Set B (38 constructed)** | L4 (Oracle*) | 35/38 (92.1%) | 1 | 1 | 2 | 93.4 | 190.8 |
| **All 50 Constructed** | **L0 (Raw)** | **8/50 (16.0%)** | **15** | **12** | **27** | **30.5** | **1607.7** |
| **All 50 Constructed** | **L1 (DAG/Docs)** | **18/50 (36.0%)** | **13** | **12** | **19** | **48.0** | **7639.7** |
| **All 50 Constructed** | **L2 (Env/Sort)** | **27/50 (54.0%)** | **8** | **9** | **15** | **58.5** | **7775.9** |
| **All 50 Constructed** | **L3 (Schema/Col)** | **38/50 (76.0%)** | **9** | **10** | **3** | **81.5** | **181.9** |
| **All 50 Constructed** | **L4 (Oracle*)** | **46/50 (92.0%)** | **1** | **1** | **3** | **93.0** | **187.3** |

*\*Three unvarnished findings exposed by removing table-lookup dispatch and fake offsets:*

1. **Deterministic resource-stress telemetry (`T07`, `T32`–`T37`):** Under `RLIMIT_AS` + `30 s` safety timeouts, `T07`, `T33`, `T35` (`256 MB`), and `T36` (`384 MB`) hit genuine OS `MemoryError`s; `T34` hits OS `TimeoutError` (`>1,000×` margin); `T37` hits a **chosen `250,000,000`-element cutoff** so the naive version fails deterministically (`WorkBudgetExceeded`, exit `124` on `L0`–`L2`; a repeatable cutoff, **not a natural OS crash**). `T32` executes `1,660,274` real comparisons and completes cleanly under the `30 s` safety cap (`Score 100` at `L0`–`L2`). At `L3`, `T07` literally executes **indexed partitioned SQLite streaming** (`sqlite_indexed_stream`, `Score 100`, auto-built via `ensure_sqlite_db()`).
2. **Pure multiplicative scale-invariance (`T45`):** Removing the prior draft's artificial `+1.0` offset reveals that a pure `0.5×` half-spread defect produces **`0.00%` error on annualized `%` change** (because `0.5` cancels between slope and `|mean|`) while leaving **raw realized-spread level off by `-50.0%`**. Thus, `8/9` semantic bugs fail the `%`-change metric at `L3`, and **`9/9` fail on raw level**!
3. **Unintended real sample-filter bug caught in `T41` (`46/50` at `L4*`):** Even after L3 strips whitespace and casts `EXPIRATION` to integer, `T41`'s filter `EXPIRATION == y*100 + 12` genuinely drops post-roll December trades (which trade under next March's contract `(y+1)*100 + 3`), producing a real **`0.48%` β drift (`Score 50`)** at both `L3` and `L4*`.

![Figure 2: Blind-Context Remediation Progression](../figures/fig2_layered_remediation_50.png)

*Figure 2. (A) Exact-match rates (`%`-change metric `≤1e-6`) across blind contexts `L0`–`L3` and non-blind oracle check `L4*`. (B) Outcome decomposition across all 50 constructed scenarios (note `T45` passes `%`-change while failing raw level by `-50%`, and `T41` retains its genuine post-roll contract-filter drift at `L3`/`L4*`).*

### 2.3 Isolated 6-Trial Storage & Streaming Benchmarks (Dual Memory: `tracemalloc` + OS Peak RSS)

**Disk footprint (`192,000` rows):** typed `.npz` **`735.0 KB` (`-46.4%` vs. raw `.csv.gz`)**, Hive-partitioned Parquet `zstd` **`1015.2 KB` (`-26.0%`)**, raw `.csv.gz` **`1371.4 KB`**, indexed SQLite **`17.97 MB` (`+1,179.6%`)**.

Each benchmark ran in **6 fresh isolated child subprocesses** in randomized order under warm OS page cache (`192,000` rows; **do not extrapolate directly to 720M-row cold-disk archives**):


| Hypothesis | Storage / Ingestion Mode | Median (ms) | IQR (ms) | Py Heap (MB) | OS Peak RSS (MB) | RSS Delta (MB) | Max abs(Δβ) |
|---|---|---:|---|---:|---:|---:|---:|
| H1 | `gzip_csv_full` | 9570.27 | [8991.1, 10057.4] | 14.034 | 177.98 | +51.28 | 0.00e+00 |
| H1 | `npz_partitioned_stream` | 323.33 | [315.1, 344.4] | 1.258 | 130.82 | +3.25 | 0.00e+00 |
| H1 | `parquet_partitioned_stream` | 484.32 | [448.6, 513.8] | 0.913 | 175.66 | +48.99 | 0.00e+00 |
| H3 | `gzip_csv_full` | 9040.60 | [8928.9, 9222.5] | 14.034 | 177.41 | +50.01 | 0.00e+00 |
| H3 | `sqlite_full_scan` | 893.35 | [874.4, 917.8] | 34.452 | 212.38 | +84.78 | 0.00e+00 |
| H3 | `npz_partitioned_stream` | 112.93 | [106.3, 123.0] | 1.246 | 127.80 | +1.22 | 0.00e+00 |
| H3 | `parquet_partitioned_stream` | 152.96 | [142.0, 160.7] | 0.788 | 151.38 | +24.67 | 0.00e+00 |
| H4 | `gzip_csv_full` | 7771.72 | [7643.6, 7939.0] | 11.731 | 171.59 | +44.83 | 0.00e+00 |
| H4 | `sqlite_indexed_stream` | 3392.24 | [3324.6, 3408.1] | 5.445 | 166.20 | +38.28 | 0.00e+00 |
| H4 | `npz_partitioned_stream` | 210.28 | [195.3, 224.8] | 1.254 | 128.89 | +2.19 | 0.00e+00 |
| H4 | `parquet_partitioned_stream` | 842.65 | [818.5, 925.7] | 2.014 | 177.71 | +51.01 | 0.00e+00 |


**Comparisons vs. Full Gzip CSV Load (2,000-Draw Bootstrap 95% CIs):**

- **H1 `.npz`:** **`29.6×`** speedup `[26.14, 32.42]` | Python heap cut `91.03%` | **OS Peak RSS cut `26.5%` `[25.34, 27.58]`** (delta `+3.25 MB` vs. `+51.28 MB`).
- **H1 Parquet:** **`19.76×`** speedup `[16.52, 22.89]` | Python heap cut `93.5%` | **OS Peak RSS cut `1.3%` `[-0.26, 2.8]`** *(statistically indistinguishable from zero — native C++ Arrow buffers sit outside `tracemalloc`!)*.
- **H3 `.npz`:** **`80.06×`** speedup `[66.92, 95.89]` | Python heap cut `91.12%` | **OS Peak RSS cut `27.97%` `[26.98, 28.78]`** (delta `+1.22 MB` vs. `+50.01 MB`).
- **H3 Parquet:** **`59.1×`** speedup `[51.49, 73.35]` | Python heap cut `94.38%` | **OS Peak RSS cut `14.67%` `[13.78, 15.64]`**.
- **H4 `.npz`:** **`36.96×`** speedup `[28.82, 43.28]` | Python heap cut `89.31%` | **OS Peak RSS cut `24.88%` `[24.24, 26.09]`** (delta `+2.19 MB` vs. `+44.83 MB`).
- **H4 Parquet:** **`9.22×`** speedup `[8.05, 10.17]` | Python heap cut `82.83%` | **OS Peak RSS cut `-3.57%` `[-5.51, -1.9]`** *(3.6% **higher** total OS RSS than gzip CSV!)*.
- **Unpartitioned SQLite full scan (`H3`):** `893.35 ms`, **`212.38 MB` OS Peak RSS** (`+84.78 MB` delta — confirms RAM blowup!). **Indexed partitioned SQLite (`H4`, `T07` path):** `3,392.24 ms`, `166.20 MB` OS Peak RSS (`+38.28 MB` delta).

![Figure 3: Isolated 6-Trial Latency, OS Peak RSS & Disk Footprint](../figures/fig3_storage_benchmarks.png)

*Figure 3. Measured median latency (A), real process-level OS peak RSS (`ru_maxrss`, B), and on-disk footprint (C) across 6 randomized isolated child subprocesses per mode (`192,000` rows, warm cache). Note how PyArrow's native buffers keep Parquet OS RSS near or above gzip CSV even though `tracemalloc` drops >82%.*

### 2.4 Complete 50-Scenario Matrix (`T01`–`T50`)


| ID | Set | Hyp. | Failure Class | L0 Exit / Err | L0 | L1 | L2 | L3 | L4* | L0 Δβ (%) | L3 ΔLvl (%) | Mechanism |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| T01 | Set A | H1 | Clean Control | 0 (OK) | 100 | 100 | 100 | 100 | 100 | 0.00% | 0.00% | Parameterized, deterministic H1 baseline (OLS SE) |
| T02 | Set A | H1_BOOT | Incomplete Doc | 1 (FileNotFoundError) | 0 | 100 | 100 | 100 | 100 | — | 0.00% | Hardcoded Windows path (C:\\Users\\...) + unpinned bootstrap RNG seed |
| T03 | Set A | H2 | Data / Schema | 1 (KeyError) | 0 | 0 | 0 | 100 | 100 | — | 0.00% | Prose-vs-header mismatch (BUY_SELL vs BUY_SELL_ID) + CSV whitespace |
| T04 | Set A | H2 | Software / Version | 1 (AttributeError) | 0 | 0 | 100 | 100 | 100 | — | 0.00% | Deprecated pandas 1.x DataFrame.append() API failing in pandas 2+/3+ |
| T05 | Set A | H3 | Incomplete Doc | 1 (FileNotFoundError) | 0 | 100 | 100 | 100 | 100 | — | 0.00% | Missing master script / reads unbuilt intermediate CSV path |
| T06 | Set A | H3 | Data / Schema | 1 (ValueError) | 0 | 0 | 0 | 100 | 100 | — | 0.00% | Unstripped CSV whitespace: ACCOUNT_ROLE == 'A' misses ' A' (epsilon fallback) |
| T07 | Set A | H4 | Compute / Memory | 1 (MemoryError) | 0 | 0 | 0 | 100 | 100 | — | — | Naive dense O(N^2) Cartesian timestamp matrix (OS-capped subprocess at L0-L2; indexed partitioned SQLite stream at L3+) |
| T08 | Set A | H4 | Software / Version | 0 (OK) | 75 | 75 | 100 | 100 | 100 | 0.33% | 0.00% | Non-deterministic tie-breaking across identical 10 ms timestamps |
| T09 | Set A | H5 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 284.37% | 16.67% | Semantic omission: fails to exclude pre-Nov 2009 blank AGGRESSOR_FLAG rows |
| T10 | Set A | H5 | Incomplete Doc | 1 (FileNotFoundError) | 0 | 100 | 100 | 100 | 100 | — | 0.00% | Hardcoded macOS path (/Users/phd_student/...) + unpinned RNG seed |
| T11 | Set A | H6 | Coding Bug | 0 (OK) | 50 | 50 | 50 | 50 | 100 | 200.00% | 200.00% | Semantic sign inversion: +1 Seller / -1 Buyer in P&L formula |
| T12 | Set A | H6 | Data / Licensing | 1 (PermissionError) | 0 | 0 | 0 | 0 | 0 | — | — | External licensed Bloomberg settlement file required (restricted / FAQ #2 barred) |
| T13 | Set B | H2 | Clean Control | 0 (OK) | 100 | 100 | 100 | 100 | 100 | 0.00% | 0.00% | Parameterized, deterministic H2 realized-spread baseline |
| T14 | Set B | H3 | Clean Control | 0 (OK) | 100 | 100 | 100 | 100 | 100 | 0.00% | 0.00% | Parameterized, deterministic H3 client volume share baseline |
| T15 | Set B | H4 | Clean Control | 0 (OK) | 100 | 100 | 100 | 100 | 100 | 0.00% | 0.00% | Parameterized, deterministic H4 client realized-spread baseline |
| T16 | Set B | H5 | Clean Control | 0 (OK) | 100 | 100 | 100 | 100 | 100 | 0.00% | 0.00% | Parameterized, deterministic H5 client market-order share baseline |
| T17 | Set B | H6 | Clean Control | 0 (OK) | 100 | 100 | 100 | 100 | 100 | 0.00% | 0.00% | Parameterized, deterministic H6 client relative GTR baseline |
| T18 | Set B | H1 | Incomplete Doc | 1 (FileNotFoundError) | 0 | 100 | 100 | 100 | 100 | — | 0.00% | Windows backslash relative path (data\\raw\\...) failing on POSIX |
| T19 | Set B | H2 | Incomplete Doc | 1 (FileNotFoundError) | 0 | 100 | 100 | 100 | 100 | — | 0.00% | Wrong uncompressed filename extension (.csv instead of .csv.gz) |
| T20 | Set B | H3 | Incomplete Doc | 1 (KeyError) | 0 | 100 | 100 | 100 | 100 | — | 0.00% | Wrong delimiter assumption (comma ',' instead of semicolon ';') |
| T21 | Set B | H1_BOOT | Incomplete Doc | 0 (OK) | 75 | 100 | 100 | 100 | 100 | 0.00% | 0.00% | Unpinned RNG in bootstrap resampling (run-to-run SE drift) |
| T22 | Set B | H5 | Incomplete Doc | 1 (FileNotFoundError) | 0 | 100 | 100 | 100 | 100 | — | 0.00% | Writes intermediate table into non-existent subdirectory without mkdir |
| T23 | Set B | H6 | Incomplete Doc | 1 (FileNotFoundError) | 0 | 100 | 100 | 100 | 100 | — | 0.00% | Assumes wrong working directory (../data/raw relative to missing scripts/) |
| T24 | Set B | H1 | Incomplete Doc | 0 (OK) | 50 | 100 | 100 | 100 | 100 | 0.06% | 0.00% | Manual transcription rounding slip (truncating beta & SE to 1 decimal place) |
| T25 | Set B | H1 | Software / Version | 1 (AttributeError) | 0 | 0 | 100 | 100 | 100 | — | 0.00% | Removed np.float alias in NumPy 2.x (AttributeError) |
| T26 | Set B | H2 | Software / Version | 1 (AttributeError) | 0 | 0 | 100 | 100 | 100 | — | 0.00% | Deprecated DataFrame.iteritems() removed in pandas 2+/3+ (AttributeError) |
| T27 | Set B | H3 | Software / Version | 0 (OK) | 75 | 75 | 100 | 100 | 100 | 0.00% | 0.00% | Population ddof=0 vs sample ddof=2 OLS residual variance mismatch |
| T28 | Set B | H4 | Software / Version | 0 (OK) | 75 | 75 | 100 | 100 | 100 | 3.19% | 0.00% | Unstable tie-breaking across identical 10 ms keys (second random seed) |
| T29 | Set B | H1_BOOT | Software / Version | 0 (OK) | 75 | 75 | 100 | 100 | 100 | 0.00% | 0.00% | Unsorted Python set() iteration order before bootstrap resampling |
| T30 | Set B | H6 | Software / Version | 1 (TypeError) | 0 | 0 | 100 | 100 | 100 | — | 0.00% | Deprecated Series.fillna(method='ffill') removed in pandas 3.x (TypeError) |
| T31 | Set B | H1 | Software / Version | 0 (OK) | 75 | 75 | 100 | 100 | 100 | 0.01% | 0.00% | Silent float32 downcast in price/log-return computation |
| T32 | Set B | H2 | Compute / Memory | 0 (OK) | 100 | 100 | 100 | 100 | 100 | 0.00% | 0.00% | Real O(N^2) Python nested-loop forward-price lookup (1.66M real comparisons; completes within 30s safety cap on 16k/yr slices) |
| T33 | Set B | H3 | Compute / Memory | 1 (MemoryError) | 0 | 0 | 0 | 100 | 100 | — | 0.00% | Real redundant Python dict-of-rows copies (OS RLIMIT_AS 384 MB cap at L0-L2) |
| T34 | Set B | H1_BOOT | Compute / Memory | 1 (TimeoutError) | 0 | 0 | 0 | 100 | 100 | — | 0.00% | Real repeated gzip CSV parsing inside 300-draw bootstrap loop (OS 2s timeout, >1000x margin) |
| T35 | Set B | H6 | Compute / Memory | 1 (MemoryError) | 0 | 0 | 0 | 100 | 100 | — | 0.00% | Real dense buyer/seller cross-join subtraction matrix (OS RLIMIT_AS 256 MB cap) |
| T36 | Set B | H1 | Compute / Memory | 1 (MemoryError) | 0 | 0 | 0 | 100 | 100 | — | 0.00% | Real repeated untyped string-object DataFrame concatenation (OS RLIMIT_AS 384 MB cap) |
| T37 | Set B | H4 | Compute / Memory | 1 (TimeoutError) | 0 | 0 | 0 | 100 | 100 | — | 0.00% | Real unindexed NumPy linear scan per client trade (250M-element deterministic budget, exit 124 at L0-L2) |
| T38 | Set B | H1 | Data / Schema | 1 (KeyError) | 0 | 0 | 0 | 100 | 100 | — | 0.00% | Unstripped leading-space header (' MATCH_PRICE' vs 'MATCH_PRICE') |
| T39 | Set B | H2 | Data / Schema | 1 (KeyError) | 0 | 0 | 0 | 100 | 100 | — | 0.00% | Splits header on '; ' instead of ';', merging AGGRESSOR_FLAG;ACCOUNT_ROLE |
| T40 | Set B | H4 | Data / Schema | 1 (ValueError) | 0 | 0 | 0 | 100 | 100 | — | 0.00% | Unstripped ' Y' filter in AGGRESSOR_FLAG (epsilon fallback drift) |
| T41 | Set B | H5 | Data / Schema | 1 (ValueError) | 0 | 0 | 0 | 50 | 50 | — | 0.16% | String vs int EXPIRATION comparison (' 201812' != 201812) dropping valid rows |
| T42 | Set B | H3 | Data / Licensing | 1 (PermissionError) | 0 | 0 | 0 | 0 | 0 | — | — | Requires proprietary Eurex limit-order-book depth snapshot |
| T43 | Set B | H4 | Data / Licensing | 1 (PermissionError) | 0 | 0 | 0 | 0 | 0 | — | — | Requires licensed Refinitiv/TAQ quote-revision feed |
| T44 | Set B | H1 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 25.19% | 15.51% | Wrong return horizon: uses 5-min AR(1) instead of 1-min AR(1) efficiency |
| T45 | Set B | H2 | Coding Bug | 0 (OK) | 100 | 100 | 100 | 100 | 100 | 0.00% | 50.00% | Isolated half-spread error (spread_factor=1.0 vs 2.0, NO offset): level drops -50.0% while annualized % change is scale-invariant (0.00% diff!) |
| T46 | Set B | H3 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 14.75% | 3.95% | Computes client share of trade COUNT instead of CONTRACT VOLUME (unweighted) |
| T47 | Set B | H4 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 10.60% | 3.92% | Filters ACCOUNT_ROLE == 'P' (non-MM principal) instead of 'A' (client agency) |
| T48 | Set B | H5 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 180.52% | 24.20% | Inverts market-order flag: filters AGGRESSOR_FLAG == 'N' instead of 'Y' |
| T49 | Set B | H6 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 23.98% | 6.29% | Isolated unweighted trade-size error: replaces TRADE_SIZE with 1 (contract multiplier unchanged) |
| T50 | Set B | H6 | Coding Bug | 0 (OK) | 25 | 25 | 25 | 25 | 100 | 59.91% | 767.58% | Isolated asymmetric leg truncation: restricts client GTR to buyer legs only (omits client seller legs) |


---

## Part III: Theoretical Projections & Secondary Literature Status

> **Quarantined Sensitivity Scenarios:** Nothing below is an empirical estimate or a treatment effect. Stratum recovery ranges (`60%–85%`, `20%–40%`, `50%–70%`) are illustrative judgements anchored to Pérignon et al. (2024) aggregate counts—and applying `50%–70%` across all `293` Score-0 tests (including `191` non-patchable blockers) is an optimistic upper bound. Scaling by `29.0%` (*Management Science*) yields `53.0%–60.4%`; scaling by `44.5%` (*AEJ: Applied Economics* mixed confidential/missing/incomplete exclusions) yields `41.5%–47.2%`.

![Figure 4: Empirical Baselines vs Theoretical Projections](../figures/fig4_projections_datawall.png)

*Figure 4. Explicit separation between published `#fincap` aggregate baselines (above dashed line) and judgement-based sensitivity projections (below dashed line).*

---

## Part IV: Limitations, Preregistration v1.0 & AI Assistance Disclosure

### 4.1 Limitations
1. **No raw `#fincap` microdata or private scripts:** Project A checks arithmetic consistency of published aggregates; Project B tests constructed engineering scenarios—neither evaluates real private team packages.
2. **Exploratory pilot & external validity:** Scenarios are designed rather than randomly sampled from published papers; `L4*` is a non-blind oracle check; no synthetic percentage generalizes to academic finance.
3. **Single-language Python & small scale:** `192,000` rows (`~0.027%` of `720M`) under warm OS page cache; cross-language chaining (`mean 1.32`, `max 5`) is not exercised.
4. **Source-verification status (Project A & secondary papers):** Metadata and abstracts of all cited 2024–2026 papers—Schwartz, Andrews & Shapiro (2026, NBER w35782); King, Xu & Yang (2026, `arXiv:2611.09214`); Coqueret, Llull, Oswald, Pérignon, Scheuch & Vilhuber (2026, `arXiv:2607.24372`); Gao & Xiao (2026, `arXiv:2611.25184`, previously misattributed to "Yu"); Miske et al. (2026, *Nature* 652:126–134); Brodeur et al. (2025, IZA DP 17645); Reiss et al. (2026, *Nature Human Behaviour*); Xu & Yang (2026, `arXiv:2602.16733`); Hurlin, Colliard & Pérignon (2024, HAL `hal-04759240`)—have been verified against official publisher/repository pages, but **not audited line-by-line from full PDFs**. Unverified stub `Vilhuber (2025, HDSR)` was removed. For **Project A**, open-access published *RFS* PDF search snippets confirm `52.0%` (`524`), `"11.3%, 2.5%, and 5.2%"` (`114/25/52`, leaving `293`), `"17.0%"` (`171`), `"273"`, `"171 (62.6%)"`, `"117 (68.4%)"`, `"54"`, and top-5 languages. However, direct full-PDF download was blocked in this sandbox and the attached file is an earlier draft manuscript (not the published *RFS* PDF), so full human verification of **Tables 3, 5, and 6, exit-survey cells, Internet Appendix C, and OSF execution reports (`https://osf.io/7zpgx/`)** remains incomplete.

### 4.2 Second Exploratory Pilot (`N = 120`, `1.2M` Rows — Not Confirmatory)
Results under `confirmatory/` are reported in [`confirmatory/CONFIRMATORY_REPORT.md`](../confirmatory/CONFIRMATORY_REPORT.md) (deviations `D1–D14` in [`preregistration/DEVIATIONS.md`](../preregistration/DEVIATIONS.md)). It is explicitly classified as a **second exploratory pilot, not confirmatory** (`L4-Blind: PENDING_HUMAN_REVIEW`, same-session fault/adapter authoring, capability flags). The fake `rng.uniform` SE perturbation at line 233 was replaced with a real 300-draw pairs bootstrap (`archive_v1_fake_se/` preserved for side-by-side comparison).

### 4.3 Authorship, Commit Provenance & AI Assistance Disclosure
The sole human author/maintainer of this repository is `Anshhh07-dy`. Earlier commits (`eda35d6`–`c448b1a`) were recorded unsigned under a placeholder local git config (`Independent Audit Contributors <audit@reproducibility.local>`); that label does **not** represent multiple independent human contributors, and prior commit hashes are left unrewritten to preserve the `prereg-v1.0` tag. Subsequent commits use `Anshhh07-dy <205879868+Anshhh07-dy@users.noreply.github.com>`. An AI coding assistant (**Antigravity / Gemini**) assisted in implementing the statistical audit script, synthetic data generator, estimators, `ExecutionContext`, OS-capped/work-budgeted subprocess worker, isolated RSS benchmarks, 72-test `pytest` suite, figures, and programmatically assembled Markdown/PDF manuscript. All numerical claims in Projects A and B come from deterministic code execution with preserved logs and tests. The human author retains sole responsibility for verifying primary PDFs, statistical assumptions, and final scholarly claims.

---

## Primary Verified References
1. Pérignon, C., Akmansoy, O., Hurlin, C., Dreber, A., Holzmeister, F., Huber, J., Johannesson, M., Kirchler, M., Menkveld, A. J., Razen, M., & Weitzel, U. (2024). *Computational Reproducibility in Finance: Evidence from 1,000 Tests.* **The Review of Financial Studies**, 37(11), 3558–3593. https://doi.org/10.1093/rfs/hhae029
2. `#fincap` Project Coordinators. *Data & Analysis Specification and FAQs.* https://fincap.academy/data_analysis.html (verified December 27, 2026).
3. Menkveld, A. J., et al. (2024). *Nonstandard Errors.* **The Journal of Finance**, 79(3), 2339–2390.
4. Fišar, M., Greiner, B., Huber, C., Katok, E., & Ozkes, A. I. (2024). *Reproducibility in Management Science.* *(As cited in Pérignon et al., 2024.)*
5. Herbert, S. J., Kingi, H., Stanchi, F., & Vilhuber, L. (2023/2024). *The Reproducibility of Economics Research: A Case Study.* *(As cited in Pérignon et al., 2024.)*
