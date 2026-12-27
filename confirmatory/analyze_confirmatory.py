"""Locked statistical analysis plan for Preregistration v1.0 (Section 5).

Computes:
  1. Wilson score 95% CIs for every stratum x layer outcome rate
  2. Omnibus Cochran's Q test across L0, L1, L2, L3 (N = 120 matched scenarios)
  3. Pairwise exact binomial McNemar tests (L0->L1, L1->L2, L2->L3, L0->L3) with
     Holm-Bonferroni multiplicity correction (family-wise alpha = 0.05) and paired
     risk-difference 95% CIs (Newcombe/Wald paired formula explicitly disclosed)
  4. H-P1: Mechanical stratum (S1-S4, n = 60) L0 vs L3 exact McNemar
  5. H-P2: Semantic strata (S5+S6, n = 36) clean-exit failure rates at L3 (both %-change & raw level)
  6. H-P3: Data-access stratum (S7, n = 12) unconditional exact match across L0-L3
  7. H-P4: Multi-fault shift test (S6, n = 18): paired exact McNemar on Y_silent_drift L0 vs L3
  8. 10,000-draw Monte Carlo prevalence-reweighting sensitivity across 3 empirical priors
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
CONF_DIR = ROOT / "confirmatory"
IN_CSV = CONF_DIR / "results" / "confirmatory_120_runs.csv"
OUT_JSON = CONF_DIR / "results" / "confirmatory_analysis.json"
OUT_LOG = CONF_DIR / "logs" / "confirmatory_analysis.log"


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> List[float]:
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / denom
    return [round(100.0 * max(0.0, center - half), 2), round(100.0 * min(1.0, center + half), 2)]


def cochrans_q(mat: np.ndarray) -> Tuple[float, int, float]:
    """mat shape (n_subjects, k_treatments), binary 0/1."""
    n, k = mat.shape
    row_sums = mat.sum(axis=1)
    col_sums = mat.sum(axis=0)
    num = (k - 1) * (k * np.sum(col_sums ** 2) - (np.sum(col_sums)) ** 2)
    den = k * np.sum(row_sums) - np.sum(row_sums ** 2)
    if den == 0:
        return 0.0, k - 1, 1.0
    q = float(num / den)
    p = float(stats.chi2.sf(q, df=k - 1))
    return q, k - 1, p


def paired_mcnemar_exact(y_a: np.ndarray, y_b: np.ndarray) -> Dict[str, object]:
    """Exact binomial McNemar + paired risk difference (y_b - y_a) with Wald paired 95% CI."""
    n = len(y_a)
    b = int(np.sum((y_a == 0) & (y_b == 1)))  # improved
    c = int(np.sum((y_a == 1) & (y_b == 0)))  # regressed
    disc = b + c
    p_exact = 1.0 if disc == 0 else float(stats.binomtest(min(b, c), disc, 0.5).pvalue)
    rd = (b - c) / n
    se_rd = math.sqrt(max(0.0, (b + c) / (n * n) - ((b - c) ** 2) / (n ** 3)))
    return {
        "n": n,
        "improved_b": b,
        "regressed_c": c,
        "rate_before_pct": round(100.0 * float(y_a.mean()), 2),
        "rate_after_pct": round(100.0 * float(y_b.mean()), 2),
        "risk_diff_pp": round(100.0 * rd, 2),
        "risk_diff_ci95_pp": [round(100.0 * (rd - 1.96 * se_rd), 2), round(100.0 * (rd + 1.96 * se_rd), 2)],
        "mcnemar_exact_p": p_exact,
    }


def holm_bonferroni(pvals: List[float]) -> List[float]:
    m = len(pvals)
    order = np.argsort(pvals)
    adj = [0.0] * m
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (m - rank) * pvals[idx])
        running_max = max(running_max, val)
        adj[idx] = float(running_max)
    return adj


def main() -> None:
    with IN_CSV.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    by_layer: Dict[str, Dict[str, Dict[str, str]]] = {f"L{l}": {} for l in range(4)}
    for r in rows:
        by_layer[r["layer"]][r["cid"]] = r
    cids = sorted(by_layer["L0"].keys())
    strata = sorted(set(by_layer["L0"][c]["stratum"] for c in cids))

    # 1. Stratum x Layer summary with Wilson 95% CIs
    stratum_table: Dict[str, Dict[str, object]] = {}
    for st in strata:
        scids = [c for c in cids if by_layer["L0"][c]["stratum"] == st]
        n = len(scids)
        stratum_table[st] = {}
        for l in ["L0", "L1", "L2", "L3"]:
            ex = sum(int(by_layer[l][c]["y_exact"]) for c in scids)
            si = sum(int(by_layer[l][c]["y_silent_drift"]) for c in scids)
            lv = sum(int(by_layer[l][c]["y_level_drift"]) for c in scids)
            cr = sum(int(by_layer[l][c]["exit_code"]) for c in scids)
            stratum_table[st][l] = {
                "n": n,
                "exact": ex, "exact_pct": round(100 * ex / n, 2), "exact_ci95": wilson_ci(ex, n),
                "silent_pct": si, "silent_pct_rate": round(100 * si / n, 2), "silent_ci95": wilson_ci(si, n),
                "level_drift": lv, "level_drift_pct": round(100 * lv / n, 2),
                "crashes": cr, "crash_pct": round(100 * cr / n, 2),
            }

    # 2. Omnibus Cochran's Q across L0..L3
    mat = np.array([[int(by_layer[f"L{l}"][c]["y_exact"]) for l in range(4)] for c in cids], dtype=int)
    q_stat, q_df, q_p = cochrans_q(mat)

    # 3. Pairwise McNemar with Holm-Bonferroni
    pairs = [("L0", "L1"), ("L1", "L2"), ("L2", "L3"), ("L0", "L3")]
    pair_res = []
    for a, b in pairs:
        ya = np.array([int(by_layer[a][c]["y_exact"]) for c in cids], dtype=int)
        yb = np.array([int(by_layer[b][c]["y_exact"]) for c in cids], dtype=int)
        r = paired_mcnemar_exact(ya, yb)
        r["comparison"] = f"{a}->{b}"
        pair_res.append(r)
    adj_ps = holm_bonferroni([r["mcnemar_exact_p"] for r in pair_res])
    for r, ap in zip(pair_res, adj_ps):
        r["holm_adjusted_p"] = ap

    # 4. Hypothesis-specific tests (H-P1 .. H-P4)
    mech_cids = [c for c in cids if by_layer["L0"][c]["stratum"] in ("S1", "S2", "S3", "S4")]
    hp1 = paired_mcnemar_exact(
        np.array([int(by_layer["L0"][c]["y_exact"]) for c in mech_cids]),
        np.array([int(by_layer["L3"][c]["y_exact"]) for c in mech_cids]),
    )

    sem_cids = [c for c in cids if by_layer["L0"][c]["stratum"] in ("S5", "S6")]
    sem_l3_clean_exit = sum(1 for c in sem_cids if int(by_layer["L3"][c]["exit_code"]) == 0)
    sem_l3_fail_pct = sum(1 for c in sem_cids if int(by_layer["L3"][c]["y_silent_drift"]) == 1)
    sem_l3_fail_lvl = sum(1 for c in sem_cids if int(by_layer["L3"][c]["y_level_drift"]) == 1)
    hp2 = {
        "n_semantic": len(sem_cids),
        "l3_clean_exit_count": sem_l3_clean_exit,
        "l3_clean_exit_pct": round(100 * sem_l3_clean_exit / len(sem_cids), 2),
        "l3_silent_fail_pct_metric": sem_l3_fail_pct,
        "l3_silent_fail_pct_rate": round(100 * sem_l3_fail_pct / len(sem_cids), 2),
        "l3_silent_fail_pct_ci95": wilson_ci(sem_l3_fail_pct, len(sem_cids)),
        "l3_silent_fail_level_metric": sem_l3_fail_lvl,
        "l3_silent_fail_level_rate": round(100 * sem_l3_fail_lvl / len(sem_cids), 2),
        "l3_silent_fail_level_ci95": wilson_ci(sem_l3_fail_lvl, len(sem_cids)),
    }

    nda_cids = [c for c in cids if by_layer["L0"][c]["stratum"] == "S7"]
    hp3 = {
        "n_nda": len(nda_cids),
        "l3_exact_count": sum(int(by_layer["L3"][c]["y_exact"]) for c in nda_cids),
        "l3_crash_count": sum(int(by_layer["L3"][c]["exit_code"]) for c in nda_cids),
        "l3_exact_ci95": wilson_ci(0, len(nda_cids)),
    }

    # H-P4: Multi-fault silent-drift shift test on S6 (L0 vs L3)
    s6_cids = [c for c in cids if by_layer["L0"][c]["stratum"] == "S6"]
    hp4_pct = paired_mcnemar_exact(
        np.array([int(by_layer["L0"][c]["y_silent_drift"]) for c in s6_cids]),
        np.array([int(by_layer["L3"][c]["y_silent_drift"]) for c in s6_cids]),
    )
    hp4_lvl = paired_mcnemar_exact(
        np.array([int(by_layer["L0"][c]["y_level_drift"]) for c in s6_cids]),
        np.array([int(by_layer["L3"][c]["y_level_drift"]) for c in s6_cids]),
    )

    # 5. 10,000-draw Monte Carlo prevalence-reweighting sensitivity (anti-tautology guardrail)
    # Draw stratum L3 exact-match probabilities from Beta(k+1, n-k+1) posteriors!
    priors = {
        "low_semantic_open_data": {"S0": 0.25, "S1": 0.20, "S2": 0.15, "S3": 0.10, "S4": 0.15, "S5": 0.05, "S6": 0.05, "S7": 0.05},
        "balanced_fincap_like": {"S0": 0.20, "S1": 0.15, "S2": 0.15, "S3": 0.10, "S4": 0.10, "S5": 0.10, "S6": 0.10, "S7": 0.10},
        "high_nda_empirical": {"S0": 0.15, "S1": 0.10, "S2": 0.10, "S3": 0.05, "S4": 0.05, "S5": 0.08, "S6": 0.07, "S7": 0.40},
    }
    rng = np.random.default_rng(20261227)
    draws = 10_000
    mc_out: Dict[str, Dict[str, object]] = {}
    for pname, weights in priors.items():
        tot_exact = np.zeros(draws)
        tot_exact_lvl = np.zeros(draws)
        for st, w in weights.items():
            d = stratum_table[st]["L3"]
            p_ex = rng.beta(d["exact"] + 0.5, d["n"] - d["exact"] + 0.5, size=draws)
            # strict level exact: exit==0 and level_drift==0
            strict_k = sum(1 for c in cids if by_layer["L0"][c]["stratum"] == st and int(by_layer["L3"][c]["exit_code"]) == 0 and int(by_layer["L3"][c]["y_level_drift"]) == 0)
            p_lv = rng.beta(strict_k + 0.5, d["n"] - strict_k + 0.5, size=draws)
            tot_exact += w * p_ex * 100.0
            tot_exact_lvl += w * p_lv * 100.0
        mc_out[pname] = {
            "weights": weights,
            "l3_exact_pct_mean": round(float(tot_exact.mean()), 2),
            "l3_exact_pct_ci95": [round(float(np.percentile(tot_exact, 2.5)), 2), round(float(np.percentile(tot_exact, 97.5)), 2)],
            "l3_strict_level_exact_mean": round(float(tot_exact_lvl.mean()), 2),
            "l3_strict_level_exact_ci95": [round(float(np.percentile(tot_exact_lvl, 2.5)), 2), round(float(np.percentile(tot_exact_lvl, 97.5)), 2)],
        }

    result = {
        "preregistration_id": "FINCAP-REPRO-ENG-PREREG-v1.0",
        "l4_blind_status": "PENDING_HUMAN_REVIEW",
        "n_scenarios": len(cids),
        "cochrans_q_all_120": {"Q": round(q_stat, 4), "df": q_df, "p_value": q_p},
        "pairwise_mcnemar_holm": pair_res,
        "hypotheses": {
            "H_P1_mechanical_L0_vs_L3": hp1,
            "H_P2_semantic_persistence_L3": hp2,
            "H_P3_nda_persistence_L3": hp3,
            "H_P4_multifault_silent_shift_pct": hp4_pct,
            "H_P4_multifault_silent_shift_level": hp4_lvl,
        },
        "stratum_by_layer": stratum_table,
        "monte_carlo_prevalence_reweighting": mc_out,
    }
    OUT_JSON.write_text(json.dumps(result, indent=2), encoding="utf-8")

    lines = [
        "=" * 95,
        "SECOND EXPLORATORY PILOT ANALYSIS (N=120, 1.2M ROWS — NOT CONFIRMATORY; L4-Blind: PENDING_HUMAN_REVIEW)",
        "=" * 95,
        f"Cochran's Q (L0..L3, N=120): Q = {q_stat:.4f}, df = {q_df}, p = {q_p:.3e}",
        "",
        "PAIRWISE EXACT McNEMAR (Holm-Bonferroni adjusted):",
    ]
    for r in pair_res:
        lines.append(
            f"  {r['comparison']}: {r['rate_before_pct']:5.1f}% -> {r['rate_after_pct']:5.1f}% "
            f"(RD={r['risk_diff_pp']:+5.1f} pp, 95% CI {r['risk_diff_ci95_pp']}, b={r['improved_b']}, c={r['regressed_c']}, "
            f"p_raw={r['mcnemar_exact_p']:.3e}, p_holm={r['holm_adjusted_p']:.3e})"
        )
    lines.extend([
        "",
        f"H-P1 (Mechanical S1-S4, n=60): L0={hp1['rate_before_pct']}% -> L3={hp1['rate_after_pct']}% "
        f"(RD={hp1['risk_diff_pp']:+} pp, p_exact={hp1['mcnemar_exact_p']:.3e})",
        f"H-P2 (Semantic S5+S6, n=36): L3 clean_exit={hp2['l3_clean_exit_count']}/36 ({hp2['l3_clean_exit_pct']}%), "
        f"silent_fail_pct={hp2['l3_silent_fail_pct_metric']}/36 ({hp2['l3_silent_fail_pct_rate']}%, CI {hp2['l3_silent_fail_pct_ci95']}), "
        f"silent_fail_level={hp2['l3_silent_fail_level_metric']}/36 ({hp2['l3_silent_fail_level_rate']}%, CI {hp2['l3_silent_fail_level_ci95']})",
        f"H-P3 (NDA S7, n=12): L3 exact={hp3['l3_exact_count']}/12 (CI {hp3['l3_exact_ci95']}), crashes={hp3['l3_crash_count']}/12",
        f"H-P4 (Multi-fault S6, n=18, Y_silent_drift L0->L3): {hp4_pct['rate_before_pct']}% -> {hp4_pct['rate_after_pct']}% "
        f"(RD={hp4_pct['risk_diff_pp']:+} pp, b={hp4_pct['improved_b']}, c={hp4_pct['regressed_c']}, p_exact={hp4_pct['mcnemar_exact_p']:.3e})",
        f"H-P4 (Multi-fault S6, n=18, Y_level_drift L0->L3): {hp4_lvl['rate_before_pct']}% -> {hp4_lvl['rate_after_pct']}% "
        f"(RD={hp4_lvl['risk_diff_pp']:+} pp, p_exact={hp4_lvl['mcnemar_exact_p']:.3e})",
        "",
        "MONTE CARLO PREVALENCE-REWEIGHTED L3 EXACT MATCH (10,000 draws):",
    ])
    for pn, pv in mc_out.items():
        lines.append(
            f"  {pn:24s}: pct={pv['l3_exact_pct_mean']:5.2f}% {pv['l3_exact_pct_ci95']} | "
            f"strict_lvl={pv['l3_strict_level_exact_mean']:5.2f}% {pv['l3_strict_level_exact_ci95']}"
        )
    text = "\n".join(lines)
    OUT_LOG.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
