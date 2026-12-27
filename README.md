# Where Workflow Engineering Stops: Arithmetic Audit & Blind-Context Reproducibility Prototype (v3.0)

This repository houses **two distinct, complementary projects**—strictly separated in research questions, evidence bases, and methodological status—plus a **formal, unexecuted Preregistration v1.0** (`git tag prereg-v1.0`).

> **Core Thesis:** Conventional mechanical workflow engineering (Layers `L1`–`L3`: parameterized DAGs, pinned environments/deterministic sorting, schema contracts, and typed columnar streaming) resolves accidental fragility—**while semantic coding errors and data-access restrictions remain fundamentally untouched and require qualitatively different interventions.**

## Two Distinct Projects

| Project | Charter | Accurate Scope | Status |
|---|---|---|---|
| **Project A** | [PROJECT_A_MATHEMATICAL_AUDIT.md](docs/PROJECT_A_MATHEMATICAL_AUDIT.md) | **Arithmetic & statistical consistency audit of published aggregate results** in Pérignon et al. (2024) (*not* a reconstruction from raw microdata) | Complete arithmetic check; awaiting independent human source verification ([INDEPENDENT_VERIFICATION_PROTOCOL.md](docs/INDEPENDENT_VERIFICATION_PROTOCOL.md)) |
| **Project B** | [PROJECT_B_REPRODUCIBILITY_ENGINEERING.md](docs/PROJECT_B_REPRODUCIBILITY_ENGINEERING.md) | **Exploratory prototype** running 50 *constructed* scenarios (`Set A`: 12 baseline constructed scenarios `T01`–`T12`—*not* the private `#fincap` scripts; `Set B`: 38 extended scenarios `T13`–`T50`) through a **blind uniform `ExecutionContext`** (**zero `resolved_at_layer` dispatch**) | **Retrospective / Exploratory** (not preregistered; oracle-L4 `46/50` is **not** a headline discovery) |
| **Next Phase** | [PREREGISTRATION_v1.0.md](preregistration/PREREGISTRATION_v1.0.md) | Confirmatory blinded multi-fault benchmark (`N = 120` scenarios, `1.2M` rows, OS RSS + `tracemalloc`, Cochran's Q / Holm–Bonferroni McNemar, prevalence-reweighted Monte Carlo) | **PREREGISTERED — NOT YET EXECUTED** (SHA-256 sealed in `preregistration/preregistration_hash.sha256`) |

## What v3.0 Changed After Code Review

- **Zero predetermined `resolved_at_layer` dispatch:** Every scenario runs its own Python code through a blind uniform `ExecutionContext` (`src/pipelines/remediation_engine.py`), enforced by an anti-cheating `pytest` assertion.
- **Real OS-capped subprocesses (`src/pipelines/resource_worker.py`):** `T07`, `T32`–`T37` execute actual naive workloads under real `RLIMIT_AS` and timeouts on 192k synthetic rows. `T07` (`1.91 GiB`), `T33`, and `T35` (`488 MiB`) hit real OS `MemoryError`; `T34`/`T36` hit real `TimeoutError`; `T32`/`T37` completed within timeout on single-year 16k-row slices. At `L3`, `T07` literally executes **indexed partitioned SQLite streaming** (`sqlite_indexed_stream`).
- **Fixed isolated defect code (`T45`, `T49`, `T50`):** `T45` is now a pure `0.5×` half-spread (no `+1.0` offset) exposing **`0.00%` error in annualized `%` change vs. `-50.0%` error in raw spread level**; `T49` isolates unweighted unit trade size (`TRADE_SIZE = 1`); `T50` isolates buyer-leg-only truncation (`buyer_only=True`).
- **Caught a real unintended contract-roll filter bug in `T41`:** Even after L3 whitespace/dtype cleaning, `EXPIRATION == y*100 + 12` drops post-roll December trades (next March contract), producing `0.48%` β drift at `L3` and `L4*`.
- **Dual memory benchmarks (6 randomized isolated child subprocesses per mode + 2,000-draw bootstrap 95% CIs):** Real **OS peak RSS (`ru_maxrss`)** overturns naive `tracemalloc` claims for Parquet—Parquet OS RSS drops only `1.3% [-0.3%, +2.8%]` on H1 and **rises `3.6%`** on H4 (native C++ Arrow buffers sit outside `tracemalloc`), whereas typed `.npz` cuts OS peak RSS by **`24.9%–28.0%`** (delta `+1.22–3.25 MB` vs. `+44.8–51.3 MB`) and runs **`29.6×–80.1×` faster**.
- **65/65 passing `pytest` tests** across 4 modules: closed-form hand-derived checks, `statsmodels.api.OLS` cross-validation, invalid-input edge cases (`NaN`/`inf`/`n<3`/zero-mean/constant/negative-mean), malformed CSV corruption tests, `pandas 3.1.2 datetime64[ns]` regression tests, anti-cheating invariants, and determinism checks.

## Key Numbers (Verified JSON Outputs)

- **Project A (`src/audit_1008_statistics.py`, 47 checks):** `407/1,008 = 40.4%` untouched exact, `+11.6 pp` patching subsidy, `137/544 = 25.2%` crash-free silent drift, `χ² = 2.7179 (p = 0.0992, uncorrected Pearson — ignores team clustering)`, McNemar `c = 12`, `χ² = 52.1277`, Hasselblad–Hedges `d_OR = 1.060` (exact Clopper–Pearson `[0.723, 1.446]`). **8 integer vectors** fit the rounded headline moments alone.
- **Project B (`results/experiment_summary.json`, 50 constructed scenarios × 5 layers):**
  - `L0`: `9/50` exact (`%` metric) | `18` silent drift | `23` crashes
  - `L1`: `19/50` exact | `16` silent drift | `15` crashes (`10/10` docs resolved)
  - `L2`: `27/50` exact | `11` silent drift | `12` crashes (`9/9` software/version resolved)
  - `L3`: `38/50` exact | `9` silent drift (`10` raw-level drift incl. `T45`!) | `3` crashes (`7/7` compute/memory, `5/6` schema, `1/9` `%` metric coding bug — `0/9` raw-level!)
  - `L4*` *(non-blind oracle diagnostic)*: `46/50` exact (`T41` post-roll filter + 3 NDA blockers remain)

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
