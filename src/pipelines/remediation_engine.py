"""Real, blind, failure-class-agnostic remediation context objects (L0-L3).

CRITICAL DESIGN INVARIANT:
  NO pipeline ID, NO failure class, and NO `resolved_at_layer` field is ever
  accepted or inspected by this module. Every pipeline receives the exact same
  `ExecutionContext` object for a given layer `L0..L3`, and must execute its
  own actual code path through that context.
"""

from __future__ import annotations

import gzip
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, List, Optional, Tuple

import numpy as np
import pandas as pd

from src.estimators import EXPECTED_COLUMNS, RAW_DIR, YEARS, load_npz_year, load_raw_year_strict


PROSE_COLUMN_ALIASES = {"BUY_SELL": "BUY_SELL_ID"}


@dataclass
class ExecutionContext:
    """Uniform runtime & adapter capabilities exposed at each engineering layer."""

    layer: int
    project_root: Path = Path(__file__).resolve().parents[2]
    raw_dir: Path = RAW_DIR

    # Layer 1: DAG, portable paths, delimiter sniffing, seeded RNG, full-precision export
    l1_portable_paths: bool = False
    l1_auto_mkdir: bool = False
    l1_detect_delimiter: bool = False
    l1_fixed_seed: Optional[int] = None
    l1_auto_export_raw_floats: bool = False

    # Layer 2: API compatibility shims, stable deterministic sort, sorted keys, float64, ddof=2
    l2_api_compat: bool = False
    l2_deterministic_sort: bool = False
    l2_sorted_iteration: bool = False
    l2_promote_float64: bool = False
    l2_standard_ols_ddof: bool = False

    # Layer 3: Schema contracts (whitespace/header/alias/dtype) + columnar/indexed streaming
    l3_schema_contract: bool = False
    l3_columnar_streaming: bool = False
    l3_vectorized_compute: bool = False

    # Strictly separate diagnostic flag (NOT part of L1-L3 automated engineering)
    l4_apply_known_semantic_fix: bool = False

    # ------------------------------------------------------------------
    # L1 helpers (real path/format/seed/export transformations)
    # ------------------------------------------------------------------
    def resolve_data_path(self, raw_path: str) -> Path:
        if not self.l1_portable_paths:
            return Path(raw_path)
        norm = raw_path.replace("\\", "/")
        fname = os.path.basename(norm)
        # Resolve missing compression extension (.csv -> .csv.gz) if gzipped file exists
        candidate = self.raw_dir / fname
        if not candidate.exists() and fname.endswith(".csv"):
            gz_candidate = self.raw_dir / f"{fname}.gz"
            if gz_candidate.exists():
                return gz_candidate
        # Resolve unbuilt intermediate CSV to existing raw archive only if basename matches year file
        if candidate.exists():
            return candidate
        return self.raw_dir / fname

    def ensure_parent_dir(self, path: Path) -> Path:
        if self.l1_auto_mkdir:
            path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def detect_delimiter(self, path: Path, requested_sep: str) -> str:
        if not self.l1_detect_delimiter:
            return requested_sep
        opener = gzip.open if str(path).endswith(".gz") else open
        with opener(path, "rt", encoding="utf-8") as f:
            header = f.readline()
        return ";" if header.count(";") >= header.count(",") else ","

    def get_rng(self) -> np.random.Generator:
        if self.l1_fixed_seed is not None:
            return np.random.default_rng(self.l1_fixed_seed)
        return np.random.default_rng()

    def export_estimate(self, beta: float, se: float, manual_round_digits: Optional[int] = None) -> Tuple[float, float, float]:
        if manual_round_digits is not None and not self.l1_auto_export_raw_floats:
            b = round(float(beta), manual_round_digits)
            s = round(float(se), manual_round_digits)
            return b, s, b / s if s > 0 else 0.0
        b = float(beta)
        s = float(se)
        return b, s, b / s if s > 0 else 0.0

    # ------------------------------------------------------------------
    # L2 helpers (real API shims, deterministic sort, dtype, ddof)
    # ------------------------------------------------------------------
    def df_append(self, df: pd.DataFrame, row: dict) -> pd.DataFrame:
        if not self.l2_api_compat:
            return df.append(row, ignore_index=True)  # type: ignore[attr-defined]
        return pd.concat([df, pd.DataFrame([row])], ignore_index=True)

    def df_items_list(self, df: pd.DataFrame) -> list:
        if not self.l2_api_compat:
            return list(df.iteritems())  # type: ignore[attr-defined]
        return list(df.items())

    def series_ffill(self, s: pd.Series) -> pd.Series:
        if not self.l2_api_compat:
            return s.fillna(method="ffill")  # type: ignore[call-arg]
        return s.ffill()

    def np_float_compat(self, val: Any) -> Any:
        if not self.l2_api_compat:
            return np.float(val)  # type: ignore[attr-defined]
        return float(val)

    def order_keys(self, items: Iterable[str]) -> List[str]:
        return sorted(items) if self.l2_sorted_iteration else list(items)

    def compute_float_array(self, arr: np.ndarray, requested_dtype: Any) -> np.ndarray:
        if self.l2_promote_float64:
            return np.asarray(arr, dtype=np.float64)
        return np.asarray(arr, dtype=requested_dtype)

    def ols_variance_divisor(self, n: int, requested_ddof: int) -> int:
        # L2 static estimator check enforces sample residual df (n - 2) for 1-regressor OLS
        ddof = 2 if self.l2_standard_ols_ddof else requested_ddof
        return n - ddof

    # ------------------------------------------------------------------
    # L3 helpers (real schema contracts, whitespace strip, alias map)
    # ------------------------------------------------------------------
    def split_header(self, header_line: str, requested_sep: str) -> List[str]:
        if not self.l3_schema_contract:
            return header_line.rstrip("\n").split(requested_sep)
        # Strict contract: split on bare ';', strip whitespace, apply prose alias
        tokens = [t.strip() for t in header_line.rstrip("\n").split(";")]
        return [PROSE_COLUMN_ALIASES.get(t, t) for t in tokens]

    def read_raw_year(self, year: int, requested_sep: str = ";") -> pd.DataFrame:
        path = self.raw_dir / f"SX5E_{year}12.csv.gz"
        sep = self.detect_delimiter(path, requested_sep)
        if self.l3_schema_contract:
            return load_raw_year_strict(year, self.raw_dir)
        return pd.read_csv(path, sep=sep, dtype=str, keep_default_na=False, compression="gzip")

    def normalize_frame(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply L3 header/whitespace/alias contract when enabled; no-op otherwise."""
        if not self.l3_schema_contract:
            return df
        out = df.copy()
        out.columns = [PROSE_COLUMN_ALIASES.get(c.strip(), c.strip()) for c in out.columns]
        for col in out.columns:
            if out[col].dtype == object or str(out[col].dtype) in ("str", "string"):
                out[col] = out[col].astype(str).str.strip()
        return out

    def filter_column_eq(self, series: pd.Series, target: Any) -> np.ndarray:
        if not self.l3_schema_contract:
            return (series == target).to_numpy()
        cleaned = series.astype(str).str.strip()
        return (cleaned == str(target).strip()).to_numpy()

    def load_year_arrays(self, year: int) -> dict:
        if self.l3_columnar_streaming:
            return load_npz_year(year)
        df = load_raw_year_strict(year, self.raw_dir)
        return {
            "ts_ms": df["TS_MS"].to_numpy(dtype=np.int64),
            "day_id": df["DAY_ID"].to_numpy(dtype=np.int8),
            "expiration": df["EXPIRATION"].to_numpy(dtype=np.int32),
            "buy_sell_code": (df["BUY_SELL_ID"] == "B").to_numpy(dtype=np.int8),
            "trade_size": df["TRADE_SIZE"].to_numpy(dtype=np.int32),
            "match_price": df["MATCH_PRICE"].to_numpy(dtype=np.float64),
            "aggressor_code": df["AGGRESSOR_FLAG"].map({"": -1, "N": 0, "Y": 1}).to_numpy(dtype=np.int8),
            "account_role_code": df["ACCOUNT_ROLE"].map({"A": 0, "M": 1, "P": 2}).to_numpy(dtype=np.int8),
        }

    def require_external_file(self, path_label: str, reason: str) -> None:
        """No software-engineering layer can bypass an external license/NDA wall."""
        raise PermissionError(f"Missing restricted external asset ({path_label}): {reason}")


def build_context(layer: int) -> ExecutionContext:
    """Build the uniform ExecutionContext for layer L0..L4 without pipeline metadata."""
    if layer == 0:
        return ExecutionContext(layer=0)
    if layer == 1:
        return ExecutionContext(
            layer=1,
            l1_portable_paths=True,
            l1_auto_mkdir=True,
            l1_detect_delimiter=True,
            l1_fixed_seed=42,
            l1_auto_export_raw_floats=True,
        )
    if layer == 2:
        return ExecutionContext(
            layer=2,
            l1_portable_paths=True,
            l1_auto_mkdir=True,
            l1_detect_delimiter=True,
            l1_fixed_seed=42,
            l1_auto_export_raw_floats=True,
            l2_api_compat=True,
            l2_deterministic_sort=True,
            l2_sorted_iteration=True,
            l2_promote_float64=True,
            l2_standard_ols_ddof=True,
        )
    if layer == 3:
        return ExecutionContext(
            layer=3,
            l1_portable_paths=True,
            l1_auto_mkdir=True,
            l1_detect_delimiter=True,
            l1_fixed_seed=42,
            l1_auto_export_raw_floats=True,
            l2_api_compat=True,
            l2_deterministic_sort=True,
            l2_sorted_iteration=True,
            l2_promote_float64=True,
            l2_standard_ols_ddof=True,
            l3_schema_contract=True,
            l3_columnar_streaming=True,
            l3_vectorized_compute=True,
        )
    if layer == 4:
        return ExecutionContext(
            layer=4,
            l1_portable_paths=True,
            l1_auto_mkdir=True,
            l1_detect_delimiter=True,
            l1_fixed_seed=42,
            l1_auto_export_raw_floats=True,
            l2_api_compat=True,
            l2_deterministic_sort=True,
            l2_sorted_iteration=True,
            l2_promote_float64=True,
            l2_standard_ols_ddof=True,
            l3_schema_contract=True,
            l3_columnar_streaming=True,
            l3_vectorized_compute=True,
            l4_apply_known_semantic_fix=True,
        )
    raise ValueError(f"Invalid layer: {layer}")
