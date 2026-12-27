# Second Exploratory Pilot Report (`N = 120`, `1.2M` Synthetic Rows) — **NOT Confirmatory**

> [!WARNING]
> **Classification Correction — Second Exploratory Pilot, NOT a Confirmatory Study:**
> Although this directory was drafted under `confirmatory/` while referencing `preregistration/PREREGISTRATION_v1.0.md` (Git tag `prereg-v1.0`, SHA-256 `dbec373ef9ce93228082d40c5e3626abb78373d3a53e94c19f4e28d57d474228` — **unmodified**), it **does not qualify as a confirmatory test** because:
> 1. **Same author/session** designed both the fault scenarios and the remediation adapters (deterministic cyclic assignment, **D5**).
> 2. **`L4-Blind` human semantic review is not executed** (`PENDING_HUMAN_REVIEW`, **D1**; `L4-AI` also deferred, **D2**).
> 3. **Boolean capability flags (`l1_*`–`l3_*`)** in `ExecutionContext` decide which engineered adapter fixes each scenario class (**D13**).
>
> Accordingly, **the `H-P1` (`8.3% → 100.0%`) and `H-P4` (`0/18 → 16/18`) progression counts and tiny McNemar/Cochran p-values are expected by design**—they confirm internal consistency of the constructed test harness, **not** empirical prevalence or causal evidence about academic finance. The non-trivial empirical/engineering findings here are **(a)** the `H4 Parquet` negative OS-RSS result (`2.92%` reduction, failing the `>20%` threshold), **(b)** scale-invariant multiplicative `half_spread` errors (`0.00%` `%`-change error vs. `-50%` level error), and **(c)** the real byte-for-byte side-by-side bootstrap comparison below.

- **Deviations & Audit Log:** [`preregistration/DEVIATIONS.md`](../preregistration/DEVIATIONS.md) (**D1–D14** + full line-by-line inventory of hardcoded/toy triggers).
- **Dataset:** `1,200,000` synthetic SX5E trade-leg rows (`50,000` matched trades / `100,000` rows per year, `2007–2018`), fresh CSPRNG seed `5030954172217701048`, generated in `22.38 s` ([`confirmatory/data/manifest_1p2m.json`](data/manifest_1p2m.json)). Binaries are gitignored (**D4**).

---

## 1. Side-by-Side Fix: Fake Uniform SE vs. Real 300-Draw Pairs Bootstrap (`unseeded_rng`)

In the initial run (preserved unmodified in [`results/archive_v1_fake_se/`](results/archive_v1_fake_se/)), line 233 of `run_confirmatory_120.py` multiplied analytical OLS `SE` by `1 + rng.uniform(0.015, 0.085)` at `L0`. That simulated perturbation has been **replaced** with a genuine 300-draw pairs bootstrap (`bootstrap_ols_se(x_arr, y_arr, draws=300, seed=ctx.l1_fixed_seed)` — `seed=None` at `L0`, `seed=42` at `L1–L3`), evaluated against clean seeded bootstrap references saved in [`results/reference_1p2m_boot.json`](results/reference_1p2m_boot.json).

| Scenario | Layer | Hyp. | Old Score (Fake Uniform SE) | New Score (Real 300-Draw Bootstrap) | Old → New Runtime (ms) | Aggregate Impact |
|---|---|---|---:|---:|---:|---|
| `C023` | `L0` | `H2` | `75` (`silent`) | `75` (`silent`) | `145.35 → 173.73` | Unchanged |
| `C063` | `L0` | `H4` | `75` (`silent`) | `75` (`silent`) | `149.52 → 162.46` | Unchanged |
| **`C103`** | **`L0`** | **`H6`** | **`75` (`silent`)** | **`50` (`silent`)** | **`117.42 → 181.19`** | **`H6` noisy series exceeds `10%` real bootstrap SE spread (`fake 1.5–8.5%` cap could never reach `50`)** |
| `C023`, `C063`, `C103` | `L1–L3` | `H2/H4/H6` | `100` | `100` | `113–148 → 146–180` | Deterministic `seed=42` match |
| All 480 rows | `L0–L3` | `H1–H6` | `19 / 38 / 55 / 76` | **`19 / 38 / 55 / 76`** | — | `confirmatory_analysis.json` **byte-identical** to `archive_v1_fake_se/` |

---

## 2. `1,200,000`-Row Dual-Memory Benchmark (`H-P5`, `5` Isolated Trials/Mode)

Each trial ran in a fresh randomized isolated child subprocess (`OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`; warm OS page cache; `10,000` percentile bootstrap draws). All 30 runs matched [`reference_1p2m.json`](results/reference_1p2m.json) with **`max_abs_diff_beta = 0.00e+00`** and **`max_abs_diff_se = 0.00e+00`**.

| Hyp. | Mode | Median Time (ms) `[IQR]` | Speedup vs. Gzip `[95% CI]` | `tracemalloc` Peak (MB) | OS Peak RSS (MB) `(Δ)` | OS RSS Cut `[95% CI]` |
|---|---|---:|---:|---:|---:|---:|
| `H3` | `gzip_csv_stream` | `15,297.01 [15,105.72, 15,733.45]` | `1.00×` | `10.290` | `205.42 (+77.27)` | — |
| `H3` | `npz_stream` | `62.49 [59.97, 69.25]` | **`244.78× [216.08, 265.98]`** | `1.041` (`-89.88%`) | `128.75 (+0.59)` | **`37.32% [35.81, 38.36]`** |
| `H3` | `parquet_stream` | `193.40 [185.11, 256.35]` | `79.09× [57.24, 89.88]` | `0.951` (`-90.76%`) | `158.96 (+30.81)` | `22.62% [20.58, 23.90]` |
| `H4` | `gzip_csv_stream` | `15,313.10 [15,094.14, 15,471.35]` | `1.00×` | `10.577` | `205.37 (+77.21)` | — |
| `H4` | `npz_stream` | `324.36 [322.43, 335.83]` | **`47.21× [37.60, 51.02]`** | `2.614` (`-75.29%`) | `129.69 (+1.54)` | **`36.85% [36.41, 37.62]`** |
| `H4` | `parquet_stream` | `3,672.71 [3,647.73, 3,748.86]` | `4.17× [3.33, 4.51]` | `8.828` (`-16.54%`) | `199.36 (+71.21)` | **`2.92% [0.11, 4.87]`** *(fails `>20%`)* |

*Disk footprint (`1,200,000` rows):* raw `.csv.gz` `10,542,043 B`, `.npz` `4,135,622 B` (**`-60.77%`**), Parquet `zstd` `5,900,586 B` (**`-44.03%`**), indexed SQLite `98,254,848 B` (**`+832.03%`**).

*Why `H4 parquet_stream` underperforms:* PyArrow/pandas string decoding (`buy_sell_id`, `aggressor_flag`, `account_role`) allocates native C++ Arrow buffers outside `tracemalloc`, erasing nearly all OS RSS savings over gzipped CSV (`199.36 MB` vs. `205.37 MB`). Integer-encoded `.npz` avoids string decoding entirely (`+1.54 MB` RSS delta over the ~`128 MB` runtime baseline).

---

## 3. Harness Verification Checks (Expected by Design — *Not* Empirical Prevalence)

Because faults and `ExecutionContext` capability flags were co-authored in the same session, the following transitions verify internal consistency of the harness rather than testing an external hypothesis:

| Check | Observed Harness Behavior | Caveat |
|---|---|---|
| **Omnibus (`L0–L3`, `N=120`)** | Cochran's `Q = 112.9787`, `df = 3`, `p = 2.507e-24` | Expected by design; `L4-Blind` omitted (**D1**) |
| **`S1–S4` (`n=60`, `H-P1`)** | `L0 = 8.33% (5/60)` → `L3 = 100.0% (60/60)`, `RD = +91.67 pp`, `p_exact = 5.551e-17` | **Expected by design** (`l1_*`–`l3_*` flags cover `S1–S4`, **D13**) |
| **`S5 + S6` (`n=36`, `H-P2`)** | Clean exit `36/36 (100%)`; `%`-change silent error `32/36 (88.89%, [74.69, 95.59])`; raw-level silent error `36/36 (100%, [90.36, 100.0])` | 4 pure `half_spread` cases pass `%`-change while off by `-50%` in level |
| **`S7` (`n=12`, `H-P3`)** | `0/12` exact (`PermissionError`, Wilson CI `[0.0, 24.25]`) | Simulated access block |
| **`S6` multi-fault (`n=18`, `H-P4`)** | `Y_silent_drift`: `0/18 → 16/18 (88.89%)`, Wald CI `[74.37, 103.41]`, `p = 3.052e-05`; raw level `0/18 → 18/18` | **Expected by design** once mechanical crashes are bypassed (**D8**, **D13**) |

Pairwise Holm–Bonferroni exact McNemar across `N = 120`: `L0→L1` `15.83%→31.67%` (`b=19, c=0, p_holm=7.629e-06`), `L1→L2` `31.67%→45.83%` (`b=17, c=0, p_holm=1.526e-05`), `L2→L3` `45.83%→63.33%` (`b=21, c=0, p_holm=2.861e-06`), `L0→L3` `15.83%→63.33%` (`b=57, c=0, p_holm=5.551e-17`).

![Second Exploratory Pilot Stratum Heatmap and Prevalence Reweighting](figures/cfig1_stratum_heatmap.png)

![Second Exploratory Pilot Multi-Fault Shift and Dual-Memory Benchmark](figures/cfig2_multifault_and_rss_1p2m.png)

---

## 4. Illustrative Prevalence-Reweighted `L3` Ceilings (`10,000` Draws, Jeffreys Beta Posteriors)

| Judgement-Based Weighting Prior | `L3` Exact (`%`-change) Mean `[95% CI]` | `L3` Strict Level Exact Mean `[95% CI]` |
|---|---|---|
| Low-Semantic / Open Data (`5%` Sem, `5%` NDA) | `83.67% [78.98, 86.45]` | `82.61% [78.12, 85.13]` |
| Balanced / `#fincap`-like (`20%` Sem, `10%` NDA) | `70.72% [66.63, 74.18]` | `68.58% [64.68, 71.35]` |
| High-NDA / Proprietary (`15%` Sem, `40%` NDA) | `47.01% [43.36, 53.26]` | `45.51% [42.07, 51.82]` |

*(Illustrative sensitivity only—neither the stratum rates nor the prior weights come from a random sample of published papers.)*

---

## 5. Remaining Open Limitations
1. `L4-Blind` and `L4-AI` are unexecuted (**D1–D2**).
2. Toy mechanical triggers remain in `run_confirmatory_120.py` (`missing_mkdir` temp file, 1-row `pd_append`/`pd_iteritems`/`pd_fillna`/`np_float`, 3-element `whitespace_filter`) as inventoried in [`preregistration/DEVIATIONS.md`](../preregistration/DEVIATIONS.md).
3. Python-only, warm OS page cache, `1.2M` synthetic rows (`0.17%` of `720M`), deterministic cyclic scenario construction (**D3, D5, D9**), Wald paired CIs (**D8**), and no formal TOST equivalence test (**D7**).
