"""Automated unit & reproducibility tests for the 1,008-test audit and 50-pipeline suite."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import numpy as np
import pytest

from src.estimators import REF_PATH, load_npz_year, score_perignon
from src.generate_synthetic_sx5e import HEADER_EXACT, MANIFEST_PATH, RAW_DIR, YEARS
from src.pipelines.implementations import execute_pipeline
from src.pipelines.registry import PIPELINES

ROOT = Path(__file__).resolve().parents[1]


def test_raw_header_matches_fincap_quirk_byte_for_byte():
    with gzip.open(RAW_DIR / "SX5E_201812.csv.gz", "rt", encoding="utf-8") as f:
        header = f.readline().rstrip("\n")
        row1 = f.readline().rstrip("\n")
    assert header == HEADER_EXACT
    assert ";ACCOUNT_ROLE" in header  # missing space before ACCOUNT_ROLE
    assert "BUY_SELL_ID" in header
    assert row1.count("; ") == 7  # leading space after every semicolon on data rows


def test_dataset_manifest_row_counts_and_aggressor_break():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["total_rows"] == 192_000
    assert len(manifest["files"]) == 12
    for rec in manifest["files"]:
        if rec["year"] < 2009:
            assert rec["aggressor_nonblank_rows"] == 0
        else:
            assert rec["aggressor_nonblank_rows"] == rec["rows"]


def test_timestamp_10ms_granularity_and_ties():
    arr = load_npz_year(2018)
    assert np.all(arr["ts_ms"] % 10 == 0)
    # Burst-matching ties present (>5% of rows share an identical 10ms timestamp with neighbor)
    ties = np.sum(np.diff(np.sort(arr["ts_ms"])) == 0)
    assert ties > 500


def test_registry_has_50_pipelines_including_original_12():
    assert len(PIPELINES) == 50
    orig = [p for p in PIPELINES if p.group == "original_12"]
    ext = [p for p in PIPELINES if p.group == "extended_38"]
    assert len(orig) == 12
    assert len(ext) == 38
    assert len({p.pipeline_id for p in PIPELINES}) == 50


def test_statistical_audit_core_identities():
    data = json.loads((ROOT / "results" / "statistical_audit_1008.json").read_text(encoding="utf-8"))
    sd_check = data["score_distribution_check"]
    assert sum(sd_check["counts"].values()) == 1008
    assert abs(sd_check["mean"] - 62.996032) < 1e-5
    assert abs(sd_check["sd_sample_ddof1"] - 44.297473) < 1e-5
    mc = data["mcnemar_overconfidence_check"]
    assert abs(mc["mcnemar_chi2_uncorrected"] - 52.12766) < 1e-4
    assert abs(mc["cohen_d_from_ln_or_hasselblad_hedges"] - 1.060) < 0.001
    assert [round(x, 3) for x in mc["cohen_d_ci_clopper_pearson"]] == [0.723, 1.446]


def test_experiment_summary_monotonic_improvement_l0_to_l4():
    summary = json.loads((ROOT / "results" / "experiment_summary.json").read_text(encoding="utf-8"))
    assert summary["total_pipelines"] == 50
    assert summary["total_executions"] == 250
    s50 = summary["all_50_summary"]
    counts = [s50[f"L{l}"]["exact_match_count"] for l in range(5)]
    assert counts == sorted(counts)
    assert s50["L3"]["exact_match_count"] > s50["L0"]["exact_match_count"]
    assert s50["L4"]["exact_match_count"] > s50["L3"]["exact_match_count"]
    # Irreducible NDA blockers remain non-reproducible even at L4
    assert s50["L4"]["crash_count"] == 3


def test_semantic_bug_t11_sign_flip_is_exact_and_remediated_only_at_l4():
    ref = json.loads(REF_PATH.read_text(encoding="utf-8"))
    rb, rs = ref["H6"]["beta"], ref["H6"]["se"]
    b_l3, s_l3, _ = execute_pipeline("T11", 3)
    assert np.isclose(b_l3, -rb, rtol=1e-6)
    score_l3, _, _, conseq = score_perignon(b_l3, s_l3, rb, rs)
    assert score_l3 < 100 and conseq is True
    b_l4, s_l4, _ = execute_pipeline("T11", 4)
    score_l4, _, _, _ = score_perignon(b_l4, s_l4, rb, rs)
    assert score_l4 == 100
