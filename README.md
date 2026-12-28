# Where Workflow Engineering Stops: Arithmetic Audit & Uniform-Context Reproducibility Prototype (v3.1.1)

> **Release status (`v3.1.1`):** Documentation, provenance, and reproducibility-maintenance release — **not** a new research finding or final scientific validation.

This repository houses **two distinct, complementary projects**—strictly separated in research questions, evidence bases, and methodological status—plus `preregistration/PREREGISTRATION_v1.0.md` (`git tag prereg-v1.0`), which has been run **only as a non-confirmatory second exploratory pilot, without the blind human review (`L4-Blind`)**.

> **Working Hypothesis (not yet tested independently):** Conventional mechanical workflow engineering (Layers `L1`–`L3`: parameterized DAGs, pinned environments/deterministic sorting, schema contracts, and typed columnar streaming) may resolve accidental fragility—**while semantic coding errors and data-access restrictions may require qualitatively different interventions.** In our constructed pilots below, these separation patterns are **expected by design** from co-authored faults and capability flags; independent blinded evaluation remains open.

## Two Distinct Projects

| Project | Charter | Accurate Scope | Status |
|---|---|---|---|
| **Project A** | [PROJECT_A_MATHEMATICAL_AUDIT.md](docs/PROJECT_A_MATHEMATICAL_AUDIT.md) | **Arithmetic & statistical consistency audit of published aggregate results** in Pérignon et al. (2024) (*not* a reconstruction from raw microdata) | Core counts cross-checked via open-access *RFS* PDF snippets; full PDF check of Tables 3, 5, 6, exit survey, Internet Appendix C, and OSF `7zpgx` remains open ([INDEPENDENT_VERIFICATION_PROTOCOL.md](docs/INDEPENDENT_VERIFICATION_PROTOCOL.md)) |
| **Project B** | [PROJECT_B_REPRODUCIBILITY_ENGINEERING.md](docs/PROJECT_B_REPRODUCIBILITY_ENGINEERING.md) | **Controlled engineering experiment** running 50 *constructed* scenarios (`Set A`: 12 baseline constructed scenarios `T01`–`T12`—*not* the private `#fincap` scripts; `Set B`: 38 extended scenarios `T13`–`T50`) on `192,000` synthetic rows through a **uniform `ExecutionContext`** (**zero `resolved_at_layer` dispatch**, but capability flags remain) | **Retrospective / Exploratory** (not preregistered; **not** real-world prevalence or autonomous diagnosis; oracle-L4 `46/50` is **not** a headline discovery) |
| **Second Exploratory Pilot** | [CONFIRMATORY_REPORT.md](confirmatory/CONFIRMATORY_REPORT.md) | `N = 120`, `1.2M`-row extension under `confirmatory/` (**NOT confirmatory**: same-session authoring, `L4-Blind` pending, capability flags); deviations `D1–D14` in [DEVIATIONS.md](preregistration/DEVIATIONS.md); fake SE replaced with real 300-draw pairs bootstrap (`archive_v1_fake_se/` preserved) | **Second Pilot (`L0–L3`); `L4-Blind`: `PENDING_HUMAN_REVIEW`** (`prereg-v1.0` SHA-256 unchanged) |

## What v3.1 / v3.1.1 Changed (and Honest Remaining Limitations)

- **Removed table-lookup `resolved_at_layer` dispatch:** Every scenario runs its own Python code through a uniform `ExecutionContext` (`src/pipelines/remediation_engine.py`), enforced by an anti-cheating `pytest` assertion. **Important caveat:** boolean capability flags (`l1_*`, `l2_*`, `l3_*`, `l4_apply_known_semantic_fix`) still determine which engineered capability applies to each failure class—this replaces dictionary-lookup dispatch with real adapters, **not** with autonomous fault diagnosis or an independent external repair agent.
- **Machine-speed-independent resource caps (`T07`, `T32`–`T37`):** `T07`, `T33`, `T35` (`256 MB`), and `T36` (`384 MB`) use real OS `RLIMIT_AS` memory caps with generous `30 s` safety timeouts (`MemoryError`). `T34` uses a `2.0 s` OS timeout (`>1,000×` below its `~2,000 s` uncapped gzip-CSV loop). **`T37`'s `250,000,000`-element limit is a chosen cutoff so the naive linear-scan version fails deterministically** (`WorkBudgetExceeded`, exit `124` on `L0`–`L2`)—it is a **repeatable benchmark cutoff, not a natural OS crash**, replacing the prior host-speed-sensitive `2.0 s` wall-clock timeout. `T32` runs `1,660,274` real comparisons and completes cleanly (`Score 100` at `L0`–`L2`).
- **Real 300-draw pairs bootstrap in `confirmatory/run_confirmatory_120.py`:** Replaced the fake `rng.uniform(0.015, 0.085)` SE multiplier at line 233 with `bootstrap_ols_se(..., draws=300, seed=ctx.l1_fixed_seed)` (`seed=None` at `L0`, `seed=42` at `L1–L3`). Old outputs are preserved in `confirmatory/results/archive_v1_fake_se/` (`C103` `H6` at `L0` shifted `score 75 → 50`; aggregate counts `19/38/55/76` unchanged).
- **Fresh-clone SQLite fix (`ensure_sqlite_db` in `src/estimators.py`):** Atomically rebuilds gitignored `data/processed/sx5e_all.sqlite` from committed `data/raw/SX5E_*.csv.gz` whenever the `trades` table is missing.
- **Removed 3 fabricated fallback/offset values (`T06`, `T40`, `T41`):** `T06`, `T40`, and `T41` fail honestly with `ValueError` at `L0`–`L2`.
- **Fixed isolated defect code (`T45`, `T49`, `T50`):** `T45` is a pure `0.5×` half-spread (`0.00%` error in `%` change vs. `-50.0%` error in raw level); `T49` isolates unweighted `TRADE_SIZE = 1`; `T50` isolates `buyer_only=True`. `T41` retains a real unintended post-roll contract-filter bug (`0.48%` β drift at `L3`/`L4*`).
- **Source & citation audit:** Fixed Pérignon et al. (2024) page range `3558–3595` → **`3558–3593`**, `arXiv:2611.25184` → **Gao & Xiao (2026)**, and `arXiv:2607.24372` → **Coqueret, Llull, Oswald, Pérignon, Scheuch & Vilhuber (2026)**. Metadata/abstracts of all remaining cited 2024–2026 papers are verified (unverified `Vilhuber 2025 HDSR` stub removed). **Project A gap:** direct full-PDF download was blocked in this sandbox and the attached file is an earlier draft manuscript (not the published *RFS* PDF), so full human verification of **Tables 3, 5, and 6, exit-survey cells, Internet Appendix C, and OSF execution reports (`https://osf.io/7zpgx/`)** remains open.
- **What the `72/72` passing `pytest` tests establish (and do NOT establish):** They verify software consistency, estimator math against `statsmodels.OLS` and hand-derived closed forms, schema/corruption guards, anti-cheating invariants (no `resolved_at_layer` dispatch, no fake bootstrap SE multiplier), deterministic `T37`/`T32` behavior, and preregistration checksum integrity. **Passing 72 tests does *not* prove scientific conclusions, establish real-world reproducibility rates, or substitute for independent human peer review.**

## Key Numbers (Verified JSON Outputs)

### Project A (`src/audit_1008_statistics.py`, 47 checks)
- **Reconciling the *RFS* `52%` headline with our derived `40.4%` baseline (no discrepancy — different definitions):**
  ```text
  524/1,008 (52.0%) = 407 untouched (40.4%) + 117 verifier-patched (11.6%)
  ```
  - **`524/1,008 = 51.98%` (`52.0%`)** is the published *RFS* headline (`RRR`, Score `100`) **after** manual verifier code modifications (it **includes** the `117` patched cases from the `273`-result initial-issue subsample, where `171` were fixed → `117` exact `Score 100` + `54` partial `Scores 25–75`).
  - **`407/1,008 = 40.38%` (`40.4%`) is a *derived* figure — NOT the *RFS* headline result** — computed by subtracting the `117` verifier-patched exact matches (`524 − 117 = 407`), conditional on the published nesting that those `117` cases are a subset of the `524` `RRR` results.
  - **Direct *RFS* PDF snippets verified via search:** `52.0%`, `11.3%` (`114`), `2.5%` (`25`), `5.2%` (`52`, leaving `293`), `17.0%` (`171`), `273`, `171 (62.6%)`, `117 (68.4%)`, `54`, and top-5 languages (`Stata 29.2%`, `Python 29.2%`, `R 28.6%`, `SAS 22.0%`, `MATLAB 11.9%`). *Tables 3, 5, 6, exit-survey cells, Internet Appendix C, and OSF `7zpgx` remain pending full-document verification.*
- **Other audit statistics:** `137/544 = 25.2%` crash-free silent drift, `χ² = 2.7179 (p = 0.0992, uncorrected Pearson — ignores team clustering)`, McNemar `c = 12`, `χ² = 52.1277`, Hasselblad–Hedges `d_OR = 1.060` (exact Clopper–Pearson `[0.723, 1.446]`). *(Note: `8` integer vectors fit the rounded headline moments alone; published snippet shares `"11.3%, 2.5%, and 5.2%"` uniquely pin `114/25/52`.)*

### Project B (`results/experiment_summary.json`, 50 constructed scenarios × 5 layers, deterministic budgets)
*Scope limit: These 50 synthetic scenarios and `192,000` rows are controlled engineering experiments—**not** estimates of how frequently these failures occur in real financial research, and capability flags do **not** implement autonomous fault diagnosis.*
- `L0`: `8/50` exact (`%` metric) | `15` silent drift | `27` crashes
- `L1`: `18/50` exact | `13` silent drift | `19` crashes (`10/10` docs resolved)
- `L2`: `27/50` exact | `8` silent drift | `15` crashes (`9/9` software/version resolved)
- `L3`: `38/50` exact | `9` silent drift (`10` raw-level drift incl. `T45`) | `3` crashes (`7/7` compute/memory, `5/6` schema, `1/9` `%` metric coding bug — `0/9` raw-level)
- `L4*` *(non-blind oracle diagnostic)*: `46/50` exact (`T41` post-roll filter + 3 NDA blockers remain)

### Second Exploratory Pilot (`confirmatory/CONFIRMATORY_REPORT.md`, `N = 120`, `1.2M` rows — NOT confirmatory)
Main non-trivial finding is **`H4 Parquet` failing the `>20%` OS RSS threshold (`2.92% [0.11, 4.87]`, vs. `.npz` `36.85% [36.41, 37.62]`)**. Harness transition checks (`S1–S4`: `8.3% → 100.0%`; `S6` silent drift: `0/18 → 16/18`) are **expected by design** from co-authored faults and capability flags (`L4-Blind: PENDING_HUMAN_REVIEW`).

## Reproduction

### 0. Setup & Preregistration Checksum
```bash
pip install -r requirements.txt
sha256sum -c preregistration/preregistration_hash.sha256
```

### 1. Project A — Arithmetic & Statistical Consistency Audit
```bash
python3 src/audit_1008_statistics.py    # 47 arithmetic checks -> results/statistical_audit_1008.json
```

### 2. Project B — 50-Scenario Exploratory Prototype (`192,000` rows)
```bash
python3 src/generate_synthetic_sx5e.py  # 192k synthetic rows (seed=20241101)
python3 src/estimators.py               # Reference estimates (auto-builds SQLite if absent)
python3 src/run_all_experiments.py      # 50 constructed scenarios x 5 layers (250 runs)
python3 src/generate_figures.py         # 4 PNG figures (fig1-fig4)
```
*(Or run `python3 run_all.py` to execute Project A + Project B + the 192k storage benchmark + figures + `pytest` in one sequence. **`run_all.py` and the Docker CMD do NOT run the separate `confirmatory/` second exploratory pilot below.**)*

### 3. Storage & Dual-Memory Benchmarks (Isolated Subprocesses)
```bash
python3 src/benchmark_storage.py        # Project B (192k rows): 6 isolated OS-RSS trials/mode
python3 confirmatory/benchmark_1p2m.py  # Second pilot (1.2M rows): 5 isolated OS-RSS trials/mode
```

### 4. Second Exploratory Pilot (`confirmatory/`, `N = 120`, `1.2M` rows — NOT Confirmatory)
```bash
python3 confirmatory/generate_1p2m_dataset.py     # Draws a fresh CSPRNG seed (committed manifest uses 5030954172217701048)
python3 confirmatory/run_confirmatory_120.py      # 120 scenarios x L0-L3 (480 runs, 300-draw bootstrap)
python3 confirmatory/analyze_confirmatory.py      # Cochran's Q, Holm McNemar, Wilson CIs, reweighting
python3 confirmatory/benchmark_1p2m.py            # 1.2M-row dual-memory benchmark (H-P5)
python3 confirmatory/generate_confirmatory_figures.py  # cfig1 & cfig2
```
*Note: Re-running `generate_1p2m_dataset.py` draws a new `secrets.randbits(63)` seed, so exact row-level outputs match the committed `confirmatory/results/` files only when run against the dataset generated with seed `5030954172217701048` (raw/processed 1.2M binaries are gitignored).*

### 5. Complete Automated Test Suite (`72/72` tests)
```bash
pytest -v                               # 72 automated tests across 5 modules (~32s)
```
Latest captured run log: `logs/pytest_v3_1_72tests.log`.

### 6. Manuscript Rebuild
```bash
python3 src/generate_manuscript.py && python3 src/build_manuscript_pdf.py
```

Or via Docker (runs the 7 core stages for Projects A & B, 192k benchmark, figures, and `pytest -q`—not `confirmatory/`):
```bash
docker build -t fincap-repro-audit . && docker run --rm fincap-repro-audit
```

## Authorship, Commit Provenance & AI Assistance Disclosure
- **Repository owner & sole human author:** `Anshhh07-dy` (no independent human reviewers have verified Project A source tables or executed `L4-Blind` yet).
- **Commit history note:** Earlier commits (`eda35d6`–`c448b1a`) were recorded under a placeholder local git identity (`Independent Audit Contributors <audit@reproducibility.local>`) and are unsigned. That label does **not** indicate multiple independent human contributors. Existing history is intentionally left unrewritten so commit hashes and the `prereg-v1.0` tag remain intact; the local `.git/config` override has been removed so subsequent commits use `Anshhh07-dy <205879868+Anshhh07-dy@users.noreply.github.com>`.
- **AI assistance:** An AI coding assistant (Antigravity / Gemini) assisted in writing, testing, executing, and documenting the scripts and revised manuscript; see Section 4.3 of `manuscript/revised_manuscript.md`.
- **License:** MIT License (`LICENSE`).
