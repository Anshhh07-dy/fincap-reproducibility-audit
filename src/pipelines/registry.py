"""Registry of all 50 stress-test pipelines (T01-T50): original 12 + 38 extended.

Every pipeline specifies:
  - pipeline_id: T01..T50
  - group: 'original_12' (T01-T12) or 'extended_38' (T13-T50)
  - hypothesis: H1, H1_BOOT, H2, H3, H4, H5, or H6
  - failure_class: Clean Control | Incomplete Doc | Software / Version |
                   Compute / Memory | Data / Schema | Data / Licensing | Coding Bug
  - resolved_at_layer: 0 (clean), 1 (DAG/Docs/Seeds), 2 (Env/API/Deterministic),
                       3 (Schema Contract/Columnar Stream), 4 (Semantic Audit),
                       or None (irreducible NDA / external data blocker)
  - description: short summary of the injected failure mechanism
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List, Optional


@dataclass(frozen=True)
class PipelineSpec:
    pipeline_id: str
    group: str
    hypothesis: str
    failure_class: str
    resolved_at_layer: Optional[int]
    is_silent_at_l0: bool
    description: str
    empirical_basis: str

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


PIPELINES: List[PipelineSpec] = [
    # ------------------------------------------------------------------
    # ORIGINAL 12 PIPELINES (T01-T12)
    # ------------------------------------------------------------------
    PipelineSpec("T01", "original_12", "H1", "Clean Control", 0, False,
                 "Parameterized, deterministic H1 baseline (OLS SE)", "Control benchmark"),
    PipelineSpec("T02", "original_12", "H1_BOOT", "Incomplete Doc", 1, False,
                 "Hardcoded Windows path (C:\\Users\\...) + unpinned bootstrap RNG seed",
                 "#fincap 33.3% no master script / hardcoded OS paths"),
    PipelineSpec("T03", "original_12", "H2", "Data / Schema", 3, False,
                 "Prose-vs-header mismatch (BUY_SELL vs BUY_SELL_ID) + CSV whitespace",
                 "fincap.academy codebook vs Dec 2018 raw CSV header"),
    PipelineSpec("T04", "original_12", "H2", "Software / Version", 2, False,
                 "Deprecated pandas 1.x DataFrame.append() API failing in pandas 2+/3+",
                 "Cross-version API churn across 14 #fincap languages"),
    PipelineSpec("T05", "original_12", "H3", "Incomplete Doc", 1, False,
                 "Missing master script / reads unbuilt intermediate CSV",
                 "#fincap 33.3% missing master execution script"),
    PipelineSpec("T06", "original_12", "H3", "Data / Schema", 3, True,
                 "Silent CSV whitespace bug: ACCOUNT_ROLE == 'A' misses ' A' (epsilon fallback)",
                 "Leading space after ';' in raw #fincap CSV rows"),
    PipelineSpec("T07", "original_12", "H4", "Compute / Memory", 3, False,
                 "Naive O(N^2) Cartesian timestamp join (trips 100 MB memory guard)",
                 "#fincap 9.66h mean CPU / 720M-row memory exhaustion"),
    PipelineSpec("T08", "original_12", "H4", "Software / Version", 2, True,
                 "Silent non-deterministic tie-breaking across identical 10ms timestamps",
                 "World Bank DIME repscan / Stata non-unique sort drift"),
    PipelineSpec("T09", "original_12", "H5", "Coding Bug", 4, True,
                 "Silent semantic omission: fails to filter pre-Nov 2009 blank AGGRESSOR_FLAG",
                 "fincap.academy AGGRESSOR_FLAG Nov 2009 structural break"),
    PipelineSpec("T10", "original_12", "H5", "Incomplete Doc", 1, False,
                 "Hardcoded macOS path (/Users/phd_student/...) + unpinned RNG seed",
                 "OS-specific absolute paths in replication packages"),
    PipelineSpec("T11", "original_12", "H6", "Coding Bug", 4, True,
                 "Silent semantic inversion: +1 Seller / -1 Buyer in P&L formula (exact sign flip)",
                 "#fincap 18 sign/significance reversals"),
    PipelineSpec("T12", "original_12", "H6", "Data / Licensing", None, False,
                 "Irreducible NDA/FAQ-#2 blocker: requires external licensed Bloomberg settlement file",
                 "Proprietary NDA walls + #fincap FAQ #2 ban on external data"),

    # ------------------------------------------------------------------
    # EXTENDED 38 PIPELINES (T13-T50) -> 50 TOTAL
    # ------------------------------------------------------------------
    # Clean controls for H2-H6 (5 pipelines)
    PipelineSpec("T13", "extended_38", "H2", "Clean Control", 0, False,
                 "Parameterized, deterministic H2 realized-spread baseline", "Control benchmark"),
    PipelineSpec("T14", "extended_38", "H3", "Clean Control", 0, False,
                 "Parameterized, deterministic H3 client volume share baseline", "Control benchmark"),
    PipelineSpec("T15", "extended_38", "H4", "Clean Control", 0, False,
                 "Parameterized, deterministic H4 client realized-spread baseline", "Control benchmark"),
    PipelineSpec("T16", "extended_38", "H5", "Clean Control", 0, False,
                 "Parameterized, deterministic H5 client market-order share baseline", "Control benchmark"),
    PipelineSpec("T17", "extended_38", "H6", "Clean Control", 0, False,
                 "Parameterized, deterministic H6 client relative GTR baseline", "Control benchmark"),

    # Incomplete Documentation (7 new pipelines -> 10 total)
    PipelineSpec("T18", "extended_38", "H1", "Incomplete Doc", 1, False,
                 "Windows backslash relative path (data\\raw\\...) failing on POSIX",
                 "AEA Data Editor cross-platform path guidance"),
    PipelineSpec("T19", "extended_38", "H2", "Incomplete Doc", 1, False,
                 "Wrong uncompressed filename extension (.csv instead of .csv.gz)",
                 "Undocumented compression format in README"),
    PipelineSpec("T20", "extended_38", "H3", "Incomplete Doc", 1, False,
                 "Wrong delimiter assumption (comma ',' instead of semicolon ';')",
                 "Missing file-format specification in README"),
    PipelineSpec("T21", "extended_38", "H1_BOOT", "Incomplete Doc", 1, True,
                 "Unpinned global NumPy RNG in bootstrap resampling (silent run-to-run SE drift)",
                 "World Bank DIME unseeded random draw findings"),
    PipelineSpec("T22", "extended_38", "H5", "Incomplete Doc", 1, False,
                 "Writes intermediate table into non-existent subdirectory without mkdir",
                 "Broken output-path assumptions in #fincap kits"),
    PipelineSpec("T23", "extended_38", "H6", "Incomplete Doc", 1, False,
                 "Assumes wrong working directory (../data/raw relative to missing scripts/)",
                 "Missing project-root convention in README"),
    PipelineSpec("T24", "extended_38", "H1", "Incomplete Doc", 1, True,
                 "Manual transcription rounding slip (truncating beta & SE to 1 decimal place)",
                 "Schwartz et al. (2026): 35.6% rounding/transcription slips"),

    # Software / Version Conflicts & Non-Determinism (7 new pipelines -> 9 total)
    PipelineSpec("T25", "extended_38", "H1", "Software / Version", 2, False,
                 "Removed np.float / np.int type alias in NumPy 2.x (AttributeError)",
                 "Major-version NumPy breaking API change"),
    PipelineSpec("T26", "extended_38", "H2", "Software / Version", 2, False,
                 "Deprecated DataFrame.iteritems() removed in pandas 2+/3+ (AttributeError)",
                 "Pandas major-version deprecation breakage"),
    PipelineSpec("T27", "extended_38", "H3", "Software / Version", 2, True,
                 "Silent population ddof=0 vs sample ddof=2 OLS residual variance mismatch",
                 "Cross-package SE convention differences (Stata/R/Python)"),
    PipelineSpec("T28", "extended_38", "H4", "Software / Version", 2, True,
                 "Unstable quicksort on duplicate 10ms keys with buyer/seller ties (silent drift)",
                 "Non-unique sort order instability across runtimes"),
    PipelineSpec("T29", "extended_38", "H1_BOOT", "Software / Version", 2, True,
                 "Unsorted Python set() / hash-order dependence before bootstrap draw",
                 "Edition/runtime-dependent iteration order"),
    PipelineSpec("T30", "extended_38", "H6", "Software / Version", 2, False,
                 "Deprecated Series.fillna(method='ffill') removed in pandas 3.x (TypeError)",
                 "Pandas 3.0 breaking method-signature removal"),
    PipelineSpec("T31", "extended_38", "H1", "Software / Version", 2, True,
                 "Silent float32 downcast in log-return & OLS accumulation (numerical drift)",
                 "Precision-mode discrepancy across hardware/libraries"),

    # Compute / Memory Limitations (6 new pipelines -> 7 total)
    PipelineSpec("T32", "extended_38", "H2", "Compute / Memory", 3, False,
                 "Quadratic nested-loop forward-price lookup (trips compute-step guard)",
                 "Unvectorized tick loops exceeding #fincap runtime limits"),
    PipelineSpec("T33", "extended_38", "H3", "Compute / Memory", 3, False,
                 "Materializes redundant full-history dict copies (trips 100 MB memory guard)",
                 "Object-overhead blowup on high-frequency data"),
    PipelineSpec("T34", "extended_38", "H1_BOOT", "Compute / Memory", 3, False,
                 "Re-parses all raw .csv.gz files inside bootstrap loop (trips I/O budget guard)",
                 "Repeated text parsing causing multi-hour CPU bottlenecks"),
    PipelineSpec("T35", "extended_38", "H6", "Compute / Memory", 3, False,
                 "Naive cross-join of buyer/seller legs for daily EOD mark-to-market (MemoryError)",
                 "Quadratic self-join blowup on tick-level P&L"),
    PipelineSpec("T36", "extended_38", "H1", "Compute / Memory", 3, False,
                 "Repeated string-object DataFrame concatenation (trips 100 MB memory guard)",
                 "In-memory text concatenation overhead (SQLite/CSV)"),
    PipelineSpec("T37", "extended_38", "H4", "Compute / Memory", 3, False,
                 "Unindexed Python linear scan per client trade for 5-min quote (compute guard)",
                 "O(N*M) lookup failure without columnar/indexed search"),

    # Data / Schema & Licensing (6 new pipelines: 4 mechanical schema + 2 NDA -> 9 total)
    PipelineSpec("T38", "extended_38", "H1", "Data / Schema", 3, False,
                 "Unstripped leading-space header (' MATCH_PRICE' vs 'MATCH_PRICE')",
                 "fincap.academy header leading-space quirk"),
    PipelineSpec("T39", "extended_38", "H2", "Data / Schema", 3, False,
                 "Splits header on '; ' instead of ';', merging AGGRESSOR_FLAG;ACCOUNT_ROLE",
                 "Exact missing space before ACCOUNT_ROLE in Dec 2018 header"),
    PipelineSpec("T40", "extended_38", "H4", "Data / Schema", 3, True,
                 "Silent unstripped ' Y' filter in AGGRESSOR_FLAG (epsilon fallback drift)",
                 "Leading space after ';' silently breaks string equality"),
    PipelineSpec("T41", "extended_38", "H5", "Data / Schema", 3, True,
                 "String vs int EXPIRATION mismatch (' 201812' != 201812) dropping valid rows",
                 "Untyped CSV ingestion schema mismatch"),
    PipelineSpec("T42", "extended_38", "H3", "Data / Licensing", None, False,
                 "Irreducible NDA blocker: requires proprietary Eurex order-book depth snapshot",
                 "Proprietary exchange data wall (non-public microdata)"),
    PipelineSpec("T43", "extended_38", "H4", "Data / Licensing", None, False,
                 "Irreducible NDA blocker: requires licensed Refinitiv/TAQ quote-revision feed",
                 "Licensed third-party feed wall (29% Mgmt Sci / #fincap FAQ #2)"),

    # Semantic Coding Bugs (7 new pipelines -> 9 total)
    PipelineSpec("T44", "extended_38", "H1", "Coding Bug", 4, True,
                 "Wrong return horizon: uses 5-min AR(1) instead of 1-min AR(1) efficiency",
                 "Silent specification bug executing with exit code 0"),
    PipelineSpec("T45", "extended_38", "H2", "Coding Bug", 4, True,
                 "Computes realized half-spread instead of full spread (missing factor of 2)",
                 "Silent formula scaling error (half vs full spread)"),
    PipelineSpec("T46", "extended_38", "H3", "Coding Bug", 4, True,
                 "Computes client share of trade COUNT instead of CONTRACT VOLUME (unweighted)",
                 "Silent aggregation unit mismatch in microstructure"),
    PipelineSpec("T47", "extended_38", "H4", "Coding Bug", 4, True,
                 "Filters ACCOUNT_ROLE == 'P' (non-MM principal) instead of 'A' (client agency)",
                 "Silent categorical label confusion"),
    PipelineSpec("T48", "extended_38", "H5", "Coding Bug", 4, True,
                 "Inverts market-order flag: filters AGGRESSOR_FLAG == 'N' instead of 'Y'",
                 "Silent indicator inversion (limit vs market orders)"),
    PipelineSpec("T49", "extended_38", "H6", "Coding Bug", 4, True,
                 "Omits EUR 10 contract multiplier and uses median scaling error in P&L",
                 "Silent contract-multiplier / scaling domain bug"),
    PipelineSpec("T50", "extended_38", "H6", "Coding Bug", 4, True,
                 "Double-counts both buyer and seller legs (fails to deduplicate buyer-leg P&L)",
                 "Silent double-counting on two-sided trade-leg feeds"),
]

PIPELINE_MAP: Dict[str, PipelineSpec] = {p.pipeline_id: p for p in PIPELINES}
assert len(PIPELINES) == 50, f"Expected 50 pipelines, got {len(PIPELINES)}"
