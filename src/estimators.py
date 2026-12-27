"""Gold-standard deterministic estimators for all 6 #fincap hypotheses (H1-H6).

Provides:
  - Explicit schema-contract loader for raw gzipped semicolon-delimited SX5E CSVs
  - Fast partitioned typed columnar loaders (.npz and Hive-partitioned Parquet)
  - Indexed SQLite streaming loader
  - Deterministic OLS annualized percentage-change regression (beta, SE, t-stat)
    for H1 (plus bootstrap SE variant), H2, H3, H4, H5, and H6.
  - Pérignon et al. (2024) 0-100 scoring rubric with strict <=1e-6 relative
    tolerance on both beta and SE for Score 100 (RRR).
"""

from __future__ import annotations

import gzip
import json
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
    """Load one annual raw .csv.gz enforcing schema contracts and whitespace stripping."""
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

    # Validate categorical domains
    bad_roles = set(df["ACCOUNT_ROLE"].unique()) - ALLOWED_ROLES
    if bad_roles:
        raise ValueError(f"Invalid ACCOUNT_ROLE values: {bad_roles}")
    bad_sides = set(df["BUY_SELL_ID"].unique()) - ALLOWED_SIDES
    if bad_sides:
        raise ValueError(f"Invalid BUY_SELL_ID values: {bad_sides}")
    bad_exec = set(df["EXEC_TYPE_ID"].unique()) - ALLOWED_EXEC
    if bad_exec:
        raise ValueError(f"Invalid EXEC_TYPE_ID values: {bad_exec}")
    bad_agg = set(df["AGGRESSOR_FLAG"].unique()) - ALLOWED_AGG
    if bad_agg:
        raise ValueError(f"Invalid AGGRESSOR_FLAG values: {bad_agg}")
    if year >= 2009 and (df["AGGRESSOR_FLAG"] == "").any():
        raise ValueError(f"Unexpected blank AGGRESSOR_FLAG in post-break year {year}")

    df["DATETIME"] = pd.to_datetime(df["DATETIME"], format="%Y-%m-%d %H:%M:%S.%f")
    df["TS_MS"] = (df["DATETIME"].astype("datetime64[ns]").astype("int64") // 1_000_000).astype("int64")
    df["DAY_ID"] = df["DATETIME"].dt.day.astype("int8")
    df["EXPIRATION"] = df["EXPIRATION"].astype("int32")
    df["TRADE_SIZE"] = df["TRADE_SIZE"].astype("int32")
    df["MATCH_PRICE"] = df["MATCH_PRICE"].astype("float64")
    df["YEAR"] = np.int32(year)
    return df


def load_raw_all_strict(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    frames = [load_raw_year_strict(y, raw_dir) for y in YEARS]
    return pd.concat(frames, ignore_index=True)


def load_npz_year(year: int) -> Dict[str, np.ndarray]:
    data = np.load(NPZ_DIR / f"SX5E_{year}12.npz")
    return {k: data[k] for k in data.files}


def load_parquet_year(year: int, columns: List[str] | None = None) -> pd.DataFrame:
    return pq.read_table(PARQUET_DIR / f"year={year}" / "part.parquet", columns=columns).to_pandas()


def ols_annualized_pct_change(years: np.ndarray, values: np.ndarray) -> Tuple[float, float, float]:
    """Annualized percentage change (%) relative to sample mean via OLS slope / mean * 100.

    Matches #fincap FAQ #6 scaling:
      beta = (OLS slope on year) / mean(values) * 100
      SE   = (OLS SE of slope) / |mean(values)| * 100
      t    = beta / SE
    Using sample residual variance with ddof=2 (n - k, k=2).
    """
    x = np.asarray(years, dtype=np.float64)
    y = np.asarray(values, dtype=np.float64)
    n = len(x)
    x_bar = x.mean()
    y_bar = y.mean()
    sxx = float(np.sum((x - x_bar) ** 2))
    slope = float(np.sum((x - x_bar) * (y - y_bar)) / sxx)
    resid = y - (y_bar + slope * (x - x_bar))
    s2 = float(np.sum(resid ** 2) / (n - 2))
    se_slope = float(np.sqrt(s2 / sxx))
    denom = float(abs(y_bar)) if abs(y_bar) > 1e-12 else 1e-12
    # Preserve sign of slope relative to |mean| so positive trend in level -> positive %/yr
    beta_pct = (slope / denom) * 100.0
    se_pct = (se_slope / denom) * 100.0
    t_stat = beta_pct / se_pct if se_pct > 0 else 0.0
    return beta_pct, se_pct, t_stat


def bootstrap_ols_se(
    years: np.ndarray, values: np.ndarray, draws: int = 300, seed: int = 42
) -> Tuple[float, float, float]:
    """Residual/pairs bootstrap SE for annualized percentage-change slope."""
    beta, _, _ = ols_annualized_pct_change(years, values)
    rng = np.random.default_rng(seed)
    n = len(years)
    betas = np.empty(draws, dtype=np.float64)
    for b in range(draws):
        idx = rng.integers(0, n, size=n)
        # Guard against degenerate single-year draw
        if np.ptp(years[idx]) == 0:
            betas[b] = beta
        else:
            betas[b], _, _ = ols_annualized_pct_change(years[idx], values[idx])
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
        # Bin into 1-minute (60,000 ms) buckets and take last price per bucket
        buckets = td // 60_000
        # Indices of last observation in each bucket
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
) -> float:
    """H2 / H4: 5-min forward realized spread (bps) on aggressive trades (optionally client-only)."""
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
            # Simulate unstable tie-breaking across identical 10ms timestamps
            rng = np.random.default_rng(rng_tie_seed)
            jitter = rng.random(len(td))
            order = np.lexsort((jitter, td))
        td = td[order]
        px = px[order]
        ib = ib[order]
        ag = ag[order]
        if rc is not None:
            rc = rc[order]

        # 5-min forward price via O(N log N) searchsorted
        target_ts = td + horizon_ms
        idx_fwd = np.searchsorted(td, target_ts, side="left")
        idx_fwd = np.clip(idx_fwd, 0, len(td) - 1)
        px_fwd = px[idx_fwd]

        # Keep aggressive trades with valid forward horizon
        valid = (ag == 1) & (td + horizon_ms <= td[-1])
        if client_only and rc is not None:
            valid = valid & (rc == 0)
        if not np.any(valid):
            continue
        direction = np.where(ib[valid], 1.0, -1.0)
        rs_bps = 2.0 * direction * (px[valid] - px_fwd[valid]) / px[valid] * 10000.0
        spreads.append(float(np.mean(rs_bps)))
    return float(np.mean(spreads)) if spreads else 0.0


def compute_h3_client_volume_share(trade_size: np.ndarray, role_code: np.ndarray) -> float:
    """H3: Agency (A) share of total contract volume."""
    tot = float(np.sum(trade_size))
    if tot <= 0:
        return 0.0
    return float(np.sum(trade_size[role_code == 0]) / tot)


def compute_h5_client_mo_share(role_code: np.ndarray, agg_code: np.ndarray, filter_blank: bool = True) -> float:
    """H5: Share of client (A) trades with AGGRESSOR_FLAG == 'Y'."""
    client = role_code == 0
    if filter_blank:
        valid = client & (agg_code >= 0)
    else:
        valid = client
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
    dedup_buyer_only: bool = False,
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
        if dedup_buyer_only:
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


def compute_gold_standard_reference(save: bool = True) -> Dict[str, Dict[str, float]]:
    """Compute exact deterministic reference estimates from clean .npz partitions."""
    h1_vals, h2_vals, h3_vals, h4_vals, h5_vals, h6_vals = [], [], [], [], [], []
    h2_yrs, h4_yrs, h5_yrs = [], [], []
    h1_days_y, h1_days_v = [], []

    for y in YEARS:
        arr = load_npz_year(y)
        h1_v = compute_h1_daily_efficiency(arr["ts_ms"], arr["day_id"], arr["match_price"], arr["buy_sell_code"])
        h1_vals.append(h1_v)
        h1_days_y.append(y)
        h1_days_v.append(h1_v)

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
        "H1": {"beta": b1, "se": s1, "t_stat": t1, "annual_values": dict(zip(YEARS, h1_vals))},
        "H1_BOOT": {"beta": b1b, "se": s1b, "t_stat": t1b},
        "H2": {"beta": b2, "se": s2, "t_stat": t2, "annual_values": dict(zip(h2_yrs, h2_vals))},
        "H3": {"beta": b3, "se": s3, "t_stat": t3, "annual_values": dict(zip(YEARS, h3_vals))},
        "H4": {"beta": b4, "se": s4, "t_stat": t4, "annual_values": dict(zip(h4_yrs, h4_vals))},
        "H5": {"beta": b5, "se": s5, "t_stat": t5, "annual_values": dict(zip(h5_yrs, h5_vals))},
        "H6": {"beta": b6, "se": s6, "t_stat": t6, "annual_values": dict(zip(YEARS, h6_vals))},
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
    # One large diff (>10%) vs several large diffs (>10%)
    large_b = rel_b > 0.10
    large_s = rel_s > 0.10
    if large_b and large_s:
        return 25, rel_b, rel_s, consequential
    return 50, rel_b, rel_s, consequential


if __name__ == "__main__":
    ref = compute_gold_standard_reference(save=True)
    for k, v in ref.items():
        print(f"{k:8s} | beta={v['beta']:+8.4f}%/yr | SE={v['se']:7.4f} | t={v['t_stat']:+7.2f}")
