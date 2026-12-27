# Project B — Controlled Experimental Study of Reproducibility Engineering Interventions

**Status of Existing 50-Pipeline Suite (`T01`–`T50`, commit `eda35d6`):** **Retrospective / Exploratory** (not preregistered).
**Next Phase:** **Confirmatory Preregistered Experiment** — see [`preregistration/PREREGISTRATION_v1.0.md`](../preregistration/PREREGISTRATION_v1.0.md) (*not yet executed*).

## Distinct Research Question (RQ-B)
> *Within a controlled, schema-matched high-frequency finance benchmark, which classes of computational reproducibility failures are reliably resolved by conventional layered workflow engineering (L1–L3: parameterized DAGs, pinned environments/deterministic sorting, schema contracts, and partitioned columnar streaming), and which classes resist mechanical engineering entirely—requiring fundamentally different interventions?*

## Central Argument (What We *Do* and *Do Not* Claim)
- **What we DO claim:** Conventional workflow engineering resolves accidental, mechanical fragility—missing scripts, path breaks, unseeded RNGs, API deprecations, unstable sorting, schema/whitespace mismatches, and naïve compute/memory bottlenecks—and yields substantial latency and memory reductions under typed columnar streaming. Crucially, **it stops short of two structurally distinct boundaries**:
  1. **Semantic coding bugs** execute cleanly with exit code `0` inside locked containers and DAGs (*"making buggy code reproducibly buggy"*), requiring adversarial domain-aware code review, specification verification, and unit testing.
  2. **Data-access & licensing restrictions** cannot be crossed by any software-engineering layer, requiring institutional, legal, enclave, pseudo-data, or cryptographic mechanisms.
- **What we DO NOT claim:** We do **not** present the exploratory `47/50 (94.0%)` figure as a headline discovery, an empirical reproducibility rate, or a realistic real-world forecast. Inside a synthetic factorial design where L4 simply replaces known injected semantic bugs with the oracle estimator, reaching `47/50` is **mechanically tautological by construction**—its sole legitimate role is verifying that all 9 injected semantic bugs sit *above* L3 and that the 3 NDA blockers remain unresolvable even after semantic repair.

## Evidence Base (Strictly Separate from Project A)
- Byte-for-byte schema-matched synthetic SX5E dataset (`192,000` trade-leg rows, `MASTER_SEED = 20241101`, `src/generate_synthetic_sx5e.py`).
- Exploratory 50-pipeline suite (`src/pipelines/`, `250` real executions across `L0`–`L4`).
- Head-to-head storage & streaming benchmarks (`src/benchmark_storage.py`, 3 timed trials each).
- Unplanned live discovery: silent `pandas 3.1.2` `datetime64[us]` resolution change breaking timestamp-based controls (`H1`, `H2`, `H4`) with exit code `0` until explicit `datetime64[ns]` normalization.
- **Explicitly excluded from evidence base:** Project B does *not* estimate the real-world prevalence of failure classes in `#fincap` or published finance journals.

## Key Artifacts
- Generator & estimators: [`src/generate_synthetic_sx5e.py`](../src/generate_synthetic_sx5e.py), [`src/estimators.py`](../src/estimators.py)
- Exploratory 50-pipeline suite: [`src/pipelines/`](../src/pipelines/), [`src/run_all_experiments.py`](../src/run_all_experiments.py)
- Outputs & logs: [`results/experiment_results_250runs.csv`](../results/experiment_results_250runs.csv), [`results/experiment_summary.json`](../results/experiment_summary.json), [`results/storage_benchmark.json`](../results/storage_benchmark.json), [`logs/`](../logs/)
- Next confirmatory study protocol: [`preregistration/PREREGISTRATION_v1.0.md`](../preregistration/PREREGISTRATION_v1.0.md)
