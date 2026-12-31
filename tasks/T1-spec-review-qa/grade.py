#!/usr/bin/env python3
"""Verify three independent final messages from the same conversation."""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from grading import regular, snapshot, unique_json, verdict, visible

EXPECTED = [
    {"rows": [["A", 3, 8, 7], ["B", 8, 6, 9], ["C", 14, 12, 4],
              ["D", 20, 7, 8], ["E", 27, 11, 6], ["F", 35, 3, 5]],
     "total_ms": 39, "decision": "SWITCH"},
    {"B_initial_wait_ms": 14, "E_initial_backlog": 21, "sections": [8, 27]},
    {"correction": "R7", "E_final_wait_ms": 12, "total_ms": 45, "peak_backlog": 12, "decision": "HOLD"},
]


def check(turns):
    if not isinstance(turns, list) or len(turns) != 3:
        raise ValueError("exactly three final messages required")
    for i, (raw, expected) in enumerate(zip(turns, EXPECTED), 1):
        text = visible(raw)
        block = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.I | re.S)
        data = unique_json(block[1] if block else text)
        # Canonical JSON distinguishes integers from booleans and floating point answers.
        if json.dumps(data, sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ValueError(f"incorrect or ambiguous response on turn {i}")


def grade(workspace, answers=None):
    try:
        files = snapshot(workspace)
        raw = regular(answers) if answers else files.pop("answers.json")
        if files != snapshot(ROOT / "workspace"):
            raise ValueError("handbook or workspace changed")
        check(unique_json(raw))
        return verdict(ROOT.name, verified_turns=3)
    except (ValueError, OSError, TypeError, KeyError, RuntimeError) as exc:
        return verdict(ROOT.name, exc)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--answers", type=Path, help="JSON array of three captured final strings")
    args = parser.parse_args()
    print(json.dumps(grade(args.workspace, args.answers)))
