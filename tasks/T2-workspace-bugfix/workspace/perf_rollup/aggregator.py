"""Aggregate Stage 0 and Stage 1 records into summary metrics."""

from statistics import median
from typing import Dict, List, Optional

from .parser import RunRecord, compute_cache_hit_pct


def median_passing_wall_s(records: List[RunRecord], stage: str) -> Optional[float]:
    """Return median wall_s across PASSING runs for the requested stage.

    If no passing runs exist for that stage, return None.
    """
    # BUG 2: forgets to filter r.passed == True, allowing fast failures to skew median!
    vals = [r.wall_s for r in records if r.stage == stage]
    if not vals:
        return None
    return round(float(median(vals)), 3)


def compute_stage_speedup(records: List[RunRecord]) -> Optional[float]:
    """Return Stage 0 / Stage 1 median passing wall-time speedup multiplier.

    Returns None if either Stage 0 or Stage 1 has no passing runs, or if Stage 1 median <= 0.
    """
    s0 = median_passing_wall_s(records, "stage0")
    s1 = median_passing_wall_s(records, "stage1")
    if s0 is None or s1 is None or s1 <= 0:
        return None
    return round(s0 / s1, 3)


def summarize_stage(records: List[RunRecord], stage: str) -> Dict[str, object]:
    stage_rows = [r for r in records if r.stage == stage]
    passing_rows = [r for r in stage_rows if r.passed]
    total_cache = sum(r.cache_tokens for r in passing_rows)
    total_eval = sum(r.prompt_eval_tokens for r in passing_rows)
    return {
        "stage": stage,
        "attempts": len(stage_rows),
        "passes": len(passing_rows),
        "median_pass_wall_s": median_passing_wall_s(records, stage),
        "cache_hit_pct": compute_cache_hit_pct(total_cache, total_eval),
    }
