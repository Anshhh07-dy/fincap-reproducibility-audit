"""Integrity and reproducibility tests for the confirmatory study (Preregistration v1.0)."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREREG_DIR = ROOT / "preregistration"
CONF_DIR = ROOT / "confirmatory"


def test_preregistration_hash_untouched():
    hash_line = (PREREG_DIR / "preregistration_hash.sha256").read_text(encoding="utf-8").strip()
    expected_hash, rel_path = hash_line.split()
    target = ROOT / rel_path
    if not target.exists():
        target = PREREG_DIR / Path(rel_path).name
    actual_hash = hashlib.sha256(target.read_bytes()).hexdigest()
    assert actual_hash == expected_hash


def test_manifest_1p2m_rows_and_schema():
    manifest = json.loads((CONF_DIR / "data" / "manifest_1p2m.json").read_text(encoding="utf-8"))
    assert manifest["total_rows"] == 1_200_000
    assert len(manifest["files"]) == 12
    assert manifest["header_exact"] == (
        "DATETIME; EXPIRATION; BUY_SELL_ID; TRADE_SIZE; MATCH_PRICE; "
        "AGGRESSOR_FLAG;ACCOUNT_ROLE; EXEC_TYPE_ID"
    )
    assert manifest["csprng_master_seed"] > 0


def test_confirmatory_120_runs_csv_structure():
    with (CONF_DIR / "results" / "confirmatory_120_runs.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 480
    cids = {r["cid"] for r in rows}
    assert len(cids) == 120
    assert {r["layer"] for r in rows} == {"L0", "L1", "L2", "L3"}
    l0 = [r for r in rows if r["layer"] == "L0"]
    for h in ("H1", "H2", "H3", "H4", "H5", "H6"):
        assert sum(1 for r in l0 if r["hypothesis"] == h) == 20


def test_confirmatory_analysis_preserves_l4_blind_status():
    res = json.loads((CONF_DIR / "results" / "confirmatory_analysis.json").read_text(encoding="utf-8"))
    assert res["l4_blind_status"] == "PENDING_HUMAN_REVIEW"
    assert res["n_scenarios"] == 120
    assert res["hypotheses"]["H_P3_nda_persistence_L3"]["l3_exact_count"] == 0
    assert res["hypotheses"]["H_P2_semantic_persistence_L3"]["l3_clean_exit_count"] == 36


def test_benchmark_1p2m_numerical_accuracy():
    bench = json.loads((CONF_DIR / "results" / "benchmark_1p2m.json").read_text(encoding="utf-8"))
    assert bench["rows"] == 1_200_000
    assert bench["trials"] == 5
    for row in bench["benchmarks"]:
        assert row["max_abs_diff_beta"] <= 1e-10
        assert row["max_abs_diff_se"] <= 1e-10


def test_real_bootstrap_replaced_fake_se_multiplier():
    src = (CONF_DIR / "run_confirmatory_120.py").read_text(encoding="utf-8")
    assert "rng.uniform(0.015, 0.085)" not in src
    assert "bootstrap_ols_se(" in src
    ref_boot = json.loads((CONF_DIR / "results" / "reference_1p2m_boot.json").read_text(encoding="utf-8"))
    assert set(ref_boot.keys()) == {"H1", "H2", "H3", "H4", "H5", "H6"}
    assert (CONF_DIR / "results" / "archive_v1_fake_se" / "confirmatory_120_runs.csv").exists()
