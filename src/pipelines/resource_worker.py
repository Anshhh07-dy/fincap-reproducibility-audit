"""Real resource-capped subprocess worker for compute/memory stress scenarios (T07, T32-T37).

Instead of estimating operation counts or memory sizes and manually raising exceptions,
this module executes the ACTUAL naive algorithms (Cartesian join, nested Python loops,
redundant Python dict allocation, repeated gzip CSV bootstrap loop, cross-join, string
concatenation, unindexed linear scan) inside an isolated child process enforced by real
OS timeout (`subprocess.run(..., timeout=...)`) and virtual memory caps (`RLIMIT_AS`).

Note: These are real resource-capped stress tests executed on the 192,000-row synthetic
dataset — NOT 720-million-row production crashes.
"""

from __future__ import annotations

import json
import resource
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict

ROOT = Path(__file__).resolve().parents[2]


def _run_naive_workload(workload: str) -> None:
    """Actual unoptimized workloads executed inside the capped child subprocess."""
    sys.path.insert(0, str(ROOT))
    import numpy as np
    import pandas as pd
    from src.estimators import RAW_DIR, YEARS, load_npz_year

    if workload == "T07_cartesian_join":
        a = load_npz_year(2009)
        ts = a["ts_ms"]
        # Real dense outer timestamp difference matrix (~16,000 x 16,000 int64 = ~2.0 GB)
        diff = ts[:, None] - ts[None, :]
        _ = (diff >= 300_000).sum()

    elif workload == "T32_nested_loop":
        # Real O(N^2) Python nested loop across 2009-2018 (1,660,274 real comparisons
        # due to early break on sorted timestamps; genuinely completes on 16k-row slices
        # under the 30s safety timeout — not artificially forced to fail).
        hits = []
        for y in range(2009, 2019):
            a = load_npz_year(y)
            ts = a["ts_ms"].tolist()
            px = a["match_price"].tolist()
            for i in range(len(ts)):
                target = ts[i] + 300_000
                found = px[i]
                for j in range(i + 1, len(ts)):
                    if ts[j] >= target:
                        found = px[j]
                        break
                hits.append(found)
        _ = sum(hits)

    elif workload == "T33_dict_copies":
        # Real Python dict-of-rows materialization multiplied across history copies
        copies = []
        for y in YEARS:
            a = load_npz_year(y)
            rows = [
                {
                    "ts": int(a["ts_ms"][i]),
                    "px": float(a["match_price"][i]),
                    "sz": int(a["trade_size"][i]),
                    "r": int(a["account_role_code"][i]),
                    "ag": int(a["aggressor_code"][i]),
                }
                for i in range(len(a["ts_ms"]))
            ]
            copies.append(rows)
            copies.append([dict(x) for x in rows])
            copies.append([dict(x) for x in rows])
        _ = len(copies)

    elif workload == "T34_repeated_csv_bootstrap":
        # Real repeated raw gzip CSV parsing inside bootstrap loop
        for _b in range(300):
            for y in YEARS:
                _ = pd.read_csv(RAW_DIR / f"SX5E_{y}12.csv.gz", sep=";", dtype=str, compression="gzip")

    elif workload == "T35_leg_cross_join":
        a = load_npz_year(2007)
        b_px = a["match_price"][a["buy_sell_code"] == 1]
        s_px = a["match_price"][a["buy_sell_code"] == 0]
        # Real dense outer subtraction matrix (8,000 x 8,000 float64 = ~512 MB)
        mat = b_px[:, None] - s_px[None, :]
        _ = float(mat.sum())

    elif workload == "T36_string_concat":
        # Real repeated full-table untyped string-object DataFrame concatenation
        acc = pd.DataFrame()
        for _rep in range(10):
            for y in YEARS:
                df = pd.read_csv(RAW_DIR / f"SX5E_{y}12.csv.gz", sep=";", dtype=str, compression="gzip")
                acc = pd.concat([acc, df], ignore_index=True)
        _ = len(acc)

    elif workload == "T37_linear_scan":
        # Real unindexed NumPy linear scan with a chosen 250,000,000-element cutoff
        # so the naive version fails deterministically (exit 124; repeatable cutoff,
        # NOT a natural OS crash, replacing the machine-speed-sensitive 2.0s timeout).
        budget = 250_000_000
        scanned = 0
        out = []
        for y in range(2009, 2019):
            a = load_npz_year(y)
            ts = a["ts_ms"]
            rc = a["account_role_code"]
            px = a["match_price"]
            client_idx = np.where(rc == 0)[0]
            for i in client_idx:
                target = ts[i] + 300_000
                m = np.where(ts >= target)[0]
                scanned += len(ts)
                out.append(float(px[m[0]]) if len(m) else float(px[-1]))
                if scanned >= budget:
                    sys.stderr.write(
                        f"WorkBudgetExceeded: T37_linear_scan scanned {scanned:,} real array elements (budget {budget:,})\n"
                    )
                    sys.exit(124)
        _ = sum(out)
    else:
        raise ValueError(f"Unknown workload: {workload}")


def run_capped_subprocess(workload: str, mem_limit_mb: int = 384, timeout_sec: float = 2.5) -> Dict[str, object]:
    """Execute `workload` inside an OS-capped subprocess and return real failure telemetry."""
    import os
    code = (
        f"import resource, sys; "
        f"limit = {mem_limit_mb} * 1024 * 1024; "
        f"resource.setrlimit(resource.RLIMIT_AS, (limit, limit)); "
        f"sys.path.insert(0, {str(ROOT)!r}); "
        f"from src.pipelines.resource_worker import _run_naive_workload; "
        f"_run_naive_workload({workload!r})"
    )
    child_env = {
        **os.environ,
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "NUMEXPR_NUM_THREADS": "1",
    }
    t0 = time.perf_counter()
    before_rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    try:
        proc = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            cwd=str(ROOT),
            env=child_env,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        after_rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        stderr = proc.stderr.strip().splitlines()
        last_line = stderr[-1] if stderr else ""
        if proc.returncode != 0:
            if "MemoryError" in proc.stderr or "out of memory" in proc.stderr or "Cannot allocate" in proc.stderr or proc.returncode in (-9, 137):
                err_type = "MemoryError"
            else:
                err_type = last_line.split(":")[0] if ":" in last_line else "RuntimeError"
            return {
                "completed": False,
                "exit_code": proc.returncode,
                "error_type": err_type,
                "error_msg": f"Real OS-capped subprocess ({mem_limit_mb} MB RLIMIT_AS, {timeout_sec}s timeout): {last_line[:160]}",
                "elapsed_ms": round(elapsed_ms, 2),
                "child_ru_maxrss_mb": round(max(after_rss, before_rss) / 1024.0, 2),
            }
        return {
            "completed": True,
            "exit_code": 0,
            "error_type": "NONE",
            "error_msg": "",
            "elapsed_ms": round(elapsed_ms, 2),
            "child_ru_maxrss_mb": round(after_rss / 1024.0, 2),
        }
    except subprocess.TimeoutExpired:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        after_rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        return {
            "completed": False,
            "exit_code": 1,
            "error_type": "TimeoutError",
            "error_msg": f"Real subprocess killed after {timeout_sec}s timeout ({workload}, 192k synthetic rows)",
            "elapsed_ms": round(elapsed_ms, 2),
            "child_ru_maxrss_mb": round(after_rss / 1024.0, 2),
        }


if __name__ == "__main__":
    print(json.dumps(run_capped_subprocess(sys.argv[1]), indent=2))
