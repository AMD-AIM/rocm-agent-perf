"""Format rollup dictionaries into a one-line Markdown table row."""

from typing import Dict, Optional


def format_markdown_row(harness: str, model: str, s0: Dict[str, object], s1: Dict[str, object], speedup: Optional[float]) -> str:
    w0 = f"{s0['median_pass_wall_s']:.2f}s" if s0["median_pass_wall_s"] is not None else "NA"
    w1 = f"{s1['median_pass_wall_s']:.2f}s" if s1["median_pass_wall_s"] is not None else "NA"
    sp = f"{speedup:.2f}x" if speedup is not None else "NA"
    return f"| {harness} | {model} | {w0} -> {w1} | {sp} | {s0['cache_hit_pct']:.1f}% -> {s1['cache_hit_pct']:.1f}% |"
