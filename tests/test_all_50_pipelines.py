"""Comprehensive tests for all 50 scenarios (T01-T50), anti-cheating invariants, and real defect mechanics."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from src.estimators import REF_PATH, score_perignon
from src.pipelines.implementations import execute_pipeline
from src.pipelines.registry import PIPELINES

ROOT = Path(__file__).resolve().parents[1]


def test_no_predetermined_resolved_at_layer_dispatch_in_codebase():
    """Anti-cheating regression test: registry/engine/implementations MUST NOT dispatch on resolved_at_layer."""
    for rel in [
        "src/pipelines/registry.py",
        "src/pipelines/remediation_engine.py",
        "src/pipelines/implementations.py",
    ]:
        src = (ROOT / rel).read_text(encoding="utf-8")
        # Ignore docstring mentions by checking code assignments/lookups
        code_lines = [ln for ln in src.splitlines() if not ln.strip().startswith(("#", '"', "'", "*"))]
        for ln in code_lines:
            assert "spec.resolved_at_layer" not in ln
            assert "resolved_at_layer =" not in ln
            assert "resolved_at_layer:" not in ln


def test_registry_has_50_unique_scenarios_and_clear_terminology():
    assert len(PIPELINES) == 50
    assert len({p.pipeline_id for p in PIPELINES}) == 50
    assert len([p for p in PIPELINES if p.group == "baseline_12"]) == 12
    assert len([p for p in PIPELINES if p.group == "extended_38"]) == 38


@pytest.mark.parametrize("pid", ["T01", "T13", "T14", "T15", "T16", "T17"])
def test_all_six_clean_controls_match_at_l0_and_l3(pid: str):
    ref = json.loads(REF_PATH.read_text(encoding="utf-8"))
    spec = next(p for p in PIPELINES if p.pipeline_id == pid)
    rb, rs = ref[spec.hypothesis]["beta"], ref[spec.hypothesis]["se"]
    for layer in (0, 3):
        b, s, _, _, _ = execute_pipeline(pid, layer)
        sc, _, _, _ = score_perignon(b, s, rb, rs)
        assert sc == 100


@pytest.mark.parametrize("pid", ["T09", "T11", "T44", "T46", "T47", "T48", "T49", "T50"])
def test_semantic_bugs_fail_numerically_even_through_l3(pid: str):
    ref = json.loads(REF_PATH.read_text(encoding="utf-8"))
    spec = next(p for p in PIPELINES if p.pipeline_id == pid)
    rb, rs = ref[spec.hypothesis]["beta"], ref[spec.hypothesis]["se"]
    b, s, _, _, _ = execute_pipeline(pid, 3)
    sc, _, _, _ = score_perignon(b, s, rb, rs)
    assert sc < 100


def test_t45_pure_half_spread_is_scale_invariant_in_pct_change_but_halves_level():
    ref = json.loads(REF_PATH.read_text(encoding="utf-8"))
    rb, rs, r_lvl = ref["H2"]["beta"], ref["H2"]["se"], ref["H2"]["mean_level"]
    b, s, _, lvl, _ = execute_pipeline("T45", 3)
    assert np.isclose(b, rb, rtol=1e-10)
    assert np.isclose(s, rs, rtol=1e-10)
    assert np.isclose(lvl, 0.5 * r_lvl, rtol=1e-10)


def test_t11_sign_flip_exact_negation_and_oracle_fix():
    ref = json.loads(REF_PATH.read_text(encoding="utf-8"))
    rb, rs = ref["H6"]["beta"], ref["H6"]["se"]
    b3, s3, _, _, _ = execute_pipeline("T11", 3)
    assert np.isclose(b3, -rb, rtol=1e-8)
    assert score_perignon(b3, s3, rb, rs)[3] is True
    b4, s4, _, _, _ = execute_pipeline("T11", 4)
    assert score_perignon(b4, s4, rb, rs)[0] == 100


def test_t07_uses_literal_sqlite_indexed_stream_at_l3():
    ref = json.loads(REF_PATH.read_text(encoding="utf-8"))
    rb, rs = ref["H4"]["beta"], ref["H4"]["se"]
    b, s, _, _, meta = execute_pipeline("T07", 3)
    assert meta.get("remediation_engine") == "sqlite_indexed_stream"
    assert score_perignon(b, s, rb, rs)[0] == 100


@pytest.mark.parametrize("pid", ["T12", "T42", "T43"])
@pytest.mark.parametrize("layer", [0, 1, 2, 3, 4])
def test_nda_blockers_raise_permission_error_at_every_layer(pid: str, layer: int):
    with pytest.raises(PermissionError):
        execute_pipeline(pid, layer)


def test_t06_whitespace_bug_remediated_by_l3_schema_contract():
    ref = json.loads(REF_PATH.read_text(encoding="utf-8"))
    rb, rs = ref["H3"]["beta"], ref["H3"]["se"]
    with pytest.raises(ValueError):
        execute_pipeline("T06", 0)
    b3, s3, _, _, _ = execute_pipeline("T06", 3)
    assert score_perignon(b3, s3, rb, rs)[0] == 100


def test_repeated_run_determinism_at_l3():
    # Two consecutive executions under L3 yield bit-identical results
    for pid in ["T01", "T02", "T06", "T08", "T21", "T29", "T31", "T40", "T41"]:
        r1 = execute_pipeline(pid, 3)
        r2 = execute_pipeline(pid, 3)
        assert r1[:3] == r2[:3]


def test_t37_deterministic_work_budget_and_t32_completes():
    for layer in (0, 1, 2):
        with pytest.raises(TimeoutError, match="WorkBudgetExceeded"):
            execute_pipeline("T37", layer)
    b, s, _, _, _ = execute_pipeline("T32", 0)
    assert np.isfinite(b) and np.isfinite(s)
