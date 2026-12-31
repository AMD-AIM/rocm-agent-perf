#!/usr/bin/env python3
"""Zero-proxy native llama-server (-lv 4) log parser for rocm-agent-perf.

Keyed strictly by (slot_id, task_id) across native llama-server log lines:
- Verifies ROCm device initialization and requires EVERY loaded model (main + optional MTP draft)
  to offload 100% of layers to GPU (X/Y with X == Y > 0, zero Vulkan).
- Extracts n_slots and n_ctx_slot directly from server startup.
- Pairs 'new prompt ... task.n_tokens = T', the FIRST 'cached n_tokens = C',
  'prompt eval time = ... / P tokens', 'eval time = ... / G tokens', and
  'draft acceptance = ... (A accepted / D generated)' per (slot_id, task_id).
- Cross-checks C == T - P on untruncated requests.
- Supports deterministic --exclude-task-ids (for READY warmup) and --aux-task-ids
  (for verified background helper requests such as auto-title calls).
"""

import argparse
import json
import re
import statistics
import math
import sys
from collections import OrderedDict
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

RE_DEVICE = re.compile(r"using device\s+(ROCm\d+|Vulkan\d+|CPU)\b", re.IGNORECASE)
RE_OFFLOAD = re.compile(r"offloaded\s+(\d+)/(\d+)\s+layers\s+to\s+GPU", re.IGNORECASE)
RE_SLOTS_INIT = re.compile(r"initializing,\s*n_slots\s*=\s*(\d+),\s*n_ctx_slot\s*=\s*(\d+)", re.IGNORECASE)

RE_NEW_PROMPT = re.compile(
    r"slot\s+operator\(\):\s*id\s*(\d+)\s*\|\s*task\s*(-?\d+)\s*\|\s*new prompt.*?task\.n_tokens\s*=\s*(\d+)",
    re.IGNORECASE,
)
RE_CACHED = re.compile(
    r"slot\s+operator\(\):\s*id\s*(\d+)\s*\|\s*task\s*(-?\d+)\s*\|\s*cached n_tokens\s*=\s*(\d+)",
    re.IGNORECASE,
)
RE_PROMPT_EVAL = re.compile(
    r"slot\s+print_timing:\s*id\s*(\d+)\s*\|\s*task\s*(-?\d+)\s*\|\s*prompt eval time\s*=\s*([0-9.]+)\s*ms\s*/\s*(\d+)\s*tokens",
    re.IGNORECASE,
)
RE_EVAL = re.compile(
    r"slot\s+print_timing:\s*id\s*(\d+)\s*\|\s*task\s*(-?\d+)\s*\|\s*eval time\s*=\s*([0-9.]+)\s*ms\s*/\s*(\d+)\s*(?:tokens|runs)",
    re.IGNORECASE,
)
RE_DRAFT = re.compile(
    r"slot\s+print_timing:\s*id\s*(\d+)\s*\|\s*task\s*(-?\d+)\s*\|\s*draft acceptance\s*=\s*[0-9.]+\s*\(\s*(\d+)\s*accepted\s*/\s*(\d+)\s*generated\)",
    re.IGNORECASE,
)


def parse_id_set(raw: Optional[str]) -> Set[int]:
    if not raw:
        return set()
    out: Set[int] = set()
    for part in raw.split(","):
        part = part.strip()
        if part:
            out.add(int(part))
    return out


def parse_log(
    log_path: Path,
    skip_warmup: int = 0,
    exclude_task_ids: Optional[Set[int]] = None,
    aux_task_ids: Optional[Set[int]] = None,
    client: Optional[dict] = None,
) -> Dict[str, object]:
    exclude_ids = exclude_task_ids or set()
    explicit_aux_ids = aux_task_ids

    text = log_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()

    devices = [m.group(1) for m in RE_DEVICE.finditer(text)]
    offloads = [(int(m.group(1)), int(m.group(2))) for m in RE_OFFLOAD.finditer(text)]
    offload_strs = [f"{a}/{b}" for a, b in offloads]
    full_gpu_offload = bool(offloads) and all(b > 0 and a == b for a, b in offloads)
    rocm_verified = (
        bool(devices)
        and all(d.upper() == "ROCM0" for d in devices)
        and full_gpu_offload
    )

    n_slots: Optional[int] = None
    n_ctx_slot: Optional[int] = None
    sm = RE_SLOTS_INIT.search(text)
    if sm:
        n_slots = int(sm.group(1))
        n_ctx_slot = int(sm.group(2))

    # Track per (batch_epoch, slot_id, task_id) in arrival order
    tasks: "OrderedDict[Tuple[int, int, int], Dict[str, object]]" = OrderedDict()
    active_epoch: Dict[Tuple[int, int], int] = {}

    def get_entry(slot_id: int, task_id: int, is_new: bool = False) -> Dict[str, object]:
        key2 = (slot_id, task_id)
        if is_new or key2 not in active_epoch:
            active_epoch[key2] = active_epoch.get(key2, 0) + 1
        key3 = (active_epoch[key2], slot_id, task_id)
        if key3 not in tasks:
            tasks[key3] = {
                "slot_id": slot_id,
                "task_id": task_id,
                "total_input_tokens": None,
                "first_cached_tokens": None,
                "prompt_ms": None,
                "prompt_eval_tokens": None,
                "eval_ms": None,
                "eval_tokens": None,
                "draft_accepted": 0,
                "draft_generated": 0,
            }
        return tasks[key3]

    for line in lines:
        m = RE_NEW_PROMPT.search(line)
        if m:
            ent = get_entry(int(m.group(1)), int(m.group(2)), is_new=True)
            ent["total_input_tokens"] = int(m.group(3))
            continue

        m = RE_CACHED.search(line)
        if m:
            ent = get_entry(int(m.group(1)), int(m.group(2)))
            # Only the FIRST cached n_tokens line for this task is initial cache reuse;
            # subsequent lines are chunk-by-chunk progress checkpoints.
            if ent["first_cached_tokens"] is None:
                ent["first_cached_tokens"] = int(m.group(3))
            continue

        m = RE_PROMPT_EVAL.search(line)
        if m:
            ent = get_entry(int(m.group(1)), int(m.group(2)))
            if ent["prompt_ms"] is not None:
                raise ValueError("duplicate prompt timing")
            ent["prompt_ms"] = float(m.group(3))
            ent["prompt_eval_tokens"] = int(m.group(4))
            continue

        m = RE_EVAL.search(line)
        if m:
            ent = get_entry(int(m.group(1)), int(m.group(2)))
            if ent["eval_ms"] is not None:
                raise ValueError("duplicate decode timing")
            ent["eval_ms"] = float(m.group(3))
            ent["eval_tokens"] = int(m.group(4))
            continue

        m = RE_DRAFT.search(line)
        if m:
            ent = get_entry(int(m.group(1)), int(m.group(2)))
            ent["draft_accepted"] = int(m.group(3))
            ent["draft_generated"] = int(m.group(4))
            continue

    completed: List[Dict[str, object]] = []
    incomplete_count = 0
    for ent in tasks.values():
        if ent["task_id"] in exclude_ids:
            continue
        if ent["prompt_eval_tokens"] is None or ent["eval_tokens"] is None:
            incomplete_count += 1
            continue

        tot_in = ent["total_input_tokens"]
        p_tok = int(ent["prompt_eval_tokens"])
        c_first = ent["first_cached_tokens"]
        cache_verified = False
        resolved_cache: Optional[int] = None

        if tot_in is not None and c_first is not None:
            if tot_in - p_tok == c_first and c_first >= 0:
                resolved_cache = c_first
                cache_verified = True
            else:
                # Context shift or checkpoint mismatch: leave null rather than reporting bogus 0
                resolved_cache = None
        elif tot_in is not None and tot_in >= p_tok:
            resolved_cache = tot_in - p_tok

        ent["cache_tokens"] = resolved_cache
        ent["cache_verified"] = cache_verified
        completed.append(ent)

    if skip_warmup > 0:
        completed = completed[skip_warmup:]

    # Role classification: never silently drop short responses on a large prompt!
    max_total_in = max(
        (int(r["total_input_tokens"]) for r in completed if r["total_input_tokens"] is not None),
        default=0,
    )
    main_reqs: List[Dict[str, object]] = []
    aux_reqs: List[Dict[str, object]] = []
    candidate_aux_ids: List[int] = []

    for r in completed:
        tid = int(r["task_id"])
        tot = r["total_input_tokens"]
        # Heuristic candidate detection only when total_input_tokens is small (< 900)
        # while the session clearly has much larger main agent prompts (>= 1400 tokens).
        is_short_isolated = (
            tot is not None
            and int(tot) < 900
            and max_total_in >= 1400
            and (r["cache_tokens"] in (0, None))
            and int(r["eval_tokens"]) <= 128
        )
        if is_short_isolated:
            candidate_aux_ids.append(tid)

        # Size is a review hint only. Exclude only client-confirmed helper IDs.
        if tid in (explicit_aux_ids or set()):
            r["role"] = "aux"
            aux_reqs.append(r)
        else:
            r["role"] = "main"
            main_reqs.append(r)

    sum_prompt_tok = sum(int(r["prompt_eval_tokens"]) for r in main_reqs)
    sum_prompt_ms = sum(float(r["prompt_ms"] or 0.0) for r in main_reqs)
    sum_eval_tok = sum(int(r["eval_tokens"]) for r in main_reqs)
    timed = [r for r in main_reqs if r["eval_tokens"] >= 2]
    intervals = sum(r["eval_tokens"] - 1 for r in timed)
    sum_eval_ms = sum(r["eval_ms"] for r in timed)
    if any(not math.isfinite(r["eval_ms"]) or r["eval_ms"] <= 0 for r in timed):
        raise ValueError("missing decode interval time")
    # Native prompt evaluation time cannot establish client TTFT.
    client = client or {}
    waits = client.get("followup_ttft_s", [])
    if not isinstance(waits, list) or len(waits) not in (0, 2):
        raise ValueError("supply both T1 follow-ups together")
    for v in waits + [client[k] for k in ("turn1_ttft_s", "post_test_wait_s", "vram_peak_mib") if k in client]:
        if type(v) not in (float, int) or not math.isfinite(v) or v <= 0:
            raise ValueError("invalid measured client or sensor value")
    runs = client.get("runs_per_task", 1)
    if type(runs) is not int or runs not in (1, 3):
        raise ValueError("runs_per_task must be 1 or 3")


    follow_reqs = main_reqs[1:] if len(main_reqs) > 1 else []
    cache_hit_pct: Optional[float] = None
    if follow_reqs and all(r["cache_verified"] for r in follow_reqs):
        follow_cache = sum(int(r["cache_tokens"]) for r in follow_reqs)
        follow_prompt = sum(int(r["prompt_eval_tokens"]) for r in follow_reqs)
        if (follow_cache + follow_prompt) > 0:
            cache_hit_pct = round(100.0 * follow_cache / (follow_cache + follow_prompt), 2)

    tot_draft_acc = sum(int(r["draft_accepted"]) for r in main_reqs)
    tot_draft_gen = sum(int(r["draft_generated"]) for r in main_reqs)
    mtp_accept_pct = round(100.0 * tot_draft_acc / tot_draft_gen, 2) if tot_draft_gen > 0 else None

    return {
        "log_file": log_path.name,
        "rocm_device_verified": rocm_verified,
        "devices_detected": sorted(set(devices)),
        "gpu_layers_offloaded": offload_strs,
        "full_gpu_offload": full_gpu_offload,
        "n_slots": n_slots,
        "n_ctx_slot": n_ctx_slot,
        "main_requests": len(main_reqs),
        "aux_requests": len(aux_reqs),
        "incomplete_requests": incomplete_count,
        "candidate_aux_task_ids": candidate_aux_ids,
        "role_attribution_mode": "explicit" if explicit_aux_ids is not None else ("needs_review" if candidate_aux_ids else "all_main"),
        "total_prompt_eval_tokens": sum_prompt_tok,
        "total_eval_tokens": sum_eval_tok,
        "decode_intervals": intervals,
        "total_eval_ms": sum_eval_ms,
        "total_prompt_ms": sum_prompt_ms,
        "tpot_ms": round(sum_eval_ms / intervals, 6) if intervals else None,
        "turn1_ttft_s": client.get("turn1_ttft_s"),
        "median_turn2_plus_wait_s": statistics.median(waits) if waits else None,
        "post_test_wait_s": client.get("post_test_wait_s"),
        "vram_peak_mib": client.get("vram_peak_mib"),
        "runs_per_task": runs,
        "concurrency_1_2_4": client.get("concurrency_1_2_4"),
        "prefill_tok_per_s": round(sum_prompt_tok / (sum_prompt_ms / 1000.0), 2) if sum_prompt_ms > 0 else 0.0,
        "decode_tok_per_s": round(1000 * intervals / sum_eval_ms, 6) if intervals else None,
        "decode_effective_tok_per_s": round(1000 * intervals / sum_eval_ms, 6) if intervals else None,
        "turn2_plus_cache_hit_pct": cache_hit_pct,
        "draft_accepted_tokens": tot_draft_acc,
        "draft_generated_tokens": tot_draft_gen,
        "mtp_acceptance_pct": mtp_accept_pct,
        "per_request": [
            {
                "slot_id": r["slot_id"],
                "task_id": r["task_id"],
                "role": r["role"],
                "total_input_tokens": r["total_input_tokens"],
                "cache_tokens": r["cache_tokens"],
                "cache_verified": r["cache_verified"],
                "prompt_eval_tokens": r["prompt_eval_tokens"],
                "prompt_ms": r["prompt_ms"],
                "eval_tokens": r["eval_tokens"],
                "eval_ms": r["eval_ms"],
                "draft_accepted": r["draft_accepted"],
                "draft_generated": r["draft_generated"],
            }
            for r in completed
        ],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Parse native llama-server (-lv 4) timing, cache & ROCm offload logs.")
    ap.add_argument("--log", required=True, type=Path, help="Path to llama-server -lv 4 log file")
    ap.add_argument("--skip-warmup", type=int, default=0, help="Number of initial warmup requests to skip")
    ap.add_argument("--exclude-task-ids", type=str, default="", help="Comma-separated task IDs to exclude (e.g., warmup)")
    ap.add_argument("--aux-task-ids", type=str, default=None, help="Comma-separated task IDs known to be auxiliary background calls")
    ap.add_argument("--client", type=Path, help="Optional measured per-session client and sensor JSON")
    args = ap.parse_args()

    if not args.log.is_file():
        print(f"Error: log file not found: {args.log}", file=sys.stderr)
        sys.exit(1)

    aux_set = parse_id_set(args.aux_task_ids) if args.aux_task_ids is not None else None
    summary = parse_log(
        args.log,
        skip_warmup=args.skip_warmup,
        exclude_task_ids=parse_id_set(args.exclude_task_ids),
        aux_task_ids=aux_set,
        client=json.loads(args.client.read_bytes()) if args.client else None,
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
