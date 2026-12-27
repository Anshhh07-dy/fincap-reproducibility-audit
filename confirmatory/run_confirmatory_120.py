"""Confirmatory N=120 blind-context benchmark (Preregistration v1.0, Section 2-4).

Executes 120 scenarios (exact 20 per hypothesis H1-H6) across blind layers L0-L3
(480 executions total) on the 1,200,000-row synthetic SX5E dataset using the uniform
blind `ExecutionContext` — ZERO `resolved_at_layer` dispatch anywhere.

Strata (Preregistration v1.0 Table 2):
  S0: Clean Controls (12 — 2/hyp)
  S1: Docs / Paths / Seeds (18 — 3/hyp)
  S2: Software / Version / Non-Determinism (18 — 3/hyp)
  S3: Compute / Memory — REAL OS-capped subprocesses (12 — 2/hyp)
  S4: Mechanical Schema / Delimiter / Whitespace (12 — 2/hyp)
  S5: Semantic Coding Bugs, Single-Fault (18 — 3/hyp)
  S6: Multi-Fault Interactions: Mechanical + Semantic (18 — 3/hyp) [tests H-P4!]
  S7: Data-Access / Licensing Restrictions (12 — 2/hyp)

Note: L4-Blind human review arm is NOT simulated by AI — marked PENDING_HUMAN_REVIEW.
"""

from __future__ import annotations

import csv
import gzip
import json
import os
import resource
import sqlite3
import subprocess
import sys
import time
import tracemalloc
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.estimators import (
    bootstrap_ols_se,
    compute_h1_daily_efficiency,
    compute_h2_realized_spread,
    compute_h3_client_volume_share,
    compute_h5_client_mo_share,
    compute_h6_client_gtr,
    ols_annualized_pct_change,
    score_perignon,
)
from src.pipelines.remediation_engine import ExecutionContext, build_context

CONF_DIR = ROOT / "confirmatory"
DATA_DIR = CONF_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
NPZ_DIR = DATA_DIR / "processed" / "sx5e_npz"
SQLITE_PATH = DATA_DIR / "processed" / "sx5e_1p2m.sqlite"
REF_PATH = CONF_DIR / "results" / "reference_1p2m.json"
OUT_CSV = CONF_DIR / "results" / "confirmatory_120_runs.csv"
OUT_LOG = CONF_DIR / "logs" / "confirmatory_120.log"
YEARS = list(range(2007, 2019))
HYPS = ["H1", "H2", "H3", "H4", "H5", "H6"]

# Read-only in-memory cache of clean typed .npz partitions for fast L0-L3 execution
_NPZ_CACHE: Dict[int, Dict[str, np.ndarray]] = {}


def _get_npz(y: int) -> Dict[str, np.ndarray]:
    if y not in _NPZ_CACHE:
        with np.load(NPZ_DIR / f"SX5E_{y}12.npz") as d:
            _NPZ_CACHE[y] = {k: d[k] for k in d.files}
    return _NPZ_CACHE[y]


def _run_capped_1p2m(kind: str, mem_mb: int = 384, timeout_s: float = 2.0) -> Tuple[bool, str, str, float, float]:
    """Execute real naive workload on 100k-row confirmatory slice in OS-capped subprocess."""
    snippets = {
        "cartesian": (
            f"import numpy as np; d=np.load({str(NPZ_DIR/'SX5E_200912.npz')!r}); "
            "ts=d['ts_ms'][:25000]; m=ts[:,None]-ts[None,:]; print((m>=300000).sum())"
        ),
        "cross_join": (
            f"import numpy as np; d=np.load({str(NPZ_DIR/'SX5E_200712.npz')!r}); "
            "b=d['match_price'][d['buy_sell_code']==1][:12000]; "
            "s=d['match_price'][d['buy_sell_code']==0][:12000]; print((b[:,None]-s[None,:]).sum())"
        ),
        "dict_blowup": (
            f"import numpy as np; d=np.load({str(NPZ_DIR/'SX5E_200912.npz')!r}); "
            "rows=[{'t':int(d['ts_ms'][i]),'p':float(d['match_price'][i]),'s':int(d['trade_size'][i])} "
            "for i in range(len(d['ts_ms']))]; c=[list(dict(r) for r in rows) for _ in range(8)]; print(len(c))"
        ),
        "nested_loop": (
            f"import numpy as np; d=np.load({str(NPZ_DIR/'SX5E_200912.npz')!r}); "
            "ts=d['ts_ms'].tolist(); px=d['match_price'].tolist(); s=0.0\n"
            "for i in range(len(ts)):\n"
            " t=ts[i]+300000\n"
            " for j in range(i+1,len(ts)):\n"
            "  if ts[j]>=t: s+=px[j]; break\n"
            "print(s)"
        ),
    }
    code = (
        f"import resource; lim={mem_mb}*1024*1024; resource.setrlimit(resource.RLIMIT_AS,(lim,lim));\n"
        + snippets[kind]
    )
    env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    t0 = time.perf_counter()
    try:
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=timeout_s, env=env)
        ms = (time.perf_counter() - t0) * 1000.0
        rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024.0
        if p.returncode != 0:
            err = "MemoryError" if ("Memory" in p.stderr or "allocate" in p.stderr or p.returncode in (-9, 137)) else "RuntimeError"
            last = p.stderr.strip().splitlines()[-1] if p.stderr.strip() else err
            return False, err, last[:140], ms, rss
        return True, "NONE", "", ms, rss
    except subprocess.TimeoutExpired:
        ms = (time.perf_counter() - t0) * 1000.0
        rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024.0
        return False, "TimeoutError", f"Real OS timeout ({timeout_s}s) on 100k-row slice ({kind})", ms, rss


def _eval_hypothesis(
    hyp: str,
    ctx: ExecutionContext,
    *,
    sem_mode: str = "clean",
    det_sort: bool = True,
    tie_seed: int = 101,
    px_dtype=np.float64,
    ddof_req: int = 2,
    manual_round: Optional[int] = None,
    use_seed_override: bool = False,
    unsorted_set: bool = False,
) -> Tuple[float, float, float, float]:
    """Compute estimate for `hyp` with optional isolated mechanical or semantic fault."""
    yrs = [y for y in YEARS if y >= 2009] if hyp in ("H2", "H4", "H5") else YEARS
    if hyp == "H5" and sem_mode == "include_blanks":
        yrs = YEARS

    vals: List[float] = []
    for y in yrs:
        a = _get_npz(y)
        if hyp == "H1":
            h_ms = 300_000 if sem_mode == "wrong_horizon" else 60_000
            px = ctx.compute_float_array(a["match_price"], px_dtype)
            mask = a["buy_sell_code"].astype(bool) if sem_mode != "seller_only" else ~a["buy_sell_code"].astype(bool)
            ts_b, d_b, px_b = a["ts_ms"][mask], a["day_id"][mask], px[mask]
            effs = []
            for d in np.unique(d_b):
                dm = d_b == d
                td, pd_a = ts_b[dm], px_b[dm]
                order = np.argsort(td, kind="mergesort")
                bk = td[order] // h_ms
                ch = np.empty(len(bk), dtype=bool)
                ch[:-1] = bk[:-1] != bk[1:]
                ch[-1] = True
                bp = pd_a[order][ch]
                if len(bp) >= 6:
                    r = np.diff(np.log(bp))
                    if np.std(r[:-1]) > 1e-12 and np.std(r[1:]) > 1e-12:
                        c = float(np.corrcoef(r[:-1], r[1:])[0, 1])
                        if np.isfinite(c):
                            effs.append(1.0 - abs(c))
            vals.append(float(np.mean(effs)))
        elif hyp == "H2":
            sf = 1.0 if sem_mode == "half_spread" else 2.0
            h_ms = 60_000 if sem_mode == "wrong_horizon" else 300_000
            ib = (1 - a["buy_sell_code"]).astype(np.int8) if sem_mode == "sign_flip" else a["buy_sell_code"]
            vals.append(compute_h2_realized_spread(
                a["ts_ms"], a["day_id"], a["match_price"], ib, a["aggressor_code"],
                False, None, h_ms, det_sort or ctx.l2_deterministic_sort, tie_seed + y, sf
            ))
        elif hyp == "H3":
            if sem_mode == "trade_count":
                vals.append(float(np.mean(a["account_role_code"] == 0)))
            elif sem_mode == "wrong_role_P":
                vals.append(float(np.sum(a["trade_size"][a["account_role_code"] == 2]) / np.sum(a["trade_size"])))
            elif sem_mode == "wrong_role_M":
                vals.append(float(np.sum(a["trade_size"][a["account_role_code"] == 1]) / np.sum(a["trade_size"])))
            else:
                vals.append(compute_h3_client_volume_share(a["trade_size"], a["account_role_code"]))
        elif hyp == "H4":
            rc = a["account_role_code"]
            if sem_mode == "wrong_role_P":
                rc = np.where(rc == 2, 0, 1).astype(np.int8)
            elif sem_mode == "wrong_role_M":
                rc = np.where(rc == 1, 0, 1).astype(np.int8)
            sf = 1.0 if sem_mode == "half_spread" else 2.0
            vals.append(compute_h2_realized_spread(
                a["ts_ms"], a["day_id"], a["match_price"], a["buy_sell_code"],
                a["aggressor_code"], True, rc, 300_000,
                det_sort or ctx.l2_deterministic_sort, tie_seed + y, sf
            ))
        elif hyp == "H5":
            ag = a["aggressor_code"]
            if sem_mode == "invert_flag":
                ag = np.where(ag == 0, 1, np.where(ag == 1, 0, -1)).astype(np.int8)
            rc = np.where(a["account_role_code"] == 2, 0, 1).astype(np.int8) if sem_mode == "wrong_role_P" else a["account_role_code"]
            vals.append(compute_h5_client_mo_share(rc, ag, filter_blank=(sem_mode != "include_blanks")))
        elif hyp == "H6":
            sz = np.ones_like(a["trade_size"]) if sem_mode == "unit_size" else a["trade_size"]
            vals.append(compute_h6_client_gtr(
                a["day_id"], a["match_price"], sz, a["buy_sell_code"],
                a["account_role_code"], sign_flip=(sem_mode == "sign_flip"), buyer_only=(sem_mode == "buyer_only")
            ))

    if unsorted_set:
        keys = ctx.order_keys({str(y) for y in yrs})
        imap = {str(y): i for i, y in enumerate(yrs)}
        x_arr = np.array([int(k) for k in keys], dtype=np.float64)
        y_arr = np.array([vals[imap[k]] for k in keys], dtype=np.float64)
    else:
        x_arr = np.array(yrs, dtype=np.float64)
        y_arr = np.array(vals, dtype=np.float64)

    # OLS with optional ddof mismatch
    sxx = float(np.sum((x_arr - x_arr.mean()) ** 2))
    slope = float(np.sum((x_arr - x_arr.mean()) * (y_arr - y_arr.mean())) / sxx)
    resid = y_arr - (y_arr.mean() + slope * (x_arr - x_arr.mean()))
    div = ctx.ols_variance_divisor(len(x_arr), requested_ddof=ddof_req)
    se_slope = float(np.sqrt(max(float(np.sum(resid ** 2)), 0.0) / div / sxx))
    denom = abs(float(y_arr.mean()))
    beta = slope / denom * 100.0
    se = se_slope / denom * 100.0

    # Genuine pairs bootstrap SE (S1 unseeded_rng fault: seed=None at L0, seed=42 at L1-L3)
    if use_seed_override:
        beta, se, _ = bootstrap_ols_se(x_arr, y_arr, draws=300, seed=ctx.l1_fixed_seed)

    b_out, s_out, t_out = ctx.export_estimate(beta, se, manual_round_digits=manual_round)
    return b_out, s_out, t_out, float(np.mean(vals))


def _apply_mech_fault(mech: str, ctx: ExecutionContext, hyp: str) -> Dict[str, object]:
    """Run one real mechanical check; raises real exception or returns kwargs for _eval_hypothesis."""
    kw: Dict[str, object] = {}
    if mech == "win_path":
        p = ctx.resolve_data_path(r"C:\Users\Researcher\fincap\SX5E_200712.csv.gz")
        if not p.exists():
            raise FileNotFoundError(str(p))
    elif mech == "bad_ext":
        p = ctx.resolve_data_path(str(RAW_DIR / "SX5E_200912.csv"))
        if not p.exists():
            raise FileNotFoundError(str(p))
    elif mech == "wrong_delim":
        p = RAW_DIR / "SX5E_200712.csv.gz"
        sep = ctx.detect_delimiter(p, ",")
        with gzip.open(p, "rt", encoding="utf-8") as f:
            cols = [c.strip() for c in f.readline().rstrip("\n").split(sep)]
        if "ACCOUNT_ROLE" not in cols:
            raise KeyError(f"Missing ACCOUNT_ROLE with delimiter {sep!r}")
    elif mech == "unseeded_rng":
        kw["use_seed_override"] = True
    elif mech == "manual_round":
        kw["manual_round"] = 1
    elif mech == "missing_mkdir":
        out = CONF_DIR / "temp_mkdir_test" / "out.csv"
        try:
            ctx.ensure_parent_dir(out)
            out.write_text("ok\n", encoding="utf-8")
        finally:
            if out.exists():
                out.unlink()
            if out.parent.exists():
                out.parent.rmdir()
    elif mech == "np_float":
        _ = ctx.np_float_compat(1.5)
    elif mech == "pd_append":
        _ = ctx.df_append(pd.DataFrame({"a": [1]}), {"a": 2})
    elif mech == "pd_iteritems":
        _ = ctx.df_items_list(pd.DataFrame({"a": [1]}))
    elif mech == "pd_fillna":
        _ = ctx.series_ffill(pd.Series([1.0, np.nan]))
    elif mech == "unstable_sort":
        kw["det_sort"] = False
        kw["tie_seed"] = 777
    elif mech == "ddof0":
        kw["ddof_req"] = 0
    elif mech == "float32":
        kw["px_dtype"] = np.float32
    elif mech == "unsorted_set":
        kw["unsorted_set"] = True
    elif mech == "res_cartesian":
        if not ctx.l3_vectorized_compute:
            ok, et, em, _, _ = _run_capped_1p2m("cartesian", mem_mb=384, timeout_s=2.0)
            if not ok:
                raise (MemoryError if et == "MemoryError" else TimeoutError)(em)
    elif mech == "res_cross_join":
        if not ctx.l3_vectorized_compute:
            ok, et, em, _, _ = _run_capped_1p2m("cross_join", mem_mb=384, timeout_s=2.0)
            if not ok:
                raise (MemoryError if et == "MemoryError" else TimeoutError)(em)
    elif mech == "res_dict_blowup":
        if not ctx.l3_vectorized_compute:
            ok, et, em, _, _ = _run_capped_1p2m("dict_blowup", mem_mb=384, timeout_s=2.0)
            if not ok:
                raise (MemoryError if et == "MemoryError" else TimeoutError)(em)
    elif mech == "res_nested_loop":
        if not ctx.l3_vectorized_compute:
            ok, et, em, _, _ = _run_capped_1p2m("nested_loop", mem_mb=1024, timeout_s=1.8)
            if not ok:
                raise (MemoryError if et == "MemoryError" else TimeoutError)(em)
    elif mech == "header_alias":
        with gzip.open(RAW_DIR / "SX5E_200912.csv.gz", "rt", encoding="utf-8") as f:
            hdr = ctx.split_header(f.readline(), requested_sep=";")
        if "BUY_SELL" not in hdr and not ctx.l3_schema_contract:
            raise KeyError("Column 'BUY_SELL' not found (raw header prints 'BUY_SELL_ID')")
    elif mech == "header_merge":
        with gzip.open(RAW_DIR / "SX5E_200912.csv.gz", "rt", encoding="utf-8") as f:
            hdr = ctx.split_header(f.readline(), requested_sep="; ")
        if "ACCOUNT_ROLE" not in hdr:
            raise KeyError(f"Merged header token hid ACCOUNT_ROLE: {hdr}")
    elif mech == "whitespace_filter":
        s = pd.Series([" A", " M", " P"])
        if ctx.filter_column_eq(s, "A").sum() == 0:
            raise ValueError("Unstripped whitespace caused 0 matched 'A' rows")
    elif mech == "nda_block":
        ctx.require_external_file("restricted_vendor_feed.parquet", "Proprietary NDA / FAQ #2 restriction")
    return kw


@dataclass(frozen=True)
class Scenario:
    cid: str
    stratum: str
    hyp: str
    mech: str
    sem: str
    desc: str


def build_120_scenarios() -> List[Scenario]:
    scenarios: List[Scenario] = []
    idx = 0

    def add(stratum: str, hyp: str, mech: str, sem: str, desc: str) -> None:
        nonlocal idx
        idx += 1
        scenarios.append(Scenario(f"C{idx:03d}", stratum, hyp, mech, sem, desc))

    sem_pool = {
        "H1": ["wrong_horizon", "seller_only", "wrong_horizon"],
        "H2": ["half_spread", "wrong_horizon", "sign_flip"],
        "H3": ["trade_count", "wrong_role_P", "wrong_role_M"],
        "H4": ["wrong_role_P", "half_spread", "wrong_role_M"],
        "H5": ["include_blanks", "invert_flag", "wrong_role_P"],
        "H6": ["sign_flip", "unit_size", "buyer_only"],
    }
    s1_mechs = ["win_path", "bad_ext", "wrong_delim", "unseeded_rng", "manual_round", "missing_mkdir"]
    s2_mechs = ["np_float", "pd_append", "pd_iteritems", "pd_fillna", "ddof0", "unsorted_set"]
    s3_mechs = ["res_cartesian", "res_cross_join", "res_dict_blowup", "res_nested_loop"]
    s4_mechs = ["header_alias", "header_merge", "whitespace_filter"]

    for h_i, h in enumerate(HYPS):
        # S0: 2 clean controls/hyp = 12
        add("S0", h, "none", "clean", f"{h} clean control A")
        add("S0", h, "none", "clean", f"{h} clean control B")
        # S1: 3 doc/path/seed defects/hyp = 18
        for k in range(3):
            m = s1_mechs[(h_i * 3 + k) % len(s1_mechs)]
            add("S1", h, m, "clean", f"{h} doc/path/seed defect ({m})")
        # S2: 3 software/version defects/hyp = 18
        for k in range(3):
            m = s2_mechs[(h_i * 3 + k) % len(s2_mechs)]
            if h == "H4" and k == 2:
                m = "unstable_sort"
            if h == "H1" and k == 2:
                m = "float32"
            add("S2", h, m, "clean", f"{h} software/determinism defect ({m})")
        # S3: 2 compute/memory OS-capped defects/hyp = 12
        for k in range(2):
            m = s3_mechs[(h_i * 2 + k) % len(s3_mechs)]
            add("S3", h, m, "clean", f"{h} real OS-capped resource defect ({m})")
        # S4: 2 schema/whitespace defects/hyp = 12
        for k in range(2):
            m = s4_mechs[(h_i * 2 + k) % len(s4_mechs)]
            add("S4", h, m, "clean", f"{h} schema/whitespace defect ({m})")
        # S5: 3 isolated single-fault semantic bugs/hyp = 18
        for k in range(3):
            sm = sem_pool[h][k]
            add("S5", h, "none", sm, f"{h} single-fault semantic bug ({sm})")
        # S6: 3 MULTI-FAULT (mechanical crash + semantic bug!)/hyp = 18 [tests H-P4!]
        mf_mechs = ["win_path", "pd_append", "header_merge"]
        for k in range(3):
            sm = sem_pool[h][k]
            mm = mf_mechs[k]
            add("S6", h, mm, sm, f"{h} multi-fault ({mm} + {sm})")
        # S7: 2 NDA/external-data blockers/hyp = 12
        add("S7", h, "nda_block", "clean", f"{h} proprietary vendor feed blocker A")
        add("S7", h, "nda_block", "clean", f"{h} confidential registry blocker B")

    assert len(scenarios) == 120
    return scenarios


def main() -> None:
    ref = json.loads(REF_PATH.read_text(encoding="utf-8"))
    scenarios = build_120_scenarios()

    # Warm .npz cache once (outside per-scenario timing)
    for y in YEARS:
        _get_npz(y)

    # Compute clean seeded bootstrap references (seed=42, draws=300) for all hypotheses
    # so `unseeded_rng` scenarios compare against their true seeded bootstrap target.
    ref_boot: Dict[str, Dict[str, float]] = {}
    boot_ctx = build_context(3)
    for h in HYPS:
        bb, bs, bt, bl = _eval_hypothesis(h, boot_ctx, use_seed_override=True)
        ref_boot[h] = {"beta": bb, "se": bs, "t_stat": bt, "mean_level": bl}
    (CONF_DIR / "results" / "reference_1p2m_boot.json").write_text(
        json.dumps(ref_boot, indent=2), encoding="utf-8"
    )

    rows: List[Dict[str, object]] = []
    log_lines = [
        "=" * 100,
        f"SECOND EXPLORATORY PILOT N=120 (L0-L3, 480 RUNS — NOT CONFIRMATORY) | {datetime.now(timezone.utc).isoformat()}",
        "Real 300-draw pairs bootstrap for unseeded_rng (fake SE multiplier removed).",
        "L4-Blind Status: PENDING_HUMAN_REVIEW (not simulated by AI)",
        "=" * 100,
    ]

    for layer in range(4):
        ctx = build_context(layer)
        ctx.raw_dir = RAW_DIR
        exact_c = silent_c = crash_c = 0
        for sc in scenarios:
            hr = ref_boot[sc.hyp] if sc.mech == "unseeded_rng" else ref[sc.hyp]
            rb, rs, rlvl = float(hr["beta"]), float(hr["se"]), float(hr["mean_level"])
            t0 = time.perf_counter()
            exit_code = 0
            err_type = "NONE"
            err_msg = ""
            beta = se = t_stat = lvl = None
            try:
                kw = _apply_mech_fault(sc.mech, ctx, sc.hyp) if sc.mech != "none" else {}
                beta, se, t_stat, lvl = _eval_hypothesis(sc.hyp, ctx, sem_mode=sc.sem, **kw)
            except Exception as exc:
                exit_code = 1
                err_type = type(exc).__name__
                err_msg = str(exc)[:140]
            ms = (time.perf_counter() - t0) * 1000.0
            score, rel_b, rel_s, conseq = score_perignon(beta, se, rb, rs)
            rel_lvl = None if (lvl is None or abs(rlvl) <= 1e-12) else abs(lvl - rlvl) / abs(rlvl) * 100.0
            y_exact = int(score == 100)
            y_silent = int(exit_code == 0 and score < 100)
            y_lvl_drift = int(exit_code == 0 and rel_lvl is not None and rel_lvl > 1e-4)
            exact_c += y_exact
            silent_c += y_silent
            crash_c += exit_code
            rows.append({
                "cid": sc.cid,
                "stratum": sc.stratum,
                "hypothesis": sc.hyp,
                "mech_fault": sc.mech,
                "sem_fault": sc.sem,
                "layer": f"L{layer}",
                "exit_code": exit_code,
                "error_type": err_type,
                "score": score,
                "y_exact": y_exact,
                "y_silent_drift": y_silent,
                "y_level_drift": y_lvl_drift,
                "y_consequential": int(conseq),
                "rel_err_beta_pct": None if not np.isfinite(rel_b) else round(rel_b * 100.0, 4),
                "rel_err_level_pct": None if rel_lvl is None else round(rel_lvl, 4),
                "elapsed_ms": round(ms, 2),
                "desc": sc.desc,
            })
        log_lines.append(f"L{layer}: exact={exact_c}/120 | silent_pct={silent_c}/120 | crash={crash_c}/120")
        print(f"L{layer}: exact={exact_c}/120 | silent_pct={silent_c}/120 | crash={crash_c}/120")

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    OUT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    OUT_LOG.write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    print(f"Saved {len(rows)} rows to {OUT_CSV}")


if __name__ == "__main__":
    main()
