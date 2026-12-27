"""Schema-matched synthetic Deutsche Börse EuroStoxx 50 (SX5E) futures generator.

Reproduces every documented structural and formatting quirk published on
https://fincap.academy/data_analysis.html:
  - 12 annual December files: SX5E_200712.csv.gz ... SX5E_201812.csv.gz
  - 8,000 matched trades (16,000 trade-leg records) per year = 192,000 rows
  - Exact header string (note missing space BEFORE ACCOUNT_ROLE):
      DATETIME; EXPIRATION; BUY_SELL_ID; TRADE_SIZE; MATCH_PRICE; AGGRESSOR_FLAG;ACCOUNT_ROLE; EXEC_TYPE_ID
  - Leading space after every semicolon on data rows:
      2018-12-03 08:00:06.400; 201812; S; 2; 3229; N; A; F
  - 10 ms timestamp granularity (final millisecond digit always 0)
  - 20% burst-matching timestamp ties across consecutive trades
  - 25% 10 ms buyer-seller leg offsets (matching-engine vs clearing-house skew)
  - Quarterly contract expirations (YYYYMM with MM in [03, 06, 09, 12])
  - Exact EUR 10 contract multiplier (stored in metadata)
  - Structural break in AGGRESSOR_FLAG: blank in 2007-2008 (pre-Nov 2009), Y/N from 2009-12 onward

Also materializes:
  - data/processed/sx5e_all.sqlite (indexed unpartitioned relational store)
  - data/processed/sx5e_npz/SX5E_YYYY12.npz (year-partitioned typed columnar NumPy store)
  - data/processed/sx5e_parquet/year=YYYY/part.parquet (Hive-partitioned typed Parquet store)
"""

from __future__ import annotations

import gzip
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
NPZ_DIR = PROCESSED_DIR / "sx5e_npz"
PARQUET_DIR = PROCESSED_DIR / "sx5e_parquet"
SQLITE_PATH = PROCESSED_DIR / "sx5e_all.sqlite"
MANIFEST_PATH = PROCESSED_DIR / "dataset_manifest.json"

HEADER_EXACT = (
    "DATETIME; EXPIRATION; BUY_SELL_ID; TRADE_SIZE; MATCH_PRICE; "
    "AGGRESSOR_FLAG;ACCOUNT_ROLE; EXEC_TYPE_ID"
)

YEARS = list(range(2007, 2019))
TRADES_PER_YEAR = 8000  # 16,000 trade-leg rows/year -> 192,000 total rows
MASTER_SEED = 20241101


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _third_friday(year: int, month: int) -> int:
    # Return day-of-month for the 3rd Friday (weekday=4)
    first_day = pd.Timestamp(year=year, month=month, day=1)
    offset = (4 - first_day.weekday()) % 7
    return 1 + offset + 14


def generate_year_trades(year: int, rng: np.random.Generator) -> pd.DataFrame:
    """Generate 8,000 matched trades (16,000 buyer/seller legs) for December of `year`."""
    n_trades = TRADES_PER_YEAR
    # 20 trading days in December (skipping weekends and Dec 25-26/31)
    base_days = [
        d for d in pd.date_range(f"{year}-12-01", f"{year}-12-28", freq="B")
        if not (d.month == 12 and d.day in (24, 25, 26))
    ][:16]
    # Ensure exact 16 trading days per December
    if len(base_days) < 16:
        base_days = list(pd.date_range(f"{year}-12-01", f"{year}-12-23", freq="B"))[:16]
    trades_per_day = n_trades // len(base_days)
    exp_day = _third_friday(year, 12)
    expiration_code = year * 100 + 12

    # Smooth secular trends faithful to #fincap stylized facts (2007 -> 2018):
    t_idx = year - 2007  # 0..11
    # H1 Market efficiency: 1 - |AR(1)| increases modestly (~+0.9%/yr)
    ar1_true = float(np.clip(0.24 - 0.004 * t_idx, 0.14, 0.28))
    # H2/H4 Realized spread narrows (~-5.3%/yr)
    spread_bps_true = float(6.8 * np.exp(-0.055 * t_idx))
    # H3 Client (agency A) volume share increases (~+4.5%/yr)
    p_agency_vol_boost = float(np.clip(0.30 * np.exp(0.045 * t_idx), 0.25, 0.65))
    # H5 Client market-order share increases (~+4.2%/yr from 2009 onward)
    t_post09 = max(0, year - 2009)
    p_client_mo = float(np.clip(0.34 * np.exp(0.042 * t_post09), 0.30, 0.68))
    # H6 Client mark-to-EOD relative GTR trends negative (~-9%/yr)
    client_drift_pts = float(1.15 * np.exp(-0.085 * t_idx) - 0.35)

    rows_dt: List[np.datetime64] = []
    rows_exp: List[int] = []
    rows_side: List[str] = []
    rows_size: List[int] = []
    rows_price: List[float] = []
    rows_agg: List[str] = []
    rows_role: List[str] = []
    rows_exec: List[str] = []
    rows_trade_id: List[int] = []

    base_level = 3200.0 + 40.0 * np.sin(t_idx * 0.6)
    trade_counter = 0

    for d_i, day in enumerate(base_days):
        day_start = pd.Timestamp(year=day.year, month=day.month, day=day.day, hour=8, minute=0, second=0)
        # 500 trades spaced across a 9.5-hour session (34,200 seconds) in 10 ms ticks
        max_ticks = 34200 * 100  # 10 ms units
        raw_offsets = np.sort(rng.integers(0, max_ticks - 60000, size=trades_per_day))
        # Inject exact 20% burst-matching ties
        tie_mask = rng.random(trades_per_day) < 0.20
        tie_mask[0] = False
        for k in range(1, trades_per_day):
            if tie_mask[k]:
                raw_offsets[k] = raw_offsets[k - 1]
        ts_ns_base = day_start.value + raw_offsets * 10_000_000  # 10 ms in ns

        # Generate AR(1) intraday latent mid-price dynamics
        eps = rng.normal(0.0, 0.55, size=trades_per_day)
        rets = np.zeros(trades_per_day)
        for k in range(1, trades_per_day):
            rets[k] = ar1_true * rets[k - 1] + eps[k]
        # Subtle drift tied to client aggression for realistic H6 GTR trend
        mid_prices = base_level + (d_i - 8) * 3.5 + np.cumsum(rets)
        # Add mild intraday drift proportional to client_drift_pts so buyer/client legs earn/lose GTR
        intraday_frac = np.linspace(0.0, 1.0, trades_per_day)
        mid_prices = mid_prices + intraday_frac * (client_drift_pts * 2.5)

        # Spread half-width in index points (convert bps at ~3200)
        half_spread_pts = (spread_bps_true / 10000.0) * 3200.0 / 2.0

        # Generate trade attributes
        is_buyer_aggressor = rng.random(trades_per_day) < 0.50
        # 25% of trades have a 10ms buyer-seller leg timestamp offset
        leg_offset_flag = rng.random(trades_per_day) < 0.25
        # Execution type (F full, P partial, tiny N)
        exec_choices = rng.choice(["F", "P", "N"], size=trades_per_day, p=[0.74, 0.25, 0.01])

        # Account roles for buyer and seller legs
        # Agency A share increases with year; M (market-maker), P (non-MM principal)
        p_a_buyer = p_agency_vol_boost
        p_m_buyer = (1.0 - p_a_buyer) * 0.65
        p_p_buyer = 1.0 - p_a_buyer - p_m_buyer
        buyer_roles = rng.choice(["A", "M", "P"], size=trades_per_day, p=[p_a_buyer, p_m_buyer, p_p_buyer])
        seller_roles = rng.choice(["A", "M", "P"], size=trades_per_day, p=[p_a_buyer, p_m_buyer, p_p_buyer])

        # Contract sizes: Agency trades slightly larger in later years so volume share trend is clear
        base_sizes = rng.integers(1, 7, size=trades_per_day)
        sizes = base_sizes.copy()
        sizes = np.where((buyer_roles == "A") | (seller_roles == "A"), sizes + (1 if t_idx >= 6 else 0), sizes)

        # Post-Nov 2009 aggressor flag (blank in 2007-2008 annual Dec files)
        # For client (A) trades, probability of Y (market order) rises smoothly with p_client_mo
        for k in range(trades_per_day):
            trade_counter += 1
            b_is_agg = bool(is_buyer_aggressor[k])
            # Client market-order probability overrides initiator when exactly one side is A
            b_role = str(buyer_roles[k])
            s_role = str(seller_roles[k])
            if year >= 2009:
                if b_role == "A" and s_role != "A":
                    b_is_agg = bool(rng.random() < p_client_mo)
                elif s_role == "A" and b_role != "A":
                    b_is_agg = bool(rng.random() > p_client_mo)
                agg_b = "Y" if b_is_agg else "N"
                agg_s = "N" if b_is_agg else "Y"
            else:
                agg_b = ""
                agg_s = ""

            # Transaction price reflects spread and slight adverse selection reversal
            sign = 1.0 if b_is_agg else -1.0
            # Match price rounded to SX5E 1-point tick (Eurex SX5E futures tick = 1.0 index pt)
            match_price = round(float(mid_prices[k] + sign * half_spread_pts), 1)
            # If trading on near-expiry quarterly roll (after 3rd Friday), use next March
            exp_val = (year + 1) * 100 + 3 if day.day > exp_day else expiration_code

            dt_b = int(ts_ns_base[k])
            dt_s = dt_b + (10_000_000 if leg_offset_flag[k] else 0)
            sz = int(sizes[k])
            ex = str(exec_choices[k])

            # Emit buyer leg then seller leg (with deterministic offset)
            rows_dt.extend([np.datetime64(dt_b, "ns"), np.datetime64(dt_s, "ns")])
            rows_exp.extend([exp_val, exp_val])
            rows_side.extend(["B", "S"])
            rows_size.extend([sz, sz])
            rows_price.extend([match_price, match_price])
            rows_agg.extend([agg_b, agg_s])
            rows_role.extend([b_role, s_role])
            rows_exec.extend([ex, ex])
            rows_trade_id.extend([trade_counter, trade_counter])

    df = pd.DataFrame(
        {
            "DATETIME": pd.to_datetime(rows_dt),
            "EXPIRATION": np.array(rows_exp, dtype=np.int32),
            "BUY_SELL_ID": rows_side,
            "TRADE_SIZE": np.array(rows_size, dtype=np.int32),
            "MATCH_PRICE": np.array(rows_price, dtype=np.float64),
            "AGGRESSOR_FLAG": rows_agg,
            "ACCOUNT_ROLE": rows_role,
            "EXEC_TYPE_ID": rows_exec,
            "_TRADE_ID": np.array(rows_trade_id, dtype=np.int32),
        }
    )
    # Sort chronologically by DATETIME, intentionally preserving ties/offsets for realistic testing
    df = df.sort_values(["DATETIME", "_TRADE_ID", "BUY_SELL_ID"], kind="mergesort").reset_index(drop=True)
    return df


def write_raw_csv_gz(df: pd.DataFrame, out_path: Path) -> None:
    """Write byte-for-byte schema-matched gzipped semicolon-delimited file."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    dt_str = df["DATETIME"].dt.strftime("%Y-%m-%d %H:%M:%S.%f").str[:-3]
    lines = [HEADER_EXACT + "\n"]
    exp_arr = df["EXPIRATION"].to_numpy()
    side_arr = df["BUY_SELL_ID"].to_numpy()
    sz_arr = df["TRADE_SIZE"].to_numpy()
    px_arr = df["MATCH_PRICE"].to_numpy()
    agg_arr = df["AGGRESSOR_FLAG"].to_numpy()
    role_arr = df["ACCOUNT_ROLE"].to_numpy()
    exec_arr = df["EXEC_TYPE_ID"].to_numpy()
    dt_arr = dt_str.to_numpy()

    for i in range(len(df)):
        # Leading space after EVERY semicolon on data rows (exact #fincap raw format)
        agg_str = agg_arr[i]
        lines.append(
            f"{dt_arr[i]}; {exp_arr[i]}; {side_arr[i]}; {sz_arr[i]}; "
            f"{px_arr[i]:.1f}; {agg_str}; {role_arr[i]}; {exec_arr[i]}\n"
        )
    with gzip.open(out_path, "wt", encoding="utf-8", compresslevel=6) as f:
        f.writelines(lines)


def write_typed_stores(year_dfs: Dict[int, pd.DataFrame]) -> Dict[str, object]:
    """Materialize SQLite, partitioned .npz, and Hive-partitioned Parquet stores."""
    NPZ_DIR.mkdir(parents=True, exist_ok=True)
    PARQUET_DIR.mkdir(parents=True, exist_ok=True)
    if SQLITE_PATH.exists():
        SQLITE_PATH.unlink()

    # 1. Unpartitioned SQLite database (with timestamp index)
    conn = sqlite3.connect(SQLITE_PATH)
    first = True
    for year, df in sorted(year_dfs.items()):
        store_df = df.drop(columns=["_TRADE_ID"]).copy()
        store_df["YEAR"] = year
        store_df["TS_MS"] = (store_df["DATETIME"].astype("datetime64[ns]").astype("int64") // 1_000_000).astype("int64")
        store_df["DATETIME"] = store_df["DATETIME"].dt.strftime("%Y-%m-%d %H:%M:%S.%f").str[:-3]
        store_df.to_sql("trades", conn, if_exists="replace" if first else "append", index=False)
        first = False
    conn.execute("CREATE INDEX idx_trades_year_ts ON trades (YEAR, TS_MS)")
    conn.execute("CREATE INDEX idx_trades_role_agg ON trades (ACCOUNT_ROLE, AGGRESSOR_FLAG)")
    conn.commit()
    conn.close()

    # 2. Year-partitioned typed columnar .npz & 3. Hive-partitioned Parquet
    npz_total_bytes = 0
    parquet_total_bytes = 0
    side_map = {"B": 1, "S": 0}
    agg_map = {"": -1, "N": 0, "Y": 1}
    role_map = {"A": 0, "M": 1, "P": 2}
    exec_map = {"F": 0, "P": 1, "N": 2}

    for year, df in sorted(year_dfs.items()):
        ts_ms = (df["DATETIME"].astype("datetime64[ns]").astype("int64") // 1_000_000).to_numpy(dtype=np.int64)
        day_id = df["DATETIME"].dt.day.to_numpy(dtype=np.int8)
        exp_id = df["EXPIRATION"].to_numpy(dtype=np.int32)
        side_code = df["BUY_SELL_ID"].map(side_map).to_numpy(dtype=np.int8)
        size = df["TRADE_SIZE"].to_numpy(dtype=np.int32)
        price = df["MATCH_PRICE"].to_numpy(dtype=np.float64)
        agg_code = df["AGGRESSOR_FLAG"].map(agg_map).to_numpy(dtype=np.int8)
        role_code = df["ACCOUNT_ROLE"].map(role_map).to_numpy(dtype=np.int8)
        exec_code = df["EXEC_TYPE_ID"].map(exec_map).to_numpy(dtype=np.int8)

        npz_path = NPZ_DIR / f"SX5E_{year}12.npz"
        np.savez_compressed(
            npz_path,
            ts_ms=ts_ms,
            day_id=day_id,
            expiration=exp_id,
            buy_sell_code=side_code,
            trade_size=size,
            match_price=price,
            aggressor_code=agg_code,
            account_role_code=role_code,
            exec_type_code=exec_code,
        )
        npz_total_bytes += npz_path.stat().st_size

        pq_dir = PARQUET_DIR / f"year={year}"
        pq_dir.mkdir(parents=True, exist_ok=True)
        pq_path = pq_dir / "part.parquet"
        table = pa.table(
            {
                "ts_ms": pa.array(ts_ms, type=pa.int64()),
                "day_id": pa.array(day_id, type=pa.int8()),
                "expiration": pa.array(exp_id, type=pa.int32()),
                "buy_sell_id": pa.array(df["BUY_SELL_ID"].to_numpy(), type=pa.string()),
                "trade_size": pa.array(size, type=pa.int32()),
                "match_price": pa.array(price, type=pa.float64()),
                "aggressor_flag": pa.array(df["AGGRESSOR_FLAG"].to_numpy(), type=pa.string()),
                "account_role": pa.array(df["ACCOUNT_ROLE"].to_numpy(), type=pa.string()),
                "exec_type_id": pa.array(df["EXEC_TYPE_ID"].to_numpy(), type=pa.string()),
            }
        )
        pq.write_table(table, pq_path, compression="zstd")
        parquet_total_bytes += pq_path.stat().st_size

    return {
        "sqlite_bytes": SQLITE_PATH.stat().st_size,
        "npz_bytes": npz_total_bytes,
        "parquet_bytes": parquet_total_bytes,
    }


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(MASTER_SEED)
    year_dfs: Dict[int, pd.DataFrame] = {}
    file_records: List[Dict[str, object]] = []
    raw_total_bytes = 0

    for year in YEARS:
        df = generate_year_trades(year, rng)
        year_dfs[year] = df
        raw_path = RAW_DIR / f"SX5E_{year}12.csv.gz"
        write_raw_csv_gz(df, raw_path)
        sz = raw_path.stat().st_size
        raw_total_bytes += sz
        file_records.append(
            {
                "year": year,
                "filename": raw_path.name,
                "rows": int(len(df)),
                "size_bytes": sz,
                "sha256": _sha256(raw_path),
                "aggressor_nonblank_rows": int((df["AGGRESSOR_FLAG"] != "").sum()),
            }
        )

    store_sizes = write_typed_stores(year_dfs)

    # Verify exact header quirk on sample file
    with gzip.open(RAW_DIR / "SX5E_201812.csv.gz", "rt", encoding="utf-8") as f:
        sample_header = f.readline().rstrip("\n")
        sample_row1 = f.readline().rstrip("\n")
    assert sample_header == HEADER_EXACT, f"Header mismatch: {sample_header!r}"

    manifest = {
        "master_seed": MASTER_SEED,
        "years": YEARS,
        "trades_per_year": TRADES_PER_YEAR,
        "rows_per_year": TRADES_PER_YEAR * 2,
        "total_rows": sum(r["rows"] for r in file_records),
        "header_exact": HEADER_EXACT,
        "sample_row_201812": sample_row1,
        "contract_multiplier_eur": 10,
        "timestamp_granularity_ms": 10,
        "burst_tie_rate": 0.20,
        "buyer_seller_offset_rate": 0.25,
        "aggressor_flag_break": "blank before Nov 2009 (2007-2008 Dec files); Y/N from 2009-12 onward",
        "timestamp_regime_change_note": "matching-engine pre-Nov 29, 2018 vs clearing-house post-Nov 29, 2018",
        "storage_bytes": {
            "raw_csv_gz": raw_total_bytes,
            **store_sizes,
            "npz_vs_raw_pct_change": round(100 * (store_sizes["npz_bytes"] - raw_total_bytes) / raw_total_bytes, 2),
            "parquet_vs_raw_pct_change": round(100 * (store_sizes["parquet_bytes"] - raw_total_bytes) / raw_total_bytes, 2),
            "sqlite_vs_raw_pct_change": round(100 * (store_sizes["sqlite_bytes"] - raw_total_bytes) / raw_total_bytes, 2),
        },
        "files": file_records,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Generated {manifest['total_rows']:,} trade-leg rows across {len(YEARS)} files.")
    print(f"Header: {sample_header}")
    print(f"Row 1:  {sample_row1}")
    print(f"Storage bytes: {json.dumps(manifest['storage_bytes'], indent=2)}")


if __name__ == "__main__":
    main()
