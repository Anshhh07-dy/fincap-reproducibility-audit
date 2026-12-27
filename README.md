# Where Workflow Engineering Stops: Mathematical Audit & Reproducibility-Engineering Study

This repository houses **two distinct, complementary projects**—strictly separated in research questions, evidence bases, and methodological status—plus a **formal, unexecuted Preregistration v1.0** for the next confirmatory experiment.

> **Core Thesis:** Conventional workflow engineering (Layers L1–L3: parameterized DAGs, pinned environments/deterministic execution, schema contracts, and partitioned columnar streaming) reliably resolves accidental mechanical failures—**while semantic coding errors and data-access restrictions require fundamentally different interventions** (adversarial domain-aware code review/testing and institutional/enclave/pseudo-data/cryptographic access protocols, respectively).

## Two Distinct Projects

| Project | Charter | Research Question | Status |
|---|---|---|---|
| **Project A** | [PROJECT_A_MATHEMATICAL_AUDIT.md](docs/PROJECT_A_MATHEMATICAL_AUDIT.md) | Are published aggregates, patching funnel counts, overconfidence tests, regression interpretations, and external denominators in Pérignon et al. (2024) internally consistent, uniquely identified, and properly interpreted? | Complete arithmetic audit (**awaiting independent human verification** via [INDEPENDENT_VERIFICATION_PROTOCOL.md](docs/INDEPENDENT_VERIFICATION_PROTOCOL.md)) |
| **Project B** | [PROJECT_B_REPRODUCIBILITY_ENGINEERING.md](docs/PROJECT_B_REPRODUCIBILITY_ENGINEERING.md) | Which classes of computational failures are resolved by layered mechanical engineering (L1–L3) vs. resisting it inside a schema-matched synthetic SX5E benchmark (`192k` rows, `50` pipelines, `250` runs)? | **Exploratory / Pilot** (not preregistered; oracle-L4 `47/50` is **not** a headline discovery!) |
| **Next Phase** | [PREREGISTRATION_v1.0.md](preregistration/PREREGISTRATION_v1.0.md) | Confirmatory blinded multi-fault benchmark (`N = 120` pipelines, `1.2M` rows, OS RSS + `tracemalloc`, Cochran's Q / Holm–Bonferroni McNemar, prevalence-reweighted Monte Carlo) | **PREREGISTERED — NOT YET EXECUTED** (SHA-256 sealed in `preregistration/preregistration_hash.sha256`, Git tag `prereg-v1.0`) |

## Summary of Key Findings

1. **Project A — Mathematical Audit (`src/audit_1008_statistics.py`, 47 checks):**
   - Verifies core funnel arithmetic (`407/1,008 = 40.4%` untouched exact, `+11.6 pp` manual-patching subsidy, `137/544 = 25.2%` crash-free silent drift, uncorrected Pearson `χ² = 2.7179, p = 0.0992`), score moments (`mean = 62.996`, sample `SD = 44.2975`), 14 software language counts (`sum = 221`, mean `1.3155`), and McNemar overconfidence (`c = 12`, `χ² = 52.1277`, Hasselblad–Hedges OR-based `d = 1.060`, exact Clopper–Pearson 95% CI `[0.723, 1.446]`).
   - Flags identification and judgement items requiring independent human audit: **8 integer vectors** satisfy the rounded headline moments alone; naive χ² tests ignore team-level clustering; Models 3–4 (`n = 906`) condition on runnable code; software contrasts are observational and multi-label; and *AEJ: Applied Economics* `122/274 = 44.5%` combines confidential, *no*, and *incomplete* data.

2. **Project B — Exploratory 50-Pipeline Pilot (`T01`–`T50`, 250 real executions):**
   - **Original 12 (`T01`–`T12`):** L0 `1/12 (8.3%)` → L3 `9/12 (75.0%)` (oracle L4 check: `11/12`).
   - **All 50 (`T01`–`T50`):** L0 `6/50 (12.0%)` → L1 `16/50 (32.0%)` → L2 `25/50 (50.0%)` → L3 `38/50 (76.0%)` (oracle L4 check: `47/50`).
   - **Substantive boundary finding:** L1–L3 clears `100%` of injected mechanical failures (`10/10` docs, `9/9` software/version, `7/7` compute/memory, `6/6` schema), **yet all 9 semantic coding bugs pass L1–L3 cleanly with exit code `0`** and all **3 NDA/external-data blockers remain blocked across all layers**.
   - **Storage & streaming benchmarks (192,000 rows, 3 trials, `0.00e+00` drift):** `.npz` / Parquet cut traced Python RAM by `88.5%–99.2%` and latency by `4.7×–55.2×`; unpartitioned SQLite full scan uses `2.47×` *more* Python RAM than gzip CSV. Disk: `.npz` `-46.4%`, Parquet (`zstd`) `-26.0%`, indexed SQLite `+1,179.6%`.

## Repository Structure

```text
fincap-reproducibility-audit/
├── run_all.py                          # Single-entry DAG reproducing all 7 stages
├── docs/
│   ├── PROJECT_A_MATHEMATICAL_AUDIT.md
│   ├── PROJECT_B_REPRODUCIBILITY_ENGINEERING.md
│   └── INDEPENDENT_VERIFICATION_PROTOCOL.md
├── preregistration/
│   ├── PREREGISTRATION_v1.0.md         # Formal unexecuted confirmatory protocol
│   └── preregistration_hash.sha256     # SHA-256 seal prior to execution
├── requirements.txt / environment.yml / pyproject.toml / Dockerfile / LICENSE
├── src/                                # Audit, generator, 50 pipelines, benchmarks, figures, PDF
├── data/                               # Synthetic SX5E (192k rows) + SHA-256 manifest
├── results/ & logs/ & figures/         # Full preserved outputs, execution logs, and PNG charts
├── manuscript/
│   ├── revised_manuscript.md           # Reframed v2.1 manuscript
│   └── revised_manuscript.pdf          # Compiled PDF with embedded figures & tables
└── tests/test_reproducibility.py       # Automated pytest verification suite (7 tests)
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
- An AI coding assistant (Antigravity / Gemini) assisted in writing, testing, executing, and documenting the scripts and revised manuscript; see Section 4.3 of `manuscript/revised_manuscript.md` for full disclosure.
