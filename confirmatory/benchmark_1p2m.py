"""H-P5: Isolated 5-trial dual-memory (tracemalloc + OS peak RSS) benchmark at 1,200,000 rows."""

from __future__ import annotations

import json
import os
import random
import resource
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.estimators import (
    compute_h1_daily_efficiency,
    compute_h2_realized_spread,
    compute_h3_client_volume_share,
    ols_annualized_pct_change,
)

CONF_DIR = ROOT / "confirmatory"
RAW_DIR = CONF_DIR / "data" / "raw"
NPZ_DIR = CONF_DIR / "data" / "processed" / "sx5e_npz"
PQ_DIR = CONF_DIR / "data" / "processed" / "sx5e_parquet"
REF_PATH = CONF_DIR / "results" / "reference_1p2m.json"
OUT_JSON = CONF_DIR / "results" / "benchmark_1p2m.json"
OUT_LOG = CONF_DIR / "logs" / "benchmark_1p2m.log"
YEARS = list(range(2007, 2019))
TRIALS = 5
BOOT_DRAWS = 10_000


def _load_raw_year(y: int) -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / f"SX5E_{y}12.csv.gz", sep=";", dtype=str, compression="gzip", keep_default_na=False)
    df.columns = [c.strip() for c in df.columns]
    for c in df.columns:
        df[c] = df[c].str.strip()
    dt = pd.to_datetime(df["DATETIME"], format="%Y-%m-%d %H:%M:%S.%f")
    df["TS_MS"] = (dt.astype("datetime64[ns]").astype("int64") // 1_000_000).astype("int64")
    df["DAY_ID"] = dt.dt.day.astype("int8")
    df["TRADE_SIZE"] = df["TRADE_SIZE"].astype("int32")
    df["MATCH_PRICE"] = df["MATCH_PRICE"].astype("float64")
    return df


def _h3_gzip() -> Tuple[float, float]:
    vals = []
    for y in YEARS:
        df = _load_raw_year(y)
        sz = df["TRADE_SIZE"].to_numpy()
        rc = (df["ACCOUNT_ROLE"] == "A").to_numpy()
        vals.append(float(np.sum(sz[rc]) / np.sum(sz)))
    b, s, _ = ols_annualized_pct_change(np.array(YEARS), np.array(vals))
    return b, s


def _h3_npz() -> Tuple[float, float]:
    vals = []
    for y in YEARS:
        with np.load(NPZ_DIR / f"SX5E_{y}12.npz") as a:
            vals.append(compute_h3_client_volume_share(a["trade_size"], a["account_role_code"]))
    b, s, _ = ols_annualized_pct_change(np.array(YEARS), np.array(vals))
    return b, s


def _h3_pq() -> Tuple[float, float]:
    vals = []
    for y in YEARS:
        tbl = pq.read_table(PQ_DIR / f"year={y}" / "part.parquet", columns=["trade_size", "account_role"])
        df = tbl.to_pandas()
        sz = df["trade_size"].to_numpy()
        rc = (df["account_role"] == "A").to_numpy()
        vals.append(float(np.sum(sz[rc]) / np.sum(sz)))
    b, s, _ = ols_annualized_pct_change(np.array(YEARS), np.array(vals))
    return b, s


def _h4_gzip() -> Tuple[float, float]:
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        df = _load_raw_year(y)
        ib = (df["BUY_SELL_ID"] == "B").to_numpy(dtype=np.int8)
        ag = df["AGGRESSOR_FLAG"].map({"": -1, "N": 0, "Y": 1}).to_numpy(dtype=np.int8)
        rc = df["ACCOUNT_ROLE"].map({"A": 0, "M": 1, "P": 2}).to_numpy(dtype=np.int8)
        vals.append(compute_h2_realized_spread(df["TS_MS"].to_numpy(), df["DAY_ID"].to_numpy(), df["MATCH_PRICE"].to_numpy(), ib, ag, True, rc))
    b, s, _ = ols_annualized_pct_change(np.array(yrs), np.array(vals))
    return b, s


def _h4_npz() -> Tuple[float, float]:
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        with np.load(NPZ_DIR / f"SX5E_{y}12.npz") as a:
            vals.append(compute_h2_realized_spread(a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"], a["aggressor_code"], True, a["account_role_code"]))
    b, s, _ = ols_annualized_pct_change(np.array(yrs), np.array(vals))
    return b, s


def _h4_pq() -> Tuple[float, float]:
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        df = pq.read_table(PQ_DIR / f"year={y}" / "part.parquet", columns=["ts_ms", "day_id", "match_price", "buy_sell_id", "aggressor_flag", "account_role"]).to_pandas()
        ib = (df["buy_sell_id"] == "B").to_numpy(dtype=np.int8)
        ag = df["aggressor_flag"].map({"": -1, "N": 0, "Y": 1}).to_numpy(dtype=np.int8)
        rc = df["account_role"].map({"A": 0, "M": 1, "P": 2}).to_numpy(dtype=np.int8)
        vals.append(compute_h2_realized_spread(df["ts_ms"].to_numpy(), df["day_id"].to_numpy(), df["match_price"].to_numpy(), ib, ag, True, rc))
    b, s, _ = ols_annualized_pct_change(np.array(yrs), np.array(vals))
    return b, s


MODES: Dict[str, Tuple[str, str, Callable[[], Tuple[float, float]]]] = {
    "H3_gzip": ("H3", "gzip_csv_stream", _h3_gzip),
    "H3_npz": ("H3", "npz_stream", _h3_npz),
    "H3_parquet": ("H3", "parquet_stream", _h3_pq),
    "H4_gzip": ("H4", "gzip_csv_stream", _h4_gzip),
    "H4_npz": ("H4", "npz_stream", _h4_npz),
    "H4_parquet": ("H4", "parquet_stream", _h4_pq),
}


def _worker(key: str) -> None:
    _, _, fn = MODES[key]
    rss_b = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    tracemalloc.start()
    t0 = time.perf_counter()
    b, s = fn()
    ms = (time.perf_counter() - t0) * 1000.0
    _, py_b = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    rss_a = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps({
        "ms": ms, "py_heap_mb": py_b / 1048576.0,
        "os_rss_peak_mb": rss_a / 1024.0,
        "os_rss_delta_mb": max(0.0, (rss_a - rss_b) / 1024.0),
        "beta": float(b), "se": float(s),
    }))


def _boot_ci(base: np.ndarray, comp: np.ndarray, kind: str) -> List[float]:
    rng = np.random.default_rng(20261227)
    out = np.empty(BOOT_DRAWS)
    for i in range(BOOT_DRAWS):
        mb = float(np.median(rng.choice(base, len(base), replace=True)))
        mc = float(np.median(rng.choice(comp, len(comp), replace=True)))
        out[i] = mb / mc if kind == "speedup" else 100.0 * (1.0 - mc / mb)
    return [round(float(np.percentile(out, 2.5)), 2), round(float(np.percentile(out, 97.5)), 2)]


def main() -> None:
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        _worker(sys.argv[2])
        return

    ref = json.loads(REF_PATH.read_text(encoding="utf-8"))
    env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    sched = list(MODES.keys()) * TRIALS
    random.Random(20261227).shuffle(sched)
    trials: Dict[str, List[Dict[str, float]]] = {k: [] for k in MODES}
    for k in sched:
        p = subprocess.run([sys.executable, str(Path(__file__)), "--worker", k], capture_output=True, text=True, check=True, env=env, cwd=str(ROOT))
        trials[k].append(json.loads(p.stdout.strip().splitlines()[-1]))

    rows = []
    lines = ["=" * 100, f"H-P5: 1,200,000-ROW ISOLATED SUBPROCESS BENCHMARK ({TRIALS} TRIALS, {BOOT_DRAWS} BOOTSTRAP DRAWS)", "=" * 100]
    for k, (hyp, mode, _) in MODES.items():
        tr = trials[k]
        ms = np.array([x["ms"] for x in tr])
        py = np.array([x["py_heap_mb"] for x in tr])
        rss = np.array([x["os_rss_peak_mb"] for x in tr])
        rd = np.array([x["os_rss_delta_mb"] for x in tr])
        db = float(max(abs(x["beta"] - ref[hyp]["beta"]) for x in tr))
        ds = float(max(abs(x["se"] - ref[hyp]["se"]) for x in tr))
        r = {
            "hypothesis": hyp, "mode": mode, "trials": TRIALS,
            "median_ms": round(float(np.median(ms)), 2),
            "iqr_ms": [round(float(np.percentile(ms, 25)), 2), round(float(np.percentile(ms, 75)), 2)],
            "py_heap_mb": round(float(np.median(py)), 3),
            "os_rss_peak_mb": round(float(np.median(rss)), 2),
            "os_rss_delta_mb": round(float(np.median(rd)), 2),
            "max_abs_diff_beta": db, "max_abs_diff_se": ds,
        }
        rows.append(r)
        lines.append(
            f"{hyp} | {mode:15s} | med={r['median_ms']:8.2f}ms IQR={r['iqr_ms']} | "
            f"py_heap={r['py_heap_mb']:6.3f}MB | os_rss_peak={r['os_rss_peak_mb']:6.2f}MB (+{r['os_rss_delta_mb']:5.2f}MB) | dB={db:.2e}"
        )

    comps = {}
    lines.append("\nCOMPARISONS VS GZIP CSV STREAM (10,000-DRAW BOOTSTRAP 95% CIs):")
    for hyp in ("H3", "H4"):
        b_ms = np.array([x["ms"] for x in trials[f"{hyp}_gzip"]])
        b_py = np.array([x["py_heap_mb"] for x in trials[f"{hyp}_gzip"]])
        b_rss = np.array([x["os_rss_peak_mb"] for x in trials[f"{hyp}_gzip"]])
        c = {}
        for lbl, suf in [("npz", "npz"), ("parquet", "parquet")]:
            c_ms = np.array([x["ms"] for x in trials[f"{hyp}_{suf}"]])
            c_py = np.array([x["py_heap_mb"] for x in trials[f"{hyp}_{suf}"]])
            c_rss = np.array([x["os_rss_peak_mb"] for x in trials[f"{hyp}_{suf}"]])
            c[f"{lbl}_speedup_x"] = round(float(np.median(b_ms) / np.median(c_ms)), 2)
            c[f"{lbl}_speedup_ci95"] = _boot_ci(b_ms, c_ms, "speedup")
            c[f"{lbl}_py_heap_cut_pct"] = round(float(100 * (1 - np.median(c_py) / np.median(b_py))), 2)
            c[f"{lbl}_os_rss_cut_pct"] = round(float(100 * (1 - np.median(c_rss) / np.median(b_rss))), 2)
            c[f"{lbl}_os_rss_cut_ci95"] = _boot_ci(b_rss, c_rss, "cut")
        comps[hyp] = c
        lines.append(f"  {hyp} NPZ: {c['npz_speedup_x']}x {c['npz_speedup_ci95']} | py_heap cut {c['npz_py_heap_cut_pct']}% | OS RSS cut {c['npz_os_rss_cut_pct']}% {c['npz_os_rss_cut_ci95']}")
        lines.append(f"  {hyp} PQ : {c['parquet_speedup_x']}x {c['parquet_speedup_ci95']} | py_heap cut {c['parquet_py_heap_cut_pct']}% | OS RSS cut {c['parquet_os_rss_cut_pct']}% {c['parquet_os_rss_cut_ci95']}")

    OUT_JSON.write_text(json.dumps({"rows": 1_200_000, "trials": TRIALS, "bootstrap_draws": BOOT_DRAWS, "benchmarks": rows, "comparisons": comps}, indent=2), encoding="utf-8")
    txt = "\n".join(lines)
    OUT_LOG.write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
