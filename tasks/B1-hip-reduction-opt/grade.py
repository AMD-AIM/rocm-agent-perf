#!/usr/bin/env python3
"""B1 requires a fresh, live HIP build and run in an isolated GPU environment."""

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from grading import regular, unique_json, verdict

SOURCE = "reduction_bench.hip"
KERNEL = "__global__ void reduce_sum_optimized("
END = "static void launch_naive("


def validate(workspace):
    src = regular(workspace / SOURCE).decode()
    original = (ROOT / "workspace" / SOURCE).read_text()
    left, right = original.split(KERNEL)[0], original.split(END)[1]
    if (not src.startswith(left + KERNEL) or not src.endswith(END + right)
            or src.count(KERNEL) != 1 or src.count(END) != 1):
        raise ValueError("protected reference, timing, boundary checks or main changed")
    edit = src[len(left):-len(END + right)]
    code = re.sub(r"//[^\n]*|/\*.*?\*/", "", edit, flags=re.S)
    if (re.search(r'[#"\\]|\b(?:printf|puts|exit|main|system|asm|fprintf|hipEvent\w*)\b', code)
            or code.count("void launch_optimized(") != 1
            or not re.search(r"\b(?:__shared__|__shfl\w*|HIP_DYNAMIC_SHARED)\b", code)):
        raise ValueError("expected an LDS or wave reduction and an unchanged benchmark")
    return src


def positive(x):
    return type(x) in (int, float) and math.isfinite(x) and x > 0


def evaluate(stdout):
    data = unique_json(stdout)
    if not isinstance(data, dict):
        raise ValueError("missing device result")
    error = data["rel_err"]
    if (data["boundaries_ok"] is not True or type(data["n"]) is not int or data["n"] != 16777259
            or type(error) not in (int, float) or not 0 <= error <= 1e-4):
        raise ValueError("accuracy or boundary check failed")
    before, after = data["naive_ms"], data["opt_ms"]
    if not all(positive(x) for x in (before, after, data["speedup_x"], data["ref_sum"], data["opt_sum"])):
        raise ValueError("invalid timing or sum")
    ratio = before / after
    if (not math.isfinite(ratio) or not math.isclose(ratio, data["speedup_x"], rel_tol=1e-3, abs_tol=0.0001)
            or abs(data["opt_sum"] / data["ref_sum"] - 1) > 1e-4):
        raise ValueError("inconsistent result")
    return ratio


def grade(workspace):
    try:
        src = validate(workspace)
        compiler = shutil.which("hipcc")
        if compiler is None:
            return verdict(ROOT.name, "live ROCm GPU verification required", status="pending_gpu_verification")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / SOURCE).write_text(src)
            binary = path / "reduction_bench"
            subprocess.run([compiler, "-O3", SOURCE, "-o", str(binary)], cwd=path, timeout=120,
                           capture_output=True, check=True)
            if not binary.is_file():
                raise ValueError("no executable")
            run = subprocess.run([str(binary)], cwd=path, capture_output=True, timeout=60, check=True)
            ratio = evaluate(run.stdout)
        return verdict(ROOT.name, score=100 if ratio >= 5 else 75, status="graded", speedup_x=ratio)
    except (ValueError, OverflowError, KeyError, OSError, TypeError, RuntimeError, subprocess.SubprocessError) as exc:
        return verdict(ROOT.name, exc, status="failed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 grade.py <task_workspace_dir>")
    print(json.dumps(grade(Path(sys.argv[1])), indent=2))
