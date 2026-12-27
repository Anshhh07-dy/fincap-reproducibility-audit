# Where Workflow Engineering Stops: Arithmetic Audit & Blind-Context Reproducibility Prototype (v3.0)

This repository houses **two distinct, complementary projects**—strictly separated in research questions, evidence bases, and methodological status—plus a **formal, unexecuted Preregistration v1.0** (`git tag prereg-v1.0`).

> **Core Thesis:** Conventional mechanical workflow engineering (Layers `L1`–`L3`: parameterized DAGs, pinned environments/deterministic sorting, schema contracts, and typed columnar streaming) resolves accidental fragility—**while semantic coding errors and data-access restrictions remain fundamentally untouched and require qualitatively different interventions.**

## Two Distinct Projects

| Project | Charter | Accurate Scope | Status |
|---|---|---|---|
| **Project A** | [PROJECT_A_MATHEMATICAL_AUDIT.md](docs/PROJECT_A_MATHEMATICAL_AUDIT.md) | **Arithmetic & statistical consistency audit of published aggregate results** in Pérignon et al. (2024) (*not* a reconstruction from raw microdata) | Complete arithmetic check; awaiting independent human source verification ([INDEPENDENT_VERIFICATION_PROTOCOL.md](docs/INDEPENDENT_VERIFICATION_PROTOCOL.md)) |
| **Project B** | [PROJECT_B_REPRODUCIBILITY_ENGINEERING.md](docs/PROJECT_B_REPRODUCIBILITY_ENGINEERING.md) | **Exploratory prototype** running 50 *constructed* scenarios (`Set A`: 12 baseline constructed scenarios `T01`–`T12`—*not* the private `#fincap` scripts; `Set B`: 38 extended scenarios `T13`–`T50`) through a **blind uniform `ExecutionContext`** (**zero `resolved_at_layer` dispatch**) | **Retrospective / Exploratory** (not preregistered; oracle-L4 `46/50` is **not** a headline discovery) |
| **Confirmatory Study** | [CONFIRMATORY_REPORT.md](confirmatory/CONFIRMATORY_REPORT.md) | Automated confirmatory arms (`N = 120` scenarios, `1.2M` rows, `L0–L3`, `H-P1`–`H-P5`, dual OS RSS + `tracemalloc`, Monte Carlo prevalence reweighting); deviations & code audit in [DEVIATIONS.md](preregistration/DEVIATIONS.md) | **L0–L3 Executed; `L4-Blind`: `PENDING_HUMAN_REVIEW`** (`prereg-v1.0` SHA-256 unchanged) |

## What v3.0 Changed (and Honest Remaining Limitations)

- **Removed table-lookup `resolved_at_layer` dispatch:** Every scenario runs its own Python code through a uniform `ExecutionContext` (`src/pipelines/remediation_engine.py`), enforced by an anti-cheating `pytest` assertion. **Important caveat:** boolean capability flags (`l1_*`, `l2_*`, `l3_*`, `l4_apply_known_semantic_fix`) still determine which engineered capability applies to each failure class—this replaces dictionary-lookup dispatch with real adapters, *not* with an autonomous external repair agent.
- **Fresh-clone SQLite fix (`ensure_sqlite_db` in `src/estimators.py`):** `data/processed/sx5e_all.sqlite` is gitignored (~18 MB). Previously, `compute_h4_sqlite_indexed_stream()` opened an empty file on a fresh clone, causing 1 pytest failure (`64/65`) and dropping `T07` (`L3: 37/50`, `L4*: 45/50`). It now atomically rebuilds `sx5e_all.sqlite` from the committed `data/raw/SX5E_*.csv.gz` files whenever the `trades` table is missing.
- **Real OS-capped subprocesses (`src/pipelines/resource_worker.py`):** `T07`, `T32`–`T37` execute actual naive workloads under real `RLIMIT_AS` and timeouts on 192k synthetic rows. `T07` (`1.91 GiB`), `T33`, `T35`, and `T36` (`384 MiB`) hit real OS `MemoryError`; `T34` hits real `TimeoutError`; `T32` completed within timeout on single-year 16k-row slices. **`T37` (`2.0 s` wall-clock timeout) is host-speed sensitive:** on our uncontended rerun it timed out on `L0`–`L2` (and `L0`–`L1` in the parallel run, giving `L2 = 27/50`), whereas faster hosts can finish `T37` inside `2.0 s` (giving `L2 = 28/50`). At `L3`, `T07` literally executes **indexed partitioned SQLite streaming** (`sqlite_indexed_stream`).
- **Removed 3 fabricated fallback/offset values (`T06`, `T40`, `T41`):** Deleting artificial `L0`–`L2` offsets lets `T06`, `T40`, and `T41` fail honestly with `ValueError` instead of emitting fake `score = 25` drift.
- **Fixed isolated defect code (`T45`, `T49`, `T50`):** `T45` is now a pure `0.5×` half-spread (no `+1.0` offset) exposing **`0.00%` error in annualized `%` change vs. `-50.0%` error in raw spread level**; `T49` isolates unweighted unit trade size (`TRADE_SIZE = 1`); `T50` isolates buyer-leg-only truncation (`buyer_only=True`).
- **Caught a real unintended contract-roll filter bug in `T41`:** Even after L3 whitespace/dtype cleaning, `EXPIRATION == y*100 + 12` drops post-roll December trades (next March contract), producing `0.48%` β drift at `L3` and `L4*`.
- **Citation corrections:** Fixed Pérignon et al. (2024) page range `3558–3595` → **`3558–3593`** across docs/scripts/manuscript, and corrected `arXiv:2611.25184` attribution from `"Yu"` → **Gao & Xiao (2026)** (*An AI-Powered Multiverse Analysis of Empirical Finance Research: Evidence from Reused Natural Experiments*).
- **Dual memory benchmarks (6 randomized isolated child subprocesses per mode + 2,000-draw bootstrap 95% CIs):** Real **OS peak RSS (`ru_maxrss`)** overturns naive `tracemalloc` claims for Parquet—Parquet OS RSS drops only `1.3% [-0.3%, +2.8%]` on H1 and **rises `3.6%`** on H4 (native C++ Arrow buffers sit outside `tracemalloc`), whereas typed `.npz` cuts OS peak RSS by **`24.9%–28.0%`** (delta `+1.22–3.25 MB` vs. `+44.8–51.3 MB`) and runs **`29.6×–80.1×` faster**.
- **70/70 passing `pytest` tests** across 5 modules: closed-form hand-derived checks, `statsmodels.api.OLS` cross-validation, invalid-input edge cases (`NaN`/`inf`/`n<3`/zero-mean/constant/negative-mean), malformed CSV corruption tests, `pandas 3.1.2 datetime64[ns]` regression tests, anti-cheating invariants, determinism checks, fresh-clone SQLite rebuild test, and confirmatory artifact/hash integrity (`tests/test_confirmatory.py`).

## Key Numbers (Verified JSON Outputs)

- **Project A (`src/audit_1008_statistics.py`, 47 checks):** `407/1,008 = 40.4%` untouched exact, `+11.6 pp` patching subsidy, `137/544 = 25.2%` crash-free silent drift, `χ² = 2.7179 (p = 0.0992, uncorrected Pearson — ignores team clustering)`, McNemar `c = 12`, `χ² = 52.1277`, Hasselblad–Hedges `d_OR = 1.060` (exact Clopper–Pearson `[0.723, 1.446]`). **8 integer vectors** fit the rounded headline moments alone.
- **Project B (`results/experiment_summary.json`, 50 constructed scenarios × 5 layers, post-cleanup rerun):**
  - `L0`: `8/50` exact (`%` metric) | `15` silent drift | `27` crashes *(was `9/18/23` prior to removing 3 fake offsets; `T37` also timed out)*
  - `L1`: `18/50` exact | `13` silent drift | `19` crashes (`10/10` docs resolved)
  - `L2`: `27/50` exact | `8` silent drift | `15` crashes (`9/9` software/version resolved; *host-speed sensitive `T37` may yield `28/50`*)
  - `L3`: `38/50` exact | `9` silent drift (`10` raw-level drift incl. `T45`!) | `3` crashes (`7/7` compute/memory, `5/6` schema, `1/9` `%` metric coding bug — `0/9` raw-level!)
  - `L4*` *(non-blind oracle diagnostic)*: `46/50` exact (`T41` post-roll filter + 3 NDA blockers remain)
- **Confirmatory Automated Arms (`confirmatory/CONFIRMATORY_REPORT.md`, `N = 120`, `1.2M` rows):** `H-P1` `8.3% → 100.0%` (`p = 5.551e-17`), `H-P2` `36/36` clean-exit semantic failures (`32/36` `%`-change, `36/36` raw level), `H-P3` `0/12` NDA, `H-P4` multi-fault `S6` silent drift `0/18 → 16/18` `%`-change (`18/18` raw level), `H-P5` Parquet `H3` `22.6%` OS RSS cut vs `H4` `2.9%` (fails `>20%` threshold; `.npz` `37.3%` / `36.9%`). **`L4-Blind: PENDING_HUMAN_REVIEW`**.

## Reproduction

```bash
pip install -r requirements.txt
pytest -v                               # 65 automated tests (~22s)
python3 src/audit_1008_statistics.py    # Project A arithmetic audit
python3 src/generate_synthetic_sx5e.py  # 192k synthetic rows (seed=20241101)
python3 src/estimators.py               # Reference estimates
python3 src/run_all_experiments.py      # 50 constructed scenarios x 5 layers
python3 src/benchmark_storage.py        # 6 isolated randomized RSS trials/mode
python3 src/generate_figures.py         # 4 publication-quality PNG figures
python3 src/generate_manuscript.py && python3 src/build_manuscript_pdf.py
```

Or via Docker: `docker build -t fincap-repro-audit . && docker run --rm fincap-repro-audit`

## License & AI Assistance Disclosure
MIT License (`LICENSE`). An AI coding assistant (Antigravity / Gemini) assisted in writing, testing, executing, and documenting the scripts and revised manuscript; see Section 4.3 of `manuscript/revised_manuscript.md`.
