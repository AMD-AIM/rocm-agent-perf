#!/usr/bin/env python3
"""Repository schema, ROCm-backend proof, numerical integrity, and Cleanroom OPSEC verifier.

Modeled after AMD-AIM/creative-factory-apps/tools/ci_verify.py.
Must exit 0 with '0 issue(s)' before committing or opening a pull request.
"""

import ipaddress
import json
import math
import re
import sys
from pathlib import Path
from typing import Dict, List, Set

if __name__ == "__main__":
    sys.dont_write_bytecode = True

if __package__:
    from .build_leaderboard import meets_quality_gate, submission_paths
else:
    from build_leaderboard import meets_quality_gate, submission_paths


REPO_ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_EXTENSIONS = {".gguf", ".safetensors", ".bin", ".pt", ".pth", ".mp4", ".mkv", ".mov", ".webm", ".key", ".pem"}
ALLOWED_HOME_EXAMPLES = {
    "/home/<user>",
    "/home/<username>",
    "/users/<user>",
    "/users/<username>",
    "c:\\users\\<user>",
    "c:\\users\\<username>",
    "c:/users/<user>",
    "c:/users/<username>",
}
ALLOWED_BACKENDS = {"llamacpp", "vllm", "sglang"}
LEGACY_UX_GRADES = {"S", "A", "B", "C", "pending"}
KNOWN_GLOBAL_HARNESSES = {"openclaw", "roo-code", "cline", "opencode", "aider", "openhands", "continue", "codex-cli", "pi"}

RE_LINUX_HOME = re.compile(r"/home/[a-zA-Z0-9_.-]+")
RE_MAC_USERS = re.compile(r"/Users/[a-zA-Z0-9_.-]+")
RE_WIN_USERS = re.compile(r"[A-Za-z]:(?:\\+|/)Users(?:\\+|/)[^\s\"'`/\\]+")
RE_WSL_MNT = re.compile(r"/mnt/[a-z]/[A-Za-z0-9_./-]+")
RE_SSH_USER_IP = re.compile(r"\b[a-zA-Z0-9_.-]+@\d{1,3}(?:\.\d{1,3}){3}\b")
RE_IPV4_CANDIDATE = re.compile(r"(?<![0-9.])(\d{1,3}(?:\.\d{1,3}){3})(?![0-9.])")
RE_REDIRECT_OR_SHORTLINK = re.compile(
    r"[g]rounding-api-redirect|https?://(?:bit\.ly|t\.co|tinyurl\.com|goo\.gl)/",
    re.IGNORECASE,
)
RE_SECRET_OR_AUTH = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|"
    r"Authorization:\s*Bearer\s+[A-Za-z0-9._\-]{12,}|"
    r"\b(?:sk-[A-Za-z0-9_\-]{20,}|ghp_[A-Za-z0-9]{25,}|gho_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{25,}|hf_[A-Za-z0-9]{25,})\b"
)
RE_OFFLOAD = re.compile(r"offloaded\s+(\d+)/(\d+)\s+layers\s+to\s+GPU", re.IGNORECASE)

REQUIRED_METRIC_TOP_KEYS = {
    "schema_version",
    "submission_id",
    "submitted_at",
    "submitter",
    "harness",
    "model",
    "hardware_and_engine",
    "suite",
    "stage0",
    "stage1",
    "comparison",
}


def is_valid_finite_number(val: object) -> bool:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return False
    return math.isfinite(val) if isinstance(val, float) else abs(val) < 10**308


def load_strict_json(path: Path, rel_label: str, issues: List[str]):
    seen_keys_error: List[str] = []

    def no_dups_hook(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                seen_keys_error.append(k)
            obj[k] = v
        return obj

    def bad_const(c):
        raise ValueError(f"Non-finite JSON constant '{c}' forbidden")

    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_dups_hook, parse_constant=bad_const)
        if seen_keys_error:
            issues.append(f"{rel_label}: duplicate JSON keys {seen_keys_error}")
        return data
    except Exception as exc:
        issues.append(f"{rel_label}: invalid JSON ({exc})")
        return None


def iter_repo_files() -> List[Path]:
    out: List[Path] = []
    for p in sorted(REPO_ROOT.rglob("*")):
        rel_parts = p.relative_to(REPO_ROOT).parts
        if any(part in {".git", "__pycache__", ".venv", "venv", "node_modules", "tmp_workspace", "scratch", ".local"} for part in rel_parts):
            continue
        if p.is_symlink():
            out.append(p)
        elif p.is_file():
            out.append(p)
    return out


def verify_cleanroom_file(path: Path, issues: List[str]) -> None:
    rel = path.relative_to(REPO_ROOT)
    if path.is_symlink():
        issues.append(f"{rel}: symbolic links are forbidden in tracked repository files")
        return

    if path.suffix.lower() in FORBIDDEN_EXTENSIONS or path.name == ".env" or path.name.startswith(".env."):
        if path.name != ".env.example":
            issues.append(f"{rel}: forbidden binary, secret, or media file tracked ({path.name})")
            return

    if path.stat().st_size > 5 * 1024 * 1024:
        issues.append(f"{rel}: file exceeds 5 MiB repository limit ({path.stat().st_size} bytes)")
        return

    if path.suffix.lower() == ".json":
        load_strict_json(path, str(rel), issues)

    if rel == Path("tools/ci_verify.py"):
        return

    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        issues.append(f"{rel}: non-UTF-8 or binary file not permitted")
        return

    for lineno, line in enumerate(text.splitlines(), start=1):
        for m in RE_LINUX_HOME.finditer(line):
            if m.group(0).lower() not in ALLOWED_HOME_EXAMPLES:
                issues.append(f"{rel}:{lineno}: real Linux home path detected ({m.group(0)})")

        for m in RE_MAC_USERS.finditer(line):
            if m.group(0).lower() not in ALLOWED_HOME_EXAMPLES:
                issues.append(f"{rel}:{lineno}: real macOS /Users path detected ({m.group(0)})")

        for m in RE_WIN_USERS.finditer(line):
            norm = m.group(0).lower().replace("\\\\", "\\")
            if norm not in ALLOWED_HOME_EXAMPLES:
                issues.append(f"{rel}:{lineno}: real Windows Users path detected ({m.group(0)})")

        if RE_WSL_MNT.search(line):
            issues.append(f"{rel}:{lineno}: WSL host mount path (/mnt/...) detected")

        if RE_SSH_USER_IP.search(line):
            issues.append(f"{rel}:{lineno}: raw user@IP SSH target detected")

        for m in RE_IPV4_CANDIDATE.finditer(line):
            ip_str = m.group(1)
            # Skip obvious software version strings preceded by 'v' or 'ROCm '
            prefix = line[max(0, m.start() - 6):m.start()].lower()
            if prefix.endswith("v") or "rocm" in prefix:
                continue
            try:
                ip_obj = ipaddress.ip_address(ip_str)
                if ip_obj.is_loopback or str(ip_obj) == "0.0.0.0":
                    continue
                if ip_obj.is_private or ip_obj.is_global:
                    issues.append(f"{rel}:{lineno}: non-loopback IPv4 endpoint detected ({ip_str})")
            except ValueError:
                pass

        if RE_REDIRECT_OR_SHORTLINK.search(line):
            issues.append(f"{rel}:{lineno}: redirect or shortened URL detected (use permanent direct URL)")

        if RE_SECRET_OR_AUTH.search(line):
            issues.append(f"{rel}:{lineno}: secret key, auth header, or API token pattern detected")


def verify_tasks_manifest(issues: List[str]) -> Dict[str, Set[str]]:
    suites_path = REPO_ROOT / "tasks" / "suites.json"
    suite_map: Dict[str, Set[str]] = {}
    if not suites_path.is_file():
        issues.append("tasks/suites.json missing")
        return suite_map
    data = load_strict_json(suites_path, "tasks/suites.json", issues)
    if not data:
        return suite_map
    for suite_id, s_obj in data.get("suites", {}).items():
        t_list = s_obj.get("tasks", [])
        suite_map[suite_id] = set(t_list)
        for tid in t_list:
            if not (REPO_ROOT / "tasks" / tid).is_dir():
                issues.append(f"tasks/suites.json: suite '{suite_id}' references missing task folder 'tasks/{tid}'")
    return suite_map


def verify_submissions(suite_map: Dict[str, Set[str]], issues: List[str]) -> None:
    sub_root = REPO_ROOT / "submissions"
    if not sub_root.is_dir():
        issues.append("submissions/ directory missing")
        return

    for owner, sub_dir in submission_paths(sub_root):
        rel = sub_dir.relative_to(REPO_ROOT)
        parts = owner.name.split("__")
        if len(parts) != 4 or not all(re.fullmatch(r"[a-z0-9][a-z0-9._-]*", part) for part in parts):
            issues.append(f"{rel}: folder name must match 4-segment <harness_id>__<model_id>__<backend_id>__<gpu_id>")
            continue

        f_harness, f_model, f_backend, f_gpu = parts
        if f_backend not in ALLOWED_BACKENDS:
            issues.append(f"{rel}: backend_id '{f_backend}' must be one of {sorted(ALLOWED_BACKENDS)}")

        m_path = sub_dir / "metrics.json"
        hr_path = owner / "human_review.json"
        sum_path = sub_dir / "summary.md"
        logs_dir = sub_dir / "logs"

        if not m_path.is_file():
            issues.append(f"{rel}: missing metrics.json")
            continue
        if not hr_path.is_file():
            issues.append(f"{rel}: missing human_review.json")
        if not sum_path.is_file():
            issues.append(f"{rel}: missing summary.md")

        m = load_strict_json(m_path, f"{rel}/metrics.json", issues)
        if not isinstance(m, dict):
            continue

        missing = REQUIRED_METRIC_TOP_KEYS - set(m.keys())
        if missing:
            issues.append(f"{rel}/metrics.json: missing required top-level keys {sorted(missing)}")
            continue

        if m.get("submission_id") != owner.name:
            issues.append(f"{rel}/metrics.json: submission_id '{m.get('submission_id')}' != folder '{owner.name}'")

        h_obj = m.get("harness", {})
        mod_obj = m.get("model", {})
        hw = m.get("hardware_and_engine", {})

        if not all(isinstance(obj, dict) for obj in (h_obj, mod_obj, hw, m.get("comparison"), m.get("stage0"), m.get("stage1"))):
            issues.append(f"{rel}/metrics.json: invalid object in package")
            continue
        if h_obj.get("id") != f_harness:
            issues.append(f"{rel}/metrics.json: harness.id '{h_obj.get('id')}' != folder segment '{f_harness}'")
        if f_harness in KNOWN_GLOBAL_HARNESSES and h_obj.get("is_global") is not True:
            issues.append(f"{rel}/metrics.json: global harness '{f_harness}' must set harness.is_global = true")
        if mod_obj.get("id") != f_model:
            issues.append(f"{rel}/metrics.json: model.id '{mod_obj.get('id')}' != folder segment '{f_model}'")
        if hw.get("backend_id") != f_backend:
            issues.append(f"{rel}/metrics.json: hardware_and_engine.backend_id '{hw.get('backend_id')}' != '{f_backend}'")
        if hw.get("gpu_id") != f_gpu:
            issues.append(f"{rel}/metrics.json: hardware_and_engine.gpu_id '{hw.get('gpu_id')}' != '{f_gpu}'")

        backend_dev = str(hw.get("backend_device", ""))
        if not backend_dev.upper().startswith("ROCM"):
            issues.append(f"{rel}/metrics.json: backend_device must be ROCm* (got '{backend_dev}')")

        suite_id = str(m.get("suite", ""))
        if sub_dir != owner:
            if suite_id == "standard-v1" or suite_id != sub_dir.name:
                issues.append(f"{rel}: specialty folder must identify the non-standard suite")
            base = load_strict_json(owner / "metrics.json", str(owner.relative_to(REPO_ROOT)), issues)
            if not isinstance(base, dict) or base.get("suite") != "standard-v1":
                issues.append(f"{rel}: keep the standard package at the four-part root")
        if suite_id not in suite_map:
            issues.append(f"{rel}/metrics.json: suite '{suite_id}' not registered in tasks/suites.json")
            expected_tasks: Set[str] = set()
        else:
            expected_tasks = suite_map[suite_id]

        qualified = meets_quality_gate(m, expected_tasks)
        for st in ("stage0", "stage1"):
            st_obj = m.get(st, {})
            if not isinstance(st_obj, dict):
                issues.append(f"{rel}/metrics.json: '{st}' must be an object")
                continue

            t_scores = st_obj.get("task_scores", {})
            if not isinstance(t_scores, dict) or not t_scores:
                issues.append(f"{rel}/metrics.json: {st}.task_scores must be a non-empty object")
            else:
                if expected_tasks and set(t_scores.keys()) != expected_tasks:
                    issues.append(
                        f"{rel}/metrics.json: {st}.task_scores keys {sorted(t_scores.keys())} != suite '{suite_id}' tasks {sorted(expected_tasks)}"
                    )
                for tk, tv in t_scores.items():
                    if not is_valid_finite_number(tv) or not (0.0 <= float(tv) <= 100.0):
                        issues.append(f"{rel}/metrics.json: {st}.task_scores['{tk}'] must be finite in [0, 100]")
                if all(is_valid_finite_number(v) for v in t_scores.values()):
                    calc_mean = sum(float(v) for v in t_scores.values()) / len(t_scores)
                    rep_mean = st_obj.get("mean_task_score")
                    if not is_valid_finite_number(rep_mean) or abs(float(rep_mean) - calc_mean) > 0.15:
                        issues.append(
                            f"{rel}/metrics.json: {st}.mean_task_score ({rep_mean}) disagrees with task_scores mean ({calc_mean:.2f})"
                        )

            for pos_field in ("total_e2e_wall_s", "prefill_tok_per_s", "decode_tok_per_s"):
                val = st_obj.get(pos_field)
                if not is_valid_finite_number(val) or float(val) <= 0.0:
                    issues.append(f"{rel}/metrics.json: {st}.{pos_field} must be a finite number > 0")

            wait_val = st_obj.get("median_turn2_plus_wait_s")
            if wait_val is not None and (not is_valid_finite_number(wait_val) or float(wait_val) < 0.0):
                issues.append(f"{rel}/metrics.json: {st}.median_turn2_plus_wait_s must be null or finite >= 0")

            cache_val = st_obj.get("turn2_plus_cache_hit_pct")
            if cache_val is not None and (not is_valid_finite_number(cache_val) or not (0.0 <= float(cache_val) <= 100.0)):
                issues.append(f"{rel}/metrics.json: {st}.turn2_plus_cache_hit_pct must be null or finite in [0, 100]")

            if suite_id == "standard-v1" and qualified:
                if wait_val is None or cache_val is None:
                    issues.append(f"{rel}/metrics.json: standard-v1 includes multi-turn T1, so {st} wait & cache_hit_pct cannot be null")

        w0 = m.get("stage0", {}).get("total_e2e_wall_s")
        w1 = m.get("stage1", {}).get("total_e2e_wall_s")
        rep_sp = m.get("comparison", {}).get("e2e_speedup_x")
        if is_valid_finite_number(w0) and is_valid_finite_number(w1) and float(w1) > 0:
            true_sp = float(w0) / float(w1)
            if not qualified and rep_sp is not None:
                issues.append(f"{rel}/metrics.json: below the quality gate, use null for e2e_speedup_x")
            elif qualified and (
                not is_valid_finite_number(rep_sp) or abs(float(rep_sp) - true_sp) > 0.05
            ):
                issues.append(
                    f"{rel}/metrics.json: comparison.e2e_speedup_x ({rep_sp}) != stage0/stage1 ratio ({true_sp:.2f})"
                )

        if hr_path.is_file() and sub_dir == owner:
            hr = load_strict_json(hr_path, f"{rel}/human_review.json", issues)
            if not isinstance(hr, dict) or hr.get("status") not in ("pending", "reviewed"):
                issues.append(f"{rel}/human_review.json: expected pending or reviewed status")
            else:
                for k in ("ui_visual_polish", "ecosystem_recognition", "interactive_feel"):
                    grade = hr.get(k)
                    if type(grade) is int and 1 <= grade <= 5:
                        continue
                    if not isinstance(grade, str) or grade not in LEGACY_UX_GRADES:
                        issues.append(f"{rel}/human_review.json: '{k}' must be 1-5, pending, or an existing S/A/B/C grade")

        # Require dedicated Stage 0 and Stage 1 ROCm log proof files
        s0_logs = list(logs_dir.glob("*stage0*.log")) if logs_dir.is_dir() else []
        s1_logs = list(logs_dir.glob("*stage1*.log")) if logs_dir.is_dir() else []
        if not s0_logs or not s1_logs or set(s0_logs).intersection(s1_logs):
            issues.append(f"{rel}/logs/: must include both *stage0*.log and *stage1*.log native excerpts")
        else:
            for stage_label, lf_list in (("stage0", s0_logs), ("stage1", s1_logs)):
                joined = "\n".join(lf.read_text(encoding="utf-8", errors="replace") for lf in lf_list)
                if "using device Vulkan" in joined:
                    issues.append(f"{rel}/logs/ ({stage_label}): Vulkan device detected; only ROCm runs are valid")
                if f_backend == "llamacpp":
                    off_pairs = [(int(a), int(b)) for a, b in RE_OFFLOAD.findall(joined)]
                    if "using device ROCm" not in joined or not off_pairs:
                        issues.append(f"{rel}/logs/ ({stage_label}): must contain 'using device ROCm...' and 'offloaded X/Y layers to GPU'")
                    elif not all(b > 0 and a == b for a, b in off_pairs):
                        issues.append(f"{rel}/logs/ ({stage_label}): partial or zero GPU offload detected ({off_pairs})")
                    if not re.search(r"prompt eval time\s*=", joined) or not re.search(r"(?<!prompt )\beval time\s*=", joined):
                        issues.append(f"{rel}/logs/ ({stage_label}): missing native 'prompt eval time' / 'eval time' lines")
                else:
                    issues.append(
                        f"{rel}/logs/ ({stage_label}): backend '{f_backend}' log verifier is reserved pending first validated ROCm adapter"
                    )


def main() -> None:
    issues: List[str] = []
    for path in iter_repo_files():
        verify_cleanroom_file(path, issues)
    suite_map = verify_tasks_manifest(issues)
    verify_submissions(suite_map, issues)

    if issues:
        for item in issues:
            print(f"[ISSUE] {item}", file=sys.stderr)
        print(f"\nVerification failed with {len(issues)} issue(s).", file=sys.stderr)
        sys.exit(1)

    print("ci_verify: 0 issue(s)")


if __name__ == "__main__":
    main()
