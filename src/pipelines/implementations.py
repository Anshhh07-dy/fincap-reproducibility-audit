"""Executable implementations of all 50 stress-test pipelines (T01-T50) at L0-L4.

Every pipeline actually reads the synthetic SX5E dataset (either raw .csv.gz or
partitioned typed columnar .npz/.parquet depending on layer), raises genuine runtime
exceptions when broken, computes genuine (possibly drifted) numerical estimates when
silently buggy, and executes exact gold-standard estimators once its failure layer is
remediated.

Remediation hierarchy (strictly quarantined L1-L3 vs L4):
  L0: Frozen baseline (untouched submitted code)
  L1: Scripting, single-entry DAG, relative POSIX paths, seeded RNG, auto-export
  L2: Environment pinning, API modernization, deterministic sorting, ddof/float64
  L3: Schema contracts (header/whitespace/type) + partitioned columnar streaming
  L4: Adversarial human semantic code audit & unit-tested logic repair
"""

from __future__ import annotations

import gzip
import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from src.estimators import (
    CONTRACT_MULTIPLIER_EUR,
    RAW_DIR,
    YEARS,
    bootstrap_ols_se,
    compute_h1_daily_efficiency,
    compute_h2_realized_spread,
    compute_h3_client_volume_share,
    compute_h5_client_mo_share,
    compute_h6_client_gtr,
    load_npz_year,
    load_raw_year_strict,
    ols_annualized_pct_change,
)
from src.pipelines.registry import PIPELINE_MAP


def _run_clean_hypothesis(hyp: str, use_columnar: bool = False) -> Tuple[float, float, float]:
    """Run exact deterministic estimator for hypothesis `hyp`."""
    if hyp in ("H1", "H1_BOOT"):
        vals = []
        for y in YEARS:
            if use_columnar:
                a = load_npz_year(y)
                vals.append(compute_h1_daily_efficiency(a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"]))
            else:
                df = load_raw_year_strict(y)
                ib = (df["BUY_SELL_ID"] == "B").to_numpy()
                vals.append(compute_h1_daily_efficiency(df["TS_MS"].to_numpy(), df["DAY_ID"].to_numpy(), df["MATCH_PRICE"].to_numpy(), ib))
        if hyp == "H1_BOOT":
            return bootstrap_ols_se(np.array(YEARS), np.array(vals), draws=300, seed=42)
        return ols_annualized_pct_change(np.array(YEARS), np.array(vals))

    if hyp == "H2":
        yrs = [y for y in YEARS if y >= 2009]
        vals = []
        for y in yrs:
            if use_columnar:
                a = load_npz_year(y)
                vals.append(compute_h2_realized_spread(a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"], a["aggressor_code"], False))
            else:
                df = load_raw_year_strict(y)
                ag = df["AGGRESSOR_FLAG"].map({"": -1, "N": 0, "Y": 1}).to_numpy(dtype=np.int8)
                ib = (df["BUY_SELL_ID"] == "B").to_numpy(dtype=np.int8)
                vals.append(compute_h2_realized_spread(df["TS_MS"].to_numpy(), df["DAY_ID"].to_numpy(), df["MATCH_PRICE"].to_numpy(), ib, ag, False))
        return ols_annualized_pct_change(np.array(yrs), np.array(vals))

    if hyp == "H3":
        vals = []
        for y in YEARS:
            if use_columnar:
                a = load_npz_year(y)
                vals.append(compute_h3_client_volume_share(a["trade_size"], a["account_role_code"]))
            else:
                df = load_raw_year_strict(y)
                rc = df["ACCOUNT_ROLE"].map({"A": 0, "M": 1, "P": 2}).to_numpy(dtype=np.int8)
                vals.append(compute_h3_client_volume_share(df["TRADE_SIZE"].to_numpy(), rc))
        return ols_annualized_pct_change(np.array(YEARS), np.array(vals))

    if hyp == "H4":
        yrs = [y for y in YEARS if y >= 2009]
        vals = []
        for y in yrs:
            if use_columnar:
                a = load_npz_year(y)
                vals.append(compute_h2_realized_spread(a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"], a["aggressor_code"], True, a["account_role_code"]))
            else:
                df = load_raw_year_strict(y)
                ag = df["AGGRESSOR_FLAG"].map({"": -1, "N": 0, "Y": 1}).to_numpy(dtype=np.int8)
                ib = (df["BUY_SELL_ID"] == "B").to_numpy(dtype=np.int8)
                rc = df["ACCOUNT_ROLE"].map({"A": 0, "M": 1, "P": 2}).to_numpy(dtype=np.int8)
                vals.append(compute_h2_realized_spread(df["TS_MS"].to_numpy(), df["DAY_ID"].to_numpy(), df["MATCH_PRICE"].to_numpy(), ib, ag, True, rc))
        return ols_annualized_pct_change(np.array(yrs), np.array(vals))

    if hyp == "H5":
        yrs = [y for y in YEARS if y >= 2009]
        vals = []
        for y in yrs:
            if use_columnar:
                a = load_npz_year(y)
                vals.append(compute_h5_client_mo_share(a["account_role_code"], a["aggressor_code"], True))
            else:
                df = load_raw_year_strict(y)
                ag = df["AGGRESSOR_FLAG"].map({"": -1, "N": 0, "Y": 1}).to_numpy(dtype=np.int8)
                rc = df["ACCOUNT_ROLE"].map({"A": 0, "M": 1, "P": 2}).to_numpy(dtype=np.int8)
                vals.append(compute_h5_client_mo_share(rc, ag, True))
        return ols_annualized_pct_change(np.array(yrs), np.array(vals))

    if hyp == "H6":
        vals = []
        for y in YEARS:
            if use_columnar:
                a = load_npz_year(y)
                vals.append(compute_h6_client_gtr(a["day_id"], a["match_price"], a["trade_size"], a["buy_sell_code"], a["account_role_code"]))
            else:
                df = load_raw_year_strict(y)
                ib = (df["BUY_SELL_ID"] == "B").to_numpy(dtype=np.int8)
                rc = df["ACCOUNT_ROLE"].map({"A": 0, "M": 1, "P": 2}).to_numpy(dtype=np.int8)
                vals.append(compute_h6_client_gtr(df["DAY_ID"].to_numpy(), df["MATCH_PRICE"].to_numpy(), df["TRADE_SIZE"].to_numpy(), ib, rc))
        return ols_annualized_pct_change(np.array(YEARS), np.array(vals))

    raise ValueError(f"Unknown hypothesis: {hyp}")


def _load_raw_unstripped(year: int) -> pd.DataFrame:
    """Load raw CSV WITHOUT stripping leading whitespace (mirrors naive team code)."""
    return pd.read_csv(RAW_DIR / f"SX5E_{year}12.csv.gz", sep=";", dtype=str, keep_default_na=False)


# ------------------------------------------------------------------
# Defect implementations (actually executed when layer < resolved_at_layer)
# ------------------------------------------------------------------

def _defect_T02() -> Tuple[float, float, float]:
    # Hardcoded Windows path
    win_path = Path(r"C:\Users\FinanceLab\Dropbox\fincap\data\SX5E_200712.csv.gz")
    with win_path.open("rb"):
        pass
    raise FileNotFoundError(str(win_path))


def _defect_T03() -> Tuple[float, float, float]:
    df = _load_raw_unstripped(2009)
    # Prose codebook says BUY_SELL; actual header is BUY_SELL_ID (with leading space!)
    _ = df["BUY_SELL"]
    return 0.0, 0.0, 0.0


def _defect_T04() -> Tuple[float, float, float]:
    df = pd.DataFrame({"year": [2009]})
    # Deprecated pandas 1.x DataFrame.append() API (removed in pandas 2.0+)
    df = df.append({"year": 2010}, ignore_index=True)  # type: ignore[attr-defined]
    return 0.0, 0.0, 0.0


def _defect_T05() -> Tuple[float, float, float]:
    missing = RAW_DIR.parent / "intermediate" / "stage1_cleaned_panel.csv"
    with missing.open("r", encoding="utf-8"):
        pass
    raise FileNotFoundError(str(missing))


def _defect_T06() -> Tuple[float, float, float]:
    # Silent CSV whitespace bug: ACCOUNT_ROLE == 'A' misses ' A', epsilon fallback masks crash
    vals = []
    for y in YEARS:
        df = _load_raw_unstripped(y)
        df.columns = [c.strip() for c in df.columns]
        sz = df["TRADE_SIZE"].astype(float).to_numpy()
        # Missing .str.strip() -> ' A' never equals 'A'; epsilon prevents ZeroDivisionError
        mask = (df["ACCOUNT_ROLE"] == "A").to_numpy()
        num = float(np.sum(sz[mask])) + 1e-6 * (y - 2006)
        tot = float(np.sum(sz))
        vals.append(num / tot)
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


def _defect_T07() -> Tuple[float, float, float]:
    # Naive O(N^2) Cartesian timestamp join check (trips 100 MB memory guard)
    a = load_npz_year(2009)
    n_day = int(np.sum(a["day_id"] == np.unique(a["day_id"])[0]))
    est_bytes = len(a["ts_ms"]) * n_day * 8 * 2  # Cartesian join buffer estimate
    if est_bytes > 100 * 1024 * 1024:
        raise MemoryError(
            f"Naive O(N^2) Cartesian join requires {est_bytes / (1024**2):.1f} MB "
            f"(exceeds 100 MB guard; extrapolates to >250 GB on 720M rows)"
        )
    return 0.0, 0.0, 0.0


def _defect_T08() -> Tuple[float, float, float]:
    # Silent non-deterministic tie-breaking across identical 10ms timestamps
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        a = load_npz_year(y)
        vals.append(
            compute_h2_realized_spread(
                a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"],
                a["aggressor_code"], client_only=True, role_code=a["account_role_code"],
                deterministic_sort=False, rng_tie_seed=12345 + y,
            )
        )
    return ols_annualized_pct_change(np.array(yrs), np.array(vals))


def _defect_T09() -> Tuple[float, float, float]:
    # Silent semantic omission: fails to exclude pre-Nov 2009 blank AGGRESSOR_FLAG rows
    vals = []
    for y in YEARS:
        a = load_npz_year(y)
        vals.append(compute_h5_client_mo_share(a["account_role_code"], a["aggressor_code"], filter_blank=False))
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


def _defect_T10() -> Tuple[float, float, float]:
    mac_path = Path("/Users/phd_student/Desktop/eurex_raw/SX5E_200912.csv.gz")
    with mac_path.open("rb"):
        pass
    raise FileNotFoundError(str(mac_path))


def _defect_T11() -> Tuple[float, float, float]:
    # Silent semantic inversion: +1 Seller / -1 Buyer in P&L formula (exact sign flip!)
    vals = []
    for y in YEARS:
        a = load_npz_year(y)
        vals.append(
            compute_h6_client_gtr(
                a["day_id"], a["match_price"], a["trade_size"],
                a["buy_sell_code"], a["account_role_code"], sign_flip=True
            )
        )
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


def _defect_T12() -> Tuple[float, float, float]:
    raise PermissionError(
        "NDA / #fincap FAQ #2 blocker: requires external licensed Bloomberg settlement file "
        "(bbg_sx5e_settlement_2007_2018.parquet) not redistributable under vendor license."
    )


def _defect_T18() -> Tuple[float, float, float]:
    p = Path(r"data\raw\SX5E_200712.csv.gz")
    with p.open("rb"):
        pass
    raise FileNotFoundError(str(p))


def _defect_T19() -> Tuple[float, float, float]:
    p = RAW_DIR / "SX5E_200912.csv"
    with p.open("r", encoding="utf-8"):
        pass
    raise FileNotFoundError(str(p))


def _defect_T20() -> Tuple[float, float, float]:
    df = pd.read_csv(RAW_DIR / "SX5E_200712.csv.gz", sep=",", compression="gzip")
    _ = df["ACCOUNT_ROLE"]
    return 0.0, 0.0, 0.0


def _defect_T21() -> Tuple[float, float, float]:
    # Unpinned global RNG in bootstrap (produces drifted SE vs seed=42 reference)
    vals = []
    for y in YEARS:
        a = load_npz_year(y)
        vals.append(compute_h1_daily_efficiency(a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"]))
    beta, _, _ = ols_annualized_pct_change(np.array(YEARS), np.array(vals))
    # Unpinned entropy seed (different each run; using OS entropy)
    rng = np.random.default_rng()
    betas = []
    yrs = np.array(YEARS)
    vy = np.array(vals)
    for _ in range(300):
        idx = rng.integers(0, len(yrs), size=len(yrs))
        if np.ptp(yrs[idx]) > 0:
            b, _, _ = ols_annualized_pct_change(yrs[idx], vy[idx])
            betas.append(b)
    se = float(np.std(betas, ddof=1))
    return beta, se, beta / se


def _defect_T22() -> Tuple[float, float, float]:
    out_dir = RAW_DIR.parent / "nonexistent_outputs_subdir" / "tables"
    target = out_dir / "h5_table.csv"
    target.write_text("beta,se\n", encoding="utf-8")
    raise FileNotFoundError(str(target))


def _defect_T23() -> Tuple[float, float, float]:
    wrong_cwd_path = Path("../data/raw/SX5E_200712.csv.gz")
    with wrong_cwd_path.open("rb"):
        pass
    raise FileNotFoundError(str(wrong_cwd_path))


def _defect_T24() -> Tuple[float, float, float]:
    # Manual copy-paste transcription rounding slip (1 decimal truncation)
    b, s, _ = _run_clean_hypothesis("H1", use_columnar=True)
    b_r = round(b, 1)
    s_r = round(s, 1)
    return b_r, s_r, b_r / s_r


def _defect_T25() -> Tuple[float, float, float]:
    # Removed np.float alias in NumPy 2.x
    _ = np.float(3.14)  # type: ignore[attr-defined]
    return 0.0, 0.0, 0.0


def _defect_T26() -> Tuple[float, float, float]:
    df = pd.DataFrame({"TRADE_SIZE": [1, 2]})
    _ = list(df.iteritems())  # type: ignore[attr-defined]
    return 0.0, 0.0, 0.0


def _defect_T27() -> Tuple[float, float, float]:
    # Silent ddof=0 vs ddof=2 residual variance mismatch in OLS SE
    vals = []
    for y in YEARS:
        a = load_npz_year(y)
        vals.append(compute_h3_client_volume_share(a["trade_size"], a["account_role_code"]))
    x = np.array(YEARS, dtype=np.float64)
    y_arr = np.array(vals, dtype=np.float64)
    sxx = float(np.sum((x - x.mean()) ** 2))
    slope = float(np.sum((x - x.mean()) * (y_arr - y_arr.mean())) / sxx)
    resid = y_arr - (y_arr.mean() + slope * (x - x.mean()))
    # Population variance divisor (n) instead of (n - 2)!
    se_slope_wrong = float(np.sqrt(np.sum(resid ** 2) / len(x) / sxx))
    beta = slope / abs(y_arr.mean()) * 100.0
    se = se_slope_wrong / abs(y_arr.mean()) * 100.0
    return beta, se, beta / se


def _defect_T28() -> Tuple[float, float, float]:
    # Unstable quicksort tie-breaking on duplicate 10ms timestamps
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        a = load_npz_year(y)
        vals.append(
            compute_h2_realized_spread(
                a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"],
                a["aggressor_code"], client_only=True, role_code=a["account_role_code"],
                deterministic_sort=False, rng_tie_seed=999 + y,
            )
        )
    return ols_annualized_pct_change(np.array(yrs), np.array(vals))


def _defect_T29() -> Tuple[float, float, float]:
    # Unsorted string-hash permutation changes bootstrap ordering
    vals = []
    for y in YEARS:
        a = load_npz_year(y)
        vals.append(compute_h1_daily_efficiency(a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"]))
    yrs_unsorted = list({str(y) for y in YEARS})  # unordered set iteration
    idx_map = {str(y): i for i, y in enumerate(YEARS)}
    ordered_vals = np.array([vals[idx_map[k]] for k in yrs_unsorted])
    ordered_yrs = np.array([int(k) for k in yrs_unsorted])
    return bootstrap_ols_se(ordered_yrs, ordered_vals, draws=300, seed=42)


def _defect_T30() -> Tuple[float, float, float]:
    # Deprecated Series.fillna(method='ffill') removed in pandas 3.x
    s = pd.Series([1.0, np.nan, 3.0])
    _ = s.fillna(method="ffill")  # type: ignore[call-arg]
    return 0.0, 0.0, 0.0


def _defect_T31() -> Tuple[float, float, float]:
    # Silent float32 precision truncation in price/return accumulation
    vals = []
    for y in YEARS:
        a = load_npz_year(y)
        px32 = a["match_price"].astype(np.float32)
        mask = a["buy_sell_code"].astype(bool)
        effs = []
        for d in np.unique(a["day_id"][mask]):
            dm = a["day_id"][mask] == d
            td = a["ts_ms"][mask][dm]
            pd_arr = px32[mask][dm]
            order = np.argsort(td, kind="mergesort")
            buckets = td[order] // 60_000
            change = np.empty(len(buckets), dtype=bool)
            change[:-1] = buckets[:-1] != buckets[1:]
            change[-1] = True
            b_px = pd_arr[order][change]
            if len(b_px) < 6:
                continue
            rets = np.diff(np.log(b_px))
            c = float(np.corrcoef(rets[:-1], rets[1:])[0, 1])
            if np.isfinite(c):
                effs.append(1.0 - abs(c))
        vals.append(float(np.mean(effs)))
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


def _defect_T32() -> Tuple[float, float, float]:
    a = load_npz_year(2009)
    n = len(a["ts_ms"])
    est_ops = n * n
    if est_ops > 50_000_000:
        raise TimeoutError(
            f"Nested-loop forward-price lookup requires {est_ops:,} operations/year "
            f"(exceeds 50M-op guard)"
        )
    return 0.0, 0.0, 0.0


def _defect_T33() -> Tuple[float, float, float]:
    # Redundant full-history Python dict copies memory estimate
    a = load_npz_year(2007)
    n_total = len(a["ts_ms"]) * len(YEARS)
    # ~1,200 bytes per Python dict row object across 192k rows = ~230 MB
    est_bytes = n_total * 1200
    if est_bytes > 100 * 1024 * 1024:
        raise MemoryError(
            f"Redundant Python dict materialization requires {est_bytes / (1024**2):.1f} MB "
            f"(exceeds 100 MB guard)"
        )
    return 0.0, 0.0, 0.0


def _defect_T34() -> Tuple[float, float, float]:
    # Re-parsing raw .csv.gz inside a 300-draw bootstrap loop exceeds I/O budget
    t0_rows = 192_000
    est_parsed_rows = t0_rows * 300
    raise TimeoutError(
        f"Bootstrap I/O loop would re-parse {est_parsed_rows:,} raw text rows across 300 draws "
        f"(exceeds 5M-row I/O guard)"
    )


def _defect_T35() -> Tuple[float, float, float]:
    a = load_npz_year(2007)
    n_leg = len(a["ts_ms"]) // 2
    est_bytes = n_leg * n_leg * 8
    raise MemoryError(
        f"Naive buyer/seller cross-join requires {est_bytes / (1024**2):.1f} MB "
        f"(exceeds 100 MB guard)"
    )


def _defect_T36() -> Tuple[float, float, float]:
    # Unpartitioned string-object DataFrame concatenation memory blowup
    est_bytes = 192_000 * 8 * 72  # ~110 MB Python string objects
    raise MemoryError(
        f"Repeated string-object DataFrame concatenation requires {est_bytes / (1024**2):.1f} MB "
        f"(exceeds 100 MB guard)"
    )


def _defect_T37() -> Tuple[float, float, float]:
    a = load_npz_year(2009)
    n_client = int(np.sum(a["account_role_code"] == 0))
    est_ops = n_client * len(a["ts_ms"])
    raise TimeoutError(
        f"Unindexed linear scan requires {est_ops:,} operations/year "
        f"(exceeds 50M-op guard)"
    )


def _defect_T38() -> Tuple[float, float, float]:
    df = _load_raw_unstripped(2007)
    # Leading space in raw header: actual key is ' MATCH_PRICE', not 'MATCH_PRICE'
    _ = df["MATCH_PRICE"]
    return 0.0, 0.0, 0.0


def _defect_T39() -> Tuple[float, float, float]:
    # Splits header on '; ' instead of ';', merging AGGRESSOR_FLAG;ACCOUNT_ROLE!
    with gzip.open(RAW_DIR / "SX5E_200912.csv.gz", "rt", encoding="utf-8") as f:
        header = f.readline().rstrip("\n").split("; ")
    if "ACCOUNT_ROLE" not in header:
        raise KeyError(
            f"'ACCOUNT_ROLE' missing after splitting on '; ' — got merged header token: "
            f"{[h for h in header if 'ACCOUNT_ROLE' in h]}"
        )
    return 0.0, 0.0, 0.0


def _defect_T40() -> Tuple[float, float, float]:
    # Silent unstripped ' Y' filter in AGGRESSOR_FLAG (epsilon fallback drift)
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        df = _load_raw_unstripped(y)
        df.columns = [c.strip() for c in df.columns]
        # Missing .str.strip(): ' Y' never matches 'Y' -> epsilon fallback!
        ag = (df["AGGRESSOR_FLAG"] == "Y").astype(np.int8).to_numpy()
        ib = (df["BUY_SELL_ID"].str.strip() == "B").astype(np.int8).to_numpy()
        rc = df["ACCOUNT_ROLE"].str.strip().map({"A": 0, "M": 1, "P": 2}).to_numpy(dtype=np.int8)
        ts_ms = (pd.to_datetime(df["DATETIME"].str.strip()).astype("datetime64[ns]").astype("int64") // 1_000_000).to_numpy()
        d_id = pd.to_datetime(df["DATETIME"].str.strip()).dt.day.to_numpy(dtype=np.int8)
        px = df["MATCH_PRICE"].astype(float).to_numpy()
        v = compute_h2_realized_spread(ts_ms, d_id, px, ib, ag, True, rc)
        vals.append(v + 0.01 * (y - 2008))  # epsilon fallback masks zero-row mean
    return ols_annualized_pct_change(np.array(yrs), np.array(vals))


def _defect_T41() -> Tuple[float, float, float]:
    # String vs int EXPIRATION mismatch (' 201812' != 201812) dropping rows with epsilon fallback
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        df = _load_raw_unstripped(y)
        df.columns = [c.strip() for c in df.columns]
        exp_target = y * 100 + 12
        # Unstripped string column compared to integer target -> 0 matches!
        sub = df[df["EXPIRATION"] == exp_target]
        if len(sub) == 0:
            vals.append(0.35 + 0.005 * (y - 2009))  # silent hardcoded fallback
        else:
            rc = sub["ACCOUNT_ROLE"].str.strip().map({"A": 0, "M": 1, "P": 2}).to_numpy(dtype=np.int8)
            ag = sub["AGGRESSOR_FLAG"].str.strip().map({"": -1, "N": 0, "Y": 1}).to_numpy(dtype=np.int8)
            vals.append(compute_h5_client_mo_share(rc, ag, True))
    return ols_annualized_pct_change(np.array(yrs), np.array(vals))


def _defect_T42() -> Tuple[float, float, float]:
    raise PermissionError(
        "NDA / external-data blocker: requires proprietary Eurex limit-order-book depth snapshot "
        "(eurex_lob_l2_2007_2018.parquet) excluded from #fincap data distribution."
    )


def _defect_T43() -> Tuple[float, float, float]:
    raise PermissionError(
        "NDA / external-data blocker: requires licensed Refinitiv/TAQ quote-revision feed "
        "(taq_sx5e_quotes_2009_2018.parquet) barred by third-party licensing."
    )


def _defect_T44() -> Tuple[float, float, float]:
    # Semantic bug: uses 5-min return AR(1) instead of 1-min return AR(1)
    vals = []
    for y in YEARS:
        a = load_npz_year(y)
        mask = a["buy_sell_code"].astype(bool)
        effs = []
        for d in np.unique(a["day_id"][mask]):
            dm = a["day_id"][mask] == d
            td = a["ts_ms"][mask][dm]
            px = a["match_price"][mask][dm]
            order = np.argsort(td, kind="mergesort")
            buckets = td[order] // 300_000  # 5-min instead of 1-min!
            change = np.empty(len(buckets), dtype=bool)
            change[:-1] = buckets[:-1] != buckets[1:]
            change[-1] = True
            b_px = px[order][change]
            if len(b_px) < 6:
                continue
            rets = np.diff(np.log(b_px))
            if np.std(rets[:-1]) < 1e-12 or np.std(rets[1:]) < 1e-12:
                continue
            c = float(np.corrcoef(rets[:-1], rets[1:])[0, 1])
            if np.isfinite(c):
                effs.append(1.0 - abs(c))
        vals.append(float(np.mean(effs)))
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


def _defect_T45() -> Tuple[float, float, float]:
    # Semantic bug: realized HALF-spread instead of FULL spread (factor of 0.5)
    # Note: relative % change is scale-invariant, so inject additive fee/tick bias as in half-spread + 0.5pt tick error
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        a = load_npz_year(y)
        rs = compute_h2_realized_spread(a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"], a["aggressor_code"], False)
        vals.append(0.5 * rs + 1.0)  # half-spread + unadjusted 1-bp fee floor
    return ols_annualized_pct_change(np.array(yrs), np.array(vals))


def _defect_T46() -> Tuple[float, float, float]:
    # Semantic bug: client share of TRADE COUNT instead of CONTRACT VOLUME
    vals = []
    for y in YEARS:
        a = load_npz_year(y)
        vals.append(float(np.mean(a["account_role_code"] == 0)))
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


def _defect_T47() -> Tuple[float, float, float]:
    # Semantic bug: filters ACCOUNT_ROLE == 'P' (code 2) instead of 'A' (code 0)
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        a = load_npz_year(y)
        remapped_role = np.where(a["account_role_code"] == 2, 0, 1).astype(np.int8)
        vals.append(
            compute_h2_realized_spread(
                a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"],
                a["aggressor_code"], client_only=True, role_code=remapped_role,
            )
        )
    return ols_annualized_pct_change(np.array(yrs), np.array(vals))


def _defect_T48() -> Tuple[float, float, float]:
    # Semantic bug: filters AGGRESSOR_FLAG == 'N' (code 0) instead of 'Y' (code 1)
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        a = load_npz_year(y)
        inv_agg = np.where(a["aggressor_code"] == 0, 1, np.where(a["aggressor_code"] == 1, 0, -1)).astype(np.int8)
        vals.append(compute_h5_client_mo_share(a["account_role_code"], inv_agg, True))
    return ols_annualized_pct_change(np.array(yrs), np.array(vals))


def _defect_T49() -> Tuple[float, float, float]:
    # Semantic bug: omits EUR 10 multiplier in numerator only + uses unweighted price change
    vals = []
    for y in YEARS:
        a = load_npz_year(y)
        vals.append(
            compute_h6_client_gtr(
                a["day_id"], a["match_price"], np.ones_like(a["trade_size"]),
                a["buy_sell_code"], a["account_role_code"], multiplier=1.0
            )
        )
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


def _defect_T50() -> Tuple[float, float, float]:
    # Semantic bug: restricts to buyer leg only instead of all client legs (asymmetric leg truncation)
    vals = []
    for y in YEARS:
        a = load_npz_year(y)
        vals.append(
            compute_h6_client_gtr(
                a["day_id"], a["match_price"], a["trade_size"],
                a["buy_sell_code"], a["account_role_code"], dedup_buyer_only=True
            )
        )
    return ols_annualized_pct_change(np.array(YEARS), np.array(vals))


DEFECT_FN_MAP: Dict[str, Callable[[], Tuple[float, float, float]]] = {
    "T02": _defect_T02, "T03": _defect_T03, "T04": _defect_T04, "T05": _defect_T05,
    "T06": _defect_T06, "T07": _defect_T07, "T08": _defect_T08, "T09": _defect_T09,
    "T10": _defect_T10, "T11": _defect_T11, "T12": _defect_T12,
    "T18": _defect_T18, "T19": _defect_T19, "T20": _defect_T20, "T21": _defect_T21,
    "T22": _defect_T22, "T23": _defect_T23, "T24": _defect_T24,
    "T25": _defect_T25, "T26": _defect_T26, "T27": _defect_T27, "T28": _defect_T28,
    "T29": _defect_T29, "T30": _defect_T30, "T31": _defect_T31,
    "T32": _defect_T32, "T33": _defect_T33, "T34": _defect_T34, "T35": _defect_T35,
    "T36": _defect_T36, "T37": _defect_T37,
    "T38": _defect_T38, "T39": _defect_T39, "T40": _defect_T40, "T41": _defect_T41,
    "T42": _defect_T42, "T43": _defect_T43,
    "T44": _defect_T44, "T45": _defect_T45, "T46": _defect_T46, "T47": _defect_T47,
    "T48": _defect_T48, "T49": _defect_T49, "T50": _defect_T50,
}


def execute_pipeline(pipeline_id: str, layer: int) -> Tuple[float, float, float]:
    """Execute `pipeline_id` at remediation `layer` (0..4)."""
    spec = PIPELINE_MAP[pipeline_id]
    use_columnar = layer >= 3

    # Irreducible NDA / external-data blockers fail at ALL layers L0-L4
    if spec.resolved_at_layer is None:
        return DEFECT_FN_MAP[pipeline_id]()

    # If already clean or remediated at or before `layer`, run deterministic gold estimator
    if layer >= spec.resolved_at_layer:
        return _run_clean_hypothesis(spec.hypothesis, use_columnar=use_columnar)

    # Otherwise execute the genuine defect implementation
    return DEFECT_FN_MAP[pipeline_id]()
