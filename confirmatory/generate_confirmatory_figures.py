"""Generate confirmatory publication-grade figures (cfig1, cfig2).

Reads only materialized outputs in `confirmatory/results/`:
  - confirmatory_analysis.json
  - benchmark_1p2m.json
  - confirmatory_120_runs.csv
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CONF_DIR = ROOT / "confirmatory"
RES_DIR = CONF_DIR / "results"
FIG_DIR = CONF_DIR / "figures"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "figure.facecolor": "white",
    "savefig.dpi": 220,
})

STRATUM_LABELS = {
    "S0": "S0: Clean Controls (n=12)",
    "S1": "S1: Docs / Paths / Seeds (n=18)",
    "S2": "S2: Software / Determinism (n=18)",
    "S3": "S3: Compute / Memory (n=12)",
    "S4": "S4: Schema / Whitespace (n=12)",
    "S5": "S5: Semantic Single-Fault (n=18)",
    "S6": "S6: Multi-Fault Mech+Sem (n=18)",
    "S7": "S7: Data-Access / NDA (n=12)",
}
LAYERS = ["L0", "L1", "L2", "L3"]


def make_cfig1(analysis: dict) -> Path:
    st_tab = analysis["stratum_by_layer"]
    mc = analysis["monte_carlo_prevalence_reweighting"]
    strata = list(STRATUM_LABELS.keys())

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(13.2, 5.8), gridspec_kw={"width_ratios": [1.55, 1.0]}
    )

    # Panel A: Exact-match heatmap (%) with exact counts + Wilson 95% CI
    mat = np.array([[st_tab[s][l]["exact_pct"] for l in LAYERS] for s in strata])
    im = ax1.imshow(mat, vmin=0, vmax=100, cmap="YlGnBu", aspect="auto")
    for i, s in enumerate(strata):
        for j, l in enumerate(LAYERS):
            d = st_tab[s][l]
            pct = d["exact_pct"]
            ci = d["exact_ci95"]
            txt_color = "white" if pct >= 58 else "#1a1a1a"
            sub = f"{d['exact']}/{d['n']} ({pct:.0f}%)\n[{ci[0]:.0f}–{ci[1]:.0f}%]"
            if s in ("S5", "S6") and l == "L3":
                sub += f"\n(lvl: 0/{d['n']})"
            ax1.text(j, i, sub, ha="center", va="center", fontsize=7.2, color=txt_color, fontweight="bold")

    ax1.set_xticks(range(len(LAYERS)))
    ax1.set_xticklabels(["L0\n(Baseline)", "L1\n(DAG/Seed)", "L2\n(Env/Det.)", "L3\n(Schema/Vec.)"])
    ax1.set_yticks(range(len(strata)))
    ax1.set_yticklabels([STRATUM_LABELS[s] for s in strata], fontsize=8.4)
    ax1.set_title("A. Exact-Match Rate (%-Change Metric, ≤1e−6) & Wilson 95% CI\n(L4-Blind: PENDING_HUMAN_REVIEW)")
    cbar = fig.colorbar(im, ax=ax1, fraction=0.042, pad=0.03)
    cbar.set_label("Exact Match (%)", fontsize=8.5)

    # Panel B: Monte Carlo prevalence-reweighted L3 ceilings (10,000 draws)
    prior_names = ["low_semantic_open_data", "balanced_fincap_like", "high_nda_empirical"]
    prior_labels = [
        "Low-Semantic /\nOpen Data\n(5% Sem, 5% NDA)",
        "Balanced /\n#fincap-like\n(20% Sem, 10% NDA)",
        "High-NDA /\nProprietary\n(15% Sem, 40% NDA)",
    ]
    x = np.arange(len(prior_names))
    w = 0.34
    pct_means = [mc[p]["l3_exact_pct_mean"] for p in prior_names]
    pct_err = [
        [mc[p]["l3_exact_pct_mean"] - mc[p]["l3_exact_pct_ci95"][0] for p in prior_names],
        [mc[p]["l3_exact_pct_ci95"][1] - mc[p]["l3_exact_pct_mean"] for p in prior_names],
    ]
    lvl_means = [mc[p]["l3_strict_level_exact_mean"] for p in prior_names]
    lvl_err = [
        [mc[p]["l3_strict_level_exact_mean"] - mc[p]["l3_strict_level_exact_ci95"][0] for p in prior_names],
        [mc[p]["l3_strict_level_exact_ci95"][1] - mc[p]["l3_strict_level_exact_mean"] for p in prior_names],
    ]

    b1 = ax2.bar(x - w / 2, pct_means, w, yerr=pct_err, capsize=4, color="#2b6cb0", label="L3 Exact (%-change)", edgecolor="#1a365d", linewidth=0.7)
    b2 = ax2.bar(x + w / 2, lvl_means, w, yerr=lvl_err, capsize=4, color="#dd6b20", label="L3 Strict Level Exact", edgecolor="#7b341e", linewidth=0.7)
    for bars, hi_errs in ((b1, pct_err[1]), (b2, lvl_err[1])):
        for bar, hi in zip(bars, hi_errs):
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + hi + 1.8, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.6, fontweight="bold")

    ax2.set_xticks(x)
    ax2.set_xticklabels(prior_labels, fontsize=8.0)
    ax2.set_ylim(0, 108)
    ax2.set_ylabel("Reweighted L3 Exact-Match Ceiling (%)")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=False, fontsize=7.8)
    ax2.set_title("B. Monte Carlo Prevalence-Reweighted L3 Ceilings\n(10,000 draws; Jeffreys Beta posteriors)")

    fig.suptitle(
        "Confirmatory Study (N=120, 1.2M Synthetic Rows): Failure-Class Boundaries Across Blind Layers L0–L3",
        fontsize=11.6, fontweight="bold", y=0.99
    )
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out = FIG_DIR / "cfig1_stratum_heatmap.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out


def make_cfig2(analysis: dict, bench: dict) -> Path:
    fig, (ax1, ax2, ax3) = plt.subplots(
        1, 3, figsize=(14.4, 5.1), gridspec_kw={"width_ratios": [1.05, 1.0, 1.1]}
    )

    # Panel A: H-P4 Multi-Fault S6 (n=18) shift from overt crashes -> silent drift
    s6 = analysis["stratum_by_layer"]["S6"]
    x = np.arange(len(LAYERS))
    crashes = [s6[l]["crashes"] for l in LAYERS]
    silent_pct = [s6[l]["silent_pct"] for l in LAYERS]
    scale_inv = [s6[l]["exact"] for l in LAYERS]  # half_spread passes %-change while failing raw level!

    ax1.bar(x, crashes, 0.56, label="Overt Crash (exit≠0)", color="#c53030", edgecolor="#742a2a", linewidth=0.6)
    ax1.bar(x, silent_pct, 0.56, bottom=crashes, label="Silent Error (%-change ≠ ref)", color="#d69e2e", edgecolor="#744210", linewidth=0.6)
    ax1.bar(x, scale_inv, 0.56, bottom=np.array(crashes) + np.array(silent_pct), label="Silent Level Error (half_spread)", color="#805ad5", edgecolor="#44337a", linewidth=0.6)

    for i in range(len(LAYERS)):
        if crashes[i] > 0:
            ax1.text(i, crashes[i] / 2, str(crashes[i]), ha="center", va="center", color="white", fontsize=8.5, fontweight="bold")
        if silent_pct[i] > 0:
            ax1.text(i, crashes[i] + silent_pct[i] / 2, str(silent_pct[i]), ha="center", va="center", color="#1a1a1a", fontsize=8.5, fontweight="bold")
        if scale_inv[i] > 0:
            ax1.text(i, crashes[i] + silent_pct[i] + scale_inv[i] / 2 + 0.05, str(scale_inv[i]), ha="center", va="center", color="white", fontsize=7.6, fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels(LAYERS)
    ax1.set_ylim(0, 21.8)
    ax1.set_ylabel("Scenario Count (out of n=18 in S6)")
    ax1.grid(axis="y", linestyle="--", alpha=0.3)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=1, frameon=True, facecolor="white", edgecolor="#e2e8f0", fontsize=7.2)
    ax1.set_title("A. H-P4 Multi-Fault S6 (n=18)\nCrashes Become Silent Errors")

    # Panel B: H-P5 Latency speedup vs gzip CSV (1.2M rows)
    comps = bench["comparisons"]
    labels = ["H3\nNPZ", "H3\nParquet", "H4\nNPZ", "H4\nParquet"]
    spd = [
        comps["H3"]["npz_speedup_x"], comps["H3"]["parquet_speedup_x"],
        comps["H4"]["npz_speedup_x"], comps["H4"]["parquet_speedup_x"],
    ]
    spd_lo = [
        comps["H3"]["npz_speedup_x"] - comps["H3"]["npz_speedup_ci95"][0],
        comps["H3"]["parquet_speedup_x"] - comps["H3"]["parquet_speedup_ci95"][0],
        comps["H4"]["npz_speedup_x"] - comps["H4"]["npz_speedup_ci95"][0],
        comps["H4"]["parquet_speedup_x"] - comps["H4"]["parquet_speedup_ci95"][0],
    ]
    spd_hi = [
        comps["H3"]["npz_speedup_ci95"][1] - comps["H3"]["npz_speedup_x"],
        comps["H3"]["parquet_speedup_ci95"][1] - comps["H3"]["parquet_speedup_x"],
        comps["H4"]["npz_speedup_ci95"][1] - comps["H4"]["npz_speedup_x"],
        comps["H4"]["parquet_speedup_ci95"][1] - comps["H4"]["parquet_speedup_x"],
    ]
    xb = np.arange(len(labels))
    colors = ["#2f855a", "#3182ce", "#2f855a", "#3182ce"]
    bars = ax2.bar(xb, spd, 0.56, yerr=[spd_lo, spd_hi], capsize=4, color=colors, edgecolor="#1a202c", linewidth=0.6)
    ax2.axhline(1.0, color="#c53030", linestyle="--", linewidth=1.0, label="1× (no speedup)")
    for bar, hi in zip(bars, spd_hi):
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2, h + hi + max(spd) * 0.03, f"{h:.1f}×", ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    ax2.set_xticks(xb)
    ax2.set_xticklabels(labels, fontsize=8.4)
    ax2.set_ylim(0, max(s + h for s, h in zip(spd, spd_hi)) * 1.18)
    ax2.set_ylabel("Speedup vs. Gzip CSV (×)")
    ax2.grid(axis="y", linestyle="--", alpha=0.3)
    ax2.legend(loc="upper right", fontsize=7.5, frameon=False)
    ax2.set_title("B. H-P5 Speedup (1.2M Rows)\n5 Isolated Trials, 95% Bootstrap CI")

    # Panel C: H-P5 Python Heap (tracemalloc) vs OS Peak RSS reduction (%)
    py_cut = [
        comps["H3"]["npz_py_heap_cut_pct"], comps["H3"]["parquet_py_heap_cut_pct"],
        comps["H4"]["npz_py_heap_cut_pct"], comps["H4"]["parquet_py_heap_cut_pct"],
    ]
    rss_cut = [
        comps["H3"]["npz_os_rss_cut_pct"], comps["H3"]["parquet_os_rss_cut_pct"],
        comps["H4"]["npz_os_rss_cut_pct"], comps["H4"]["parquet_os_rss_cut_pct"],
    ]
    rss_lo = [
        comps["H3"]["npz_os_rss_cut_pct"] - comps["H3"]["npz_os_rss_cut_ci95"][0],
        comps["H3"]["parquet_os_rss_cut_pct"] - comps["H3"]["parquet_os_rss_cut_ci95"][0],
        comps["H4"]["npz_os_rss_cut_pct"] - comps["H4"]["npz_os_rss_cut_ci95"][0],
        comps["H4"]["parquet_os_rss_cut_pct"] - comps["H4"]["parquet_os_rss_cut_ci95"][0],
    ]
    rss_hi = [
        comps["H3"]["npz_os_rss_cut_ci95"][1] - comps["H3"]["npz_os_rss_cut_pct"],
        comps["H3"]["parquet_os_rss_cut_ci95"][1] - comps["H3"]["parquet_os_rss_cut_pct"],
        comps["H4"]["npz_os_rss_cut_ci95"][1] - comps["H4"]["npz_os_rss_cut_pct"],
        comps["H4"]["parquet_os_rss_cut_ci95"][1] - comps["H4"]["parquet_os_rss_cut_pct"],
    ]
    w = 0.36
    bp = ax3.bar(xb - w / 2, py_cut, w, color="#9ae6b4", edgecolor="#22543d", linewidth=0.6, label="tracemalloc Python heap")
    br = ax3.bar(xb + w / 2, rss_cut, w, yerr=[rss_lo, rss_hi], capsize=3.5, color="#2b6cb0", edgecolor="#1a365d", linewidth=0.6, label="OS Peak RSS (ru_maxrss)")
    ax3.axhline(20.0, color="#c53030", linestyle="--", linewidth=1.0, label="H-P5 +20% threshold")
    ax3.axhline(0.0, color="#4a5568", linewidth=0.8)
    for bar in bp:
        h = bar.get_height()
        if 14.0 <= h <= 21.0:
            ax3.text(bar.get_x() + bar.get_width() / 2, h - 2.2, f"{h:.0f}%", ha="center", va="top", fontsize=7.0, fontweight="bold", color="#22543d")
        else:
            ax3.text(bar.get_x() + bar.get_width() / 2, h + 2.0, f"{h:.0f}%", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color="#22543d")
    for bar, hi, lo in zip(br, rss_hi, rss_lo):
        h = bar.get_height()
        if h >= 0:
            ax3.text(bar.get_x() + bar.get_width() / 2, h + hi + 2.2, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color="#1a365d")
        else:
            ax3.text(bar.get_x() + bar.get_width() / 2, h - lo - 2.5, f"{h:.1f}%", ha="center", va="top", fontsize=7.0, fontweight="bold", color="#c53030")

    ymin = min(0.0, min(r - l for r, l in zip(rss_cut, rss_lo))) - 10.0
    ax3.set_xticks(xb)
    ax3.set_xticklabels(labels, fontsize=8.4)
    ax3.set_ylim(ymin, 126)
    ax3.set_ylabel("Peak Memory Reduction vs. Gzip CSV (%)")
    ax3.grid(axis="y", linestyle="--", alpha=0.3)
    ax3.legend(loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=1, frameon=True, facecolor="white", edgecolor="#e2e8f0", fontsize=7.0)
    ax3.set_title("C. H-P5 Dual Memory (1.2M Rows)\nOS Peak RSS vs. tracemalloc")

    fig.suptitle(
        "Confirmatory Diagnostics: Multi-Fault Covert Shift (H-P4) & 1.2M-Row Dual-Memory Benchmark (H-P5)",
        fontsize=11.4, fontweight="bold", y=0.99
    )
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out = FIG_DIR / "cfig2_multifault_and_rss_1p2m.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    analysis = json.loads((RES_DIR / "confirmatory_analysis.json").read_text(encoding="utf-8"))
    bench = json.loads((RES_DIR / "benchmark_1p2m.json").read_text(encoding="utf-8"))
    p1 = make_cfig1(analysis)
    p2 = make_cfig2(analysis, bench)
    print(f"Generated {p1} and {p2}")


if __name__ == "__main__":
    main()
