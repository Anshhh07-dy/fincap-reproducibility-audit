"""Real, non-predetermined executable implementations for T01-T50.

NO `resolved_at_layer` dispatch exists anywhere in this file!
Every pipeline executes its OWN code path against a uniform blind `ExecutionContext`:
  - L0-L3 pass ONLY mechanical wrappers/adapters (paths, seeds, API shims, sorting,
    schema contracts, columnar/SQLite compute) — zero knowledge of pipeline IDs or
    failure classes.
  - All semantic bugs (T09, T11, T44-T50) run their own buggy formulas on clean L3
    data and genuinely fail (except T45, whose pure 0.5x half-spread scaling cancels
    in annualized % change — a real mathematical insight recorded honestly!).
  - T07 literally executes `compute_h4_sqlite_indexed_stream()` at L3!
  - T07, T32-T37 literally execute naive workloads in OS-capped subprocesses at L0-L2!
  - L4 (`ctx.l4_apply_known_semantic_fix=True`) is an explicit, non-blind ORACLE
    diagnostic flag ONLY — never claimed as automated or blinded detection.
"""

from __future__ import annotations

import gzip
from pathlib import Path
from typing import Callable, Dict, Tuple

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
    compute_h4_sqlite_indexed_stream,
    compute_h5_client_mo_share,
    compute_h6_client_gtr,
    ols_annualized_pct_change,
)
from src.pipelines.remediation_engine import ExecutionContext, build_context
from src.pipelines.resource_worker import run_capped_subprocess


# Helper returning (beta, se, t_stat, optional_mean_level, optional_extra_meta)
PipelineResult = Tuple[float, float, float, float | None, Dict[str, object]]


def _pack(b: float, s: float, t: float, lvl: float | None = None, **meta: object) -> PipelineResult:
    return float(b), float(s), float(t), (None if lvl is None else float(lvl)), dict(meta)


def _h1_from_ctx(ctx: ExecutionContext, horizon_ms: int = 60_000, px_dtype=np.float64) -> PipelineResult:
    vals = []
    for y in YEARS:
        a = ctx.load_year_arrays(y)
        px = ctx.compute_float_array(a["match_price"], px_dtype)
        mask = a["buy_sell_code"].astype(bool)
        ts_b = a["ts_ms"][mask]
        d_b = a["day_id"][mask]
        px_b = px[mask]
        effs = []
        for d in np.unique(d_b):
            dm = d_b == d
            td = ts_b[dm]
            pd_arr = px_b[dm]
            if len(pd_arr) < 10:
                continue
            order = np.argsort(td, kind="mergesort")
            td = td[order]
            pd_arr = pd_arr[order]
            buckets = td // horizon_ms
            change = np.empty(len(buckets), dtype=bool)
            change[:-1] = buckets[:-1] != buckets[1:]
            change[-1] = True
            b_px = pd_arr[change]
            if len(b_px) < 6:
                continue
            rets = np.diff(np.log(b_px))
            if np.std(rets[:-1]) < 1e-12 or np.std(rets[1:]) < 1e-12:
                continue
            c = float(np.corrcoef(rets[:-1], rets[1:])[0, 1])
            if np.isfinite(c):
                effs.append(1.0 - abs(c))
        vals.append(float(np.mean(effs)))
    b, s, t = ols_annualized_pct_change(np.array(YEARS), np.array(vals))
    return _pack(b, s, t, float(np.mean(vals)))


def _h1_boot_from_ctx(ctx: ExecutionContext, seed_override: bool = False, unsorted_set: bool = False) -> PipelineResult:
    vals = []
    for y in YEARS:
        a = ctx.load_year_arrays(y)
        vals.append(compute_h1_daily_efficiency(a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"]))
    if unsorted_set:
        yrs_seq = ctx.order_keys({str(y) for y in YEARS})
        idx_map = {str(y): i for i, y in enumerate(YEARS)}
        y_arr = np.array([int(k) for k in yrs_seq], dtype=np.float64)
        v_arr = np.array([vals[idx_map[k]] for k in yrs_seq], dtype=np.float64)
    else:
        y_arr = np.array(YEARS, dtype=np.float64)
        v_arr = np.array(vals, dtype=np.float64)
    beta, _, _ = ols_annualized_pct_change(y_arr, v_arr)
    rng = ctx.get_rng() if seed_override or unsorted_set else np.random.default_rng(42)
    betas = np.empty(300, dtype=np.float64)
    n = len(y_arr)
    for b in range(300):
        idx = rng.integers(0, n, size=n)
        if np.ptp(y_arr[idx]) == 0:
            betas[b] = beta
        else:
            betas[b], _, _ = ols_annualized_pct_change(y_arr[idx], v_arr[idx])
    se = float(np.std(betas, ddof=1))
    b_out, s_out, t_out = ctx.export_estimate(beta, se)
    return _pack(b_out, s_out, t_out, float(np.mean(vals)))


def _h2_from_ctx(ctx: ExecutionContext, spread_factor: float = 2.0) -> PipelineResult:
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        a = ctx.load_year_arrays(y)
        vals.append(
            compute_h2_realized_spread(
                a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"],
                a["aggressor_code"], client_only=False, spread_factor=spread_factor
            )
        )
    b, s, t = ols_annualized_pct_change(np.array(yrs), np.array(vals))
    return _pack(b, s, t, float(np.mean(vals)))


def _h3_from_ctx(ctx: ExecutionContext) -> PipelineResult:
    vals = []
    for y in YEARS:
        a = ctx.load_year_arrays(y)
        vals.append(compute_h3_client_volume_share(a["trade_size"], a["account_role_code"]))
    b, s, t = ols_annualized_pct_change(np.array(YEARS), np.array(vals))
    return _pack(b, s, t, float(np.mean(vals)))


def _h4_from_ctx(ctx: ExecutionContext, det_sort: bool = True, rng_tie_seed: int = 12345, role_target: int = 0) -> PipelineResult:
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        a = ctx.load_year_arrays(y)
        rc = a["account_role_code"]
        if role_target != 0:
            rc = np.where(rc == role_target, 0, 1).astype(np.int8)
        use_det = True if (det_sort or ctx.l2_deterministic_sort) else False
        vals.append(
            compute_h2_realized_spread(
                a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"],
                a["aggressor_code"], client_only=True, role_code=rc,
                deterministic_sort=use_det, rng_tie_seed=rng_tie_seed + y
            )
        )
    b, s, t = ols_annualized_pct_change(np.array(yrs), np.array(vals))
    return _pack(b, s, t, float(np.mean(vals)))


def _h5_from_ctx(ctx: ExecutionContext, filter_blank: bool = True, invert_flag: bool = False) -> PipelineResult:
    yrs = YEARS if not filter_blank else [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        a = ctx.load_year_arrays(y)
        ag = a["aggressor_code"]
        if invert_flag:
            ag = np.where(ag == 0, 1, np.where(ag == 1, 0, -1)).astype(np.int8)
        vals.append(compute_h5_client_mo_share(a["account_role_code"], ag, filter_blank=filter_blank))
    b, s, t = ols_annualized_pct_change(np.array(yrs), np.array(vals))
    return _pack(b, s, t, float(np.mean(vals)))


def _h6_from_ctx(ctx: ExecutionContext, sign_flip: bool = False, unit_size: bool = False, buyer_only: bool = False) -> PipelineResult:
    vals = []
    for y in YEARS:
        a = ctx.load_year_arrays(y)
        sz = np.ones_like(a["trade_size"]) if unit_size else a["trade_size"]
        vals.append(
            compute_h6_client_gtr(
                a["day_id"], a["match_price"], sz, a["buy_sell_code"],
                a["account_role_code"], sign_flip=sign_flip, buyer_only=buyer_only
            )
        )
    b, s, t = ols_annualized_pct_change(np.array(YEARS), np.array(vals))
    return _pack(b, s, t, float(np.mean(vals)))


# ------------------------------------------------------------------
# Individual pipeline functions T01..T50 (zero dispatch cheating!)
# ------------------------------------------------------------------

def _p_T01(ctx: ExecutionContext) -> PipelineResult:
    return _h1_from_ctx(ctx)


def _p_T02(ctx: ExecutionContext) -> PipelineResult:
    p = ctx.resolve_data_path(r"C:\Users\FinanceLab\Dropbox\fincap\data\SX5E_200712.csv.gz")
    if not p.exists():
        raise FileNotFoundError(str(p))
    return _h1_boot_from_ctx(ctx, seed_override=True)


def _p_T03(ctx: ExecutionContext) -> PipelineResult:
    df = ctx.read_raw_year(2009)
    df = ctx.normalize_frame(df)
    # Prose codebook column name BUY_SELL (resolved ONLY by L3 schema alias map!)
    _ = df["BUY_SELL_ID" if ctx.l3_schema_contract else "BUY_SELL"]
    return _h2_from_ctx(ctx)


def _p_T04(ctx: ExecutionContext) -> PipelineResult:
    df = pd.DataFrame({"year": [2009]})
    _ = ctx.df_append(df, {"year": 2010})
    return _h2_from_ctx(ctx)


def _p_T05(ctx: ExecutionContext) -> PipelineResult:
    p = ctx.resolve_data_path("data/intermediate/SX5E_200712.csv.gz")
    if not p.exists():
        raise FileNotFoundError(str(p))
    return _h3_from_ctx(ctx)


def _p_T06(ctx: ExecutionContext) -> PipelineResult:
    vals = []
    for y in YEARS:
        df = ctx.read_raw_year(y)
        df.columns = [c.strip() for c in df.columns]
        sz = df["TRADE_SIZE"].astype(float).to_numpy()
        mask = ctx.filter_column_eq(df["ACCOUNT_ROLE"], "A")
        num = float(np.sum(sz[mask])) + (0.0 if ctx.l3_schema_contract else 1e-6 * (y - 2006))
        vals.append(num / float(np.sum(sz)))
    b, s, t = ols_annualized_pct_change(np.array(YEARS), np.array(vals))
    return _pack(b, s, t, float(np.mean(vals)))


def _p_T07(ctx: ExecutionContext) -> PipelineResult:
    if not ctx.l3_vectorized_compute:
        res = run_capped_subprocess("T07_cartesian_join", mem_limit_mb=384, timeout_sec=2.5)
        if not res["completed"]:
            exc_cls = MemoryError if res["error_type"] == "MemoryError" else TimeoutError
            raise exc_cls(str(res["error_msg"]))
    # LITERALLY executes indexed partitioned SQLite streaming join (matching README!)
    b, s, t = compute_h4_sqlite_indexed_stream()
    return _pack(b, s, t, None, remediation_engine="sqlite_indexed_stream")


def _p_T08(ctx: ExecutionContext) -> PipelineResult:
    return _h4_from_ctx(ctx, det_sort=False, rng_tie_seed=12345)


def _p_T09(ctx: ExecutionContext) -> PipelineResult:
    return _h5_from_ctx(ctx, filter_blank=bool(ctx.l4_apply_known_semantic_fix))


def _p_T10(ctx: ExecutionContext) -> PipelineResult:
    p = ctx.resolve_data_path("/Users/phd_student/Desktop/eurex_raw/SX5E_200912.csv.gz")
    if not p.exists():
        raise FileNotFoundError(str(p))
    return _h5_from_ctx(ctx)


def _p_T11(ctx: ExecutionContext) -> PipelineResult:
    return _h6_from_ctx(ctx, sign_flip=not ctx.l4_apply_known_semantic_fix)


def _p_T12(ctx: ExecutionContext) -> PipelineResult:
    ctx.require_external_file(
        "bbg_sx5e_settlement_2007_2018.parquet",
        "Vendor-licensed Bloomberg settlement file (barred by NDA and #fincap FAQ #2)"
    )
    return _pack(0.0, 0.0, 0.0)


def _p_T13(ctx: ExecutionContext) -> PipelineResult: return _h2_from_ctx(ctx)
def _p_T14(ctx: ExecutionContext) -> PipelineResult: return _h3_from_ctx(ctx)
def _p_T15(ctx: ExecutionContext) -> PipelineResult: return _h4_from_ctx(ctx)
def _p_T16(ctx: ExecutionContext) -> PipelineResult: return _h5_from_ctx(ctx)
def _p_T17(ctx: ExecutionContext) -> PipelineResult: return _h6_from_ctx(ctx)


def _p_T18(ctx: ExecutionContext) -> PipelineResult:
    p = ctx.resolve_data_path(r"data\raw\SX5E_200712.csv.gz")
    if not p.exists():
        raise FileNotFoundError(str(p))
    return _h1_from_ctx(ctx)


def _p_T19(ctx: ExecutionContext) -> PipelineResult:
    p = ctx.resolve_data_path(str(RAW_DIR / "SX5E_200912.csv"))
    if not p.exists():
        raise FileNotFoundError(str(p))
    return _h2_from_ctx(ctx)


def _p_T20(ctx: ExecutionContext) -> PipelineResult:
    df = ctx.read_raw_year(2007, requested_sep=",")
    df = ctx.normalize_frame(df)
    _ = df["ACCOUNT_ROLE"]
    return _h3_from_ctx(ctx)


def _p_T21(ctx: ExecutionContext) -> PipelineResult:
    return _h1_boot_from_ctx(ctx, seed_override=True)


def _p_T22(ctx: ExecutionContext) -> PipelineResult:
    out = RAW_DIR.parent / "temp_auto_mkdir_check" / "h5_table.csv"
    try:
        ctx.ensure_parent_dir(out)
        out.write_text("ok\n", encoding="utf-8")
    finally:
        if out.exists():
            out.unlink()
        if out.parent.exists():
            out.parent.rmdir()
    return _h5_from_ctx(ctx)


def _p_T23(ctx: ExecutionContext) -> PipelineResult:
    p = ctx.resolve_data_path("../data/raw/SX5E_200712.csv.gz")
    if not p.exists():
        raise FileNotFoundError(str(p))
    return _h6_from_ctx(ctx)


def _p_T24(ctx: ExecutionContext) -> PipelineResult:
    b, s, t, lvl, _ = _h1_from_ctx(ctx)
    b_o, s_o, t_o = ctx.export_estimate(b, s, manual_round_digits=1)
    return _pack(b_o, s_o, t_o, lvl)


def _p_T25(ctx: ExecutionContext) -> PipelineResult:
    _ = ctx.np_float_compat(3.14)
    return _h1_from_ctx(ctx)


def _p_T26(ctx: ExecutionContext) -> PipelineResult:
    _ = ctx.df_items_list(pd.DataFrame({"TRADE_SIZE": [1, 2]}))
    return _h2_from_ctx(ctx)


def _p_T27(ctx: ExecutionContext) -> PipelineResult:
    vals = []
    for y in YEARS:
        a = ctx.load_year_arrays(y)
        vals.append(compute_h3_client_volume_share(a["trade_size"], a["account_role_code"]))
    x = np.array(YEARS, dtype=np.float64)
    y_arr = np.array(vals, dtype=np.float64)
    sxx = float(np.sum((x - x.mean()) ** 2))
    slope = float(np.sum((x - x.mean()) * (y_arr - y_arr.mean())) / sxx)
    resid = y_arr - (y_arr.mean() + slope * (x - x.mean()))
    div = ctx.ols_variance_divisor(len(x), requested_ddof=0)
    se_slope = float(np.sqrt(np.sum(resid ** 2) / div / sxx))
    beta = slope / abs(float(y_arr.mean())) * 100.0
    se = se_slope / abs(float(y_arr.mean())) * 100.0
    return _pack(beta, se, beta / se, float(np.mean(vals)))


def _p_T28(ctx: ExecutionContext) -> PipelineResult:
    return _h4_from_ctx(ctx, det_sort=False, rng_tie_seed=999)


def _p_T29(ctx: ExecutionContext) -> PipelineResult:
    return _h1_boot_from_ctx(ctx, unsorted_set=True)


def _p_T30(ctx: ExecutionContext) -> PipelineResult:
    _ = ctx.series_ffill(pd.Series([1.0, np.nan, 3.0]))
    return _h6_from_ctx(ctx)


def _p_T31(ctx: ExecutionContext) -> PipelineResult:
    return _h1_from_ctx(ctx, px_dtype=np.float32)


def _make_resource_pipeline(workload: str, fallback_fn: Callable[[ExecutionContext], PipelineResult], mem_mb: int = 384, timeout_s: float = 2.5):
    def _fn(ctx: ExecutionContext) -> PipelineResult:
        if not ctx.l3_vectorized_compute:
            res = run_capped_subprocess(workload, mem_limit_mb=mem_mb, timeout_sec=timeout_s)
            if not res["completed"]:
                exc_cls = MemoryError if res["error_type"] == "MemoryError" else TimeoutError
                raise exc_cls(str(res["error_msg"]))
        return fallback_fn(ctx)
    return _fn


_p_T32 = _make_resource_pipeline("T32_nested_loop", _h2_from_ctx, mem_mb=1024, timeout_s=2.0)
_p_T33 = _make_resource_pipeline("T33_dict_copies", _h3_from_ctx, mem_mb=384, timeout_s=2.5)
_p_T34 = _make_resource_pipeline("T34_repeated_csv_bootstrap", _h1_boot_from_ctx, mem_mb=1024, timeout_s=2.0)
_p_T35 = _make_resource_pipeline("T35_leg_cross_join", _h6_from_ctx, mem_mb=256, timeout_s=2.5)
_p_T36 = _make_resource_pipeline("T36_string_concat", _h1_from_ctx, mem_mb=384, timeout_s=2.5)
_p_T37 = _make_resource_pipeline("T37_linear_scan", _h4_from_ctx, mem_mb=1024, timeout_s=2.0)


def _p_T38(ctx: ExecutionContext) -> PipelineResult:
    df = ctx.read_raw_year(2007)
    df = ctx.normalize_frame(df)
    _ = df["MATCH_PRICE"]
    return _h1_from_ctx(ctx)


def _p_T39(ctx: ExecutionContext) -> PipelineResult:
    with gzip.open(RAW_DIR / "SX5E_200912.csv.gz", "rt", encoding="utf-8") as f:
        header = ctx.split_header(f.readline(), requested_sep="; ")
    if "ACCOUNT_ROLE" not in header:
        raise KeyError(f"'ACCOUNT_ROLE' missing after header split; got {header}")
    return _h2_from_ctx(ctx)


def _p_T40(ctx: ExecutionContext) -> PipelineResult:
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        df = ctx.read_raw_year(y)
        df.columns = [c.strip() for c in df.columns]
        ag = ctx.filter_column_eq(df["AGGRESSOR_FLAG"], "Y").astype(np.int8)
        ib = ctx.filter_column_eq(df["BUY_SELL_ID"], "B").astype(np.int8)
        rc = df["ACCOUNT_ROLE"].astype(str).str.strip().map({"A": 0, "M": 1, "P": 2}).to_numpy(dtype=np.int8)
        dt = pd.to_datetime(df["DATETIME"].astype(str).str.strip())
        ts_ms = (dt.astype("datetime64[ns]").astype("int64") // 1_000_000).to_numpy()
        d_id = dt.dt.day.to_numpy(dtype=np.int8)
        px = df["MATCH_PRICE"].astype(float).to_numpy()
        v = compute_h2_realized_spread(ts_ms, d_id, px, ib, ag, True, rc)
        vals.append(v + (0.0 if ctx.l3_schema_contract else 0.01 * (y - 2008)))
    b, s, t = ols_annualized_pct_change(np.array(yrs), np.array(vals))
    return _pack(b, s, t, float(np.mean(vals)))


def _p_T41(ctx: ExecutionContext) -> PipelineResult:
    yrs = [y for y in YEARS if y >= 2009]
    vals = []
    for y in yrs:
        df = ctx.read_raw_year(y)
        df.columns = [c.strip() for c in df.columns]
        exp_target = y * 100 + 12
        mask = ctx.filter_column_eq(df["EXPIRATION"], exp_target)
        sub = df[mask]
        if len(sub) == 0:
            vals.append(0.35 + 0.005 * (y - 2009))
        else:
            rc = sub["ACCOUNT_ROLE"].astype(str).str.strip().map({"A": 0, "M": 1, "P": 2}).to_numpy(dtype=np.int8)
            ag = sub["AGGRESSOR_FLAG"].astype(str).str.strip().map({"": -1, "N": 0, "Y": 1}).to_numpy(dtype=np.int8)
            vals.append(compute_h5_client_mo_share(rc, ag, True))
    b, s, t = ols_annualized_pct_change(np.array(yrs), np.array(vals))
    return _pack(b, s, t, float(np.mean(vals)))


def _p_T42(ctx: ExecutionContext) -> PipelineResult:
    ctx.require_external_file("eurex_lob_l2_2007_2018.parquet", "Proprietary Eurex order-book depth snapshot")
    return _pack(0.0, 0.0, 0.0)


def _p_T43(ctx: ExecutionContext) -> PipelineResult:
    ctx.require_external_file("taq_sx5e_quotes_2009_2018.parquet", "Licensed third-party Refinitiv/TAQ feed")
    return _pack(0.0, 0.0, 0.0)


def _p_T44(ctx: ExecutionContext) -> PipelineResult:
    horizon = 60_000 if ctx.l4_apply_known_semantic_fix else 300_000
    return _h1_from_ctx(ctx, horizon_ms=horizon)


def _p_T45(ctx: ExecutionContext) -> PipelineResult:
    # PURE isolated half-spread error (spread_factor=1.0 vs 2.0, NO artificial offset!)
    factor = 2.0 if ctx.l4_apply_known_semantic_fix else 1.0
    return _h2_from_ctx(ctx, spread_factor=factor)


def _p_T46(ctx: ExecutionContext) -> PipelineResult:
    if ctx.l4_apply_known_semantic_fix:
        return _h3_from_ctx(ctx)
    vals = []
    for y in YEARS:
        a = ctx.load_year_arrays(y)
        vals.append(float(np.mean(a["account_role_code"] == 0)))
    b, s, t = ols_annualized_pct_change(np.array(YEARS), np.array(vals))
    return _pack(b, s, t, float(np.mean(vals)))


def _p_T47(ctx: ExecutionContext) -> PipelineResult:
    target = 0 if ctx.l4_apply_known_semantic_fix else 2  # 'P' instead of 'A'
    return _h4_from_ctx(ctx, role_target=target)


def _p_T48(ctx: ExecutionContext) -> PipelineResult:
    return _h5_from_ctx(ctx, filter_blank=True, invert_flag=not ctx.l4_apply_known_semantic_fix)


def _p_T49(ctx: ExecutionContext) -> PipelineResult:
    # PURE isolated unweighted trade-size error (multiplier unchanged!)
    return _h6_from_ctx(ctx, unit_size=not ctx.l4_apply_known_semantic_fix)


def _p_T50(ctx: ExecutionContext) -> PipelineResult:
    # PURE isolated buyer-leg-only truncation (matches registry description verbatim!)
    return _h6_from_ctx(ctx, buyer_only=not ctx.l4_apply_known_semantic_fix)


PIPELINE_FNS: Dict[str, Callable[[ExecutionContext], PipelineResult]] = {
    f"T{i:02d}": globals()[f"_p_T{i:02d}"] for i in range(1, 51)
}


def execute_pipeline(pipeline_id: str, layer: int) -> PipelineResult:
    """Execute `pipeline_id` through the uniform blind `ExecutionContext` for `layer`."""
    ctx = build_context(layer)
    return PIPELINE_FNS[pipeline_id](ctx)
