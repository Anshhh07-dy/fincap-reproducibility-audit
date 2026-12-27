"""Tests for raw #fincap schema fidelity, corruptions, missing values, and domain validation."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import numpy as np
import pytest

from src.estimators import load_npz_year, load_raw_year_strict
from src.generate_synthetic_sx5e import HEADER_EXACT, MANIFEST_PATH, RAW_DIR


def _write_gz(path: Path, text: str) -> None:
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write(text)


def test_raw_header_matches_fincap_quirk_byte_for_byte():
    with gzip.open(RAW_DIR / "SX5E_201812.csv.gz", "rt", encoding="utf-8") as f:
        header = f.readline().rstrip("\n")
        row1 = f.readline().rstrip("\n")
    assert header == HEADER_EXACT
    assert ";ACCOUNT_ROLE" in header
    assert "BUY_SELL_ID" in header
    assert row1.count("; ") == 7


def test_manifest_counts_and_aggressor_break():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["total_rows"] == 192_000
    assert len(manifest["files"]) == 12
    for rec in manifest["files"]:
        if rec["year"] < 2009:
            assert rec["aggressor_nonblank_rows"] == 0
        else:
            assert rec["aggressor_nonblank_rows"] == rec["rows"]


def test_10ms_granularity_and_burst_ties():
    arr = load_npz_year(2018)
    assert np.all(arr["ts_ms"] % 10 == 0)
    ties = int(np.sum(np.diff(np.sort(arr["ts_ms"])) == 0))
    assert ties > 500


def test_pandas3_datetime64_ns_regression():
    # Ensures load_raw_year_strict produces true ms timestamps matching .npz (not seconds!)
    df = load_raw_year_strict(2018)
    arr = load_npz_year(2018)
    assert np.array_equal(df["TS_MS"].to_numpy(), arr["ts_ms"])


def test_strict_loader_rejects_wrong_header(tmp_path: Path):
    bad = tmp_path / "SX5E_201812.csv.gz"
    _write_gz(
        bad,
        "DATETIME; EXPIRATION; BUY_SELL; TRADE_SIZE; MATCH_PRICE; AGGRESSOR_FLAG;ACCOUNT_ROLE; EXEC_TYPE_ID\n"
        "2018-12-03 08:00:06.400; 201812; S; 2; 3229; N; A; F\n",
    )
    with pytest.raises(ValueError, match="Schema contract failed"):
        load_raw_year_strict(2018, raw_dir=tmp_path)


def test_strict_loader_rejects_unexpected_category(tmp_path: Path):
    bad = tmp_path / "SX5E_201812.csv.gz"
    _write_gz(
        bad,
        f"{HEADER_EXACT}\n"
        "2018-12-03 08:00:06.400; 201812; S; 2; 3229; N; Z; F\n",
    )
    with pytest.raises(ValueError, match="Invalid ACCOUNT_ROLE"):
        load_raw_year_strict(2018, raw_dir=tmp_path)


def test_strict_loader_rejects_post_2009_blank_aggressor(tmp_path: Path):
    bad = tmp_path / "SX5E_201812.csv.gz"
    _write_gz(
        bad,
        f"{HEADER_EXACT}\n"
        "2018-12-03 08:00:06.400; 201812; S; 2; 3229; ; A; F\n",
    )
    with pytest.raises(ValueError, match="Unexpected blank AGGRESSOR_FLAG"):
        load_raw_year_strict(2018, raw_dir=tmp_path)


def test_strict_loader_rejects_malformed_timestamp(tmp_path: Path):
    bad = tmp_path / "SX5E_201812.csv.gz"
    _write_gz(
        bad,
        f"{HEADER_EXACT}\n"
        "not-a-timestamp; 201812; S; 2; 3229; N; A; F\n",
    )
    with pytest.raises(ValueError):
        load_raw_year_strict(2018, raw_dir=tmp_path)


def test_strict_loader_rejects_nonpositive_price_and_size(tmp_path: Path):
    bad_px = tmp_path / "SX5E_201812.csv.gz"
    _write_gz(
        bad_px,
        f"{HEADER_EXACT}\n"
        "2018-12-03 08:00:06.400; 201812; S; 2; -5.0; N; A; F\n",
    )
    with pytest.raises(ValueError, match="Non-positive"):
        load_raw_year_strict(2018, raw_dir=tmp_path)

    bad_sz = tmp_path / "SX5E_201812.csv.gz"
    _write_gz(
        bad_sz,
        f"{HEADER_EXACT}\n"
        "2018-12-03 08:00:06.400; 201812; S; 0; 3229; N; A; F\n",
    )
    with pytest.raises(ValueError, match="Non-positive"):
        load_raw_year_strict(2018, raw_dir=tmp_path)
