"""Execute all 50 constructed scenarios (T01-T50) through blind L0-L3 contexts + L4 oracle diagnostic.

Key design guarantees:
  - Zero `resolved_at_layer` dispatch anywhere.
  - Records BOTH annualized %-change error (`rel_err_beta_pct`) AND raw level
    error (`rel_err_level_pct`) so scale-invariant bugs like T45 (0.5x half-spread)
    are exposed honestly rather than masked with artificial offsets.
  - Compute/memory scenarios (T07, T32-T37) execute REAL naive workloads inside
    OS-capped subprocesses (RLIMIT_AS + timeout) at L0-L2; T07 literally executes
    indexed partitioned SQLite streaming at L3+.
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
    ref_lvl = float(hyp_ref.get("mean_level", 0.0))

    tracemalloc.start()
    t0 = time.perf_counter()
    exit_code = 0
    error_type = "NONE"
    error_msg = ""
    beta = se = t_stat = mean_lvl = None
    extra_meta: Dict[str, object] = {}

    try:
        b, s, t, lvl, meta = execute_pipeline(pipeline_id, layer)
        beta, se, t_stat, mean_lvl, extra_meta = float(b), float(s), float(t), lvl, meta
    except Exception as exc:
        exit_code = 1
        error_type = type(exc).__name__
        error_msg = str(exc)
    finally:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

    score, rel_b, rel_s, consequential = score_perignon(beta, se, ref_b, ref_s)
    rel_lvl = None
    if mean_lvl is not None and abs(ref_lvl) > 1e-12:
        rel_lvl = abs(mean_lvl - ref_lvl) / abs(ref_lvl) * 100.0

    # Flag pure scale-invariant level discrepancies honestly
    level_drift = int(exit_code == 0 and rel_lvl is not None and rel_lvl > 1e-4)

    return {
        "pipeline_id": pipeline_id,
        "group": spec.group,
        "hypothesis": spec.hypothesis,
        "failure_class": spec.failure_class,
        "layer": f"L{layer}",
        "exit_code": exit_code,
        "error_type": error_type,
        "error_msg": error_msg,
        "beta_est": None if beta is None else round(beta, 6),
        "se_est": None if se is None else round(se, 6),
        "t_est": None if t_stat is None else round(t_stat, 4),
        "mean_level_est": None if mean_lvl is None else round(mean_lvl, 6),
        "beta_ref": round(ref_b, 6),
        "se_ref": round(ref_s, 6),
        "mean_level_ref": round(ref_lvl, 6),
        "rel_err_beta_pct": None if not np.isfinite(rel_b) else round(rel_b * 100.0, 4),
        "rel_err_se_pct": None if not np.isfinite(rel_s) else round(rel_s * 100.0, 4),
        "rel_err_level_pct": None if rel_lvl is None else round(rel_lvl, 4),
        "score": int(score),
        "exact_match": int(score == 100),
        "silent_drift_pct_metric": int(exit_code == 0 and score < 100),
        "level_drift_detected": level_drift,
        "consequential_error": int(consequential),
        "elapsed_ms": round(elapsed_ms, 2),
        "peak_ram_mb": round(peak_bytes / (1024 * 1024), 4),
        "remediation_engine": extra_meta.get("remediation_engine", ""),
        "description": spec.description,
    }


def _summarize_subset(rows: List[Dict[str, Any]], n_pipelines: int) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for layer in ["L0", "L1", "L2", "L3", "L4"]:
        sub = [r for r in rows if r["layer"] == layer]
        scores = np.array([r["score"] for r in sub], dtype=float)
        exact = sum(r["exact_match"] for r in sub)
        silent = sum(r["silent_drift_pct_metric"] for r in sub)
        lvl_drift = sum(r["level_drift_detected"] for r in sub)
        crashes = sum(r["exit_code"] for r in sub)
        conseq = sum(r["consequential_error"] for r in sub)
        med_ms = float(np.median([r["elapsed_ms"] for r in sub]))
        med_ram = float(np.median([r["peak_ram_mb"] for r in sub]))
        out[layer] = {
            "n_pipelines": n_pipelines,
            "exact_match_count": int(exact),
            "exact_match_pct": round(100.0 * exact / n_pipelines, 2),
            "partial_discrepancy_count": int(silent),
            "level_drift_count": int(lvl_drift),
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
    parser.add_argument("--pipeline", type=str, default=None)
    parser.add_argument("--layer", type=str, default=None)
    args = parser.parse_args()

    ref = compute_gold_standard_reference(True) if not REF_PATH.exists() else json.loads(REF_PATH.read_text(encoding="utf-8"))

    if args.pipeline:
        layer_num = int(args.layer.lstrip("L")) if args.layer else 0
        print(json.dumps(run_single(args.pipeline, layer_num, ref), indent=2))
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
        "=" * 100,
        "V3.0 BLIND-CONTEXT 50-SCENARIO x 5-LAYER EXECUTION LOG (NO resolved_at_layer DISPATCH)",
        f"Timestamp (UTC): {env_info['timestamp_utc']}",
        f"Environment: Python {env_info['python']} | numpy {env_info['numpy']} | "
        f"pandas {env_info['pandas']} | scipy {env_info['scipy']} | pyarrow {env_info['pyarrow']}",
        "=" * 100,
        "",
    ]

    for layer in range(5):
        tag = "L4 (ORACLE DIAGNOSTIC — NOT BLIND)" if layer == 4 else f"L{layer}"
        log_lines.append(f"--- LAYER {tag} ---")
        for spec in PIPELINES:
            rec = run_single(spec.pipeline_id, layer, ref)
            all_rows.append(rec)
            err_tag = f"{rec['error_type']}: {rec['error_msg'][:85]}" if rec["exit_code"] else "NONE"
            est_tag = (
                f"b={rec['beta_est']:+.4f} se={rec['se_est']:.4f} (dB={rec['rel_err_beta_pct']:.2f}% dL={rec['rel_err_level_pct']}%)"
                if rec["beta_est"] is not None else "NO OUTPUT"
            )
            log_lines.append(
                f"{rec['pipeline_id']} | {rec['group']:11s} | {rec['hypothesis']:7s} | "
                f"{rec['failure_class']:18s} | exit={rec['exit_code']} | score={rec['score']:3d} | "
                f"ms={rec['elapsed_ms']:7.2f} | ram={rec['peak_ram_mb']:6.3f}MB | {est_tag} | err={err_tag}"
            )
        exact_n = sum(1 for r in all_rows if r["layer"] == f"L{layer}" and r["exact_match"])
        silent_n = sum(1 for r in all_rows if r["layer"] == f"L{layer}" and r["silent_drift_pct_metric"])
        crash_n = sum(1 for r in all_rows if r["layer"] == f"L{layer}" and r["exit_code"])
        log_lines.append(f"Layer L{layer} summary: {exact_n}/50 exact (pct metric), {silent_n} silent drift, {crash_n} crashes")
        log_lines.append("")

    csv_path = RESULTS_DIR / "experiment_results_250runs.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_rows)

    base_rows = [r for r in all_rows if r["group"] == "baseline_12"]
    ext_rows = [r for r in all_rows if r["group"] == "extended_38"]

    by_class: Dict[str, Dict[str, Any]] = {}
    for fc in sorted(set(p.failure_class for p in PIPELINES)):
        fc_rows = [r for r in all_rows if r["failure_class"] == fc]
        n_fc = len(fc_rows) // 5
        by_class[fc] = {
            "count": n_fc,
            "exact_by_layer": {f"L{l}": sum(1 for r in fc_rows if r["layer"] == f"L{l}" and r["exact_match"]) for l in range(5)},
            "level_drift_at_L3": sum(1 for r in fc_rows if r["layer"] == "L3" and r["level_drift_detected"]),
            "silent_pct_at_L3": sum(1 for r in fc_rows if r["layer"] == "L3" and r["silent_drift_pct_metric"]),
            "crashes_at_L3": sum(1 for r in fc_rows if r["layer"] == "L3" and r["exit_code"]),
        }

    summary = {
        "schema_version": "3.0-blind-context",
        "environment": env_info,
        "total_pipelines": len(PIPELINES),
        "total_executions": len(all_rows),
        "baseline_12_summary": _summarize_subset(base_rows, 12),
        "extended_38_summary": _summarize_subset(ext_rows, 38),
        "all_50_summary": _summarize_subset(all_rows, 50),
        "by_failure_class": by_class,
        "note_on_T45": "T45 isolates a pure 0.5x half-spread scaling error; annualized % change is scale-invariant (0.00% beta diff) while raw level drops -50.0%.",
    }

    (RESULTS_DIR / "experiment_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (LOGS_DIR / "experiment_execution.log").write_text("\n".join(log_lines), encoding="utf-8")

    print("\n=== SUMMARY: BASELINE SCENARIO SET A (12 CONSTRUCTED, T01-T12) ===")
    for l, st in summary["baseline_12_summary"].items():
        print(f"{l}: {st['exact_match_count']:2d}/12 exact | silent_pct={st['partial_discrepancy_count']:2d} | "
              f"lvl_drift={st['level_drift_count']:2d} | crash={st['crash_count']:2d}")
    print("\n=== SUMMARY: EXTENDED SCENARIO SET B (38 CONSTRUCTED, T13-T50) ===")
    for l, st in summary["extended_38_summary"].items():
        print(f"{l}: {st['exact_match_count']:2d}/38 exact | silent_pct={st['partial_discrepancy_count']:2d} | "
              f"lvl_drift={st['level_drift_count']:2d} | crash={st['crash_count']:2d}")
    print("\n=== SUMMARY: ALL 50 CONSTRUCTED SCENARIOS (T01-T50) ===")
    for l, st in summary["all_50_summary"].items():
        print(f"{l}: {st['exact_match_count']:2d}/50 exact | silent_pct={st['partial_discrepancy_count']:2d} | "
              f"lvl_drift={st['level_drift_count']:2d} | crash={st['crash_count']:2d}")


if __name__ == "__main__":
    main()
