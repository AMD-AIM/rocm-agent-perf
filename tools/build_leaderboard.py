#!/usr/bin/env python3
"""Aggregate submissions/*/metrics.json + human_review.json into LEADERBOARD.md.

Guarantees:
1. Reads human_review.json in read-only mode; NEVER modifies or overwrites any file under submissions/.
2. Derives mean_task_score and e2e_speedup_x from raw per-task scores and wall times (never trusts hand-inflated multipliers).
3. Enforces canonical global ('*') tagging for known overseas Agent Harnesses.
4. Ranks complete 'standard-v1' (T1+T2+T3) submissions on the main table and lists specialty suites separately.
"""

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
SUBMISSIONS_DIR = REPO_ROOT / "submissions"
SUITES_PATH = REPO_ROOT / "tasks" / "suites.json"
LEADERBOARD_PATH = REPO_ROOT / "LEADERBOARD.md"

START_MARKER = "<!-- LEADERBOARD:START -->"
END_MARKER = "<!-- LEADERBOARD:END -->"

BACKEND_DISPLAY = {
    "llamacpp": "llama.cpp",
    "vllm": "vLLM",
    "sglang": "SGLang",
}

KNOWN_GLOBAL_HARNESSES = {
    "openclaw",
    "roo-code",
    "cline",
    "opencode",
    "aider",
    "openhands",
    "continue",
    "codex-cli",
    "pi",
}


def clamp(val: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, val))


def is_global_harness(h_obj: Dict[str, object]) -> bool:
    hid = str(h_obj.get("id", "")).strip().lower()
    if hid in KNOWN_GLOBAL_HARNESSES:
        return True
    return bool(h_obj.get("is_global", False))


def derived_mean_score(stage_obj: Dict[str, object]) -> float:
    scores = stage_obj.get("task_scores", {})
    if not isinstance(scores, dict) or not scores:
        return 0.0
    vals = [float(v) for v in scores.values()]
    return sum(vals) / len(vals)


def derived_speedup(m: Dict[str, object]) -> Optional[float]:
    w0 = float(m["stage0"]["total_e2e_wall_s"])
    w1 = float(m["stage1"]["total_e2e_wall_s"])
    if w0 <= 0 or w1 <= 0 or not (math.isfinite(w0) and math.isfinite(w1)):
        return None
    return w0 / w1


def compute_objective_score(m: Dict[str, object]) -> float:
    s0 = m["stage0"]
    s1 = m["stage1"]

    s_task = clamp(derived_mean_score(s1))

    raw_w0 = float(s0["total_e2e_wall_s"])
    raw_w1 = float(s1["total_e2e_wall_s"])
    speedup = raw_w0 / raw_w1 if raw_w1 > 0 else 1.0
    e2e_s1_clamped = max(10.0, raw_w1)
    s_e2e = clamp(min(70.0, (60.0 / e2e_s1_clamped) * 70.0) + min(30.0, max(0.0, (speedup - 1.0) * 15.0)))

    wait_s1 = s1.get("median_turn2_plus_wait_s")
    if wait_s1 is not None and math.isfinite(float(wait_s1)) and float(wait_s1) >= 0:
        s_wait = clamp(100.0 * (1.0 / (1.0 + float(wait_s1) / 2.0)))
    else:
        s_wait = 0.0

    dec_s1 = float(s1.get("decode_tok_per_s") or 0.0)
    cache_s1 = s1.get("turn2_plus_cache_hit_pct")
    cache_val = clamp(float(cache_s1)) if (cache_s1 is not None and math.isfinite(float(cache_s1))) else 0.0
    s_engine = clamp(min(70.0, dec_s1 / 2.0) + 0.30 * cache_val)

    total = 0.40 * s_task + 0.30 * s_e2e + 0.15 * s_wait + 0.15 * s_engine
    return round(total, 1)


def sanitize_cell(val: object) -> str:
    return str(val).replace("|", "/").replace("\n", " ").replace("`", "").strip()


def format_ux(hr: Optional[Dict[str, object]]) -> str:
    if not hr or str(hr.get("status", "pending")).lower() == "pending":
        return "`Pending video review`"
    ui = sanitize_cell(hr.get("ui_visual_polish", "NA"))
    pop = sanitize_cell(hr.get("ecosystem_recognition", "NA"))
    feel = sanitize_cell(hr.get("interactive_feel", "NA"))
    return f"`{ui} / {pop} / {feel}`"


def fmt_pair(v0, v1, fmt_str: str = "{:.1f}", suffix: str = "") -> str:
    if v0 is None and v1 is None:
        return "`NA`"
    s0 = fmt_str.format(float(v0)) + suffix if v0 is not None else "NA"
    s1 = fmt_str.format(float(v1)) + suffix if v1 is not None else "NA"
    return f"`{s0} → {s1}`"


def get_backend_label(m: Dict[str, object]) -> str:
    hw = m.get("hardware_and_engine", {})
    bid = str(hw.get("backend_id") or hw.get("engine") or "llamacpp").lower().replace(".", "")
    return BACKEND_DISPLAY.get(bid, sanitize_cell(hw.get("engine", bid)))


def submission_paths(root: Path):
    """Yield (four-part owner, evidence directory). Shared UX stays at the owner."""
    for owner in sorted(root.iterdir()):
        if owner.name.startswith("_") or owner.is_symlink() or not owner.is_dir():
            continue
        yield owner, owner
        suites = owner / "suites"
        if suites.is_dir() and not suites.is_symlink():
            for extra in sorted(suites.iterdir()):
                if not extra.is_symlink() and extra.is_dir():
                    yield owner, extra


def meets_quality_gate(metrics: dict, expected_tasks) -> bool:
    """Every required task in both stages must reach the floor, after taking per-task medians."""
    if not expected_tasks:
        return False
    for stage in ("stage0", "stage1"):
        row = metrics.get(stage)
        if not isinstance(row, dict):
            return False
        scores = row.get("task_scores")
        if not isinstance(scores, dict) or set(scores) != set(expected_tasks):
            return False
        if not all(type(v) in (int, float) and 60 <= v <= 100 for v in scores.values()):
            return False
        if derived_mean_score(row) < 60:
            return False
    return True


def load_submissions() -> Tuple[List[Dict[str, object]], List[Dict[str, object]], List[Dict[str, object]]]:
    suites_cfg = json.loads(SUITES_PATH.read_text(encoding="utf-8"))["suites"]

    std_qualified: List[Dict[str, object]] = []
    specialty: List[Dict[str, object]] = []
    unqualified: List[Dict[str, object]] = []

    for owner, sub_dir in submission_paths(SUBMISSIONS_DIR):
        metrics_file = sub_dir / "metrics.json"
        if not metrics_file.is_file():
            continue
        metrics = json.loads(metrics_file.read_text(encoding="utf-8"))
        hr_file = owner / "human_review.json"
        hr = json.loads(hr_file.read_text(encoding="utf-8")) if hr_file.is_file() else None

        suite_id = str(metrics.get("suite", ""))
        s0_mean = derived_mean_score(metrics["stage0"])
        s1_mean = derived_mean_score(metrics["stage1"])
        eligible = meets_quality_gate(metrics, suites_cfg.get(suite_id, {}).get("tasks"))
        sp = derived_speedup(metrics) if eligible else None
        has_turn2_metrics = all(
            metrics[stage].get(field) is not None
            for stage in ("stage0", "stage1")
            for field in ("median_turn2_plus_wait_s", "turn2_plus_cache_hit_pct")
        )
        entry = {
            "dir": sub_dir.relative_to(SUBMISSIONS_DIR).as_posix(),
            "metrics": metrics,
            "human_review": hr,
            "s0_mean": s0_mean,
            "s1_mean": s1_mean,
            "speedup": sp,
            "is_global": is_global_harness(metrics["harness"]),
            "obj_score": compute_objective_score(metrics) if eligible else None,
        }

        if suite_id == "standard-v1" and sub_dir == owner and has_turn2_metrics and sp is not None:
            std_qualified.append(entry)
        elif suite_id != "standard-v1" and eligible:
            specialty.append(entry)
        else:
            unqualified.append(entry)

    std_qualified.sort(
        key=lambda x: (x["obj_score"], x["s1_mean"], x["speedup"] or 0.0, x["dir"]),
        reverse=True,
    )
    return std_qualified, specialty, unqualified


def render_block(
    qualified: List[Dict[str, object]],
    specialty: List[Dict[str, object]],
    unqualified: List[Dict[str, object]],
) -> str:
    lines: List[str] = ["### Top Picks (Auto-Updated from Complete `standard-v1` Submissions)", ""]

    if qualified:
        top_all = qualified[0]
        m_all = top_all["metrics"]
        h_all = sanitize_cell(m_all["harness"]["display_name"]) + ("*" if top_all["is_global"] else "")
        b_all = get_backend_label(m_all)
        lines.append(
            f"- **Overall Top Pick (All Harnesses):** `{h_all}` + `{sanitize_cell(m_all['model']['display_name'])} ({sanitize_cell(m_all['model']['quant'])})` on `{b_all}` "
            f"— Objective Score **`{top_all['obj_score']:.1f}`**, Stage 1 Decode **`{float(m_all['stage1']['decode_tok_per_s']):.1f} tok/s`**, "
            f"E2E Speedup **`{top_all['speedup']:.2f}×`**."
        )

        domestic = [q for q in qualified if not q["is_global"]]
        if domestic:
            top_dom = domestic[0]
            m_dom = top_dom["metrics"]
            b_dom = get_backend_label(m_dom)
            lines.append(
                f"- **Domestic Top Pick (Unstarred Harnesses):** `{sanitize_cell(m_dom['harness']['display_name'])}` + "
                f"`{sanitize_cell(m_dom['model']['display_name'])} ({sanitize_cell(m_dom['model']['quant'])})` on `{b_dom}` — Objective Score **`{top_dom['obj_score']:.1f}`**, "
                f"Stage 1 Decode **`{float(m_dom['stage1']['decode_tok_per_s']):.1f} tok/s`**, E2E Speedup **`{top_dom['speedup']:.2f}×`**."
            )
        else:
            lines.append("- **Domestic Top Pick (Unstarred Harnesses):** *Awaiting first qualified domestic `standard-v1` submission.*")
    else:
        lines.append("- **Overall Top Pick (All Harnesses):** *Awaiting initial `standard-v1` (`T1 + T2 + T3`) paired Stage 0 → Stage 1 submissions.*")
        lines.append("- **Domestic Top Pick (Unstarred Harnesses):** *Awaiting initial domestic `standard-v1` (`WorkBuddy`, `DSH`, `CPM-o Desktop`) submissions.*")

    lines.extend(
        [
            "",
            "| Rank | Harness (`*` = Global) | Model (Quant, Arch) | Backend | GPU | Task Score `S0 → S1` | E2E Time `S0 → S1` (`s`) | **E2E Speedup** | Turn-2+ Wait `S0 → S1` (`s`) | Decode `S0 → S1` (`tok/s`) | Cache Hit `S0 → S1` | **Obj. Score** | Human UX (`UI / Pop / Feel`) | Package |",
            "|---:|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
        ]
    )

    if not qualified:
        lines.append(
            "| — | *No qualifying `standard-v1` packages yet* | — | — | — | — | — | — | — | — | — | — | — | See [`BENCHMARK_GUIDE.md`](BENCHMARK_GUIDE.md) |"
        )

    for idx, item in enumerate(qualified, start=1):
        m = item["metrics"]
        s0, s1 = m["stage0"], m["stage1"]
        h_name = sanitize_cell(m["harness"]["display_name"]) + ("*" if item["is_global"] else "")
        mod_str = f"`{sanitize_cell(m['model']['display_name'])}` (`{sanitize_cell(m['model']['quant'])}`, {sanitize_cell(m['model']['architecture'])})"
        bkd_str = f"`{get_backend_label(m)}`"
        gpu_str = f"`{sanitize_cell(m['hardware_and_engine'].get('gpu_id', 'rocm'))}`"
        t_score = f"`{item['s0_mean']:.1f} → {item['s1_mean']:.1f}`"
        e2e_str = fmt_pair(s0.get("total_e2e_wall_s"), s1.get("total_e2e_wall_s"), "{:.1f}")
        wait_str = fmt_pair(s0.get("median_turn2_plus_wait_s"), s1.get("median_turn2_plus_wait_s"), "{:.2f}")
        dec_str = fmt_pair(s0.get("decode_tok_per_s"), s1.get("decode_tok_per_s"), "{:.1f}")
        cache_str = fmt_pair(s0.get("turn2_plus_cache_hit_pct"), s1.get("turn2_plus_cache_hit_pct"), "{:.1f}", "%")
        ux_str = format_ux(item["human_review"])
        pkg_link = f"[pkg](submissions/{item['dir']}/)"
        lines.append(
            f"| {idx} | `{h_name}` | {mod_str} | {bkd_str} | {gpu_str} | {t_score} | {e2e_str} | **`{item['speedup']:.2f}×`** | "
            f"{wait_str} | {dec_str} | {cache_str} | **`{item['obj_score']:.1f}`** | {ux_str} | {pkg_link} |"
        )

    lines.extend(["", "## 2. Specialty results (unranked)", ""])
    if not any(item["metrics"]["suite"] == "rocm-backend-v1" for item in specialty):
        lines.extend(["Awaiting verified `rocm-backend-v1` submissions. B1 needs a live GPU check.", ""])
    if specialty:
        for item in specialty:
            m = item["metrics"]
            h_name = sanitize_cell(m["harness"]["display_name"]) + ("*" if item["is_global"] else "")
            lines.append(
                f"- `{h_name}` × `{sanitize_cell(m['model']['display_name'])}` on `{get_backend_label(m)}` "
                f"(`{sanitize_cell(m.get('suite'))}`): Stage 1 Mean Score `{item['s1_mean']:.1f}` — [pkg](submissions/{item['dir']}/)"
            )

    if unqualified:
        lines.extend(["", "### Below Quality Gate (unranked)", ""])
        for item in unqualified:
            m = item["metrics"]
            h_name = sanitize_cell(m["harness"]["display_name"]) + ("*" if item["is_global"] else "")
            lines.append(
                f"- `{h_name}` × `{sanitize_cell(m['model']['display_name'])}` on `{get_backend_label(m)}` "
                f"(`{sanitize_cell(m.get('suite'))}`): Stage 0 `{item['s0_mean']:.1f}` → Stage 1 `{item['s1_mean']:.1f}` — [pkg](submissions/{item['dir']}/)"
            )

    return "\n".join(lines).rstrip()


def main() -> None:
    ap = argparse.ArgumentParser(description="Build LEADERBOARD.md from verified submissions.")
    ap.add_argument("--check", action="store_true", help="Read-only check that LEADERBOARD.md is up to date")
    args = ap.parse_args()

    content = LEADERBOARD_PATH.read_text(encoding="utf-8")
    if content.count(START_MARKER) != 1 or content.count(END_MARKER) != 1:
        print("Error: LEADERBOARD.md must contain START and END markers exactly once", file=sys.stderr)
        sys.exit(1)

    if content.index(START_MARKER) >= content.index(END_MARKER):
        sys.exit("Error: leaderboard markers out of order")
    qualified, specialty, unqualified = load_submissions()
    rendered = render_block(qualified, specialty, unqualified)

    before, rest = content.split(START_MARKER, 1)
    _, after = rest.split(END_MARKER, 1)
    updated = f"{before}{START_MARKER}\n{rendered}\n{END_MARKER}{after}"

    if args.check:
        if updated != content:
            print("LEADERBOARD.md is out of sync with submissions/; run python3 tools/build_leaderboard.py", file=sys.stderr)
            sys.exit(1)
        print("LEADERBOARD.md check: up to date.")
        return

    LEADERBOARD_PATH.write_text(updated, encoding="utf-8")
    print(
        f"Updated LEADERBOARD.md with {len(qualified)} qualified standard-v1, "
        f"{len(specialty)} specialty, and {len(unqualified)} diagnostic submission(s)."
    )


if __name__ == "__main__":
    main()
