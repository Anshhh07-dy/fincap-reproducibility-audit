# Preregistration v1.0 — Confirmatory Study of Reproducibility Engineering Boundaries in Empirical Finance

- **Preregistration ID:** `FINCAP-REPRO-ENG-PREREG-v1.0`
- **Date Frozen (UTC):** `2026-12-27`
- **Status:** **PREREGISTERED — NOT YET EXECUTED** *(precedes any confirmatory data generation, pipeline authoring, or execution; SHA-256 sealed in `preregistration/preregistration_hash.sha256` and Git tag `prereg-v1.0`)*
- **Relation to Prior Work:** The existing 50-pipeline suite (`T01`–`T50`, commit `eda35d6`) is classified strictly as **exploratory / pilot**. No result from `eda35d6` enters the confirmatory analysis dataset below.

---

## 1. Research Question & Falsifiable Hypotheses

**Core Research Question (Confirmatory Study):** *In a blinded, multi-fault synthetic microstructure benchmark with realistic empirical failure weights, to what extent do conventional mechanical workflow engineering layers (L1–L3) eliminate computational failures, and do semantic coding errors and data-access restrictions persist independently of mechanical engineering?*

- **H-P1 (Mechanical Resolution):** Layer `L3` (combined L1 DAG/docs/seeds + L2 locked environment/deterministic execution + L3 schema contracts/columnar streaming) achieves a strictly higher exact-match rate than `L0` on the **mechanical-only** failure stratum (documentation, software/version, compute/memory, schema/whitespace), with paired McNemar `p < 0.001` (Holm–Bonferroni adjusted).
- **H-P2 (Silent-Bug Persistence Through L1–L3 — Primary Boundary Claim):** On the **semantic-bug** stratum (single-fault and multi-fault pipelines containing at least one domain/formula/filter error), `L3` produces a **non-inferiorly high clean-exit (`exit_code = 0`) failure rate** — i.e., mechanical engineering converts crashes into *reproducibly wrong* outputs rather than catching semantic errors (`exact_match(L3 | semantic) ≈ 0%`, equivalence margin `±2 pp`).
- **H-P3 (Data-Access Wall Persistence):** On the **restricted/external-data** stratum, `L3` *and* blinded `L4` code review yield `0%` unconditional exact match unless paired with a distinct access intervention (schema-matched pseudo-data smoke test or authorized enclave execution).
- **H-P4 (Multi-Fault Non-Additivity):** On pipelines combining *both* a mechanical defect and a semantic defect, `L1`–`L3` increases `exit_code = 0` silent-drift prevalence relative to `L0` (moving items from overt `Score 0` crashes into covert `Score 25–75` numerical errors!).
- **H-P5 (Columnar Streaming Efficiency — Measured Under Both Python Heap and OS RSS):** On the clean and `L3`-remediated workloads scaled to `1,000,000+` trade-leg rows, Hive-partitioned Parquet streaming reduces median **OS RSS peak memory** and **wall-clock latency** relative to full gzipped CSV loading (one-sided bootstrap lower 95% CI > 1.0× speedup and > 20% RSS reduction) while maintaining `max(|Δβ|, |ΔSE|) ≤ 1e-10`.

---

## 2. Failure Scenarios & Blinded Sampling Frame (`N = 120` Pipelines)

A **separate generator/author** (or frozen randomized defect injector using a newly revealed seed `PREREG_SEED` **not** used in `eda35d6`) constructs `N = 120` pipelines spanning all six `#fincap` hypotheses (`H1`–`H6`, `20` pipelines per hypothesis):

| Stratum | Count | Share | Description |
|---|---:|---:|---|
| **S0 — Clean Controls** | 12 | 10.0% | 2 clean pipelines per hypothesis (one OLS SE, one bootstrap/alternate implementation) |
| **S1 — Documentation / Path / Seed Defects** | 18 | 15.0% | Hardcoded paths, wrong cwd, missing DAG steps, unpinned RNGs, missing mkdir, manual rounding |
| **S2 — Software / Version / Non-Determinism** | 18 | 15.0% | Deprecated NumPy/pandas APIs, unstable tie-breaking, `ddof` mismatch, hash-order sets, float32 truncation |
| **S3 — Compute / Memory Bottlenecks** | 12 | 10.0% | $O(N^2)$ joins/loops, repeated `.csv.gz` parsing, redundant dict/string copies |
| **S4 — Mechanical Schema / Delimiter Defects** | 12 | 10.0% | Header mismatch (`BUY_SELL` vs `BUY_SELL_ID`), leading whitespace, merged `;` header, string/int type mismatch |
| **S5 — Semantic Coding Bugs (Single-Fault)** | 18 | 15.0% | Unfiltered pre-Nov 2009 blanks, sign flips, half vs. full spread, count vs. volume, wrong role/flag, missing multiplier, double counting |
| **S6 — Multi-Fault Interactions (Mechanical + Semantic)** | 18 | 15.0% | Random pairs combining 1 defect from `S1`–`S4` + 1 defect from `S5` (directly tests **H-P4**!) |
| **S7 — Data-Access / Licensing Restrictions** | 12 | 10.0% | Proprietary external feeds, NDA-restricted tables, deleted microdata partitions |
| **Total** | **120** | **100.0%** | **Stratified `20` per hypothesis (`H1`–`H6`)** |

**Scale-Up Dataset:** Synthetic SX5E benchmark scaled from `192,000` rows to **`1,200,000` trade-leg rows** (`50,000` matched trades/year × `12` years, fresh seed drawn at execution from a public beacon or documented `secrets` hash) preserving all byte-for-byte `#fincap` schema quirks. At least one cross-language subset (`12` pipelines) will test Python→R or Python→SQLite/DuckDB serialization boundaries.

---

## 3. Interventions (Strictly Defined & Blinded)

1. **`L0` — Frozen Baseline:** Untouched pipeline executed as submitted in a clean container.
2. **`L1` — Scripting, DAG & Documentation:** Single-entry runner, OS-independent relative paths, explicit file formats/delimiters, top-level seeded RNG, automated numeric export (no code-logic edits).
3. **`L2` — Environment Pinning & Deterministic Execution:** Frozen container image + exact lockfile + static linting (`repscan`-style patterns) + deterministic composite-key sorting + explicit `float64` / `datetime64[ns]` casting.
4. **`L3` — Schema Contracts & Partitioned Columnar Streaming:** Strict ingestion validator (column names, whitespace stripping, dtype/enum/structural-break checks) + Hive-partitioned Parquet streaming (`PyArrow` / `DuckDB`).
5. **`L4-Blind` — Blinded Semantic Review (NOT Oracle Replacement!):** Independent human reviewer (or documented protocol-blinded auditor) who **does not know which pipelines contain injected defects** inspects `L3` code + data specification and writes domain unit tests. *(This replaces the tautological oracle `L4` used in the pilot!)*
6. **`L4-AI` — Optional Exploratory Comparison Arm:** Human-supervised LLM code review under identical blinded prompt constraints, scored strictly separately from `L4-Blind` to measure false-positive and false-negative bug-detection rates.

---

## 4. Success Criteria (Primary & Secondary Outcomes)

- **Primary Outcome (`Y_exact`):** Binary indicator equal to `1` iff `exit_code == 0`, both `β` and `SE` are finite, AND `max(|β − β_ref| / max(|β_ref|, 1e-12), |SE − SE_ref| / max(|SE_ref|, 1e-12)) ≤ 1e-6`.
- **Co-Primary Diagnostic Outcome (`Y_silent_drift`):** Binary indicator equal to `1` iff `exit_code == 0` AND `Y_exact == 0` (*covert failure*).
- **Secondary Outcomes:**
  - `Y_consequential`: Sign reversal OR change in two-sided `|t| > 1.96` significance relative to gold-standard reference.
  - `Pérignon 0–100 Score`: Ordinal rubric (`0, 25, 50, 75, 100`).
  - `Detection Recall / Precision` (for `L4-Blind` & `L4-AI` only): True positive semantic-bug detections vs. false alarms on clean controls.
  - `Latency & Dual Memory`: Median of `5` warm-checked timed trials (`perf_counter` ms), **Python heap peak (`tracemalloc` MB)**, AND **OS maximum RSS (`resource.getrusage(RUSAGE_SELF).ru_maxrss` / subprocess `/usr/bin/time -v` MB)**, plus on-disk bytes.

---

## 5. Statistical Analysis Plan (Locked Prior to Execution)

1. **Matched Layer Comparisons:** Omnibus **Cochran's Q test** across `L0, L1, L2, L3, L4-Blind` on all `120` matched pipelines, followed by pairwise **exact McNemar tests** (`L0→L1`, `L1→L2`, `L2→L3`, `L0→L3`, `L3→L4-Blind`) with **Holm–Bonferroni multiplicity adjustment** (`family-wise α = 0.05`).
2. **Proportion Confidence Intervals:** Exact **Wilson score 95% CIs** for every stratum × layer rate (never reporting point estimates without uncertainty bounds).
3. **Multi-Fault Shift Test (H-P4):** Paired exact McNemar test on `Y_silent_drift` comparing `L0` vs. `L3` specifically within stratum `S6` (`n = 18`).
4. **Effect-Size Reporting Rule:** Always state the **exact formula** alongside every effect size (e.g., risk difference in percentage points with Newcombe paired 95% CI; if reporting `d`, specify paired `d_z` vs. OR-converted Hasselblad–Hedges `d_OR` explicitly).
5. **Performance Ratios (H-P5):** **10,000-draw nonparametric bootstrap** 95% CIs for speedup (`median_ms_base / median_ms_col`) and peak memory reduction (`1 − peak_col / peak_base`) reported separately for `tracemalloc` and OS RSS.
6. **Prevalence Reweighting Sensitivity (Anti-Tautology Guardrail):** Rather than reporting only equal-stratum totals, reweight stratum resolution rates using **three external empirical prevalence priors** (low-semantic, balanced, high-NDA regimes) via Monte Carlo simulation (`10,000` draws) to show how real-world reproducibility ceilings depend on *underlying failure mix*, not synthetic benchmark counts!
7. **Deviations & Stopping Rules:** Any deviation from Sections 2–5 (bug fix, timeout change, package patch) must be logged in `preregistration/DEVIATIONS.md` with timestamp, rationale, and **both** original and amended results reported side by side.
8. **Negative-Result Commitment:** All results—including any failure of `L1`–`L3` or poor detection recall by `L4-Blind` / `L4-AI`—will be published unchanged.
