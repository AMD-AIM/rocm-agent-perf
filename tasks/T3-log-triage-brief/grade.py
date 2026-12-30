#!/usr/bin/env python3
"""Deterministic 0-100 grader (4 x 25 checkpoints) for Task T3-log-triage-brief."""

import json
import math
import re
import sys
from pathlib import Path


def close_num(got, exp: float, tol: float = 0.015) -> bool:
    if isinstance(got, bool) or not isinstance(got, (int, float)):
        return False
    val = float(got)
    return math.isfinite(val) and abs(val - exp) <= tol


def grade(workspace: Path) -> dict:
    report = workspace / "triage_report.md"
    score = 0
    checks = []

    if not report.is_file():
        return {"task_id": "T3-log-triage-brief", "score": 0, "checks": ["FAIL: triage_report.md not found"]}

    text = report.read_text(encoding="utf-8", errors="replace")
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if not blocks:
        return {"task_id": "T3-log-triage-brief", "score": 0, "checks": ["FAIL: triage_report.md missing fenced JSON block"]}

    # Parse ONLY the final JSON block
    try:
        payload = json.loads(blocks[-1])
    except json.JSONDecodeError as exc:
        return {"task_id": "T3-log-triage-brief", "score": 0, "checks": [f"FAIL: final JSON block invalid ({exc})"]}

    prose = re.sub(r"```.*?```", "", text, flags=re.DOTALL).strip()
    table_lines = [ln for ln in prose.splitlines() if ln.strip().startswith("|") and ln.strip().count("|") >= 3]
    mentions_eviction = any(k in prose.lower() for k in ("auto_title", "1_bg", "evict"))

    # Checkpoint 1 (+25): Genuine narrative (>=300 chars outside JSON), real >=4-row Markdown table, and eviction diagnosis
    if len(prose) >= 300 and len(table_lines) >= 4 and mentions_eviction:
        score += 25
        checks.append("PASS (+25): Narrative diagnosis (>=300 chars), Markdown table (>=4 rows), and auto_title eviction analysis present")
    else:
        checks.append(
            f"FAIL (+0): Prose/table check failed (prose_len={len(prose)}, table_rows={len(table_lines)}, eviction={mentions_eviction})"
        )

    # Checkpoint 2 (+25): Wall times & E2E speedup excluding background 1_bg row (tight rounding tolerance <= 0.015)
    if (
        close_num(payload.get("stage0_main_wall_s"), 105.47)
        and close_num(payload.get("stage1_main_wall_s"), 16.45)
        and close_num(payload.get("e2e_speedup_x"), 6.41)
    ):
        score += 25
        checks.append("PASS (+25): Main-turn wall times (105.47s -> 16.45s) and 6.41x speedup exact")
    else:
        checks.append(
            f"FAIL (+0): Wall time / speedup mismatch: {payload.get('stage0_main_wall_s')}, {payload.get('stage1_main_wall_s')}, {payload.get('e2e_speedup_x')}"
        )

    # Checkpoint 3 (+25): Turn-2 eviction speedup, decode tok/s, and Turn 2+ cache hit %
    if (
        close_num(payload.get("turn2_ttft_speedup_x"), 39.63)
        and close_num(payload.get("stage0_decode_tps"), 20.98)
        and close_num(payload.get("stage1_decode_tps"), 140.00)
        and close_num(payload.get("stage0_turn2_plus_cache_hit_pct"), 49.34)
        and close_num(payload.get("stage1_turn2_plus_cache_hit_pct"), 95.15)
    ):
        score += 25
        checks.append("PASS (+25): Turn-2 TTFT speedup (39.63x), decode tok/s (20.98 -> 140.00), and cache hit % (49.34% -> 95.15%) exact")
    else:
        checks.append("FAIL (+0): One or more decode_tps / turn2_ttft_speedup_x / cache_hit_pct values out of tight rounding tolerance")

    # Checkpoint 4 (+25): Hardware SOL cold-read lower bound (2.048 us) & efficiency (10.58%)
    if close_num(payload.get("sol_cold_read_us"), 2.048, 0.002) and close_num(payload.get("sol_efficiency_pct"), 10.58, 0.015):
        score += 25
        checks.append("PASS (+25): Single-expert Q4_K cold-read SOL (2.048 us) and efficiency (10.58%) exact")
    else:
        checks.append(f"FAIL (+0): SOL values mismatch: got {payload.get('sol_cold_read_us')} us, {payload.get('sol_efficiency_pct')}%")

    return {"task_id": "T3-log-triage-brief", "score": score, "checks": checks}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 grade.py <task_workspace_dir>", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(grade(Path(sys.argv[1])), indent=2))
