#!/usr/bin/env python3
"""Aggregate submissions/*/metrics.json + human_review.json into LEADERBOARD.md.

Guarantees:
1. Reads human_review.json in read-only mode; NEVER modifies or overwrites any file under submissions/.
2. Derives mean_task_score and e2e_speedup_x from raw per-task scores and wall times (never trusts hand-inflated multipliers).
3. Enforces canonical global ('*') tagging for known overseas Agent Harnesses.
4. Ranks complete 'standard-v1' (T1+T2+T3) submissions on the main table and lists specialty suites separately.
"""

import argparse
from collections import defaultdict
import statistics
import json
import math
import sys
from pathlib import Path
from typing import Dict, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
SUBMISSIONS_DIR = REPO_ROOT / "submissions"
SUITES_PATH = REPO_ROOT / "tasks" / "suites.json"
LEADERBOARD_PATH = REPO_ROOT / "LEADERBOARD.md"

START_MARKER = "<!-- LEADERBOARD:START -->"
END_MARKER = "<!-- LEADERBOARD:END -->"

if __package__:
    from .protocol import MODELS, STAGES, TASKS, objective, positive, selected
else:
    from protocol import MODELS, STAGES, TASKS, objective, positive, selected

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


def sanitize_cell(val: object) -> str:
    return str(val).replace("|", "/").replace("\n", " ").replace("`", "").strip()


def format_ux(hr: Optional[Dict[str, object]]) -> str:
    if not hr or str(hr.get("status", "pending")).lower() == "pending":
        return "`Pending video review`"
    ui = sanitize_cell(hr.get("ui_visual_polish", "NA"))
    pop = sanitize_cell(hr.get("ecosystem_recognition", "NA"))
    feel = sanitize_cell(hr.get("interactive_feel", "NA"))
    return f"`{ui} / {pop} / {feel}`"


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
    if metrics.get("suite") == "standard-v1":
        return selected(metrics)[0]
    return True


def load_submissions():
    cfg = json.loads(SUITES_PATH.read_bytes())["suites"]
    qualified, specialty, below = [], [], []
    for owner, directory in submission_paths(SUBMISSIONS_DIR):
        m = json.loads((directory / "metrics.json").read_bytes())
        eligible = meets_quality_gate(m, cfg[m["suite"]]["tasks"])
        entry = dict(metrics=m, review=json.loads((owner / "human_review.json").read_bytes()),
                     path=directory.relative_to(SUBMISSIONS_DIR).as_posix(), eligible=eligible)
        if not eligible:
            below.append(entry)
        elif m["suite"] == "standard-v1":
            qualified.append(entry)
        else:
            specialty.append(entry)
    return qualified, specialty, below


def geomean(values):
    values = list(values)
    if values and all(map(positive, values)):
        return math.exp(statistics.mean(math.log(v) for v in values))
    return None


def field(rows, key, precision=2):
    values = [geomean(r[s][key] for r in rows) for s in STAGES]
    return " → ".join(f"{v:.{precision}f}" if v is not None else "NA" for v in values)


def speedup(rows):
    x = geomean(m["stage0"]["total_e2e_wall_s"] / m["stage1"]["total_e2e_wall_s"] for m in rows)
    return f"{x:.3f}×" if x is not None else "NA"


def label(entry):
    h = entry["metrics"]["harness"]
    return "`" + sanitize_cell(h["id"]) + ("*" if is_global_harness(h) else "") + "` " + sanitize_cell(h["mode"])


def link(entry):
    return f"[package](submissions/{entry['path']}/)"


def counts(m, stage):
    a = m[stage]["attempts"]
    passed = [sum(r["score"] >= 60 for r in a[t]) for t in TASKS]
    return sum(x > m["runs_per_task"] // 2 for x in passed), sum(passed)


def overall(entries):
    scores = [objective(e["metrics"]) for e in entries.values()]
    if len(scores) == len(MODELS) and None not in scores:
        return statistics.mean(scores)
    return None


def cohort(lines, group, n):
    keys = [{mid for mid, entry in models.items() if entry["eligible"]} for models in group.values()]
    common = sorted(set.intersection(*keys)) if keys else []
    coverage = f"{len(common)}/4"
    lines.extend([f"Shared paired models **{coverage}** — " + (", ".join(common) or "No common qualified model."), "",
        "| Harness / entry | Own pairs | Common | On tasks / attempts | Prefill tok/s | Decode tok/s | Wait s | Total s | Speedup | Score (35+25+25+15) | UX stars (read-only) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"])
    if not group:
        lines.append("| Awaiting submissions | — | 0/4 | — | — | — | — | — | — | — | Pending |")
    order = sorted(group, key=lambda h: (overall(group[h]) is None, -(overall(group[h]) or 0), h))
    for h in order:
        models = group[h]
        first = next(iter(models.values()))
        own = sum(e["eligible"] for e in models.values())
        x, y = map(sum, zip(*(counts(e["metrics"], "stage1") for e in models.values())))
        on = f"{x}/{3*len(models)} · {y}/{3*len(models)*n}"
        rows = [models[mid]["metrics"] for mid in common]
        score = overall(models)
        display_score = "Pending" if score is None else f"{score:.1f}"
        stars = sorted({format_ux(e["review"]) for e in models.values()})
        review = stars[0] if len(stars) == 1 else "See detail"
        lines.append(f"| {label(first)} | {own}/4 | {coverage} | {on} | {field(rows, 'prefill_tok_per_s')} | "
                     f"{field(rows, 'decode_tok_per_s')} | {field(rows, 'median_turn2_plus_wait_s', 3)} | "
                     f"{field(rows, 'total_e2e_wall_s')} | {speedup(rows)} | {display_score} | {review} |")
    lines.extend(["", "### 4-Model `FA Off → FA On` Detail Table", ""])
    if not order:
        lines.extend(["No measured packages yet.", ""])
    for h in order:
        entries = group[h]
        lines.extend(["#### " + label(next(iter(entries.values()))), "",
            "| Model | Passed /3 | Pairs T1/2/3 | Prefill tok/s | Decode tok/s | TPOT ms | First TTFT s | Follow-up s | Post-test s | Cache % | Total s | Speedup | Peak MiB | UX stars | Evidence |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|"])
        for mid in MODELS:
            if mid not in entries:
                lines.append(f"| `{mid}` | Pending |" + " — |" * 13)
                continue
            e = entries[mid]
            m = e["metrics"]
            passed = " → ".join(str(counts(m, s)[0]) for s in STAGES)
            pairs = "/".join(str(sum(a["score"] >= 60 and b["score"] >= 60
                                     for a, b in zip(m["stage0"]["attempts"][t], m["stage1"]["attempts"][t])))
                             for t in TASKS)
            fields = [field([m], key, precision) for key, precision in (
                ("prefill_tok_per_s", 2), ("decode_tok_per_s", 2), ("tpot_ms", 3),
                ("turn1_ttft_s", 3), ("followup_wait_s", 3), ("post_test_wait_s", 3),
                ("turn2_plus_cache_hit_pct", 1), ("total_e2e_wall_s", 2))]
            for i, s in enumerate(STAGES):
                # A measured zero cache hit is a real reading.
                if m[s]["turn2_plus_cache_hit_pct"] == 0:
                    cache = fields[6].split(" → ")
                    cache[i] = "0.0"
                    fields[6] = " → ".join(cache)
            ratio = speedup([m]) if e["eligible"] else "Unpaired"
            lines.append(" | ".join([f"| `{mid}`", passed, pairs, *fields, ratio, field([m], "vram_peak_mib", 1),
                                     format_ux(e["review"]), link(e) + " |"]))
        lines.append("")


def render_block(qualified, specialty, unqualified):
    groups = defaultdict(lambda: defaultdict(dict))
    for entry in qualified + unqualified:
        m = entry["metrics"]
        if m["suite"] == "standard-v1":
            hw = m["hardware_and_engine"]
            key = (hw["gpu_id"], hw["rocm_version"], hw["engine_commit"], m["runs_per_task"])
            h = m["harness"]
            groups[key][(h["id"], h["mode"], h["version"])][m["model"]["id"]] = entry
    lines = ["## Harness Rollup Summary Table", "",
             f"**{len(qualified)}** qualified standard packages. **{len(unqualified)}** below the gate.", ""]
    if not groups:
        cohort(lines, {}, 0)
    for (gpu, version, commit, n), group in sorted(groups.items()):
        kind = "pilot" if n == 1 else "formal"
        lines.extend([f"### {gpu} · ROCm {sanitize_cell(version)} · `{commit[:12]}` · {n} pair(s) ({kind})", ""])
        cohort(lines, group, n)
    for heading, entries in (("Below Quality Gate", unqualified), ("Specialty results", specialty)):
        lines.extend([f"## {heading} (unranked)", ""])
        if not entries:
            lines.extend(["No entries.", ""])
        for e in entries:
            m = e["metrics"]
            means = " → ".join(f"{derived_mean_score(m[s]):.1f}" for s in STAGES)
            lines.append(f"- {label(e)} · `{m['model']['id']}` · `{m['suite']}` · mean {means} · {link(e)}")
        lines.append("")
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
