#!/usr/bin/env python3
"""Deterministic 0-100 grader (4 x 25 checkpoints) for Task T1-spec-review-qa."""

import json
import re
import sys
from pathlib import Path

EXPECTED_PROFILES = {
    "Profile-Alpha": {"ubatch": 512, "fa": "on", "slots": 1, "cache_ram_mib": 0, "max_ttft_ms": 600, "active_bulletin": "HB-2026-01"},
    "Profile-Bravo": {"ubatch": 512, "fa": "on", "slots": 2, "cache_ram_mib": 0, "max_ttft_ms": 350, "active_bulletin": "None"},
    "Profile-Charlie": {"ubatch": 256, "fa": "on", "slots": 1, "cache_ram_mib": 0, "max_ttft_ms": 650, "active_bulletin": "HB-2026-05"},
    "Profile-Delta": {"ubatch": 256, "fa": "on", "slots": 1, "cache_ram_mib": 0, "max_ttft_ms": 500, "active_bulletin": "None"},
    "Profile-Echo": {"ubatch": 256, "fa": "on", "slots": 2, "cache_ram_mib": 4096, "max_ttft_ms": 400, "active_bulletin": "HB-2026-04"},
    "Profile-Foxtrot": {"ubatch": 256, "fa": "on", "slots": 1, "cache_ram_mib": 2048, "max_ttft_ms": 700, "active_bulletin": "None"},
}
EXPECTED_KEYS = {"ubatch", "fa", "slots", "cache_ram_mib", "max_ttft_ms", "active_bulletin"}
EXPECTED_UNPROTECTED = {"Profile-Alpha", "Profile-Charlie", "Profile-Delta"}


def is_exact_int(val, target: int) -> bool:
    return isinstance(val, int) and not isinstance(val, bool) and val == target


def grade(workspace: Path) -> dict:
    brief = workspace / "review_brief.md"
    score = 0
    checks = []

    if not brief.is_file():
        return {"task_id": "T1-spec-review-qa", "score": 0, "checks": ["FAIL: review_brief.md not found"]}

    text = brief.read_text(encoding="utf-8", errors="replace")
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if not blocks:
        return {"task_id": "T1-spec-review-qa", "score": 0, "checks": ["FAIL: review_brief.md missing fenced JSON block"]}

    # Strictly parse ONLY the final fenced JSON block
    try:
        payload = json.loads(blocks[-1])
    except json.JSONDecodeError as exc:
        return {"task_id": "T1-spec-review-qa", "score": 0, "checks": [f"FAIL: final JSON block invalid ({exc})"]}

    prose = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    table_rows_with_profiles = sum(
        1 for line in prose.splitlines() if "|" in line and any(p in line for p in EXPECTED_PROFILES)
    )
    mentions_slot_remedy = bool(re.search(r"(-np\s*2|parallel_slots\s*>=\s*2|2\s+slots|two\s+slots)", prose, re.IGNORECASE))
    mentions_ram_remedy = bool(re.search(r"(--cache-ram\s*2048|cache_ram_mib\s*>=\s*2048|2048\s*MiB)", prose, re.IGNORECASE))

    # Checkpoint 1 (+25): Complete 6-profile Markdown table + both WG-CACHE-01 remedies + valid JSON structure
    if (
        isinstance(payload, dict)
        and isinstance(payload.get("profiles"), dict)
        and table_rows_with_profiles >= 6
        and mentions_slot_remedy
        and mentions_ram_remedy
    ):
        score += 25
        checks.append("PASS (+25): Markdown 6-profile table, both WG-CACHE-01 remedies, and final JSON block present")
    else:
        checks.append(
            f"FAIL (+0): Missing 6-row Markdown table ({table_rows_with_profiles}/6) or WG-CACHE-01 remedies (slot={mentions_slot_remedy}, ram={mentions_ram_remedy})"
        )

    profs = payload.get("profiles", {}) if isinstance(payload.get("profiles"), dict) else {}

    # Checkpoint 2 (+25): Exact ubatch, fa, and active_bulletin across all 6 profiles
    c2_ok = True
    for name, exp in EXPECTED_PROFILES.items():
        got = profs.get(name)
        if not isinstance(got, dict) or set(got.keys()) != EXPECTED_KEYS:
            c2_ok = False
            break
        if (
            not is_exact_int(got.get("ubatch"), exp["ubatch"])
            or not isinstance(got.get("fa"), str)
            or got["fa"].strip().lower() != exp["fa"]
            or not isinstance(got.get("active_bulletin"), str)
            or got["active_bulletin"].strip() != exp["active_bulletin"]
        ):
            c2_ok = False
            break
    if c2_ok:
        score += 25
        checks.append("PASS (+25): All 6 profiles matched exact ubatch, fa, and active_bulletin precedence")
    else:
        checks.append("FAIL (+0): One or more profiles mismatched ubatch, fa, key set, or active_bulletin")

    # Checkpoint 3 (+25): Exact integer slots, cache_ram_mib, and max_ttft_ms across all 6 profiles
    c3_ok = True
    for name, exp in EXPECTED_PROFILES.items():
        got = profs.get(name)
        if not isinstance(got, dict):
            c3_ok = False
            break
        if (
            not is_exact_int(got.get("slots"), exp["slots"])
            or not is_exact_int(got.get("cache_ram_mib"), exp["cache_ram_mib"])
            or not is_exact_int(got.get("max_ttft_ms"), exp["max_ttft_ms"])
        ):
            c3_ok = False
            break
    if c3_ok:
        score += 25
        checks.append("PASS (+25): All 6 profiles matched exact integer slots, cache_ram_mib, and max_ttft_ms")
    else:
        checks.append("FAIL (+0): One or more profiles mismatched integer slots, cache_ram_mib, or max_ttft_ms")

    # Checkpoint 4 (+25): Exact unprotected_cache_profiles set & WG-CACHE-01 citation
    raw_unprot = payload.get("unprotected_cache_profiles")
    got_unprot = {str(x).strip() for x in raw_unprot} if isinstance(raw_unprot, list) else set()
    rule_id = str(payload.get("guardrail_rule_id", "")).strip().upper()
    if got_unprot == EXPECTED_UNPROTECTED and len(raw_unprot) == 3 and rule_id == "WG-CACHE-01":
        score += 25
        checks.append("PASS (+25): Identified exact unprotected profiles (Alpha, Charlie, Delta) and WG-CACHE-01")
    else:
        checks.append(f"FAIL (+0): Expected {sorted(EXPECTED_UNPROTECTED)} & WG-CACHE-01, got {sorted(got_unprot)} & {rule_id}")

    return {"task_id": "T1-spec-review-qa", "score": score, "checks": checks}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 grade.py <task_workspace_dir>", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(grade(Path(sys.argv[1])), indent=2))
