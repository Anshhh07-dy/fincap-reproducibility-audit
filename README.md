# Independent Audit & 50-Pipeline Reproducibility Stress-Test of Pérignon et al. (2024)

This repository contains the complete, reproducible codebase, synthetic dataset generator, 50-pipeline controlled stress-test (`T01`–`T50`, original 12 + 38 new), preserved execution logs, statistical audit outputs, figures, automated `pytest` verification suite, and revised manuscript (`manuscript/revised_manuscript.md` and `manuscript/revised_manuscript.pdf`).

> **Structured after the Social Science Data Editors README v1.1 / DCAS v1.0 conventions.**

## Overview & Key Findings

1. **Mathematical Audit of 1,008 Tests (`src/audit_1008_statistics.py`):**
   - 47 programmatic checks verifying every published count, percentage, mean (`62.996`), sample SD (`44.2975`), median (`100.0`), conditional mean (`88.811`), patching funnel (`407/1,008 = 40.4%` untouched exact, `+11.6 pp` manual-patching subsidy, `137/544 = 25.2%` crash-free silent drift, Pearson `χ² = 2.7179, p = 0.0992`), 14 software language counts (`sum = 221`, mean `1.3155`), and McNemar overconfidence statistics (`c = 12`, `χ² = 52.1277`, Hasselblad–Hedges OR-based `d = 1.060`, exact Clopper–Pearson 95% CI `[0.723, 1.446]`).
   - Flags 3 corrections (non-uniqueness of `(n50=25, n25=52)` from rounded headline moments alone; `AEJ: Applied Economics` `122/274 = 44.5%` mixed exclusion denominator; leaked markup/placeholders in the prior draft) and 2 econometric interpretation caveats (`n = 906` selection; non-causal multi-label software contrasts).

2. **50-Pipeline Controlled Stress-Test (`T01`–`T50`, 250 real executions):**
   - **Original 12 (`T01`–`T12`):** L0 `1/12 (8.3%)` → L1 `4/12 (33.3%)` → L2 `6/12 (50.0%)` → L3 `9/12 (75.0%)` → L4 `11/12 (91.7%)`.
   - **Extended 38 (`T13`–`T50`):** L0 `5/38 (13.2%)` → L1 `12/38 (31.6%)` → L2 `19/38 (50.0%)` → L3 `29/38 (76.3%)` → L4 `36/38 (94.7%)`.
   - **All 50 (`T01`–`T50`):** L0 `6/50 (12.0%)` → L1 `16/50 (32.0%)` → L2 `25/50 (50.0%)` → L3 `38/50 (76.0%)` → L4 `47/50 (94.0%)`.
   - **Hard boundaries:** All 9 semantic coding bugs pass L1–L3 cleanly with exit code `0` and require L4 human audit; 3 NDA/external-data blockers (`T12`, `T42`, `T43`) remain irreducible across all layers.

3. **Storage & Streaming Benchmarks (192,000 rows, 3 timed trials each, `0.00e+00` max numerical diff):**
   - **H1:** `.npz` `11.64×` faster (`91.1%` RAM cut); Parquet `13.34×` faster (`98.3%` RAM cut).
   - **H3:** `.npz` `36.56×` faster (`91.22%` RAM cut); Parquet `55.16×` faster (`99.23%` RAM cut); unpartitioned SQLite full scan uses `2.47×` *more* Python RAM than gzip CSV.
   - **H4:** `.npz` `20.31×` faster (`89.53%` RAM cut); Parquet `4.68×` faster (`88.46%` RAM cut); indexed partitioned SQLite stream rescues `T07` from OOM (`3,021.46 ms`, `5.27 MB`).
   - **Disk footprint:** `.npz` `-46.4%` vs raw `.csv.gz` (`752.6 KB` vs `1,404.3 KB`); Parquet (`zstd`) `-26.0%` (`1,039.5 KB`); SQLite indexed `+1,179.6%` (`17.97 MB`).

## Repository Structure

```text
fincap-reproducibility-audit/
├── run_all.py                          # Single-entry DAG reproducing all 7 stages
├── requirements.txt                    # Exact pinned Python dependencies
├── environment.yml                     # Conda environment specification
├── pyproject.toml                      # Package & pytest config
├── Dockerfile                          # Reproducible OCI container (TZ=UTC, PYTHONHASHSEED=42)
├── LICENSE                             # MIT License
├── src/
│   ├── audit_1008_statistics.py        # 47-check mathematical audit of Pérignon et al. (2024)
│   ├── generate_synthetic_sx5e.py      # Byte-for-byte schema-matched SX5E generator (192k rows)
│   ├── estimators.py                   # Gold-standard H1–H6 estimators, schema loader & scorer
│   ├── pipelines/
│   │   ├── registry.py                 # Metadata registry for T01–T50
│   │   └── implementations.py          # Executable L0–L4 code for all 50 pipelines
│   ├── run_all_experiments.py          # Runs 50 x 5 = 250 executions with timing/RAM logging
│   ├── benchmark_storage.py            # Head-to-head CSV.gz / SQLite / .npz / Parquet benchmarks
│   ├── generate_figures.py             # Generates 4 publication-quality PNG figures
│   ├── generate_manuscript.py          # Programmatically builds revised_manuscript.md
│   └── build_manuscript_pdf.py         # Compiles revised_manuscript.pdf via WeasyPrint
├── data/
│   ├── raw/                            # 12 synthetic SX5E_YYYY12.csv.gz files (192,000 rows)
│   └── processed/                      # dataset_manifest.json (SHA-256), .npz, Parquet stores
├── results/
│   ├── statistical_audit_1008.json     # Full 47-check audit output
│   ├── gold_standard_reference.json    # Deterministic reference beta/SE/t-stat for H1–H6
│   ├── experiment_results_250runs.csv  # Every single run across T01–T50 x L0–L4
│   ├── experiment_summary.json         # Aggregated metrics (Original 12, Extended 38, All 50)
│   └── storage_benchmark.json          # Raw timing/RAM/accuracy benchmark results
├── logs/
│   ├── statistical_audit_1008.log      # Preserved human-readable audit log
│   ├── experiment_execution.log        # Preserved 250-run execution trace
│   └── storage_benchmark.log           # Preserved storage benchmark log
├── figures/                            # 4 high-DPI PNG charts
├── manuscript/
│   ├── revised_manuscript.md           # Revised manuscript (verified / experimental / projected)
│   └── revised_manuscript.pdf          # Compiled PDF with embedded figures & tables
└── tests/
    └── test_reproducibility.py         # Automated pytest verification suite (7 tests)
```

## Reproduction Instructions

### Option A: Local Python Environment
```bash
pip install -r requirements.txt
python3 run_all.py
```

To inspect a single pipeline at a specific layer (e.g., `T06` silent whitespace bug at `L0`):
```bash
python3 src/run_all_experiments.py --pipeline T06 --layer L0
```

To rebuild the revised manuscript from the JSON/CSV outputs:
```bash
python3 src/generate_manuscript.py
python3 src/build_manuscript_pdf.py
```

### Option B: Docker (Fully Encapsulated)
```bash
docker build -t fincap-repro-audit .
docker run --rm fincap-repro-audit
```

## Expected Runtime & Hardware
- Tested on Linux x86_64/arm64, Python 3.12.16, single-threaded BLAS.
- Full 7-stage `python3 run_all.py`: **~4–5 minutes** total, `< 100 MB` peak RAM, `< 30 MB` disk.

## Data Availability & Provenance
- Raw Deutsche Börse EuroStoxx 50 tick data (720M rows) and the 168 private `#fincap` team scripts are NDA-restricted / anonymized and are **not** included in this repository.
- All data inside `data/` are **100% synthetic** (`MASTER_SEED = 20241101`), generated deterministically by `src/generate_synthetic_sx5e.py` to match the public schema published on `https://fincap.academy/data_analysis.html`. SHA-256 checksums for every `.csv.gz` file are recorded in `data/processed/dataset_manifest.json`.

## License & AI Assistance Disclosure
- Licensed under the **MIT License** (`LICENSE`).
- An AI coding assistant (Antigravity / Gemini) assisted in writing, testing, executing, and documenting the scripts and revised manuscript; see Section 4.2 of `manuscript/revised_manuscript.md` for full disclosure.
