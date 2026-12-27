# Project B — Controlled Experimental Study of Reproducibility Engineering Interventions

**Status of Existing 50-Scenario Suite (`T01`–`T50`, v3.0 blind-context, commit `c9a6a73`):** **Retrospective / Exploratory** (not preregistered).
**Next Phase:** **Confirmatory Preregistered Experiment** — see [`preregistration/PREREGISTRATION_v1.0.md`](../preregistration/PREREGISTRATION_v1.0.md) (*SHA-256 sealed at tag `prereg-v1.0`; **not yet executed***).

## Distinct Research Question (RQ-B)
> *Within a controlled, schema-matched high-frequency finance benchmark, which classes of computational reproducibility failures are reliably resolved by conventional layered workflow engineering (L1–L3: parameterized DAGs, pinned environments/deterministic sorting, schema contracts, and partitioned columnar streaming), and which classes resist mechanical engineering entirely—requiring fundamentally different interventions?*

## Central Argument (What We *Do* and *Do Not* Claim)
- **What we DO claim:** Inside a blind, uniform `ExecutionContext` (zero `resolved_at_layer` dispatch), conventional workflow engineering resolves accidental, mechanical fragility—documentation/path/seed issues (`10/10`), software/version & non-determinism (`9/9`), and compute/memory bottlenecks (`7/7`, with `T07` literally executing indexed partitioned SQLite streaming)—while leaving two structurally distinct boundaries untouched:
  1. **Semantic coding bugs** execute cleanly with exit code `0` inside locked containers and DAGs (*"making buggy code reproducibly buggy"*): `8/9` fail the annualized `%`-change metric at `L3` and **`9/9` fail on raw level** (because `T45`, a pure `0.5×` half-spread, cancels in `%` change while halving raw spread level by `-50.0%`).
  2. **Data-access & licensing restrictions** (`T12`, `T42`, `T43`) cannot be crossed by any software-engineering layer, requiring institutional, legal, enclave, pseudo-data, or cryptographic mechanisms.
- **What we DO NOT claim:** We do **not** present the exploratory oracle-L4 figure (**`46/50` exact on the `%`-change metric** in v3.0 `results/experiment_summary.json`; `T41` retains its genuine post-roll `EXPIRATION` contract-filter drift of `0.48%` plus the 3 NDA blockers) as a headline discovery, an empirical reproducibility rate, or a realistic real-world forecast. Because `L4*` applies known oracle patches strictly to the injected semantic bugs, its count is a diagnostic sanity check—not an independent evaluation of blinded bug detection. *(Note: the superseded v2.0 pilot had reported `47/50` before predetermined dispatch was removed.)*

## Evidence Base (Strictly Separate from Project A)
- Byte-for-byte schema-matched synthetic SX5E dataset (`192,000` trade-leg rows, `MASTER_SEED = 20241101`, `src/generate_synthetic_sx5e.py`).
- Exploratory 50-scenario suite (`src/pipelines/`, `250` runs across blind `L0`–`L3` + non-blind oracle `L4*`), with real OS-capped subprocesses (`RLIMIT_AS` + timeout) for `T07`, `T32`–`T37`.
- Controlled storage & streaming benchmarks (`src/benchmark_storage.py`, **6 randomized isolated child subprocesses per mode**, measuring **both** `tracemalloc` Python heap **and** real OS peak RSS `ru_maxrss` with 2,000-draw bootstrap 95% CIs). Note: OS peak RSS overturned naive `tracemalloc` claims for Parquet (`1.3% [-0.3%, +2.8%]` cut on H1; `+3.6%` higher on H4), while typed `.npz` cut OS peak RSS by `24.9%–28.0%`.
- Unplanned live discovery: silent `pandas 3.1.2` `datetime64[us]` resolution change breaking timestamp-based controls (`H1`, `H2`, `H4`) with exit code `0` until explicit `datetime64[ns]` normalization; plus `T41`'s real post-roll `EXPIRATION` contract-filter drift caught naturally once predetermined dispatch was removed.
- **Explicitly excluded from evidence base:** Project B does *not* estimate the real-world prevalence of failure classes in `#fincap` or published finance journals.

## Key Artifacts
- Generator & estimators: [`src/generate_synthetic_sx5e.py`](../src/generate_synthetic_sx5e.py), [`src/estimators.py`](../src/estimators.py)
- Blind-context 50-scenario suite: [`src/pipelines/`](../src/pipelines/), [`src/run_all_experiments.py`](../src/run_all_experiments.py)
- Outputs & logs: [`results/experiment_results_250runs.csv`](../results/experiment_results_250runs.csv), [`results/experiment_summary.json`](../results/experiment_summary.json), [`results/storage_benchmark.json`](../results/storage_benchmark.json), [`logs/`](../logs/)
- Automated verification: `tests/` (**65/65 `pytest` tests passing**)
- Next confirmatory study protocol: [`preregistration/PREREGISTRATION_v1.0.md`](../preregistration/PREREGISTRATION_v1.0.md)
