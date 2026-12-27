"""Deterministic estimators for the six #fincap-inspired hypotheses (H1-H6).

Provides:
  - Explicit schema-contract loader for raw gzipped semicolon-delimited SX5E CSVs
  - Partitioned typed columnar loaders (.npz and Hive-partitioned Parquet)
  - Indexed partitioned SQLite streaming loader (used literally by T07 at L3)
  - Input-validated OLS annualized percentage-change regression (beta, SE, t-stat)
    cross-validated against statsmodels.api.OLS in tests/test_estimators_independent.py
  - Pérignon et al. (2024) 0-100 scoring rubric with strict <=1e-6 relative
    tolerance on both beta and SE for Score 100 (RRR).

Important methodological caveat on tie-breaking:
  On duplicate 10 ms timestamps, `deterministic_sort=True` enforces a canonical
  composite key (timestamp, side_code) purely for run-to-run repeatability. It
  does NOT prove recovery of true chronological matching-engine order.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import pyarrow.parquet as pq


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
NPZ_DIR = PROCESSED_DIR / "sx5e_npz"
PARQUET_DIR = PROCESSED_DIR / "sx5e_parquet"
SQLITE_PATH = PROCESSED_DIR / "sx5e_all.sqlite"
REF_PATH = ROOT / "results" / "gold_standard_reference.json"

EXPECTED_COLUMNS = [
    "DATETIME",
    "EXPIRATION",
    "BUY_SELL_ID",
    "TRADE_SIZE",
    "MATCH_PRICE",
    "AGGRESSOR_FLAG",
    "ACCOUNT_ROLE",
    "EXEC_TYPE_ID",
]
ALLOWED_ROLES = {"A", "M", "P"}
ALLOWED_SIDES = {"B", "S"}
ALLOWED_EXEC = {"F", "P", "N"}
ALLOWED_AGG = {"Y", "N", ""}
CONTRACT_MULTIPLIER_EUR = 10.0
YEARS = list(range(2007, 2019))


def load_raw_year_strict(year: int, raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Load one annual raw .csv.gz enforcing schema contracts, domains, and dtypes."""
    path = raw_dir / f"SX5E_{year}12.csv.gz"
    df = pd.read_csv(
        path,
        sep=";",
        dtype=str,
        keep_default_na=False,
        compression="gzip",
    )
    df.columns = [c.strip() for c in df.columns]
    if list(df.columns) != EXPECTED_COLUMNS:
        raise ValueError(f"Schema contract failed for {path.name}: {list(df.columns)}")
    for col in df.columns:
        df[col] = df[col].str.strip()

    # Validate categorical domains strictly
    for col, allowed in [
        ("ACCOUNT_ROLE", ALLOWED_ROLES),
        ("BUY_SELL_ID", ALLOWED_SIDES),
        ("EXEC_TYPE_ID", ALLOWED_EXEC),
        ("AGGRESSOR_FLAG", ALLOWED_AGG),
    ]:
        bad = set(df[col].unique()) - allowed
        if bad:
            raise ValueError(f"Invalid {col} values in {path.name}: {sorted(bad)}")

    if year >= 2009 and (df["AGGRESSOR_FLAG"] == "").any():
        raise ValueError(f"Unexpected blank AGGRESSOR_FLAG in post-break year {year}")

    dt = pd.to_datetime(df["DATETIME"], format="%Y-%m-%d %H:%M:%S.%f", errors="raise")
    if dt.isna().any():
        raise ValueError(f"Unparseable DATETIME entries in {path.name}")
    df["DATETIME"] = dt
    # Explicit datetime64[ns] avoids pandas 3.x default datetime64[us] silent unit shift
    df["TS_MS"] = (dt.astype("datetime64[ns]").astype("int64") // 1_000_000).astype("int64")
    df["DAY_ID"] = dt.dt.day.astype("int8")

    df["EXPIRATION"] = pd.to_numeric(df["EXPIRATION"], errors="raise").astype("int32")
    df["TRADE_SIZE"] = pd.to_numeric(df["TRADE_SIZE"], errors="raise").astype("int32")
    df["MATCH_PRICE"] = pd.to_numeric(df["MATCH_PRICE"], errors="raise").astype("float64")
    if (df["TRADE_SIZE"] <= 0).any() or (df["MATCH_PRICE"] <= 0).any():
        raise ValueError(f"Non-positive TRADE_SIZE or MATCH_PRICE in {path.name}")
    if not np.all(np.isfinite(df["MATCH_PRICE"].to_numpy())):
        raise ValueError(f"Non-finite MATCH_PRICE in {path.name}")
    df["YEAR"] = np.int32(year)
    return df


def load_raw_all_strict(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    frames = [load_raw_year_strict(y, raw_dir) for y in YEARS]
    return pd.concat(frames, ignore_index=True)


def load_npz_year(year: int) -> Dict[str, np.ndarray]:
    with np.load(NPZ_DIR / f"SX5E_{year}12.npz") as data:
        return {k: data[k] for k in data.files}


def load_parquet_year(year: int, columns: List[str] | None = None) -> pd.DataFrame:
    return pq.read_table(PARQUET_DIR / f"year={year}" / "part.parquet", columns=columns).to_pandas()


def ols_annualized_pct_change(years: np.ndarray, values: np.ndarray) -> Tuple[float, float, float]:
    """Annualized percentage change (%) relative to |sample mean| via OLS slope.

    Convention (inspired by #fincap FAQ #6):
      beta_pct = (OLS slope on year) / |mean(values)| * 100
      se_pct   = (OLS SE of slope, ddof=2) / |mean(values)| * 100
      t_stat   = beta_pct / se_pct

    Note on negative means: dividing by |mean(values)| preserves direction of change
    relative to baseline magnitude (e.g., -10 -> -8 yields +20%/yr).

    Note on pure multiplicative scaling: multiplying all values by a positive constant
    c > 0 cancels identically between slope and |mean(values)|.
    """
    x = np.asarray(years, dtype=np.float64)
    y = np.asarray(values, dtype=np.float64)
    if x.ndim != 1 or y.ndim != 1 or len(x) != len(y):
        raise ValueError("years and values must be 1-D arrays of equal length.")
    n = len(x)
    if n < 3:
        raise ValueError(f"At least 3 observations required for OLS SE (got {n}).")
    if not (np.all(np.isfinite(x)) and np.all(np.isfinite(y))):
        raise ValueError("years and values must contain only finite numbers (no NaN/inf).")

    # Sort by x for strict input-order invariance
    order = np.argsort(x, kind="mergesort")
    x = x[order]
    y = y[order]

    x_bar = float(np.mean(x))
    y_bar = float(np.mean(y))
    if abs(y_bar) <= 1e-12:
        raise ValueError(f"Mean of values is zero or near-zero ({y_bar}); percentage change undefined.")

    sxx = float(np.sum((x - x_bar) ** 2))
    if sxx <= 1e-15:
        raise ValueError("years has zero variance; OLS slope undefined.")

    slope = float(np.sum((x - x_bar) * (y - y_bar)) / sxx)
    resid = y - (y_bar + slope * (x - x_bar))
    rss = float(np.sum(resid ** 2))
    s2 = max(rss, 0.0) / (n - 2)
    se_slope = float(np.sqrt(s2 / sxx))

    denom = abs(y_bar)
    beta_pct = (slope / denom) * 100.0
    se_pct = (se_slope / denom) * 100.0
    if se_pct == 0.0:
        t_stat = 0.0 if beta_pct == 0.0 else float(np.sign(beta_pct) * np.inf)
    else:
        t_stat = beta_pct / se_pct
    return float(beta_pct), float(se_pct), float(t_stat)


def bootstrap_ols_se(
    years: np.ndarray, values: np.ndarray, draws: int = 300, seed: int | None = 42
) -> Tuple[float, float, float]:
    """Pairs bootstrap SE for annualized percentage-change slope."""
    beta, _, _ = ols_annualized_pct_change(years, values)
    x = np.asarray(years, dtype=np.float64)
    y = np.asarray(values, dtype=np.float64)
    rng = np.random.default_rng(seed)
    n = len(x)
    betas = np.empty(draws, dtype=np.float64)
    for b in range(draws):
        idx = rng.integers(0, n, size=n)
        if np.ptp(x[idx]) == 0 or abs(float(np.mean(y[idx]))) <= 1e-12:
            betas[b] = beta
        else:
            betas[b], _, _ = ols_annualized_pct_change(x[idx], y[idx])
    se = float(np.std(betas, ddof=1))
    t_stat = beta / se if se > 0 else 0.0
    return beta, se, t_stat


def compute_h1_daily_efficiency(
    ts_ms: np.ndarray, day_id: np.ndarray, price: np.ndarray, is_buyer: np.ndarray
) -> float:
    """H1: Average daily 1-min return market efficiency (1 - |AR(1)|) on buyer legs."""
    mask = is_buyer.astype(bool)
    ts_b = ts_ms[mask]
    d_b = day_id[mask]
    px_b = price[mask]
    effs: List[float] = []
    for d in np.unique(d_b):
        dm = d_b == d
        td = ts_b[dm]
        pd_arr = px_b[dm]
        if len(pd_arr) < 10:
            continue
        order = np.argsort(td, kind="mergesort")
        td = td[order]
        pd_arr = pd_arr[order]
        buckets = td // 60_000
        change = np.empty(len(buckets), dtype=bool)
        change[:-1] = buckets[:-1] != buckets[1:]
        change[-1] = True
        b_px = pd_arr[change]
        if len(b_px) < 6:
            continue
        rets = np.diff(np.log(b_px))
        if np.std(rets[:-1]) < 1e-12 or np.std(rets[1:]) < 1e-12:
            continue
        corr = float(np.corrcoef(rets[:-1], rets[1:])[0, 1])
        if np.isfinite(corr):
            effs.append(1.0 - abs(corr))
    return float(np.mean(effs)) if effs else 0.0


def compute_h2_realized_spread(
    ts_ms: np.ndarray,
    day_id: np.ndarray,
    price: np.ndarray,
    is_buyer: np.ndarray,
    agg_code: np.ndarray,
    client_only: bool = False,
    role_code: np.ndarray | None = None,
    horizon_ms: int = 300_000,
    deterministic_sort: bool = True,
    rng_tie_seed: int | None = None,
    spread_factor: float = 2.0,
) -> float:
    """H2 / H4: Forward realized spread (bps) on aggressive trades (optionally client-only).

    Default `spread_factor=2.0` gives full round-trip realized spread; `1.0` gives half-spread.
    NOTE: On identical 10 ms timestamps, `deterministic_sort=True` guarantees repeatable
    ordering (ts_ms, side_code) — NOT recovery of true chronological matching-engine order.
    """
    spreads: List[float] = []
    for d in np.unique(day_id):
        dm = day_id == d
        td = ts_ms[dm]
        px = price[dm]
        ib = is_buyer[dm]
        ag = agg_code[dm]
        rc = role_code[dm] if role_code is not None else None
        if len(px) < 10:
            continue
        if deterministic_sort:
            order = np.lexsort((1 - ib.astype(np.int8), td))
        else:
            rng = np.random.default_rng(rng_tie_seed)
            jitter = rng.random(len(td))
            order = np.lexsort((jitter, td))
        td = td[order]
        px = px[order]
        ib = ib[order]
        ag = ag[order]
        if rc is not None:
            rc = rc[order]

        target_ts = td + horizon_ms
        idx_fwd = np.searchsorted(td, target_ts, side="left")
        idx_fwd = np.clip(idx_fwd, 0, len(td) - 1)
        px_fwd = px[idx_fwd]

        valid = (ag == 1) & (td + horizon_ms <= td[-1])
        if client_only and rc is not None:
            valid = valid & (rc == 0)
        if not np.any(valid):
            continue
        direction = np.where(ib[valid], 1.0, -1.0)
        rs_bps = spread_factor * direction * (px[valid] - px_fwd[valid]) / px[valid] * 10000.0
        spreads.append(float(np.mean(rs_bps)))
    return float(np.mean(spreads)) if spreads else 0.0


def ensure_sqlite_db(sqlite_path: Path = SQLITE_PATH) -> Path:
    """Ensure the indexed SQLite `trades` table exists (rebuilds from raw CSV.gz on fresh clones)."""
    if sqlite_path.exists() and sqlite_path.stat().st_size > 0:
        conn = sqlite3.connect(sqlite_path)
        try:
            row = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='trades'"
            ).fetchone()
            if row is not None:
                return sqlite_path
        finally:
            conn.close()
    if sqlite_path != SQLITE_PATH:
        raise FileNotFoundError(f"SQLite database missing or lacks 'trades' table: {sqlite_path}")
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = sqlite_path.with_suffix(".sqlite.tmp")
    if tmp_path.exists():
        tmp_path.unlink()
    conn = sqlite3.connect(tmp_path)
    try:
        for i, y in enumerate(YEARS):
            df = load_raw_year_strict(y, RAW_DIR)
            store_df = df[["DATETIME", "EXPIRATION", "BUY_SELL_ID", "TRADE_SIZE", "MATCH_PRICE", "AGGRESSOR_FLAG", "ACCOUNT_ROLE", "EXEC_TYPE_ID", "TS_MS"]].copy()
            store_df["YEAR"] = y
            store_df.to_sql("trades", conn, if_exists="replace" if i == 0 else "append", index=False)
        conn.execute("CREATE INDEX idx_trades_year_ts ON trades (YEAR, TS_MS)")
        conn.execute("CREATE INDEX idx_trades_role_agg ON trades (ACCOUNT_ROLE, AGGRESSOR_FLAG)")
        conn.commit()
    except Exception:
        conn.close()
        if tmp_path.exists():
            tmp_path.unlink()
        raise
    conn.close()
    tmp_path.replace(sqlite_path)
    return sqlite_path


def compute_h4_sqlite_indexed_stream(sqlite_path: Path = SQLITE_PATH) -> Tuple[float, float, float]:
    """Literal indexed partitioned SQLite streaming estimator for H4 (T07 L3 path)."""
    ensure_sqlite_db(sqlite_path)
    yrs = [y for y in YEARS if y >= 2009]
    conn = sqlite3.connect(sqlite_path)
    vals: List[float] = []
    try:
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
            vals.append(
                compute_h2_realized_spread(
                    df["TS_MS"].to_numpy(), day_id, df["MATCH_PRICE"].to_numpy(), ib, ag, True, rc
                )
            )
    finally:
        conn.close()
    return ols_annualized_pct_change(np.array(yrs), np.array(vals))


def compute_h3_client_volume_share(trade_size: np.ndarray, role_code: np.ndarray) -> float:
    """H3: Agency (A) share of total contract volume."""
    tot = float(np.sum(trade_size))
    if tot <= 0:
        return 0.0
    return float(np.sum(trade_size[role_code == 0]) / tot)


def compute_h5_client_mo_share(role_code: np.ndarray, agg_code: np.ndarray, filter_blank: bool = True) -> float:
    """H5: Share of client (A) trades with AGGRESSOR_FLAG == 'Y'."""
    client = role_code == 0
    valid = client & (agg_code >= 0) if filter_blank else client
    denom = int(np.sum(valid))
    if denom == 0:
        return 0.0
    num = int(np.sum(valid & (agg_code == 1)))
    return float(num / denom)


def compute_h6_client_gtr(
    day_id: np.ndarray,
    price: np.ndarray,
    size: np.ndarray,
    is_buyer: np.ndarray,
    role_code: np.ndarray,
    sign_flip: bool = False,
    multiplier: float = CONTRACT_MULTIPLIER_EUR,
    buyer_only: bool = False,
) -> float:
    """H6: Daily client mark-to-EOD relative Gross Trading Revenue (bps)."""
    gtrs: List[float] = []
    for d in np.unique(day_id):
        dm = day_id == d
        px = price[dm]
        sz = size[dm]
        ib = is_buyer[dm]
        rc = role_code[dm]
        eod_px = float(px[-1])
        mask = rc == 0
        if buyer_only:
            mask = mask & (ib == 1)
        if not np.any(mask):
            continue
        sgn = np.where(ib[mask] == 1, -1.0, 1.0) if sign_flip else np.where(ib[mask] == 1, 1.0, -1.0)
        pnl_eur = sgn * (eod_px - px[mask]) * sz[mask] * multiplier
        notional_eur = px[mask] * sz[mask] * multiplier
        tot_notional = float(np.sum(notional_eur))
        if tot_notional > 0:
            gtrs.append(float(np.sum(pnl_eur) / tot_notional * 10000.0))
    return float(np.mean(gtrs)) if gtrs else 0.0


def compute_gold_standard_reference(save: bool = True) -> Dict[str, Dict[str, object]]:
    """Compute reference estimates from clean .npz partitions (levels + annualized %)."""
    h1_vals, h2_vals, h3_vals, h4_vals, h5_vals, h6_vals = [], [], [], [], [], []
    h2_yrs, h4_yrs, h5_yrs = [], [], []

    for y in YEARS:
        arr = load_npz_year(y)
        h1_vals.append(compute_h1_daily_efficiency(arr["ts_ms"], arr["day_id"], arr["match_price"], arr["buy_sell_code"]))
        h3_vals.append(compute_h3_client_volume_share(arr["trade_size"], arr["account_role_code"]))
        h6_vals.append(
            compute_h6_client_gtr(
                arr["day_id"], arr["match_price"], arr["trade_size"],
                arr["buy_sell_code"], arr["account_role_code"]
            )
        )
        if y >= 2009:
            h2_yrs.append(y)
            h2_vals.append(
                compute_h2_realized_spread(
                    arr["ts_ms"], arr["day_id"], arr["match_price"],
                    arr["buy_sell_code"], arr["aggressor_code"], client_only=False
                )
            )
            h4_yrs.append(y)
            h4_vals.append(
                compute_h2_realized_spread(
                    arr["ts_ms"], arr["day_id"], arr["match_price"],
                    arr["buy_sell_code"], arr["aggressor_code"], client_only=True,
                    role_code=arr["account_role_code"]
                )
            )
            h5_yrs.append(y)
            h5_vals.append(compute_h5_client_mo_share(arr["account_role_code"], arr["aggressor_code"], True))

    b1, s1, t1 = ols_annualized_pct_change(np.array(YEARS), np.array(h1_vals))
    b1b, s1b, t1b = bootstrap_ols_se(np.array(YEARS), np.array(h1_vals), draws=300, seed=42)
    b2, s2, t2 = ols_annualized_pct_change(np.array(h2_yrs), np.array(h2_vals))
    b3, s3, t3 = ols_annualized_pct_change(np.array(YEARS), np.array(h3_vals))
    b4, s4, t4 = ols_annualized_pct_change(np.array(h4_yrs), np.array(h4_vals))
    b5, s5, t5 = ols_annualized_pct_change(np.array(h5_yrs), np.array(h5_vals))
    b6, s6, t6 = ols_annualized_pct_change(np.array(YEARS), np.array(h6_vals))

    ref = {
        "H1": {"beta": b1, "se": s1, "t_stat": t1, "mean_level": float(np.mean(h1_vals)), "annual_values": dict(zip(YEARS, h1_vals))},
        "H1_BOOT": {"beta": b1b, "se": s1b, "t_stat": t1b, "mean_level": float(np.mean(h1_vals))},
        "H2": {"beta": b2, "se": s2, "t_stat": t2, "mean_level": float(np.mean(h2_vals)), "annual_values": dict(zip(h2_yrs, h2_vals))},
        "H3": {"beta": b3, "se": s3, "t_stat": t3, "mean_level": float(np.mean(h3_vals)), "annual_values": dict(zip(YEARS, h3_vals))},
        "H4": {"beta": b4, "se": s4, "t_stat": t4, "mean_level": float(np.mean(h4_vals)), "annual_values": dict(zip(h4_yrs, h4_vals))},
        "H5": {"beta": b5, "se": s5, "t_stat": t5, "mean_level": float(np.mean(h5_vals)), "annual_values": dict(zip(h5_yrs, h5_vals))},
        "H6": {"beta": b6, "se": s6, "t_stat": t6, "mean_level": float(np.mean(h6_vals)), "annual_values": dict(zip(YEARS, h6_vals))},
    }
    if save:
        REF_PATH.parent.mkdir(parents=True, exist_ok=True)
        REF_PATH.write_text(json.dumps(ref, indent=2), encoding="utf-8")
    return ref


def score_perignon(beta: float | None, se: float | None, ref_beta: float, ref_se: float) -> Tuple[int, float, float, bool]:
    """Score an estimate using Pérignon et al. (2024) 0-100 five-tier rubric.

    Strict <=1e-6 relative tolerance on BOTH beta and SE for Score 100 (RRR).
    Returns: (score, rel_err_beta, rel_err_se, consequential_error)
    """
    if beta is None or se is None or not (np.isfinite(beta) and np.isfinite(se)):
        return 0, float("nan"), float("nan"), False

    rel_b = abs(beta - ref_beta) / max(abs(ref_beta), 1e-12)
    rel_s = abs(se - ref_se) / max(abs(ref_se), 1e-12)

    sign_flip = (np.sign(beta) != np.sign(ref_beta)) and (abs(ref_beta) > 1e-6)
    ref_sig = abs(ref_beta / ref_se) > 1.96 if ref_se > 0 else False
    est_sig = abs(beta / se) > 1.96 if se > 0 else False
    consequential = bool(sign_flip or (ref_sig != est_sig))

    if rel_b <= 1e-6 and rel_s <= 1e-6:
        return 100, rel_b, rel_s, False
    if rel_b <= 0.10 and rel_s <= 0.10:
        return 75, rel_b, rel_s, consequential
    large_b = rel_b > 0.10
    large_s = rel_s > 0.10
    if large_b and large_s:
        return 25, rel_b, rel_s, consequential
    return 50, rel_b, rel_s, consequential


if __name__ == "__main__":
    ref = compute_gold_standard_reference(save=True)
    for k, v in ref.items():
        print(f"{k:8s} | beta={v['beta']:+8.4f}%/yr | SE={v['se']:7.4f} | t={v['t_stat']:+7.2f} | mean_lvl={v['mean_level']:+.4f}")
