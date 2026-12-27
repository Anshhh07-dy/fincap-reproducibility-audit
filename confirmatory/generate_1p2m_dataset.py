"""Generate the confirmatory 1,200,000-row synthetic SX5E benchmark dataset.

Specs (Preregistration v1.0, Section 2):
  - 12 annual December files: SX5E_200712.csv.gz ... SX5E_201812.csv.gz
  - 50,000 matched trades / 100,000 trade-leg rows per year = 1,200,000 rows total
  - Fresh CSPRNG master seed drawn via `secrets.randbits(63)` (logged in manifest)
  - Preserves every documented #fincap raw schema quirk byte-for-byte:
      DATETIME; EXPIRATION; BUY_SELL_ID; TRADE_SIZE; MATCH_PRICE; AGGRESSOR_FLAG;ACCOUNT_ROLE; EXEC_TYPE_ID
    leading spaces after ';' on data rows, 10 ms granularity, 20% burst ties,
    25% 10 ms buyer-seller leg offsets, Nov 2009 AGGRESSOR_FLAG structural break.
  - Materializes raw .csv.gz, typed .npz, Hive-partitioned Parquet (zstd), and indexed SQLite.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import secrets
import sqlite3
import sys
import time
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.estimators import (
    compute_h1_daily_efficiency,
    compute_h2_realized_spread,
    compute_h3_client_volume_share,
    compute_h5_client_mo_share,
    compute_h6_client_gtr,
    bootstrap_ols_se,
    ols_annualized_pct_change,
)

CONF_DIR = ROOT / "confirmatory"
DATA_DIR = CONF_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROC_DIR = DATA_DIR / "processed"
NPZ_DIR = PROC_DIR / "sx5e_npz"
PQ_DIR = PROC_DIR / "sx5e_parquet"
SQLITE_PATH = PROC_DIR / "sx5e_1p2m.sqlite"
MANIFEST_PATH = DATA_DIR / "manifest_1p2m.json"
REF_PATH = CONF_DIR / "results" / "reference_1p2m.json"

HEADER_EXACT = (
    "DATETIME; EXPIRATION; BUY_SELL_ID; TRADE_SIZE; MATCH_PRICE; "
    "AGGRESSOR_FLAG;ACCOUNT_ROLE; EXEC_TYPE_ID"
)
YEARS = list(range(2007, 2019))
TRADES_PER_YEAR = 50_000  # 100,000 legs/year x 12 = 1,200,000 rows


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 17), b""):
            h.update(chunk)
    return h.hexdigest()


def _third_friday(year: int, month: int) -> int:
    first_day = pd.Timestamp(year=year, month=month, day=1)
    offset = (4 - first_day.weekday()) % 7
    return 1 + offset + 14


def generate_year_fast(year: int, rng: np.random.Generator) -> Dict[str, np.ndarray]:
    """Vectorized generation of 50,000 matched trades (100,000 legs) for December `year`."""
    base_days = [
        d for d in pd.date_range(f"{year}-12-01", f"{year}-12-28", freq="B")
        if not (d.month == 12 and d.day in (24, 25, 26))
    ][:16]
    if len(base_days) < 16:
        base_days = list(pd.date_range(f"{year}-12-01", f"{year}-12-23", freq="B"))[:16]
    tpd = TRADES_PER_YEAR // len(base_days)  # 3,125 trades/day
    n_trades = tpd * len(base_days)
    exp_day = _third_friday(year, 12)
    exp_curr = year * 100 + 12
    exp_next = (year + 1) * 100 + 3

    t_idx = year - 2007
    ar1_true = float(np.clip(0.24 - 0.004 * t_idx, 0.14, 0.28))
    spread_bps = float(6.8 * np.exp(-0.055 * t_idx))
    p_a = float(np.clip(0.30 * np.exp(0.045 * t_idx), 0.25, 0.65))
    t_post09 = max(0, year - 2009)
    p_client_mo = float(np.clip(0.34 * np.exp(0.042 * t_post09), 0.30, 0.68))
    client_drift = float(1.15 * np.exp(-0.085 * t_idx) - 0.35)
    base_level = 3200.0 + 40.0 * np.sin(t_idx * 0.6)
    half_spread = (spread_bps / 10000.0) * 3200.0 / 2.0

    # Allocate output arrays (2 legs per trade)
    n_legs = n_trades * 2
    ts_ms_all = np.empty(n_legs, dtype=np.int64)
    day_all = np.empty(n_legs, dtype=np.int8)
    exp_all = np.empty(n_legs, dtype=np.int32)
    side_all = np.empty(n_legs, dtype=np.int8)  # 1=B, 0=S
    sz_all = np.empty(n_legs, dtype=np.int32)
    px_all = np.empty(n_legs, dtype=np.float64)
    agg_all = np.empty(n_legs, dtype=np.int8)   # -1='', 0='N', 1='Y'
    role_all = np.empty(n_legs, dtype=np.int8)  # 0='A', 1='M', 2='P'
    exec_all = np.empty(n_legs, dtype=np.int8)  # 0='F', 1='P', 2='N'
    tid_all = np.empty(n_legs, dtype=np.int32)

    p_m = (1.0 - p_a) * 0.65
    p_p = 1.0 - p_a - p_m

    for d_i, day in enumerate(base_days):
        s_t = d_i * tpd
        s_l = s_t * 2
        e_l = s_l + tpd * 2

        day_start_ms = pd.Timestamp(year=day.year, month=day.month, day=day.day, hour=8).value // 1_000_000
        # 9.5h session in 10ms units
        offsets = np.sort(rng.integers(0, 34200 * 100 - 60000, size=tpd))
        ties = rng.random(tpd) < 0.20
        ties[0] = False
        for k in range(1, tpd):
            if ties[k]:
                offsets[k] = offsets[k - 1]
        ts_b = day_start_ms + offsets * 10
        leg_off = (rng.random(tpd) < 0.25).astype(np.int64) * 10
        ts_s = ts_b + leg_off

        eps = rng.normal(0.0, 0.35, size=tpd)
        rets = np.zeros(tpd, dtype=np.float64)
        for k in range(1, tpd):
            rets[k] = ar1_true * rets[k - 1] + eps[k]
        mid = base_level + (d_i - 8) * 3.5 + np.cumsum(rets) + np.linspace(0.0, client_drift * 2.5, tpd)

        b_roles = rng.choice(np.array([0, 1, 2], dtype=np.int8), size=tpd, p=[p_a, p_m, p_p])
        s_roles = rng.choice(np.array([0, 1, 2], dtype=np.int8), size=tpd, p=[p_a, p_m, p_p])
        b_is_agg = rng.random(tpd) < 0.50

        if year >= 2009:
            only_b_client = (b_roles == 0) & (s_roles != 0)
            only_s_client = (s_roles == 0) & (b_roles != 0)
            draws_agg = rng.random(tpd) < p_client_mo
            b_is_agg = np.where(only_b_client, draws_agg, np.where(only_s_client, ~draws_agg, b_is_agg))
            agg_b = b_is_agg.astype(np.int8)
            agg_s = (~b_is_agg).astype(np.int8)
        else:
            agg_b = np.full(tpd, -1, dtype=np.int8)
            agg_s = np.full(tpd, -1, dtype=np.int8)

        sgn = np.where(b_is_agg, 1.0, -1.0)
        px = np.round(mid + sgn * half_spread, 1)
        sz = rng.integers(1, 7, size=tpd, dtype=np.int32)
        if t_idx >= 6:
            sz = sz + ((b_roles == 0) | (s_roles == 0)).astype(np.int32)
        ex = rng.choice(np.array([0, 1, 2], dtype=np.int8), size=tpd, p=[0.74, 0.25, 0.01])
        exp_val = exp_next if day.day > exp_day else exp_curr
        tids = np.arange(s_t + 1, s_t + tpd + 1, dtype=np.int32)

        # Interleave buyer & seller legs
        ts_ms_all[s_l:e_l:2] = ts_b
        ts_ms_all[s_l + 1:e_l:2] = ts_s
        day_all[s_l:e_l] = np.int8(day.day)
        exp_all[s_l:e_l] = np.int32(exp_val)
        side_all[s_l:e_l:2] = 1
        side_all[s_l + 1:e_l:2] = 0
        sz_all[s_l:e_l:2] = sz
        sz_all[s_l + 1:e_l:2] = sz
        px_all[s_l:e_l:2] = px
        px_all[s_l + 1:e_l:2] = px
        agg_all[s_l:e_l:2] = agg_b
        agg_all[s_l + 1:e_l:2] = agg_s
        role_all[s_l:e_l:2] = b_roles
        role_all[s_l + 1:e_l:2] = s_roles
        exec_all[s_l:e_l:2] = ex
        exec_all[s_l + 1:e_l:2] = ex
        tid_all[s_l:e_l:2] = tids
        tid_all[s_l + 1:e_l:2] = tids

    order = np.lexsort((1 - side_all, tid_all, ts_ms_all))
    return {
        "ts_ms": ts_ms_all[order],
        "day_id": day_all[order],
        "expiration": exp_all[order],
        "buy_sell_code": side_all[order],
        "trade_size": sz_all[order],
        "match_price": px_all[order],
        "aggressor_code": agg_all[order],
        "account_role_code": role_all[order],
        "exec_type_code": exec_all[order],
    }


def main() -> None:
    t0 = time.perf_counter()
    for d in (RAW_DIR, NPZ_DIR, PQ_DIR, CONF_DIR / "results"):
        d.mkdir(parents=True, exist_ok=True)
    if SQLITE_PATH.exists():
        SQLITE_PATH.unlink()

    master_seed = int(secrets.randbits(63))
    rng = np.random.default_rng(master_seed)

    side_lbl = np.array(["S", "B"])
    agg_lbl = np.array(["", "N", "Y"])  # index via code + 1
    role_lbl = np.array(["A", "M", "P"])
    exec_lbl = np.array(["F", "P", "N"])

    conn = sqlite3.connect(SQLITE_PATH)
    raw_bytes = npz_bytes = pq_bytes = 0
    file_records: List[Dict[str, object]] = []

    h1_v, h2_v, h3_v, h4_v, h5_v, h6_v = [], [], [], [], [], []
    h2_y, h4_y, h5_y = [], [], []

    for y in YEARS:
        a = generate_year_fast(y, rng)
        # 1. Reference metrics computed immediately on clean typed arrays
        h1_v.append(compute_h1_daily_efficiency(a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"]))
        h3_v.append(compute_h3_client_volume_share(a["trade_size"], a["account_role_code"]))
        h6_v.append(compute_h6_client_gtr(a["day_id"], a["match_price"], a["trade_size"], a["buy_sell_code"], a["account_role_code"]))
        if y >= 2009:
            h2_y.append(y)
            h2_v.append(compute_h2_realized_spread(a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"], a["aggressor_code"], False))
            h4_y.append(y)
            h4_v.append(compute_h2_realized_spread(a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"], a["aggressor_code"], True, a["account_role_code"]))
            h5_y.append(y)
            h5_v.append(compute_h5_client_mo_share(a["account_role_code"], a["aggressor_code"], True))

        # 2. Save typed .npz
        npz_p = NPZ_DIR / f"SX5E_{y}12.npz"
        np.savez_compressed(npz_p, **a)
        npz_bytes += npz_p.stat().st_size

        # 3. Save Hive-partitioned Parquet (zstd)
        s_str = side_lbl[a["buy_sell_code"]]
        ag_str = agg_lbl[a["aggressor_code"] + 1]
        r_str = role_lbl[a["account_role_code"]]
        e_str = exec_lbl[a["exec_type_code"]]

        pqd = PQ_DIR / f"year={y}"
        pqd.mkdir(parents=True, exist_ok=True)
        pq_p = pqd / "part.parquet"
        tbl = pa.table({
            "ts_ms": pa.array(a["ts_ms"], type=pa.int64()),
            "day_id": pa.array(a["day_id"], type=pa.int8()),
            "expiration": pa.array(a["expiration"], type=pa.int32()),
            "buy_sell_id": pa.array(s_str, type=pa.string()),
            "trade_size": pa.array(a["trade_size"], type=pa.int32()),
            "match_price": pa.array(a["match_price"], type=pa.float64()),
            "aggressor_flag": pa.array(ag_str, type=pa.string()),
            "account_role": pa.array(r_str, type=pa.string()),
            "exec_type_id": pa.array(e_str, type=pa.string()),
        })
        pq.write_table(tbl, pq_p, compression="zstd")
        pq_bytes += pq_p.stat().st_size

        # 4. Save raw gzipped semicolon-delimited CSV (byte-for-byte #fincap quirks)
        dt_ser = pd.to_datetime(a["ts_ms"], unit="ms").strftime("%Y-%m-%d %H:%M:%S.%f").str[:-3]
        df_fmt = pd.DataFrame({
            "DATETIME": dt_ser,
            "EXPIRATION": a["expiration"].astype(str),
            "BUY_SELL_ID": s_str,
            "TRADE_SIZE": a["trade_size"].astype(str),
            "MATCH_PRICE": np.char.mod("%.1f", a["match_price"]),
            "AGGRESSOR_FLAG": ag_str,
            "ACCOUNT_ROLE": r_str,
            "EXEC_TYPE_ID": e_str,
        })
        raw_p = RAW_DIR / f"SX5E_{y}12.csv.gz"
        with gzip.open(raw_p, "wt", encoding="utf-8", compresslevel=3) as f:
            f.write(HEADER_EXACT + "\n")
            df_fmt.to_csv(f, sep=";", index=False, header=False)
        # Re-insert exact leading spaces after ';' fast via streaming text pass
        tmp_p = RAW_DIR / f"_tmp_{y}.csv.gz"
        with gzip.open(raw_p, "rt", encoding="utf-8") as fin, gzip.open(tmp_p, "wt", encoding="utf-8", compresslevel=3) as fout:
            fout.write(fin.readline())  # exact header unchanged!
            for line in fin:
                fout.write(line.replace(";", "; "))
        tmp_p.replace(raw_p)
        rsz = raw_p.stat().st_size
        raw_bytes += rsz

        # 5. Save SQLite rows
        df_sql = pd.DataFrame({
            "DATETIME": dt_ser,
            "TS_MS": a["ts_ms"],
            "DAY_ID": a["day_id"],
            "YEAR": np.full(len(a["ts_ms"]), y, dtype=np.int32),
            "EXPIRATION": a["expiration"],
            "BUY_SELL_ID": s_str,
            "TRADE_SIZE": a["trade_size"],
            "MATCH_PRICE": a["match_price"],
            "AGGRESSOR_FLAG": ag_str,
            "ACCOUNT_ROLE": r_str,
        })
        df_sql.to_sql("trades", conn, if_exists="replace" if y == YEARS[0] else "append", index=False)

        file_records.append({
            "year": y,
            "filename": raw_p.name,
            "rows": int(len(a["ts_ms"])),
            "size_bytes": rsz,
            "sha256": _sha256(raw_p),
            "aggressor_nonblank_rows": int(np.sum(a["aggressor_code"] >= 0)),
        })
        print(f"  Year {y}: {len(a['ts_ms']):,} rows generated ({rsz/1e6:.2f} MB csv.gz)")

    conn.execute("CREATE INDEX idx_trades_year_ts ON trades (YEAR, TS_MS)")
    conn.commit()
    conn.close()
    sq_bytes = SQLITE_PATH.stat().st_size

    # Verify exact header & sample row
    with gzip.open(RAW_DIR / "SX5E_201812.csv.gz", "rt", encoding="utf-8") as f:
        hdr = f.readline().rstrip("\n")
        row1 = f.readline().rstrip("\n")
    assert hdr == HEADER_EXACT, f"Header mismatch: {hdr!r}"
    assert row1.count("; ") == 7

    # Reference estimates
    b1, s1, t1 = ols_annualized_pct_change(np.array(YEARS), np.array(h1_v))
    b1b, s1b, t1b = bootstrap_ols_se(np.array(YEARS), np.array(h1_v), draws=300, seed=42)
    b2, s2, t2 = ols_annualized_pct_change(np.array(h2_y), np.array(h2_v))
    b3, s3, t3 = ols_annualized_pct_change(np.array(YEARS), np.array(h3_v))
    b4, s4, t4 = ols_annualized_pct_change(np.array(h4_y), np.array(h4_v))
    b5, s5, t5 = ols_annualized_pct_change(np.array(h5_y), np.array(h5_v))
    b6, s6, t6 = ols_annualized_pct_change(np.array(YEARS), np.array(h6_v))

    ref = {
        "H1": {"beta": b1, "se": s1, "t_stat": t1, "mean_level": float(np.mean(h1_v))},
        "H1_BOOT": {"beta": b1b, "se": s1b, "t_stat": t1b, "mean_level": float(np.mean(h1_v))},
        "H2": {"beta": b2, "se": s2, "t_stat": t2, "mean_level": float(np.mean(h2_v))},
        "H3": {"beta": b3, "se": s3, "t_stat": t3, "mean_level": float(np.mean(h3_v))},
        "H4": {"beta": b4, "se": s4, "t_stat": t4, "mean_level": float(np.mean(h4_v))},
        "H5": {"beta": b5, "se": s5, "t_stat": t5, "mean_level": float(np.mean(h5_v))},
        "H6": {"beta": b6, "se": s6, "t_stat": t6, "mean_level": float(np.mean(h6_v))},
    }
    REF_PATH.write_text(json.dumps(ref, indent=2), encoding="utf-8")

    manifest = {
        "preregistration_id": "FINCAP-REPRO-ENG-PREREG-v1.0",
        "csprng_master_seed": master_seed,
        "trades_per_year": TRADES_PER_YEAR,
        "rows_per_year": TRADES_PER_YEAR * 2,
        "total_rows": sum(r["rows"] for r in file_records),
        "header_exact": HEADER_EXACT,
        "sample_row_201812": row1,
        "generation_seconds": round(time.perf_counter() - t0, 2),
        "storage_bytes": {
            "raw_csv_gz": raw_bytes,
            "npz_bytes": npz_bytes,
            "parquet_bytes": pq_bytes,
            "sqlite_bytes": sq_bytes,
            "npz_vs_raw_pct_change": round(100 * (npz_bytes - raw_bytes) / raw_bytes, 2),
            "parquet_vs_raw_pct_change": round(100 * (pq_bytes - raw_bytes) / raw_bytes, 2),
            "sqlite_vs_raw_pct_change": round(100 * (sq_bytes - raw_bytes) / raw_bytes, 2),
        },
        "files": file_records,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Done: {manifest['total_rows']:,} rows in {manifest['generation_seconds']}s | seed={master_seed}")
    print(json.dumps(manifest["storage_bytes"], indent=2))
    for k, v in ref.items():
        print(f"  {k:8s} | beta={v['beta']:+8.4f}%/yr | SE={v['se']:7.4f} | mean_lvl={v['mean_level']:+.4f}")


if __name__ == "__main__":
    main()
