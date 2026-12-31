#!/usr/bin/env python3
"""Read a measured package and print its recomputed metrics. No files are written."""

import argparse
import json
import re
import statistics
from pathlib import Path

if __package__:
    from .protocol import MODELS, STAGES, TASKS, check_flags, positive, selected, task_wait, typical
    from .parse_llama_log import parse_log
else:
    from protocol import MODELS, STAGES, TASKS, check_flags, positive, selected, task_wait, typical
    from parse_llama_log import parse_log


def require(ok, message):
    if not ok:
        raise ValueError(message)


def native(path, model, mode, aux):
    require(path.is_file() and not path.is_symlink(), "missing dedicated stage log")
    text = path.read_text(encoding="utf-8")
    require(not re.search(r"Vulkan|using device\s+(?!ROCm0\b)\S|draft acceptance|draft-mtp", text, re.I),
            "wrong device or speculative decoding")
    states = re.findall(r"flash[_ ]att(?:ention|n)(?:_type)?\s*[:=]\s*(\w+)", text, re.I)
    require(states and all(v.lower() in (("on", "enabled", "true", "1") if mode == "on"
                              else ("off", "disabled", "false", "0")) for v in states), "missing or wrong FA state")
    require(isinstance(aux, list) and all(type(x) is int for x in aux) and len(set(aux)) == len(aux),
            "invalid auxiliary task IDs")
    proof = parse_log(path, aux_task_ids=set(aux))
    layers = (41, 29, 48, 66)[MODELS.index(model)]
    require(proof["rocm_device_verified"] and proof["gpu_layers_offloaded"] == [f"{layers}/{layers}"],
            "require ROCm0 and full main model offload")
    require((proof["n_slots"], proof["n_ctx_slot"]) == (1, 32768), "wrong slots or context")
    require(proof["aux_requests"] == len(aux) and {r["task_id"] for r in proof["per_request"] if r["role"] == "aux"} == set(aux), "ambiguous auxiliary IDs")
    return proof


def inspect_row(row, task, proof):
    require(type(row["score"]) is int and row["score"] in (0, 100), "binary task score required")
    require(positive(row["wall_s"]) and positive(row["vram_peak_mib"]), "invalid elapsed or peak")
    require(row.get("interaction") is None or type(row["interaction"]) is bool, "invalid UI evidence")
    if not row["score"]:
        require(bool(row.get("failure")), "record a failure category")
        return
    require(not row.get("failure"), "failure marked as success")
    main = [r for r in proof["per_request"] if r["role"] == "main"]
    require(main and not proof["incomplete_requests"] and all(
        positive(r["prompt_ms"]) and positive(r["prompt_eval_tokens"]) and r["eval_tokens"] > 0
        and r["slot_id"] == 0 and positive(r["total_input_tokens"]) and r["total_input_tokens"] <= 32768
        for r in main), "missing, incomplete or invalid native timing")
    require(all(r["total_input_tokens"] >= r["prompt_eval_tokens"] for r in main),
            "evaluated tokens exceed total input")
    require(sum(r["eval_ms"] for r in main if r["eval_tokens"] >= 2) <= row["wall_s"] * 1000 + 1,
            "decode time exceeds wall")
    if task == TASKS[0]:
        require(len(main) == 3 and 18000 <= main[0]["total_input_tokens"] <= 24576,
                "T1 needs full first input and three turns")
        require(positive(row["turn1_ttft_s"]) and isinstance(row["followup_ttft_s"], list)
                and len(row["followup_ttft_s"]) == 2 and all(map(positive, row["followup_ttft_s"])),
                "T1 missing request times")
        require(row["turn1_ttft_s"] + sum(row["followup_ttft_s"]) <= row["wall_s"], "TTFT exceeds wall")
    elif task == TASKS[1]:
        require(len(main) >= 2 and positive(row["post_test_wait_s"])
                and row["post_test_wait_s"] <= row["wall_s"], "T2 missing post-test wait")
    else:
        require(type(row["body_tokens"]) is int and 1350 <= row["body_tokens"] <= 1650
                and row["body_tokens"] <= proof["total_eval_tokens"], "T3 invalid effective length")
        require(proof["decode_intervals"] and positive(proof["total_eval_ms"]), "T3 missing decode timing")
        row.update(decode_intervals=proof["decode_intervals"], decode_s=proof["total_eval_ms"] / 1000)


def summarize(stage, selection, proofs):
    rows = stage["attempts"]
    chosen = {t: [rows[t][i] for i in selection[t]] for t in TASKS}
    scores = {t: statistics.median(r["score"] for r in rows[t]) for t in TASKS}
    passed = all(s >= 60 for s in scores.values())
    wall = sum(typical(r["wall_s"] for r in chosen[t]) for t in TASKS) if passed else None
    timed = [proofs[t, i] for t in TASKS for i in selection[t]]
    first = typical(r["turn1_ttft_s"] for r in chosen[TASKS[0]])
    waits = [typical(task_wait(t, r) for r in chosen[t]) for t in TASKS[:2]]
    follow = [r for p in timed for r in [r for r in p["per_request"] if r["role"] == "main"][1:]]
    cache = None
    if follow and all(r["cache_verified"] for r in follow):
        cache = 100 * sum(r["cache_tokens"] for r in follow) / sum(r["total_input_tokens"] for r in follow)
    pp = sum(p["total_prompt_eval_tokens"] for p in timed)
    pp_ms = sum(p["total_prompt_ms"] for p in timed)
    intervals = sum(p["decode_intervals"] for p in timed)
    ms = sum(p["total_eval_ms"] for p in timed)
    return dict(task_scores=scores, mean_task_score=statistics.mean(scores.values()),
                total_e2e_wall_s=wall, turn1_ttft_s=first, median_turn2_plus_wait_s=typical(waits),
                followup_wait_s=waits[0], post_test_wait_s=waits[1], turn2_plus_cache_hit_pct=cache,
                prefill_tok_per_s=1000 * pp / pp_ms if pp_ms else None,
                decode_tok_per_s=1000 * intervals / ms if ms else None,
                tpot_ms=ms / intervals if intervals else None,
                main_requests=sum(p["main_requests"] for p in proofs.values()),
                aux_requests=sum(p["aux_requests"] for p in proofs.values()),
                vram_peak_mib=max(r["vram_peak_mib"] for group in rows.values() for r in group))


def recompute(m, directory):
    check_flags(m)
    n = m["runs_per_task"]
    require(type(n) is int and n in (1, 3), "runs_per_task must be 1 or 3")
    require(m["suite"] == "standard-v1", "expected the standard suite")
    proofs = {s: {} for s in STAGES}
    expected = set()
    for s, mode in zip(STAGES, ("off", "on")):
        attempts = m[s]["attempts"]
        require(set(attempts) == set(TASKS), "wrong tasks")
        for task, rows in attempts.items():
            require(isinstance(rows, list) and len(rows) == n, "missing repeat")
            for i, row in enumerate(rows):
                filename = f"{s}_{task[:2]}_{i+1}.log"
                expected.add(filename)
                proof = native(directory / "logs" / filename, m["model"]["id"], mode,
                               row.get("aux_task_ids", []))
                inspect_row(row, task, proof)
                limit = m["hardware_and_engine"]["vram_mib"]
                require(positive(limit) and row["vram_peak_mib"] <= limit, "peak exceeds device capacity")
                proofs[s][task, i] = proof
    require({p.name for p in (directory / "logs").iterdir()} == expected, "unassigned stage log")
    paired, use = selected(m)
    for s in STAGES:
        m[s].update(summarize(m[s], use[s], proofs[s]))
        if paired:
            require(m[s]["turn2_plus_cache_hit_pct"] is not None and positive(m[s]["tpot_ms"]),
                    "paired result requires verified cache and generation timing")
    a, b = m["stage0"], m["stage1"]
    m["comparison"] = dict(
        e2e_speedup_x=a["total_e2e_wall_s"] / b["total_e2e_wall_s"] if paired else None,
        turn2_wait_speedup_x=a["median_turn2_plus_wait_s"] / b["median_turn2_plus_wait_s"] if paired else None,
        decode_speedup_x=b["decode_tok_per_s"] / a["decode_tok_per_s"] if paired else None)
    return m


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("package", type=Path)
    directory = p.parse_args().package
    data = json.loads((directory / "metrics.json").read_bytes())
    print(json.dumps(recompute(data, directory), allow_nan=False, indent=2))
