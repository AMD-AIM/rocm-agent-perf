#!/usr/bin/env python3
"""Check release inputs, evidence, isolation of the FA change and public data hygiene."""

import copy
import json
import math
import os
import re
import stat
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote

if __name__ == "__main__":
    sys.dont_write_bytecode = True

if __package__:
    from .build_leaderboard import KNOWN_GLOBAL_HARNESSES, meets_quality_gate, submission_paths
    from .metrics import native, recompute, require
    from .protocol import LEVELS, MODELS, STAGES, TASKS, check_flags, finite, positive
    from .task_lock import manifest, digest
else:
    from build_leaderboard import KNOWN_GLOBAL_HARNESSES, meets_quality_gate, submission_paths
    from metrics import native, recompute, require
    from protocol import LEVELS, MODELS, STAGES, TASKS, check_flags, finite, positive
    from task_lock import manifest, digest

REPO_ROOT = Path(__file__).resolve().parents[1]
LOCK_SHA256 = "d4bfdaf9bddfe93de231d47d526ddfe6391c637e296c784bf705c659b714d5cd"
BANNED = set(".gguf .safetensors .bin .pt .pth .mov .mp4 .mkv .webm .pem .key .zip .tar .gz .p12 .pfx .jpg .png .gif".split())
PATTERNS = {
    "private path": r"(?:^|[/\\])(?:home|Users|root|mnt[/\\][a-z])[/\\]+(?!<user(?:name)?>)[^/\\\s]+|(?:^|\s)~[\w.-]+/",
    "network address": r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?!\d)|(?<!\w)(?:[a-f\d]{1,4}:){3,7}[a-f\d]{1,4}\b|(?<!\w)(?:[a-f\d]{1,4}:)*[a-f\d]{0,4}::(?:[a-f\d]{0,4}:)*[a-f\d]{1,4}\b",
    "port": r"(?:--port(?:[ =]+)|\b(?:ssh[_ -]?)?port[`\"' :\t=]+|(?:\bssh\b.*\s-p\s*)|(?:localhost|[a-z][\w.-]*|\]):)\d{1,5}\b",
    "redirect": r"grounding-api[-/]redirect|(?:bit\.ly|t\.co|tinyurl\.com|goo\.gl|ow\.ly|is\.gd|aka\.ms|shorturl\.at|lnkd\.in|g\.co)/|(?:google\.[\w.]+/url\?|bing\.com/ck/|search\.yahoo\.[^ ]+/redirect|baidu\.com/link\?|link\.zhihu\.com/\?)",
    "credential": r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|\b(?:bearer|basic)\s+[a-z\d._~+/-]{8,}={0,2}|"
                  r"\b(?:sk-[a-z\d_-]{10,}|gh[pousr]_[a-z\d]{10,}|github_pat_[a-z\d_]{10,}|hf_[a-z\d]{10,}|AKIA[A-Z0-9]{16}|AIza[\w-]{24,}|xox[baprs]-[\w-]{8,})|"
                  r"(?:api[_-]?key|access[_-]?token|refresh[_-]?token|password|passwd|secret|authorization|cookie)[\"']?\s*[:=]\s*[\"']?[\w./+~-]{3,}|https?://[^/\s]+@|\b(?:ssh-rsa|ssh-ed25519)\s+[a-z\d/+]{15,}",
    "personal identifier": r"\b[\w.+-]+@[\w.-]+\b|(?<![\w/])@[a-z0-9][\w.-]{1,}\b(?!/)|"
                           r"\b(?:user(?:name)?|author|reviewer|submitter|full[_ ]?name|real[_ ]?name|contact|owner|login|maintainer|written by|submitted by|reviewed by|prepared by)[\"']?\s*[:=]\s*[\"']?(?!anonymous\b|panel\b|null\b)[\w.-]{2,}",
}
SCANS = [(label, re.compile(pat, re.I)) for label, pat in PATTERNS.items()]
ERRORS = (OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError, IndexError, RuntimeError)


def strict_json(text):
    def pairs(fields):
        if len(dict(fields)) != len(fields):
            raise ValueError("duplicate JSON key")
        return dict(fields)

    def number(value):
        n = float(value)
        if not finite(n):
            raise ValueError("invalid float")
        return n

    return json.loads(text, object_pairs_hook=pairs, parse_constant=number, parse_float=number)


def iter_repo_files():
    for root, dirs, names in os.walk(REPO_ROOT):
        base = Path(root)
        for item in dirs.copy():
            p = base / item
            if p.is_symlink():
                dirs.remove(item)
                yield p
            elif item == "__pycache__" or (base == REPO_ROOT and item in {
                    ".git", ".venv", "venv", "tmp_workspace", "scratch", ".local", "node_modules"}):
                dirs.remove(item)
        for item in names:
            yield base / item


def privacy(text, source=False):
    text = unicodedata.normalize("NFKC", unquote(text))
    if any(unicodedata.category(c) == "Cf" for c in text):
        return "hidden control"
    if source:
        text = re.sub(r"^\s*@(dataclass|lru_cache|staticmethod|classmethod|property|patch)\b", "", text)
    for label, pattern in SCANS:
        if pattern.search(text):
            return label
    return None


def verify_cleanroom_file(path, issues):
    rel = path.relative_to(REPO_ROOT)
    if privacy(str(rel)):
        issues.append("private information in a filename")
        return
    info = path.lstat()
    suffix = path.suffix.lower()
    if (not stat.S_ISREG(info.st_mode) or info.st_size > 5 * 1024**2
            or suffix in BANNED or path.name.lower().split(".")[:2] == ["", "env"]):
        issues.append(f"{rel} forbidden file, size or link")
        return
    try:
        text = path.read_text(encoding="utf-8")
        require("\0" not in text, "binary file")
        if suffix == ".json":
            obj = strict_json(text)
            text += "\n" + json.dumps(obj, ensure_ascii=False, indent=1)
    except ERRORS:
        issues.append(f"{rel} invalid UTF-8, binary or non-strict JSON")
        return
    for i, line in enumerate(text.splitlines(), 1):
        # A pinned action looks like an email. Still scan any trailing comment.
        if rel.as_posix() == ".github/workflows/ci.yml":
            line = re.sub(r"^\s*- uses: actions/(?:checkout|setup-python)@[0-9a-f]{40}(?=\s|$)", "", line)
        kind = privacy(line, suffix == ".py")
        if rel.parts[0] == "submissions" and (
                re.search(r"\b(?:by|[Nn]ame|[Tt]ester|[Oo]perator)\s*[:=]?\s+[A-Z][a-z]+ [A-Z][a-z]+\b", line)
                or re.search(r"[\u3400-\u9fff]", line)):
            kind = "unreviewed name or non-English evidence"
        if kind:
            issues.append(f"{rel} line {i} contains {kind}")


def verify_tasks_manifest(issues):
    task = REPO_ROOT / "tasks"
    try:
        lock = task / "tasks.lock.json"
        require(digest(lock) == LOCK_SHA256 and strict_json(lock.read_text()) == manifest(task),
                "task lock mismatch")
        cfg = strict_json((task / "suites.json").read_text())
        suites = {k: set(v["tasks"]) for k, v in cfg["suites"].items()}
        require(cfg["default_shared_suite"] == "standard-v1" and suites["standard-v1"] == set(TASKS)
                and len(set.union(*suites.values())) == 7, "wrong suite composition")
        for tid in set.union(*suites.values()):
            require((task / tid).is_dir(), "missing task")
        template = strict_json((REPO_ROOT / "submissions/_template/metrics.json").read_text())
        check_flags(template)
        require(template["tasks_lock_sha256"] == LOCK_SHA256, "stale submission template")
        return suites
    except ERRORS:
        issues.append("tasks or template differ from the reviewed release")
        return {}


def check_concurrency(rows):
    if rows is None:
        return
    require(isinstance(rows, dict) and set(rows) == {"off", "on"}, "both FA service modes required")
    for group in rows.values():
        require(isinstance(group, dict) and set(group) == set(LEVELS), "require concurrency 1, 2 and 4")
        for result in group.values():
            for k in ("total_decode_tok_per_s", "elapsed_s", "ttft_s", "tpot_ms", "p95_ttft_s",
                      "p95_latency_s", "vram_peak_mib"):
                require(positive(result[k]), "invalid service metric")
            require(result["requests"] == 100 and result["p95_latency_s"] >= result["p95_ttft_s"] >= result["ttft_s"]
                    and math.isclose(25600 / result["elapsed_s"], result["total_decode_tok_per_s"], rel_tol=1e-5),
                    "inconsistent service totals")


def locked_weights(model):
    """Use the file registry in the public catalog. Exclude the optional draft."""
    rows = [line.split("`") for line in (REPO_ROOT / "catalogs/models.md").read_text().splitlines()
            if line.startswith(f"| `{model}` |") and ".gguf` |" in line]
    return rows[0][5], [row[9] for row in rows]


def check_review(hr):
    require(hr["status"] in ("pending", "reviewed") and hr.get("reviewer", "") in ("", "panel"),
            "invalid or identifying review")
    for key in ("ui_visual_polish", "ecosystem_recognition", "interactive_feel"):
        v = hr[key]
        valid = type(v) is int and 1 <= v <= 5 or v in ("S", "A", "B", "C")
        require(valid if hr["status"] == "reviewed" else v == "pending", "invalid review value")


def check_optional(m, directory, expected):
    require(m["suite"] == directory.name and m["suite"] != "standard-v1", "wrong specialty folder")
    base = strict_json((directory.parents[1] / "metrics.json").read_text())
    require(base["suite"] == "standard-v1", "missing standard parent")
    for s, mode in zip(STAGES, ("off", "on")):
        stage = m[s]
        scores = stage["task_scores"]
        require(set(scores) == expected and all(finite(x) and 0 <= x <= 100 for x in scores.values())
                and finite(stage["mean_task_score"])
                and math.isclose(sum(scores.values()) / len(expected), stage["mean_task_score"], abs_tol=0.005),
                "incorrect specialty scores")
        if m["suite"] == "rocm-backend-v1":
            require(stage.get("gpu_verification") == "graded", "live B1 proof required")
        for key in ("total_e2e_wall_s", "prefill_tok_per_s", "decode_tok_per_s", "tpot_ms", "vram_peak_mib"):
            require(positive(stage[key]), "invalid specialty metric")
        require(math.isclose(stage["tpot_ms"] * stage["decode_tok_per_s"], 1000, rel_tol=0.001), "wrong TPOT")
        proof = native(directory / "logs" / f"{s}.log", m["model"]["id"], mode, [])
        require(proof["main_requests"] > 0, "missing native timing")
    ratio = m["comparison"]["e2e_speedup_x"]
    if meets_quality_gate(m, expected):
        require(positive(ratio) and math.isclose(
            ratio, m["stage0"]["total_e2e_wall_s"] / m["stage1"]["total_e2e_wall_s"], abs_tol=0.005),
            "invalid specialty ratio")
    else:
        require(ratio is None, "no ratio below quality gate")


def check_package(owner, folder, suites, references):
    parts = owner.name.split("__")
    require(len(parts) == 4 and all(re.fullmatch(r"[a-z0-9][a-z0-9._-]*", x) for x in parts),
            "invalid four-part directory")
    harness, model, backend, gpu = parts
    m = strict_json((folder / "metrics.json").read_text())
    require(m["schema_version"] == "2.0" and m["submission_id"] == owner.name
            and m["submitter"] == "anonymous" and m["submitted_at"] and m["tasks_lock_sha256"] == LOCK_SHA256,
            "missing identity, date or release lock")
    h, mod, hw = (m[k] for k in ("harness", "model", "hardware_and_engine"))
    require(h["id"] == harness and type(h["is_global"]) is bool
            and (harness not in KNOWN_GLOBAL_HARNESSES or h["is_global"]), "incorrect harness metadata")
    require(mod["id"] == model and model in MODELS and mod["quant"] == "Q4_K_M"
            and mod["architecture"] == ("Dense" if model == MODELS[-1] else "MoE")
            and (mod["hf_revision"], mod["weight_sha256"]) == locked_weights(model), "unlocked model")
    require(hw["backend_device"] == "ROCm0" and hw["gpu_id"] == gpu and hw["backend_id"] == backend == "llamacpp"
            and hw["gpu_layers_offloaded"] == "all" and hw["per_slot_context"] == 32768
            and hw["engine"] == "llama.cpp" and re.fullmatch("[a-f0-9]{40}", hw["engine_commit"]), "invalid hardware")
    require(type(m["runs_per_task"]) is int and m["runs_per_task"] in (1, 3), "wrong repeat count")
    require(not any("draft" in k or "mtp" in k for obj in (mod, m, m["stage0"], m["stage1"]) for k in obj),
            "draft metadata not allowed")
    require((folder / "summary.md").read_text().strip(), "empty summary")
    check_review(strict_json((owner / "human_review.json").read_text()))
    ub = check_flags(m)
    check_concurrency(m.get("concurrency_1_2_4"))
    require(m["suite"] in suites, "unknown suite")
    if folder != owner:
        check_optional(m, folder, suites[m["suite"]])
        return
    key = (gpu, hw["engine_commit"], hw["rocm_version"], model)
    locked = references.setdefault(key, [ub, None])
    require(ub == locked[0], "use the same paired microbatch across clients")
    refs = m.get("references")
    if refs is not None:
        require(set(refs) == set(TASKS), "wrong calibration set")
        for task, row in refs.items():
            require(set(row) == {"wall_s", "report_tok_per_s" if task == TASKS[2] else "wait_s"}
                    and all(v is None or positive(v) for v in row.values()), "invalid reference")
        if all(positive(v) for row in refs.values() for v in row.values()):
            require(locked[1] is None or refs == locked[1], "inconsistent frozen references")
            locked[1] = refs
    expected = recompute(copy.deepcopy(m), folder)
    require(json.dumps(m, sort_keys=True) == json.dumps(expected, sort_keys=True),
            "raw attempts, native timings or comparison mismatch, run tools/metrics.py")


def verify_submissions(suite_map, issues):
    root = REPO_ROOT / "submissions"
    references = {}
    for owner in root.iterdir():
        if owner.name != "_template" and (owner.name.startswith("_") or not owner.is_dir()):
            issues.append("invalid submission directory or file")
    for owner, folder in submission_paths(root):
        try:
            check_package(owner, folder, suite_map, references)
        except ERRORS as exc:
            msg = str(exc) if type(exc) is ValueError else "missing or invalid evidence"
            issues.append(f"{folder.relative_to(REPO_ROOT)} {msg}")


def main():
    issues = []
    for path in iter_repo_files():
        verify_cleanroom_file(path, issues)
    if not issues:
        suites = verify_tasks_manifest(issues)
        verify_submissions(suites, issues)
    for issue in issues:
        print(f"[ISSUE] {issue}", file=sys.stderr)
    print(f"ci_verify: {len(issues)} issue(s)")
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
