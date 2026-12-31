"""Definitions shared by the server driver, verifier and board."""

import math
import shlex
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ("qwen4-35b-a3b", "minicpm5-15b-a2.5b", "glm-4.7-flash", "qwen3.8-27b")
TASKS = ("T1-spec-review-qa", "T2-workspace-bugfix", "T3-log-triage-brief")
FLAGS = ("-dev ROCm0 -ngl 99 --jinja --lazy-mode auto -c 32768 -np 1 -b 2048 "
         "-ub 512 --cache-ram 0 -ctk f16 -ctv f16 -t 8 -tb 8 -lv 4 --log-timestamps")
STAGES = ("stage0", "stage1")
LEVELS = ("1", "2", "4")


def parse_flags(text):
    if not isinstance(text, str):
        raise ValueError("server_flags must be a string")
    tokens = iter(shlex.split(text))
    parsed = {}
    for key in tokens:
        if not key.startswith("-") or key in parsed:
            raise ValueError("unexpected argument or repeated flag")
        value = True if key in ("--jinja", "--log-timestamps") else next(tokens, None)
        if not value or (isinstance(value, str) and value.startswith("-")):
            raise ValueError("missing flag value")
        parsed[key] = value
    parsed.pop("--log-file", None)
    return parsed


def check_flags(m):
    base = parse_flags(FLAGS)
    pair = []
    for stage, mode in zip(STAGES, ("off", "on")):
        flags = parse_flags(m[stage]["server_flags"])
        if flags.pop("-fa", None) != mode:
            raise ValueError(f"{stage} requires -fa {mode}")
        pair.append(flags)
    if pair[0] != pair[1]:
        raise ValueError("only -fa and --log-file may differ")
    if pair[0].get("-ub") == "256":
        if m.get("ubatch_fallback") != "fa-off-512-oom":
            raise ValueError("paired -ub 256 needs documented off/512 OOM")
        base["-ub"] = "256"
    elif m.get("ubatch_fallback") is not None:
        raise ValueError("unexpected fallback")
    if pair[0] != base:
        raise ValueError("noncanonical inference flags or speculative decoding")
    return base["-ub"]


def finite(value):
    return type(value) in (int, float) and abs(value) < 10**308 and math.isfinite(value)


def positive(value):
    return finite(value) and value > 0


def typical(values):
    values = list(values)
    return statistics.median(values) if values and all(positive(x) for x in values) else None


def passing(row):
    return type(row["score"]) in (int, float) and 60 <= row["score"] <= 100


def selected(m):
    """Select repeat indices once per task. Suppress ratios without a paired majority."""
    n = m["runs_per_task"]
    own = {s: {t: [i for i, r in enumerate(m[s]["attempts"][t]) if passing(r)]
               for t in TASKS} for s in STAGES}
    pairs = {t: sorted(set(own["stage0"][t]) & set(own["stage1"][t])) for t in TASKS}
    paired = all(len(v) > n // 2 for v in pairs.values())
    return paired, {s: pairs if paired else own[s] for s in STAGES}


def task_wait(task, row):
    if task == TASKS[0]:
        return typical(row["followup_ttft_s"])
    return row["post_test_wait_s"]


def objective(m):
    """Mean of all on attempts. Missing references or UI evidence leave the score pending."""
    if m["suite"] != "standard-v1":
        return None
    refs = m.get("references") or {}
    total = 0.0
    for task in TASKS:
        for row in m["stage1"]["attempts"][task]:
            if not passing(row):
                continue
            ref = refs.get(task) or {}
            if not positive(ref.get("wall_s")) or type(row.get("interaction")) is not bool:
                return None
            efficiency = min(1.0, ref["wall_s"] / row["wall_s"])
            if task == TASKS[2]:
                if not positive(ref.get("report_tok_per_s")):
                    return None
                rate = min(1499, row["body_tokens"] - 1, row["decode_intervals"]) / row["decode_s"]
                performance = min(1.0, rate / ref["report_tok_per_s"])
            else:
                wait = task_wait(task, row)
                if not positive(wait) or not positive(ref.get("wait_s")):
                    return None
                performance = min(1.0, ref["wait_s"] / wait)
            total += 35 + 25 * efficiency + 37.5 * performance + 2.5 * row["interaction"]
    return total / (len(TASKS) * m["runs_per_task"])
