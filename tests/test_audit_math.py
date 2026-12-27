"""Verification tests for Project A mathematical consistency audit of published aggregates."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_audit_1008_core_identities():
    data = json.loads((ROOT / "results" / "statistical_audit_1008.json").read_text(encoding="utf-8"))
    sd = data["score_distribution_check"]
    assert sum(sd["counts"].values()) == 1008
    assert abs(sd["mean"] - 62.996032) < 1e-5
    assert abs(sd["sd_sample_ddof1"] - 44.297473) < 1e-5
    assert abs(sd["conditional_mean_gt0"] - 88.811189) < 1e-5
    # Verify non-uniqueness explicitly documented (>1 vector matches rounded headline moments)
    assert sd["candidate_vectors_matching_rounded_moments"] > 1


def test_audit_funnel_and_mcnemar():
    data = json.loads((ROOT / "results" / "statistical_audit_1008.json").read_text(encoding="utf-8"))
    fn = data["funnel_check"]
    assert fn["n_untouched_exact"] == 407
    assert fn["n_smooth_silent_drift"] == 137
    assert fn["n_unfixable_code_issue"] == 102
    assert fn["n_non_patchable_zero"] == 191
    assert abs(fn["chi2_smooth_vs_patched_uncorrected"] - 2.7179) < 1e-3

    mc = data["mcnemar_overconfidence_check"]
    assert mc["contingency_a_b_c_d"] == [35, 82, 12, 37]
    assert abs(mc["mcnemar_chi2_uncorrected"] - 52.1277) < 1e-3
    assert abs(mc["cohen_d_from_ln_or_hasselblad_hedges"] - 1.060) < 0.001
    assert [round(x, 3) for x in mc["cohen_d_ci_clopper_pearson"]] == [0.723, 1.446]
    # Language count sum
    assert data["languages_check"]["total_mentions"] == 221
    assert data["languages_check"]["pct_mismatches"] == []
