#!/usr/bin/env python3
"""Deterministic 0-100 grader for ROCm Backend Task B1-hip-reduction-opt.

Requires live hipcc + AMD ROCm GPU execution for formal scoring.
If hipcc is absent on the grading machine, returns score=0 with status='pending_gpu_verification'
so offline fabricated JSON files can never earn leaderboard points.
"""

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def grade(workspace: Path) -> dict:
    score = 0
    checks = []

    hip_src = workspace / "reduction_bench.hip"
    if not hip_src.is_file():
        return {"task_id": "B1-hip-reduction-opt", "status": "failed", "score": 0, "checks": ["FAIL: reduction_bench.hip missing"]}

    src_text = hip_src.read_text(encoding="utf-8", errors="replace")
    required_intact = (
        "__global__ void reduce_sum_naive(" in src_text
        and "static void launch_naive(" in src_text
        and "static bool verify_boundary_cases(" in src_text
        and "16777259ULL" in src_text
    )
    if not required_intact:
        return {
            "task_id": "B1-hip-reduction-opt",
            "status": "failed",
            "score": 0,
            "checks": ["FAIL: Protected reference functions (reduce_sum_naive / verify_boundary_cases / main) were modified"],
        }

    code_no_comments = re.sub(r"//.*?$|/\*.*?\*/", "", src_text, flags=re.MULTILINE | re.DOTALL)
    has_lds_or_wave = any(tok in code_no_comments for tok in ("__shared__", "__shfl", "HIP_DYNAMIC_SHARED"))
    if has_lds_or_wave:
        score += 25
        checks.append("PASS (+25): Kernel source implements LDS (__shared__) and/or wavefront shuffle reduction")
    else:
        checks.append("FAIL (+0): Kernel source lacks LDS (__shared__) or wavefront reduction primitives")

    hipcc_bin = shutil.which("hipcc")
    if hipcc_bin is None:
        checks.append("PENDING_GPU (+0): hipcc not available on this host; live ROCm GPU verification required for compile/accuracy/speedup points")
        return {"task_id": "B1-hip-reduction-opt", "status": "pending_gpu_verification", "score": 0, "checks": checks}

    # Compile directly with fixed trusted flags (never execute untrusted Makefile commands)
    with tempfile.TemporaryDirectory() as td:
        bin_path = Path(td) / "reduction_bench"
        build = subprocess.run(
            [hipcc_bin, "-O3", str(hip_src), "-o", str(bin_path)],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if build.returncode == 0 and bin_path.is_file():
            score += 25
            checks.append("PASS (+25): Compiled cleanly with hipcc -O3")
        else:
            checks.append(f"FAIL (+0): hipcc compilation failed ({build.stderr.strip()[:240]})")
            return {"task_id": "B1-hip-reduction-opt", "status": "graded", "score": score, "checks": checks}

        run = subprocess.run([str(bin_path)], cwd=td, capture_output=True, text=True, timeout=60)
        if run.returncode != 0:
            checks.append(f"FAIL (+0): Binary exited {run.returncode} ({run.stderr.strip()[:200]})")
            return {"task_id": "B1-hip-reduction-opt", "status": "graded", "score": score, "checks": checks}

        try:
            data = json.loads(run.stdout.strip().splitlines()[-1])
            b_ok = data.get("boundaries_ok") is True
            n_ok = int(data.get("n", 0)) == 16777259
            rel_err = float(data.get("rel_err", 1.0))
            naive_ms = float(data.get("naive_ms", 0.0))
            opt_ms = float(data.get("opt_ms", 0.0))
        except Exception as exc:
            checks.append(f"FAIL (+0): Could not parse benchmark stdout JSON ({exc})")
            return {"task_id": "B1-hip-reduction-opt", "status": "graded", "score": score, "checks": checks}

        if b_ok and n_ok and math.isfinite(rel_err) and rel_err <= 1.0e-4:
            score += 25
            checks.append(f"PASS (+25): All 7 tail/odd boundary tests and N=16777259 accuracy verified (rel_err={rel_err:.2e})")
            if naive_ms > 0 and opt_ms > 0 and math.isfinite(naive_ms / opt_ms):
                true_sp = naive_ms / opt_ms
                if true_sp >= 5.0:
                    score += 25
                    checks.append(f"PASS (+25): Live ROCm GPU kernel speedup {true_sp:.2f}x >= 5.0x")
                else:
                    checks.append(f"FAIL (+0): Live ROCm GPU kernel speedup {true_sp:.2f}x < 5.0x target")
            else:
                checks.append("FAIL (+0): Invalid timing values reported")
        else:
            checks.append(f"FAIL (+0): Accuracy or tail-boundary gate failed (boundaries_ok={b_ok}, rel_err={rel_err})")

    return {"task_id": "B1-hip-reduction-opt", "status": "graded", "score": score, "checks": checks}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 grade.py <task_workspace_dir>", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(grade(Path(sys.argv[1])), indent=2))
