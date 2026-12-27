"""Single-entry DAG controller reproducing every audit, experiment, figure, and test.

Usage:
    python3 run_all.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STEPS = [
    ("1/7 Statistical audit of 1,008 published tests", [sys.executable, "src/audit_1008_statistics.py"]),
    ("2/7 Synthetic SX5E dataset generation (192k rows)", [sys.executable, "src/generate_synthetic_sx5e.py"]),
    ("3/7 Gold-standard deterministic reference estimates", [sys.executable, "src/estimators.py"]),
    ("4/7 Execute 50 pipelines x 5 layers (250 runs)", [sys.executable, "src/run_all_experiments.py"]),
    ("5/7 Head-to-head storage & streaming benchmarks", [sys.executable, "src/benchmark_storage.py"]),
    ("6/7 Generate figures", [sys.executable, "src/generate_figures.py"]),
    ("7/7 Automated reproducibility test suite", [sys.executable, "-m", "pytest", "-q"]),
]


def main() -> None:
    for label, cmd in STEPS:
        print(f"\n==> {label}: {' '.join(cmd)}")
        proc = subprocess.run(cmd, cwd=ROOT)
        if proc.returncode != 0:
            raise SystemExit(f"Step failed ({label}) with exit code {proc.returncode}")
    print("\nAll 7 reproduction stages completed successfully.")


if __name__ == "__main__":
    main()
