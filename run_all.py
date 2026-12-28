"""Single-entry DAG controller reproducing core Projects A & B, figures, and tests.

Covers Project A (1,008-test audit), Project B (192k dataset, 50-scenario prototype,
192k storage benchmark, fig1-fig4), and the full 72-test pytest suite.
Does NOT run the separate `confirmatory/` second exploratory pilot (1.2M rows);
see README.md Section 4 for explicit commands to run `confirmatory/`.

Usage:
    python3 run_all.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STEPS = [
    ("1/7 Statistical audit of 1,008 published tests (Project A)", [sys.executable, "src/audit_1008_statistics.py"]),
    ("2/7 Synthetic SX5E dataset generation (192k rows, Project B)", [sys.executable, "src/generate_synthetic_sx5e.py"]),
    ("3/7 Gold-standard deterministic reference estimates", [sys.executable, "src/estimators.py"]),
    ("4/7 Execute 50 pipelines x 5 layers (250 runs, Project B)", [sys.executable, "src/run_all_experiments.py"]),
    ("5/7 Head-to-head storage & streaming benchmarks (192k rows)", [sys.executable, "src/benchmark_storage.py"]),
    ("6/7 Generate figures (fig1-fig4)", [sys.executable, "src/generate_figures.py"]),
    ("7/7 Automated reproducibility test suite (72 tests)", [sys.executable, "-m", "pytest", "-q"]),
]


def main() -> None:
    for label, cmd in STEPS:
        print(f"\n==> {label}: {' '.join(cmd)}")
        proc = subprocess.run(cmd, cwd=ROOT)
        if proc.returncode != 0:
            raise SystemExit(f"Step failed ({label}) with exit code {proc.returncode}")
    print("\nAll 7 core reproduction stages completed (excludes separate confirmatory/ second exploratory pilot; see README.md).")


if __name__ == "__main__":
    main()
