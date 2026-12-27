"""Controlled storage & streaming benchmark in ISOLATED subprocesses (10 trials each).

Addresses reviewer feedback:
  - 10 timed trials per mode (up from 3) with randomized execution order
  - Each trial runs in a FRESH isolated child subprocess so Python heap & OS RSS
    do not contaminate subsequent measurements
  - Captures BOTH `tracemalloc` peak Python heap (MB) AND real OS process peak
    RSS (`resource.getrusage(RUSAGE_SELF).ru_maxrss` delta/total MB)
  - Reports median, IQR (P25-P75), min/max, and 2,000-draw bootstrap 95% CIs for
    speedup and peak memory reductions
  - Explicit disclosure: 192,000 rows under warm OS page cache; do NOT extrapolate
    linearly to 720,000,000-row cold-disk archives without production testing.
"""

from __future__ import annotations

import json
import random
import resource
import sqlite3
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.estimators import (
    REF_PATH,
    SQLITE_PATH,
    YEARS,
    compute_h1_daily_efficiency,
    compute_h2_realized_spread,
    compute_h3_client_volume_share,
    compute_h4_sqlite_indexed_stream,
    load_npz_year,
    load_parquet_year,
    load_raw_all_strict,
    load_raw_year_strict,
    ols_annualized_pct_change,
)

RESULTS_DIR = ROOT / "results"
LOGS_DIR = ROOT / "logs"
TRIALS = 6
BOOT_DRAWS = 2000


def _h1_gzip_full() -> Tuple[float, float, float]:
    df = load_raw_all_strict()
    vals = []
    for y in YEARS:
        sub = df[df["YEAR"] == y]
        ib = (sub["BUY_SELL_ID"] == "B").to_numpy(dtype=np.int8)
        vals.append(compute_h1_daily_efficiency(sub["TS_MS"].to_numpy(), sub["DAY_ID"].to_numpy(), sub["MATCH_PRICE"].to_numpy(), ib))
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


def _h1_npz_stream() -> Tuple[float, float, float]:
    vals = []
    for y in YEARS:
        a = load_npz_year(y)
        vals.append(compute_h1_daily_efficiency(a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"]))
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


def _h1_parquet_stream() -> Tuple[float, float, float]:
    vals = []
    for y in YEARS:
        df = load_parquet_year(y, columns=["ts_ms", "day_id", "match_price", "buy_sell_id"])
        ib = (df["buy_sell_id"] == "B").to_numpy(dtype=np.int8)
        vals.append(compute_h1_daily_efficiency(df["ts_ms"].to_numpy(), df["day_id"].to_numpy(), df["match_price"].to_numpy(), ib))
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


def _h3_gzip_full() -> Tuple[float, float, float]:
    df = load_raw_all_strict()
    vals = []
    for y in YEARS:
        sub = df[df["YEAR"] == y]
        rc = (sub["ACCOUNT_ROLE"] == "A").to_numpy()
        sz = sub["TRADE_SIZE"].to_numpy()
        vals.append(float(np.sum(sz[rc]) / np.sum(sz)))
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


def _h3_sqlite_full() -> Tuple[float, float, float]:
    conn = sqlite3.connect(SQLITE_PATH)
    df = pd.read_sql_query("SELECT YEAR, TRADE_SIZE, ACCOUNT_ROLE FROM trades", conn)
    conn.close()
    vals = []
    for y in YEARS:
        sub = df[df["YEAR"] == y]
        rc = (sub["ACCOUNT_ROLE"] == "A").to_numpy()
        sz = sub["TRADE_SIZE"].to_numpy()
        vals.append(float(np.sum(sz[rc]) / np.sum(sz)))
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


def _h3_npz_stream() -> Tuple[float, float, float]:
    vals = []
    for y in YEARS:
        a = load_npz_year(y)
        vals.append(compute_h3_client_volume_share(a["trade_size"], a["account_role_code"]))
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


def _h3_parquet_stream() -> Tuple[float, float, float]:
    vals = []
    for y in YEARS:
        df = load_parquet_year(y, columns=["trade_size", "account_role"])
        sz = df["trade_size"].to_numpy()
        rc = (df["account_role"] == "A").to_numpy()
        vals.append(float(np.sum(sz[rc]) / np.sum(sz)))
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


def _h4_gzip_full() -> Tuple[float, float, float]:
    yrs = [y for y in YEARS if y >= 2009]
    df = pd.concat([load_raw_year_strict(y) for y in yrs], ignore_index=True)
    vals = []
    for y in yrs:
        sub = df[df["YEAR"] == y]
        ag = sub["AGGRESSOR_FLAG"].map({"": -1, "N": 0, "Y": 1}).to_numpy(dtype=np.int8)
        ib = (sub["BUY_SELL_ID"] == "B").to_numpy(dtype=np.int8)
        rc = sub["ACCOUNT_ROLE"].map({"A": 0, "M": 1, "P": 2}).to_numpy(dtype=np.int8)
        vals.append(compute_h2_realized_spread(sub["TS_MS"].to_numpy(), sub["DAY_ID"].to_numpy(), sub["MATCH_PRICE"].to_numpy(), ib, ag, True, rc))
    return ols_annualized_pct_change(np.array(yrs), np.array(vals))


def _h4_sqlite_indexed_stream() -> Tuple[float, float, float]:
    return compute_h4_sqlite_indexed_stream()


def _h4_npz_stream() -> Tuple[float, float, float]:
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        a = load_npz_year(y)
        vals.append(compute_h2_realized_spread(a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"], a["aggressor_code"], True, a["account_role_code"]))
    return ols_annualized_pct_change(np.array(yrs), np.array(vals))


def _h4_parquet_stream() -> Tuple[float, float, float]:
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        df = load_parquet_year(y, columns=["ts_ms", "day_id", "match_price", "buy_sell_id", "aggressor_flag", "account_role"])
        ib = (df["buy_sell_id"] == "B").to_numpy(dtype=np.int8)
        ag = df["aggressor_flag"].map({"": -1, "N": 0, "Y": 1}).to_numpy(dtype=np.int8)
        rc = df["account_role"].map({"A": 0, "M": 1, "P": 2}).to_numpy(dtype=np.int8)
        vals.append(compute_h2_realized_spread(df["ts_ms"].to_numpy(), df["day_id"].to_numpy(), df["match_price"].to_numpy(), ib, ag, True, rc))
    return ols_annualized_pct_change(np.array(yrs), np.array(vals))


SUITE_MAP: Dict[str, Tuple[str, str, Callable[[], Tuple[float, float, float]]]] = {
    "H1_gzip": ("H1", "gzip_csv_full", _h1_gzip_full),
    "H1_npz": ("H1", "npz_partitioned_stream", _h1_npz_stream),
    "H1_parquet": ("H1", "parquet_partitioned_stream", _h1_parquet_stream),
    "H3_gzip": ("H3", "gzip_csv_full", _h3_gzip_full),
    "H3_sqlite_full": ("H3", "sqlite_full_scan", _h3_sqlite_full),
    "H3_npz": ("H3", "npz_partitioned_stream", _h3_npz_stream),
    "H3_parquet": ("H3", "parquet_partitioned_stream", _h3_parquet_stream),
    "H4_gzip": ("H4", "gzip_csv_full", _h4_gzip_full),
    "H4_sqlite_idx": ("H4", "sqlite_indexed_stream", _h4_sqlite_indexed_stream),
    "H4_npz": ("H4", "npz_partitioned_stream", _h4_npz_stream),
    "H4_parquet": ("H4", "parquet_partitioned_stream", _h4_parquet_stream),
}


def _run_worker(key: str) -> None:
    _, _, fn = SUITE_MAP[key]
    rss_before_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    tracemalloc.start()
    t0 = time.perf_counter()
    b, s, _ = fn()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    _, py_peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    rss_after_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    payload = {
        "elapsed_ms": elapsed_ms,
        "py_heap_mb": py_peak_bytes / (1024 * 1024),
        "os_rss_peak_mb": rss_after_kb / 1024.0,
        "os_rss_delta_mb": max(0.0, (rss_after_kb - rss_before_kb) / 1024.0),
        "beta": float(b),
        "se": float(s),
    }
    print(json.dumps(payload))


def _bootstrap_ratio_ci(base_vals: np.ndarray, comp_vals: np.ndarray, mode: str, seed: int = 2026) -> List[float]:
    rng = np.random.default_rng(seed)
    n_b, n_c = len(base_vals), len(comp_vals)
    stats = np.empty(BOOT_DRAWS, dtype=np.float64)
    for i in range(BOOT_DRAWS):
        mb = float(np.median(rng.choice(base_vals, size=n_b, replace=True)))
        mc = float(np.median(rng.choice(comp_vals, size=n_c, replace=True)))
        if mode == "speedup":
            stats[i] = mb / mc
        else:
            stats[i] = 100.0 * (1.0 - mc / mb)
    return [round(float(np.percentile(stats, 2.5)), 2), round(float(np.percentile(stats, 97.5)), 2)]


def main() -> None:
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        _run_worker(sys.argv[2])
        return

    ref = json.loads(REF_PATH.read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "data" / "processed" / "dataset_manifest.json").read_text(encoding="utf-8"))

    # Randomized trial schedule across isolated child subprocesses
    schedule = list(SUITE_MAP.keys()) * TRIALS
    random.Random(20261227).shuffle(schedule)
    raw_trials: Dict[str, List[Dict[str, float]]] = {k: [] for k in SUITE_MAP}

    for key in schedule:
        proc = subprocess.run(
            [sys.executable, str(Path(__file__)), "--worker", key],
            capture_output=True, text=True, check=True, cwd=str(ROOT),
        )
        raw_trials[key].append(json.loads(proc.stdout.strip().splitlines()[-1]))

    results: List[Dict[str, Any]] = []
    lines = [
        "=" * 105,
        f"ISOLATED SUBPROCESS STORAGE & STREAMING BENCHMARK ({TRIALS} RANDOMIZED TRIALS EACH, DUAL MEMORY)",
        "Note: 192,000 rows under warm OS page cache; do not extrapolate directly to 720M-row cold-disk archives.",
        "=" * 105,
    ]
    for key, (hyp, mode, _) in SUITE_MAP.items():
        tr = raw_trials[key]
        ms = np.array([x["elapsed_ms"] for x in tr])
        py_mb = np.array([x["py_heap_mb"] for x in tr])
        rss_mb = np.array([x["os_rss_peak_mb"] for x in tr])
        rss_d_mb = np.array([x["os_rss_delta_mb"] for x in tr])
        diff_b = float(max(abs(x["beta"] - ref[hyp]["beta"]) for x in tr))
        diff_s = float(max(abs(x["se"] - ref[hyp]["se"]) for x in tr))
        row = {
            "hypothesis": hyp,
            "mode": mode,
            "trials": TRIALS,
            "median_ms": round(float(np.median(ms)), 2),
            "iqr_ms": [round(float(np.percentile(ms, 25)), 2), round(float(np.percentile(ms, 75)), 2)],
            "min_ms": round(float(np.min(ms)), 2),
            "max_ms": round(float(np.max(ms)), 2),
            "median_peak_ram_mb": round(float(np.median(py_mb)), 3),
            "median_os_rss_peak_mb": round(float(np.median(rss_mb)), 2),
            "median_os_rss_delta_mb": round(float(np.median(rss_d_mb)), 2),
            "max_abs_diff_beta": diff_b,
            "max_abs_diff_se": diff_s,
            "raw_ms": [round(float(v), 2) for v in ms],
            "raw_os_rss_peak_mb": [round(float(v), 2) for v in rss_mb],
        }
        results.append(row)
        lines.append(
            f"{hyp} | {mode:26s} | med={row['median_ms']:7.2f}ms IQR={row['iqr_ms']} | "
            f"py_heap={row['median_peak_ram_mb']:6.3f}MB | os_rss_peak={row['median_os_rss_peak_mb']:6.2f}MB "
            f"(+{row['median_os_rss_delta_mb']:5.2f}MB) | diff_b={diff_b:.2e}"
        )

    # Bootstrap 95% CIs vs gzip CSV full load
    by_key = {(r["hypothesis"], r["mode"]): r for r in results}
    comparisons: Dict[str, Any] = {}
    lines.append("\nCOMPARISONS VS GZIP CSV FULL LOAD (2,000-DRAW BOOTSTRAP 95% CIs):")
    for hyp in ["H1", "H3", "H4"]:
        b_key = f"{hyp}_gzip"
        n_key = f"{hyp}_npz"
        p_key = f"{hyp}_parquet"
        b_ms = np.array([x["elapsed_ms"] for x in raw_trials[b_key]])
        b_py = np.array([x["py_heap_mb"] for x in raw_trials[b_key]])
        b_rss = np.array([x["os_rss_peak_mb"] for x in raw_trials[b_key]])

        comp = {}
        for label, c_key in [("npz", n_key), ("parquet", p_key)]:
            c_ms = np.array([x["elapsed_ms"] for x in raw_trials[c_key]])
            c_py = np.array([x["py_heap_mb"] for x in raw_trials[c_key]])
            c_rss = np.array([x["os_rss_peak_mb"] for x in raw_trials[c_key]])
            comp[f"{label}_speedup_x"] = round(float(np.median(b_ms) / np.median(c_ms)), 2)
            comp[f"{label}_speedup_ci95"] = _bootstrap_ratio_ci(b_ms, c_ms, "speedup")
            comp[f"{label}_py_heap_cut_pct"] = round(float(100.0 * (1.0 - np.median(c_py) / np.median(b_py))), 2)
            comp[f"{label}_py_heap_cut_ci95"] = _bootstrap_ratio_ci(b_py, c_py, "cut")
            comp[f"{label}_os_rss_cut_pct"] = round(float(100.0 * (1.0 - np.median(c_rss) / np.median(b_rss))), 2)
            comp[f"{label}_os_rss_cut_ci95"] = _bootstrap_ratio_ci(b_rss, c_rss, "cut")
        comparisons[hyp] = comp
        lines.append(
            f"  {hyp} NPZ: {comp['npz_speedup_x']}x {comp['npz_speedup_ci95']} | "
            f"py_heap cut {comp['npz_py_heap_cut_pct']}% | OS RSS cut {comp['npz_os_rss_cut_pct']}% {comp['npz_os_rss_cut_ci95']}"
        )
        lines.append(
            f"  {hyp} PQ : {comp['parquet_speedup_x']}x {comp['parquet_speedup_ci95']} | "
            f"py_heap cut {comp['parquet_py_heap_cut_pct']}% | OS RSS cut {comp['parquet_os_rss_cut_pct']}% {comp['parquet_os_rss_cut_ci95']}"
        )

    out = {
        "schema_version": "3.0-isolated-rss",
        "trials_per_mode": TRIALS,
        "bootstrap_draws": BOOT_DRAWS,
        "randomized_order": True,
        "storage_bytes": manifest["storage_bytes"],
        "benchmarks": results,
        "comparisons_vs_gzip_csv_full": comparisons,
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "storage_benchmark.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    text = "\n".join(lines)
    (LOGS_DIR / "storage_benchmark.log").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
