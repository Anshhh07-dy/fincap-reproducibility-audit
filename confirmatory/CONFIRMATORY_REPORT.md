# Confirmatory Study Report — Automated Arms (`L0`–`L3`, `H-P1` through `H-P5`)

- **Preregistration ID:** `FINCAP-REPRO-ENG-PREREG-v1.0` ([`preregistration/PREREGISTRATION_v1.0.md`](../preregistration/PREREGISTRATION_v1.0.md), Git tag `prereg-v1.0`, SHA-256 `dbec373ef9ce93228082d40c5e3626abb78373d3a53e94c19f4e28d57d474228` — **unmodified**).
- **Deviations & Code Audit Log:** [`preregistration/DEVIATIONS.md`](../preregistration/DEVIATIONS.md) (**D1–D12** plus complete line-by-line inventory of every hardcoded offset, fallback, or simulated trigger in `confirmatory/`).
- **`L4-Blind` Human Semantic Review Status:** **`PENDING_HUMAN_REVIEW`** *(not simulated by AI; `L4-AI` also deferred per D2).*
- **Dataset:** `1,200,000` synthetic SX5E trade-leg rows (`50,000` matched trades / `100,000` rows per year, `2007–2018`), fresh CSPRNG seed `5030954172217701048`, generated in `22.38 s` ([`confirmatory/data/manifest_1p2m.json`](data/manifest_1p2m.json)). Raw/processed binaries are gitignored (D4) and byte-reproducible from `confirmatory/generate_1p2m_dataset.py` with the logged seed.

> [!IMPORTANT]
> This report separates **executed automated results (`L0`–`L3`, `H-P1`–`H-P5`)** from the unexecuted human-review arm (`L4-Blind: PENDING_HUMAN_REVIEW`). The `120` scenarios remain **constructed synthetic benchmarks** (authored deterministically in the same repository session, D5), not an empirical sample of published finance papers. Consequently, the central defensible claim is the **failure-class boundary**—conventional mechanical engineering resolves accidental fragility while shifting multi-fault pipelines into silent semantic errors and leaving data-access restrictions untouched—**not** any single aggregate exact-match percentage.

---

## 1. Synthetic `1.2M`-Row Reference Estimates & Storage Footprint

| Metric | Annualized `β` (%/yr) | `SE` | `t`-stat | Mean Level |
|---|---:|---:|---:|---:|
| `H1` (OLS SE) | `+1.6039` | `0.1108` | `+14.47` | `+0.7391` |
| `H1_BOOT` (300 draws, seed 42) | `+1.6039` | `0.1125` | `+14.25` | `+0.7391` |
| `H2` (realized spread, 2009–2018) | `-5.1085` | `0.2757` | `-18.53` | `+4.7917` |
| `H3` (client volume share) | `+5.2047` | `0.2002` | `+25.99` | `+0.4060` |
| `H4` (client realized spread, 2009–2018) | `-4.9015` | `0.3197` | `-15.33` | `+4.8322` |
| `H5` (client MO share, 2009–2018) | `+2.6229` | `0.0589` | `+44.55` | `+0.4465` |
| `H6` (client gross trading revenue) | `+0.1640` | `9.3199` | `+0.02` | `+0.2268` |

*On-disk size (`1,200,000` rows, [`manifest_1p2m.json`](data/manifest_1p2m.json)):* raw `.csv.gz` `10,542,043 B` (`10.54 MB`), typed `.npz` `4,135,622 B` (**`-60.77%`**), Hive Parquet `zstd` `5,900,586 B` (**`-44.03%`**), indexed SQLite `98,254,848 B` (**`+832.03%`**).

---

## 2. Hypothesis-by-Hypothesis Outcomes (`N = 120`, `480` Blind `L0`–`L3` Runs)

| Hypothesis | Preregistered Test | Observed Result | Verdict (w/ Caveats) |
|---|---|---|---|
| **Omnibus** | Cochran's Q across `L0–L3` (`L4-Blind` omitted, D1) | `Q = 112.9787`, `df = 3`, `p = 2.507e-24` | Rejects equal exact-match rates across `L0–L3` |
| **H-P1** | Mechanical stratum `S1–S4` (`n = 60`), `L0` vs `L3` exact McNemar | `L0 = 8.33% (5/60)` → `L3 = 100.0% (60/60)`, `b = 55, c = 0`, `RD = +91.67 pp` (Wald 95% CI `[84.67, 98.66]`), `p_exact = 5.551e-17` | **Supported** *(subject to D5, D6, and `unseeded_rng`/toy-trigger caveats in `DEVIATIONS.md`)* |
| **H-P2** | Semantic strata `S5 + S6` (`n = 36`) at `L3` | Clean exit (`exit_code = 0`): **`36/36 (100.0%)`**. Silent `%`-change failure: **`32/36 (88.89%`, Wilson 95% CI `[74.69, 95.59]`)**. Silent raw-level failure: **`36/36 (100.0%`, Wilson 95% CI `[90.36, 100.0]`)**. | **Supported on raw level (`0/36` exact); nuanced on `%`-change** — 4 pure `half_spread` cases (`H2`/`H4` × `S5`/`S6`) are scale-invariant in `%` change while off by `-50%` in level (no formal TOST run, D7) |
| **H-P3** | Data-access stratum `S7` (`n = 12`) at `L3` | **`0/12 (0.0%`, Wilson 95% CI `[0.0, 24.25]`)** exact match; **`12/12`** `PermissionError` crashes | **Supported at `L0–L3`** (`L4-Blind` pending, D1) |
| **H-P4** | Multi-fault stratum `S6` (`n = 18`), `Y_silent_drift` `L0` vs `L3` | `%`-change metric: `L0 = 0.0% (0/18)` → `L3 = 88.89% (16/18)`, `b = 16, c = 0`, `RD = +88.89 pp` (Wald CI `[74.37, 103.41]`), `p_exact = 3.052e-05`. Raw level: `0.0% (0/18)` → `100.0% (18/18)`, `b = 18, c = 0`, `p_exact = 7.629e-06`. | **Supported** — fixing mechanical crashes moves 100% of `S6` from overt failures to covert outputs *(note Wald upper CI >100%, D8)* |
| **H-P5** | Hive Parquet vs gzip CSV at `1.2M` rows (`>1.0×` speedup & `>20%` OS RSS cut, `max(|Δβ|, |ΔSE|) ≤ 1e-10`) | `H3 Parquet`: `79.09× [57.24, 89.88]`, OS RSS cut **`22.62% [20.58, 23.90]`**; `H4 Parquet`: `4.17× [3.33, 4.51]`, OS RSS cut **`2.92% [0.11, 4.87]`** (both `dB = 0.00e+00`, `dSE = 0.00e+00`). By contrast, **typed `.npz`** gives `244.78×` / `37.32%` (`H3`) and `47.21×` / `36.85%` (`H4`) OS RSS cuts. | **Partially supported / mixed (negative result on `H4`)**: Parquet passes `H3` (`22.62%`, lower CI `20.58%`) but **fails the `>20%` OS RSS threshold on `H4` (`2.92%`)**; two-sided CIs, warm cache, `H3`/`H4` only (D9) |

### Pairwise Exact McNemar Across All `N = 120` Scenarios (Holm–Bonferroni Adjusted)

| Contrast | Before → After | `RD` (pp, Wald 95% CI) | `b` / `c` | `p_raw` | `p_holm` |
|---|---|---|---:|---:|---:|
| `L0 → L1` | `15.83% → 31.67%` | `+15.83 [9.30, 22.36]` | `19 / 0` | `3.815e-06` | `7.629e-06` |
| `L1 → L2` | `31.67% → 45.83%` | `+14.17 [7.93, 20.41]` | `17 / 0` | `1.526e-05` | `1.526e-05` |
| `L2 → L3` | `45.83% → 63.33%` | `+17.50 [10.70, 24.30]` | `21 / 0` | `9.537e-07` | `2.861e-06` |
| `L0 → L3` | `15.83% → 63.33%` | `+47.50 [38.57, 56.43]` | `57 / 0` | `1.388e-17` | `5.551e-17` |

*(No single aggregate total such as `76/120 = 63.3%` should be generalized beyond this constructed sampling frame — see prevalence reweighting below.)*

---

## 3. Stratum × Layer Breakdown (`confirmatory_analysis.json`)

| Stratum | `L0` Exact `[CI]` | `L1` Exact `[CI]` | `L2` Exact `[CI]` | `L3` Exact `[CI]` | `L3` Silent `%` / Level / Crash |
|---|---|---|---|---|---|
| `S0` Clean Controls (`n=12`) | `12/12` (`100%`) `[75.8–100]` | `12/12` (`100%`) `[75.8–100]` | `12/12` (`100%`) `[75.8–100]` | `12/12` (`100%`) `[75.8–100]` | `0` / `0` / `0` |
| `S1` Docs / Paths / Seeds (`n=18`) | `0/18` (`0%`) `[0–17.6]` | `18/18` (`100%`) `[82.4–100]` | `18/18` (`100%`) `[82.4–100]` | `18/18` (`100%`) `[82.4–100]` | `0` / `0` / `0` |
| `S2` Software / Det. (`n=18`) | `2/18` (`11.1%`) `[3.1–32.8]` | `2/18` (`11.1%`) `[3.1–32.8]` | `18/18` (`100%`) `[82.4–100]` | `18/18` (`100%`) `[82.4–100]` | `0` / `0` / `0` |
| `S3` Compute / Memory (`n=12`) | `3/12` (`25.0%`) `[8.9–53.2]` | `3/12` (`25.0%`) `[8.9–53.2]` | `3/12` (`25.0%`) `[8.9–53.2]` | `12/12` (`100%`) `[75.8–100]` | `0` / `0` / `0` |
| `S4` Schema / Whitespace (`n=12`) | `0/12` (`0%`) `[0–24.3]` | `0/12` (`0%`) `[0–24.3]` | `0/12` (`0%`) `[0–24.3]` | `12/12` (`100%`) `[75.8–100]` | `0` / `0` / `0` |
| `S5` Semantic Single-Fault (`n=18`) | `2/18` (`11.1%`) `[3.1–32.8]` | `2/18` (`11.1%`) `[3.1–32.8]` | `2/18` (`11.1%`) `[3.1–32.8]` | `2/18` (`11.1%`) `[3.1–32.8]` | `16` / **`18`** / `0` |
| `S6` Multi-Fault Mech+Sem (`n=18`) | `0/18` (`0%`) `[0–17.6]` | `1/18` (`5.6%`) `[1.0–25.8]` | `2/18` (`11.1%`) `[3.1–32.8]` | `2/18` (`11.1%`) `[3.1–32.8]` | `16` / **`18`** / `0` |
| `S7` Data-Access / NDA (`n=12`) | `0/12` (`0%`) `[0–24.3]` | `0/12` (`0%`) `[0–24.3]` | `0/12` (`0%`) `[0–24.3]` | `0/12` (`0%`) `[0–24.3]` | `0` / `0` / **`12`** |

*Note:* `S3` at `L0–L2` had 9 real OS-capped failures (`3` `cartesian` `MemoryError`, `3` `cross_join` `MemoryError`, `3` `dict_blowup` `TimeoutError`) and `3` `nested_loop` runs that finished within the `1.8 s` timeout on `100k`-row slices.

![Stratum x Layer Heatmap and Monte Carlo Prevalence Reweighting](figures/cfig1_stratum_heatmap.png)

---

## 4. Monte Carlo Prevalence-Reweighted `L3` Ceilings (`10,000` draws)

Using Jeffreys posteriors `Beta(k + 0.5, n - k + 0.5)` (D11) across three illustrative external failure-mix priors (judgement-based scenario weights, not empirically estimated from a random sample of papers):

| Prevalence Regime | `L3` Exact (`%`-change) Mean `[95% CI]` | `L3` Strict Level Exact Mean `[95% CI]` |
|---|---|---|
| Low-Semantic / Open Data (`5%` Sem, `5%` NDA) | `83.67% [78.98, 86.45]` | `82.61% [78.12, 85.13]` |
| Balanced / `#fincap`-like (`20%` Sem, `10%` NDA) | `70.72% [66.63, 74.18]` | `68.58% [64.68, 71.35]` |
| High-NDA / Proprietary (`15%` Sem, `40%` NDA) | `47.01% [43.36, 53.26]` | `45.51% [42.07, 51.82]` |

---

## 5. `H-P5`: `1,200,000`-Row Isolated Dual-Memory Benchmark (`5` Trials/Mode)

Each trial ran in a fresh randomized isolated child subprocess (`OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`; warm OS page cache; `10,000` percentile bootstrap draws). All 30 runs matched `reference_1p2m.json` with **`max_abs_diff_beta = 0.00e+00`** and **`max_abs_diff_se = 0.00e+00`**.

| Hyp. | Mode | Median Time (ms) `[IQR]` | Speedup vs. Gzip `[95% CI]` | `tracemalloc` Peak (MB) | OS Peak RSS (MB) `(Δ)` | OS RSS Cut `[95% CI]` |
|---|---|---:|---:|---:|---:|---:|
| `H3` | `gzip_csv_stream` | `15,297.01 [15,105.72, 15,733.45]` | `1.00×` | `10.290` | `205.42 (+77.27)` | — |
| `H3` | `npz_stream` | `62.49 [59.97, 69.25]` | **`244.78× [216.08, 265.98]`** | `1.041` (`-89.88%`) | `128.75 (+0.59)` | **`37.32% [35.81, 38.36]`** |
| `H3` | `parquet_stream` | `193.40 [185.11, 256.35]` | `79.09× [57.24, 89.88]` | `0.951` (`-90.76%`) | `158.96 (+30.81)` | `22.62% [20.58, 23.90]` |
| `H4` | `gzip_csv_stream` | `15,313.10 [15,094.14, 15,471.35]` | `1.00×` | `10.577` | `205.37 (+77.21)` | — |
| `H4` | `npz_stream` | `324.36 [322.43, 335.83]` | **`47.21× [37.60, 51.02]`** | `2.614` (`-75.29%`) | `129.69 (+1.54)` | **`36.85% [36.41, 37.62]`** |
| `H4` | `parquet_stream` | `3,672.71 [3,647.73, 3,748.86]` | `4.17× [3.33, 4.51]` | `8.828` (`-16.54%`) | `199.36 (+71.21)` | **`2.92% [0.11, 4.87]`** |

![H-P4 Multi-Fault Shift and H-P5 Dual Memory Benchmark at 1.2M Rows](figures/cfig2_multifault_and_rss_1p2m.png)

*Why `H4 parquet_stream` underperforms:* PyArrow/pandas string-to-categorical mapping (`buy_sell_id`, `aggressor_flag`, `account_role`) allocates native C++ Arrow buffers and intermediate pandas string arrays outside Python's `tracemalloc` heap, erasing most OS RSS savings over gzipped CSV (`199.36 MB` vs `205.37 MB`). Integer-encoded `.npz` avoids string decoding entirely (`+1.54 MB` RSS delta over the ~`128 MB` Python/NumPy runtime baseline).

---

## 6. Key Limitations & Open Requirements

1. **`L4-Blind` and `L4-AI` remain unexecuted (D1–D2):** True semantic-bug detection recall and precision require independent human reviewers (or an isolated session) blind to which scenarios contain defects.
2. **Known simulated/toy triggers inside `run_confirmatory_120.py`:** As audited line-by-line in [`preregistration/DEVIATIONS.md`](../preregistration/DEVIATIONS.md), `unseeded_rng` (lines 230–233) applies a synthetic uniform SE multiplier at `L0` rather than an unseeded bootstrap, `whitespace_filter` uses a 3-element toy `Series`, `missing_mkdir` writes a temp `"ok\n"` file, and `pd_append`/`pd_iteritems`/`pd_fillna`/`np_float` trigger deprecated APIs on 1-row toys. Per instructions, `confirmatory_120_runs.csv` was kept unchanged and these items are disclosed rather than silently patched.
3. **Single-language, warm-cache, synthetic-scale scope:** Python + NumPy/pandas/PyArrow only (no R/DuckDB cross-language run, D3); warm Linux page cache (D9); `1.2M` synthetic rows (`0.17%` of the 720M-row `#fincap` archive); deterministic cyclic defect assignment by the same session/author (D5).
4. **Statistical details:** Wald paired 95% CIs used instead of Newcombe paired CIs (D8, yielding `103.41%` upper bound on `H-P4` `%`-change); no formal TOST equivalence test for `H-P2` (D7); Jeffreys `Beta(k+0.5, n-k+0.5)` prior used (D11).
