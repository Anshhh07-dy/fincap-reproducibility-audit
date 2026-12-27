"""Metadata registry of all 50 constructed stress-test scenarios (T01-T50).

IMPORTANT TERMINOLOGY & DESIGN NOTE:
  - `baseline_12` (T01-T12) are 12 CONSTRUCTED scenarios mirroring the failure
    classes discussed in the prior draft — they are NOT the 12 private #fincap
    research-team scripts.
  - `extended_38` (T13-T50) are 38 additional constructed scenarios (5 clean
    controls + 33 single-mechanism defects).
  - THIS REGISTRY CONTAINS NO `resolved_at_layer` FIELD. Execution dispatch
    (`src/pipelines/implementations.py`) never reads this file to decide whether
    to switch to a clean implementation. Every pipeline executes its own real code
    through the uniform blind `ExecutionContext`.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List


@dataclass(frozen=True)
class PipelineSpec:
    pipeline_id: str
    group: str
    hypothesis: str
    failure_class: str
    is_silent_mechanism: bool
    description: str
    empirical_basis: str
    note: str = ""

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


PIPELINES: List[PipelineSpec] = [
    # ------------------------------------------------------------------
    # BASELINE SCENARIO SET A: 12 CONSTRUCTED SCENARIOS (T01-T12)
    # ------------------------------------------------------------------
    PipelineSpec("T01", "baseline_12", "H1", "Clean Control", False,
                 "Parameterized, deterministic H1 baseline (OLS SE)", "Control benchmark"),
    PipelineSpec("T02", "baseline_12", "H1_BOOT", "Incomplete Doc", False,
                 "Hardcoded Windows path (C:\\Users\\...) + unpinned bootstrap RNG seed",
                 "#fincap missing master script / hardcoded OS paths"),
    PipelineSpec("T03", "baseline_12", "H2", "Data / Schema", False,
                 "Prose-vs-header mismatch (BUY_SELL vs BUY_SELL_ID) + CSV whitespace",
                 "fincap.academy codebook vs Dec 2018 raw CSV header"),
    PipelineSpec("T04", "baseline_12", "H2", "Software / Version", False,
                 "Deprecated pandas 1.x DataFrame.append() API failing in pandas 2+/3+",
                 "Cross-version API churn across ecosystems"),
    PipelineSpec("T05", "baseline_12", "H3", "Incomplete Doc", False,
                 "Missing master script / reads unbuilt intermediate CSV path",
                 "#fincap missing master execution script"),
    PipelineSpec("T06", "baseline_12", "H3", "Data / Schema", True,
                 "Unstripped CSV whitespace: ACCOUNT_ROLE == 'A' misses ' A' (epsilon fallback)",
                 "Leading space after ';' in raw #fincap CSV rows"),
    PipelineSpec("T07", "baseline_12", "H4", "Compute / Memory", False,
                 "Naive dense O(N^2) Cartesian timestamp matrix (OS-capped subprocess at L0-L2; indexed partitioned SQLite stream at L3+)",
                 "High-frequency memory exhaustion; real resource-capped stress test on 192k rows"),
    PipelineSpec("T08", "baseline_12", "H4", "Software / Version", True,
                 "Non-deterministic tie-breaking across identical 10 ms timestamps",
                 "Non-unique sort instability (deterministic key != true chronological order)"),
    PipelineSpec("T09", "baseline_12", "H5", "Coding Bug", True,
                 "Semantic omission: fails to exclude pre-Nov 2009 blank AGGRESSOR_FLAG rows",
                 "fincap.academy AGGRESSOR_FLAG Nov 2009 structural break"),
    PipelineSpec("T10", "baseline_12", "H5", "Incomplete Doc", False,
                 "Hardcoded macOS path (/Users/phd_student/...) + unpinned RNG seed",
                 "OS-specific absolute paths in replication packages"),
    PipelineSpec("T11", "baseline_12", "H6", "Coding Bug", True,
                 "Semantic sign inversion: +1 Seller / -1 Buyer in P&L formula",
                 "Directional sign-reversal error class"),
    PipelineSpec("T12", "baseline_12", "H6", "Data / Licensing", False,
                 "External licensed Bloomberg settlement file required (restricted / FAQ #2 barred)",
                 "Proprietary vendor data wall + #fincap FAQ #2 ban"),

    # ------------------------------------------------------------------
    # EXTENDED SCENARIO SET B: 38 CONSTRUCTED SCENARIOS (T13-T50)
    # ------------------------------------------------------------------
    PipelineSpec("T13", "extended_38", "H2", "Clean Control", False,
                 "Parameterized, deterministic H2 realized-spread baseline", "Control benchmark"),
    PipelineSpec("T14", "extended_38", "H3", "Clean Control", False,
                 "Parameterized, deterministic H3 client volume share baseline", "Control benchmark"),
    PipelineSpec("T15", "extended_38", "H4", "Clean Control", False,
                 "Parameterized, deterministic H4 client realized-spread baseline", "Control benchmark"),
    PipelineSpec("T16", "extended_38", "H5", "Clean Control", False,
                 "Parameterized, deterministic H5 client market-order share baseline", "Control benchmark"),
    PipelineSpec("T17", "extended_38", "H6", "Clean Control", False,
                 "Parameterized, deterministic H6 client relative GTR baseline", "Control benchmark"),

    # Incomplete Documentation (7 new -> 10 total)
    PipelineSpec("T18", "extended_38", "H1", "Incomplete Doc", False,
                 "Windows backslash relative path (data\\raw\\...) failing on POSIX",
                 "Cross-platform path separator issue"),
    PipelineSpec("T19", "extended_38", "H2", "Incomplete Doc", False,
                 "Wrong uncompressed filename extension (.csv instead of .csv.gz)",
                 "Undocumented compression format"),
    PipelineSpec("T20", "extended_38", "H3", "Incomplete Doc", False,
                 "Wrong delimiter assumption (comma ',' instead of semicolon ';')",
                 "Missing file-format specification"),
    PipelineSpec("T21", "extended_38", "H1_BOOT", "Incomplete Doc", True,
                 "Unpinned RNG in bootstrap resampling (run-to-run SE drift)",
                 "Unseeded random draw instability"),
    PipelineSpec("T22", "extended_38", "H5", "Incomplete Doc", False,
                 "Writes intermediate table into non-existent subdirectory without mkdir",
                 "Missing output-directory creation"),
    PipelineSpec("T23", "extended_38", "H6", "Incomplete Doc", False,
                 "Assumes wrong working directory (../data/raw relative to missing scripts/)",
                 "Missing project-root convention"),
    PipelineSpec("T24", "extended_38", "H1", "Incomplete Doc", True,
                 "Manual transcription rounding slip (truncating beta & SE to 1 decimal place)",
                 "Manual copy-paste rounding error class"),

    # Software / Version Conflicts & Non-Determinism (7 new -> 9 total)
    PipelineSpec("T25", "extended_38", "H1", "Software / Version", False,
                 "Removed np.float alias in NumPy 2.x (AttributeError)",
                 "Major-version NumPy breaking API change"),
    PipelineSpec("T26", "extended_38", "H2", "Software / Version", False,
                 "Deprecated DataFrame.iteritems() removed in pandas 2+/3+ (AttributeError)",
                 "Major-version pandas deprecation breakage"),
    PipelineSpec("T27", "extended_38", "H3", "Software / Version", True,
                 "Population ddof=0 vs sample ddof=2 OLS residual variance mismatch",
                 "Cross-package SE convention differences"),
    PipelineSpec("T28", "extended_38", "H4", "Software / Version", True,
                 "Unstable tie-breaking across identical 10 ms keys (second random seed)",
                 "Non-unique sort order instability"),
    PipelineSpec("T29", "extended_38", "H1_BOOT", "Software / Version", True,
                 "Unsorted Python set() iteration order before bootstrap resampling",
                 "Hash-order dependence across runtimes"),
    PipelineSpec("T30", "extended_38", "H6", "Software / Version", False,
                 "Deprecated Series.fillna(method='ffill') removed in pandas 3.x (TypeError)",
                 "Pandas 3.0 breaking method removal"),
    PipelineSpec("T31", "extended_38", "H1", "Software / Version", True,
                 "Silent float32 downcast in price/log-return computation",
                 "Precision-mode numerical drift"),

    # Compute / Memory Stress Scenarios — REAL OS-capped subprocesses (6 new -> 7 total)
    PipelineSpec("T32", "extended_38", "H2", "Compute / Memory", False,
                 "Real O(N^2) Python nested-loop forward-price lookup (1.66M real comparisons; completes within 30s safety cap on 16k/yr slices)",
                 "Unvectorized tick loop; disclosed as completing at 192k-row scale"),
    PipelineSpec("T33", "extended_38", "H3", "Compute / Memory", False,
                 "Real redundant Python dict-of-rows copies (OS RLIMIT_AS 384 MB cap at L0-L2)",
                 "Object-overhead memory blowup; deterministic memory-cap stress test"),
    PipelineSpec("T34", "extended_38", "H1_BOOT", "Compute / Memory", False,
                 "Real repeated gzip CSV parsing inside 300-draw bootstrap loop (OS 2s timeout, >1000x margin)",
                 "Repeated text I/O bottleneck; real resource-capped stress test"),
    PipelineSpec("T35", "extended_38", "H6", "Compute / Memory", False,
                 "Real dense buyer/seller cross-join subtraction matrix (OS RLIMIT_AS 256 MB cap)",
                 "Quadratic leg self-join; deterministic memory-cap stress test"),
    PipelineSpec("T36", "extended_38", "H1", "Compute / Memory", False,
                 "Real repeated untyped string-object DataFrame concatenation (OS RLIMIT_AS 384 MB cap)",
                 "In-memory text concatenation overhead; deterministic memory-cap stress test"),
    PipelineSpec("T37", "extended_38", "H4", "Compute / Memory", False,
                 "Real unindexed NumPy linear scan with chosen 250M-element cutoff (exit 124 at L0-L2; repeatable cutoff, not a natural crash)",
                 "O(N*M) lookup without sorted index; chosen machine-speed-independent cutoff"),

    # Data / Schema & Licensing (6 new -> 9 total)
    PipelineSpec("T38", "extended_38", "H1", "Data / Schema", False,
                 "Unstripped leading-space header (' MATCH_PRICE' vs 'MATCH_PRICE')",
                 "fincap.academy header leading-space quirk"),
    PipelineSpec("T39", "extended_38", "H2", "Data / Schema", False,
                 "Splits header on '; ' instead of ';', merging AGGRESSOR_FLAG;ACCOUNT_ROLE",
                 "Exact missing space before ACCOUNT_ROLE in Dec 2018 header"),
    PipelineSpec("T40", "extended_38", "H4", "Data / Schema", True,
                 "Unstripped ' Y' filter in AGGRESSOR_FLAG (0 matched rows -> ValueError at L0-L2)",
                 "Leading space after ';' silently breaks string equality"),
    PipelineSpec("T41", "extended_38", "H5", "Data / Schema", True,
                 "String vs int EXPIRATION comparison (' 201812' != 201812) dropping valid rows",
                 "Untyped CSV ingestion schema mismatch"),
    PipelineSpec("T42", "extended_38", "H3", "Data / Licensing", False,
                 "Requires proprietary Eurex limit-order-book depth snapshot",
                 "Proprietary exchange data wall"),
    PipelineSpec("T43", "extended_38", "H4", "Data / Licensing", False,
                 "Requires licensed Refinitiv/TAQ quote-revision feed",
                 "Licensed third-party feed wall"),

    # Isolated Semantic Coding Bugs (7 new -> 9 total)
    PipelineSpec("T44", "extended_38", "H1", "Coding Bug", True,
                 "Wrong return horizon: uses 5-min AR(1) instead of 1-min AR(1) efficiency",
                 "Isolated specification-horizon bug executing with exit code 0"),
    PipelineSpec("T45", "extended_38", "H2", "Coding Bug", True,
                 "Isolated half-spread error (spread_factor=1.0 vs 2.0, NO offset): level drops -50.0% while annualized % change is scale-invariant (0.00% diff!)",
                 "Demonstrates scale-invariance masking pure multiplicative bugs under #fincap FAQ #6",
                 note="SCALE_INVARIANT_PCT_CHANGE"),
    PipelineSpec("T46", "extended_38", "H3", "Coding Bug", True,
                 "Computes client share of trade COUNT instead of CONTRACT VOLUME (unweighted)",
                 "Isolated aggregation-unit mismatch"),
    PipelineSpec("T47", "extended_38", "H4", "Coding Bug", True,
                 "Filters ACCOUNT_ROLE == 'P' (non-MM principal) instead of 'A' (client agency)",
                 "Isolated categorical-label confusion"),
    PipelineSpec("T48", "extended_38", "H5", "Coding Bug", True,
                 "Inverts market-order flag: filters AGGRESSOR_FLAG == 'N' instead of 'Y'",
                 "Isolated indicator inversion"),
    PipelineSpec("T49", "extended_38", "H6", "Coding Bug", True,
                 "Isolated unweighted trade-size error: replaces TRADE_SIZE with 1 (contract multiplier unchanged)",
                 "Isolated weighting omission in client relative GTR"),
    PipelineSpec("T50", "extended_38", "H6", "Coding Bug", True,
                 "Isolated asymmetric leg truncation: restricts client GTR to buyer legs only (omits client seller legs)",
                 "Isolated side-filtering error on two-sided trade-leg feeds"),
]

PIPELINE_MAP: Dict[str, PipelineSpec] = {p.pipeline_id: p for p in PIPELINES}
assert len(PIPELINES) == 50, f"Expected 50 pipelines, got {len(PIPELINES)}"
