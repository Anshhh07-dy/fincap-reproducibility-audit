"""Head-to-head storage and streaming benchmark (192,000 SX5E trade-leg rows).

Compares:
  1. Full Gzip CSV load (pandas read_csv + schema validation)
  2. Unpartitioned SQLite full-table scan (SELECT * INTO pandas)
  3. Year-partitioned typed columnar .npz streaming
  4. Hive-partitioned Parquet streaming (PyArrow column pushdown)
  5. Indexed partitioned SQLite stream (T07 OOM-recovery architecture)

Runs 3 timed trials per mode and records median/mean latency (ms), peak traced
Python RAM (MB), disk footprint (KB), and max absolute discrepancy vs gold standard.
"""

from __future__ import annotations

import gc
import json
import sqlite3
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
    load_npz_year,
    load_parquet_year,
    load_raw_all_strict,
    load_raw_year_strict,
    ols_annualized_pct_change,
)

RESULTS_DIR = ROOT / "results"
LOGS_DIR = ROOT / "logs"
TRIALS = 3


def _bench(fn: Callable[[], Tuple[float, float, float]], trials: int = TRIALS) -> Dict[str, Any]:
    times_ms: List[float] = []
    peaks_mb: List[float] = []
    out = (0.0, 0.0, 0.0)
    for _ in range(trials):
        gc.collect()
        tracemalloc.start()
        t0 = time.perf_counter()
        out = fn()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        times_ms.append(elapsed_ms)
        peaks_mb.append(peak_bytes / (1024 * 1024))
    return {
        "median_ms": round(float(np.median(times_ms)), 2),
        "mean_ms": round(float(np.mean(times_ms)), 2),
        "min_ms": round(float(np.min(times_ms)), 2),
        "max_ms": round(float(np.max(times_ms)), 2),
        "median_peak_ram_mb": round(float(np.median(peaks_mb)), 3),
        "beta": out[0],
        "se": out[1],
    }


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


def _h4_sqlite_indexed_stream() -> Tuple[float, float, float]:
    yrs = [y for y in YEARS if y >= 2009]
    conn = sqlite3.connect(SQLITE_PATH)
    vals = []
    for y in yrs:
        df = pd.read_sql_query(
            "SELECT TS_MS, DATETIME, MATCH_PRICE, BUY_SELL_ID, AGGRESSOR_FLAG, ACCOUNT_ROLE "
            "FROM trades WHERE YEAR = ? ORDER BY TS_MS",
            conn,
            params=(y,),
        )
        day_id = df["DATETIME"].str.slice(8, 10).astype(np.int8).to_numpy()
        ib = (df["BUY_SELL_ID"] == "B").to_numpy(dtype=np.int8)
        ag = df["AGGRESSOR_FLAG"].map({"": -1, "N": 0, "Y": 1}).to_numpy(dtype=np.int8)
        rc = df["ACCOUNT_ROLE"].map({"A": 0, "M": 1, "P": 2}).to_numpy(dtype=np.int8)
        vals.append(compute_h2_realized_spread(df["TS_MS"].to_numpy(), day_id, df["MATCH_PRICE"].to_numpy(), ib, ag, True, rc))
    conn.close()
    return ols_annualized_pct_change(np.array(yrs), np.array(vals))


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


def main() -> None:
    ref = json.loads(REF_PATH.read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "data" / "processed" / "dataset_manifest.json").read_text(encoding="utf-8"))

    suites = [
        ("H1", "gzip_csv_full", _h1_gzip_full),
        ("H1", "npz_partitioned_stream", _h1_npz_stream),
        ("H1", "parquet_partitioned_stream", _h1_parquet_stream),
        ("H3", "gzip_csv_full", _h3_gzip_full),
        ("H3", "sqlite_full_scan", _h3_sqlite_full),
        ("H3", "npz_partitioned_stream", _h3_npz_stream),
        ("H3", "parquet_partitioned_stream", _h3_parquet_stream),
        ("H4", "gzip_csv_full", _h4_gzip_full),
        ("H4", "sqlite_indexed_stream", _h4_sqlite_indexed_stream),
        ("H4", "npz_partitioned_stream", _h4_npz_stream),
        ("H4", "parquet_partitioned_stream", _h4_parquet_stream),
    ]

    results: List[Dict[str, Any]] = []
    lines = ["=" * 90, "STORAGE & STREAMING HEAD-TO-HEAD BENCHMARK (3 TRIALS EACH)", "=" * 90]
    for hyp, mode, fn in suites:
        r = _bench(fn, trials=TRIALS)
        diff_b = abs(r["beta"] - ref[hyp]["beta"])
        diff_s = abs(r["se"] - ref[hyp]["se"])
        row = {
            "hypothesis": hyp,
            "mode": mode,
            **r,
            "max_abs_diff_beta": float(diff_b),
            "max_abs_diff_se": float(diff_s),
        }
        results.append(row)
        lines.append(
            f"{hyp} | {mode:26s} | med={r['median_ms']:7.2f} ms | "
            f"ram={r['median_peak_ram_mb']:6.3f} MB | diff_b={diff_b:.2e} | diff_se={diff_s:.2e}"
        )

    # Compute comparative ratios (NPZ & Parquet vs Gzip CSV full load)
    by_key = {(r["hypothesis"], r["mode"]): r for r in results}
    comparisons = {}
    for hyp in ["H1", "H3", "H4"]:
        base = by_key[(hyp, "gzip_csv_full")]
        npz = by_key[(hyp, "npz_partitioned_stream")]
        pq = by_key[(hyp, "parquet_partitioned_stream")]
        comparisons[hyp] = {
            "npz_speedup_x": round(base["median_ms"] / npz["median_ms"], 2),
            "npz_ram_cut_pct": round(100.0 * (1.0 - npz["median_peak_ram_mb"] / base["median_peak_ram_mb"]), 2),
            "parquet_speedup_x": round(base["median_ms"] / pq["median_ms"], 2),
            "parquet_ram_cut_pct": round(100.0 * (1.0 - pq["median_peak_ram_mb"] / base["median_peak_ram_mb"]), 2),
        }

    out = {
        "trials_per_mode": TRIALS,
        "storage_bytes": manifest["storage_bytes"],
        "benchmarks": results,
        "comparisons_vs_gzip_csv_full": comparisons,
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "storage_benchmark.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    lines.append("")
    lines.append("COMPARISONS VS GZIP CSV FULL LOAD:")
    for hyp, c in comparisons.items():
        lines.append(
            f"  {hyp}: NPZ {c['npz_speedup_x']}x faster, {c['npz_ram_cut_pct']}% RAM cut | "
            f"Parquet {c['parquet_speedup_x']}x faster, {c['parquet_ram_cut_pct']}% RAM cut"
        )
    text = "\n".join(lines)
    (LOGS_DIR / "storage_benchmark.log").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
