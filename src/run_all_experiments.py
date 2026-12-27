"""Execute all 50 stress-test pipelines (T01-T50) across remediation layers L0-L4.

Runs 250 genuine executions (50 pipelines x 5 layers), measures real wall-clock
runtime and peak Python traced RAM via tracemalloc, records exact exit codes,
exception types/messages, estimated beta/SE/t-stat, relative errors, consequential
error flags, and Pérignon et al. (2024) 0-100 rubric scores.

Usage:
  python3 src/run_all_experiments.py
  python3 src/run_all_experiments.py --pipeline T06 --layer L0
"""

from __future__ import annotations

import argparse
import csv
import json
import platform
import sys
import time
import tracemalloc
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd
import pyarrow as pa
import scipy

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.estimators import REF_PATH, compute_gold_standard_reference, score_perignon
from src.pipelines.implementations import execute_pipeline
from src.pipelines.registry import PIPELINES, PIPELINE_MAP

RESULTS_DIR = ROOT / "results"
LOGS_DIR = ROOT / "logs"


def run_single(pipeline_id: str, layer: int, ref: Dict[str, Any]) -> Dict[str, Any]:
    spec = PIPELINE_MAP[pipeline_id]
    hyp_ref = ref[spec.hypothesis]
    ref_b = float(hyp_ref["beta"])
    ref_s = float(hyp_ref["se"])

    tracemalloc.start()
    t0 = time.perf_counter()
    exit_code = 0
    error_type = "NONE"
    error_msg = ""
    beta = None
    se = None
    t_stat = None

    try:
        b, s, t = execute_pipeline(pipeline_id, layer)
        beta, se, t_stat = float(b), float(s), float(t)
    except Exception as exc:
        exit_code = 1
        error_type = type(exc).__name__
        error_msg = str(exc)
    finally:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

    score, rel_b, rel_s, consequential = score_perignon(beta, se, ref_b, ref_s)

    return {
        "pipeline_id": pipeline_id,
        "group": spec.group,
        "hypothesis": spec.hypothesis,
        "failure_class": spec.failure_class,
        "resolved_at_layer": "IRREDUCIBLE" if spec.resolved_at_layer is None else f"L{spec.resolved_at_layer}",
        "layer": f"L{layer}",
        "exit_code": exit_code,
        "error_type": error_type,
        "error_msg": error_msg,
        "beta_est": None if beta is None else round(beta, 6),
        "se_est": None if se is None else round(se, 6),
        "t_est": None if t_stat is None else round(t_stat, 4),
        "beta_ref": round(ref_b, 6),
        "se_ref": round(ref_s, 6),
        "rel_err_beta_pct": None if not np.isfinite(rel_b) else round(rel_b * 100.0, 4),
        "rel_err_se_pct": None if not np.isfinite(rel_s) else round(rel_s * 100.0, 4),
        "score": int(score),
        "exact_match": int(score == 100),
        "silent_drift": int(exit_code == 0 and score < 100),
        "consequential_error": int(consequential),
        "elapsed_ms": round(elapsed_ms, 2),
        "peak_ram_mb": round(peak_bytes / (1024 * 1024), 4),
        "description": spec.description,
    }


def _summarize_subset(rows: List[Dict[str, Any]], n_pipelines: int) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for layer in ["L0", "L1", "L2", "L3", "L4"]:
        sub = [r for r in rows if r["layer"] == layer]
        scores = np.array([r["score"] for r in sub], dtype=float)
        exact = sum(r["exact_match"] for r in sub)
        silent = sum(r["silent_drift"] for r in sub)
        crashes = sum(r["exit_code"] for r in sub)
        conseq = sum(r["consequential_error"] for r in sub)
        med_ms = float(np.median([r["elapsed_ms"] for r in sub]))
        med_ram = float(np.median([r["peak_ram_mb"] for r in sub]))
        out[layer] = {
            "n_pipelines": n_pipelines,
            "exact_match_count": int(exact),
            "exact_match_pct": round(100.0 * exact / n_pipelines, 2),
            "partial_discrepancy_count": int(silent),
            "crash_count": int(crashes),
            "consequential_error_count": int(conseq),
            "mean_score": round(float(scores.mean()), 2),
            "sd_score": round(float(scores.std(ddof=1)), 2),
            "median_elapsed_ms": round(med_ms, 2),
            "median_peak_ram_mb": round(med_ram, 4),
        }
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pipeline", type=str, default=None, help="Optional single pipeline ID (e.g. T06)")
    parser.add_argument("--layer", type=str, default=None, help="Optional layer (L0..L4)")
    args = parser.parse_args()

    ref = json.loads(REF_PATH.read_text(encoding="utf-8")) if REF_PATH.exists() else compute_gold_standard_reference(True)

    if args.pipeline:
        layer_num = int(args.layer.lstrip("L")) if args.layer else 0
        rec = run_single(args.pipeline, layer_num, ref)
        print(json.dumps(rec, indent=2))
        return

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    env_info = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scipy": scipy.__version__,
        "pyarrow": pa.__version__,
    }

    all_rows: List[Dict[str, Any]] = []
    log_lines: List[str] = [
        "=" * 96,
        "FULL 50-PIPELINE x 5-LAYER REPRODUCIBILITY STRESS-TEST EXECUTION LOG",
        f"Timestamp (UTC): {env_info['timestamp_utc']}",
        f"Environment: Python {env_info['python']} | numpy {env_info['numpy']} | "
        f"pandas {env_info['pandas']} | scipy {env_info['scipy']} | pyarrow {env_info['pyarrow']}",
        f"Host: {env_info['platform']} ({env_info['machine']})",
        "=" * 96,
        "",
    ]

    for layer in range(5):
        log_lines.append(f"--- LAYER L{layer} ---")
        for spec in PIPELINES:
            rec = run_single(spec.pipeline_id, layer, ref)
            all_rows.append(rec)
            err_tag = f"{rec['error_type']}: {rec['error_msg'][:90]}" if rec["exit_code"] else "NONE"
            est_tag = (
                f"beta={rec['beta_est']:+.4f} se={rec['se_est']:.4f} (dB={rec['rel_err_beta_pct']:.3f}%)"
                if rec["beta_est"] is not None else "NO OUTPUT"
            )
            log_lines.append(
                f"{rec['pipeline_id']} | {rec['group']:11s} | {rec['hypothesis']:7s} | "
                f"{rec['failure_class']:18s} | exit={rec['exit_code']} | score={rec['score']:3d} | "
                f"ms={rec['elapsed_ms']:7.2f} | ram={rec['peak_ram_mb']:6.3f}MB | {est_tag} | err={err_tag}"
            )
        layer_exact = sum(1 for r in all_rows if r["layer"] == f"L{layer}" and r["exact_match"])
        layer_mean = float(np.mean([r["score"] for r in all_rows if r["layer"] == f"L{layer}"]))
        log_lines.append(f"Layer L{layer} summary: {layer_exact}/50 exact ({100*layer_exact/50:.1f}%), mean score={layer_mean:.2f}")
        log_lines.append("")

    # Save CSV
    csv_path = RESULTS_DIR / "experiment_results_250runs.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_rows)

    # Save summary JSON
    orig_rows = [r for r in all_rows if r["group"] == "original_12"]
    ext_rows = [r for r in all_rows if r["group"] == "extended_38"]

    by_class: Dict[str, Dict[str, Any]] = {}
    for fc in sorted(set(p.failure_class for p in PIPELINES)):
        fc_rows = [r for r in all_rows if r["failure_class"] == fc]
        n_fc = len(fc_rows) // 5
        by_class[fc] = {
            "count": n_fc,
            "exact_by_layer": {
                f"L{l}": sum(1 for r in fc_rows if r["layer"] == f"L{l}" and r["exact_match"])
                for l in range(5)
            },
            "silent_drift_at_L0": sum(1 for r in fc_rows if r["layer"] == "L0" and r["silent_drift"]),
            "consequential_at_L0": sum(1 for r in fc_rows if r["layer"] == "L0" and r["consequential_error"]),
        }

    summary = {
        "environment": env_info,
        "total_pipelines": len(PIPELINES),
        "total_executions": len(all_rows),
        "original_12_summary": _summarize_subset(orig_rows, 12),
        "extended_38_summary": _summarize_subset(ext_rows, 38),
        "all_50_summary": _summarize_subset(all_rows, 50),
        "by_failure_class": by_class,
        "l0_score_counts_all_50": {
            str(s): sum(1 for r in all_rows if r["layer"] == "L0" and r["score"] == s)
            for s in [100, 75, 50, 25, 0]
        },
        "l3_score_counts_all_50": {
            str(s): sum(1 for r in all_rows if r["layer"] == "L3" and r["score"] == s)
            for s in [100, 75, 50, 25, 0]
        },
        "l4_score_counts_all_50": {
            str(s): sum(1 for r in all_rows if r["layer"] == "L4" and r["score"] == s)
            for s in [100, 75, 50, 25, 0]
        },
    }

    (RESULTS_DIR / "experiment_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (LOGS_DIR / "experiment_execution.log").write_text("\n".join(log_lines), encoding="utf-8")

    # Print concise summary table to stdout
    print("\n=== SUMMARY: ORIGINAL 12 PIPELINES (T01-T12) ===")
    for l, st in summary["original_12_summary"].items():
        print(f"{l}: {st['exact_match_count']:2d}/12 exact ({st['exact_match_pct']:5.1f}%) | "
              f"silent={st['partial_discrepancy_count']:2d} | crash={st['crash_count']:2d} | mean_score={st['mean_score']:5.1f}")
    print("\n=== SUMMARY: EXTENDED 38 PIPELINES (T13-T50) ===")
    for l, st in summary["extended_38_summary"].items():
        print(f"{l}: {st['exact_match_count']:2d}/38 exact ({st['exact_match_pct']:5.1f}%) | "
              f"silent={st['partial_discrepancy_count']:2d} | crash={st['crash_count']:2d} | mean_score={st['mean_score']:5.1f}")
    print("\n=== SUMMARY: ALL 50 PIPELINES (T01-T50) ===")
    for l, st in summary["all_50_summary"].items():
        print(f"{l}: {st['exact_match_count']:2d}/50 exact ({st['exact_match_pct']:5.1f}%) | "
              f"silent={st['partial_discrepancy_count']:2d} | crash={st['crash_count']:2d} | mean_score={st['mean_score']:5.1f}")


if __name__ == "__main__":
    main()
