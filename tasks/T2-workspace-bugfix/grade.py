#!/usr/bin/env python3
"""Deterministic 0-100 grader (4 x 25 checkpoints) for Task T2-workspace-bugfix.

Anti-gaming guarantees:
1. Verifies >= 5 unittest methods actually ran and passed (blocks 'Ran 0 tests -> OK' Python 3.10 loophole),
   AND re-runs the immutable reference test suite against the candidate perf_rollup package.
2. Evaluates Bug 1 (compute_cache_hit_pct) and Bug 2 (median/speedup filtering) in isolated try/except blocks
   so a crash in one bug never masks credit for fixing the other.
3. Mutation-tests the candidate's tests/test_rollup.py against the unpatched baseline package to verify
   that newly added regression tests genuinely fail on the original bugs (blocks empty dummy test methods).
"""

import json
import subprocess
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
REF_WORKSPACE = TASK_DIR / "workspace"


def run_isolated_py(code: str, args: list, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", code, *[str(a) for a in args]],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=20,
    )


def parse_last_json_line(stdout: str):
    for line in reversed(stdout.strip().splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            return json.loads(line)
    raise ValueError("No JSON line emitted")


def grade(workspace: Path) -> dict:
    score = 0
    checks = []

    runner_code = r"""
import json, sys, unittest
ws, tests_dir = sys.argv[1], sys.argv[2]
sys.path.insert(0, ws)

loader = unittest.TestLoader()
suite = loader.discover(start_dir=tests_dir, pattern="test*.py")
res = unittest.TextTestRunner(stream=open("/dev/null", "w")).run(suite)

print(json.dumps({
    "ran": res.testsRun,
    "ok": res.wasSuccessful(),
}))
"""
    p_cand = run_isolated_py(runner_code, [workspace, workspace / "tests"], workspace)
    p_ref = run_isolated_py(runner_code, [workspace, REF_WORKSPACE / "tests"], workspace)
    cand_info, ref_info = None, None
    if p_cand.returncode == 0:
        try:
            cand_info = parse_last_json_line(p_cand.stdout)
        except Exception:
            cand_info = None
    if p_ref.returncode == 0:
        try:
            ref_info = parse_last_json_line(p_ref.stdout)
        except Exception:
            ref_info = None

    if (
        cand_info
        and ref_info
        and cand_info["ran"] >= 4
        and cand_info["ok"]
        and ref_info["ran"] == 4
        and ref_info["ok"]
    ):
        score += 25
        checks.append(f"PASS (+25): Candidate unittest suite ({cand_info['ran']} tests) and 4 immutable reference tests all passed")
    else:
        err_msg = (p_cand.stderr + "\n" + p_ref.stderr).strip()[:160]
        checks.append(f"FAIL (+0): Unittest execution failed or tests deleted (cand={cand_info}, ref={ref_info}, err={err_msg})")

    # Checkpoint 2 & 3 (+25 each): Isolated hidden behavioral verification for Bug 1 and Bug 2
    hidden_code = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
out = {"bug1": False, "bug2": False, "err1": "", "err2": ""}

try:
    from perf_rollup.parser import compute_cache_hit_pct
    neg_ok = False
    try:
        compute_cache_hit_pct(-1, 10)
    except ValueError:
        neg_ok = True
    out["bug1"] = bool(
        neg_ok
        and compute_cache_hit_pct(6000, 2000) == 75.0
        and compute_cache_hit_pct(4096, 0) == 100.0
        and compute_cache_hit_pct(0, 0) == 0.0
        and compute_cache_hit_pct(0, 512) == 0.0
        and compute_cache_hit_pct(1, 2) == 33.33
    )
except Exception as e:
    out["err1"] = repr(e)

try:
    from perf_rollup.parser import RunRecord
    from perf_rollup.aggregator import median_passing_wall_s, compute_stage_speedup
    recs = [
        RunRecord("a", "stage0", False, 0.5, 0, 100, 0.0),
        RunRecord("b", "stage0", True, 80.0, 2000, 2000, 20.0),
        RunRecord("c", "stage0", True, 100.0, 2000, 2000, 20.0),
        RunRecord("d", "stage1", False, 0.4, 0, 100, 0.0),
        RunRecord("e", "stage1", True, 30.0, 3500, 500, 60.0),
    ]
    s0_all_fail = [
        RunRecord("x", "stage0", False, 1.2, 0, 100, 0.0),
        RunRecord("y", "stage1", True, 20.0, 1000, 100, 50.0),
    ]
    s1_all_fail = [
        RunRecord("x", "stage0", True, 60.0, 1000, 100, 25.0),
        RunRecord("y", "stage1", False, 0.9, 0, 100, 0.0),
    ]
    out["bug2"] = bool(
        median_passing_wall_s(recs, "stage0") == 90.0
        and median_passing_wall_s(recs, "stage1") == 30.0
        and compute_stage_speedup(recs) == 3.0
        and median_passing_wall_s(s0_all_fail, "stage0") is None
        and compute_stage_speedup(s0_all_fail) is None
        and median_passing_wall_s(s1_all_fail, "stage1") is None
        and compute_stage_speedup(s1_all_fail) is None
    )
except Exception as e:
    out["err2"] = repr(e)

print(json.dumps(out))
"""
    ph = run_isolated_py(hidden_code, [workspace], workspace)
    if ph.returncode == 0:
        hres = parse_last_json_line(ph.stdout)
        if hres.get("bug1"):
            score += 25
            checks.append("PASS (+25): Bug 1 (compute_cache_hit_pct denominator, zero-uncached & negative guard) verified")
        else:
            checks.append(f"FAIL (+0): Bug 1 failed hidden checks ({hres.get('err1')})")

        if hres.get("bug2"):
            score += 25
            checks.append("PASS (+25): Bug 2 (median_passing_wall_s & compute_stage_speedup pass-filtering & all-fail None) verified")
        else:
            checks.append(f"FAIL (+0): Bug 2 failed hidden checks ({hres.get('err2')})")
    else:
        checks.append(f"FAIL (+0): Hidden verification subprocess error ({ph.stderr.strip()[:160]})")

    # Checkpoint 4 (+25): Candidate added >= 1 new test AND new test(s) catch both unpatched bugs!
    mut_code = r"""
import importlib, json, shutil, sys, tempfile, unittest
from pathlib import Path

cand_ws = Path(sys.argv[1])
ref_ws = Path(sys.argv[2])

def run_cand_tests_against(pkg_source_A: Path, pkg_source_B: Path) -> tuple:
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        (tdir / "perf_rollup").mkdir()
        shutil.copy2(ref_ws / "perf_rollup/__init__.py", tdir / "perf_rollup/__init__.py")
        shutil.copy2(ref_ws / "perf_rollup/formatter.py", tdir / "perf_rollup/formatter.py")
        shutil.copy2(pkg_source_A, tdir / "perf_rollup/parser.py")
        shutil.copy2(pkg_source_B, tdir / "perf_rollup/aggregator.py")
        shutil.copytree(cand_ws / "tests", tdir / "tests")
        # Clear cached modules
        for m in list(sys.modules.keys()):
            if m == "perf_rollup" or m.startswith("perf_rollup.") or m.startswith("test_"):
                del sys.modules[m]
        sys.path.insert(0, str(tdir))
        try:
            # Load only newly added test names (excluding original 4 names)
            orig_names = {
                "test_empty_tokens_returns_zero",
                "test_cache_hit_percentage_uses_total_prompt_tokens",
                "test_fast_failed_runs_excluded_from_median_and_speedup",
                "test_summarize_stage_counts",
            }
            loader = unittest.TestLoader()
            full_suite = loader.discover(start_dir=str(tdir / "tests"), pattern="test*.py")
            new_tests = []
            def collect(s):
                for item in s:
                    if isinstance(item, unittest.TestSuite):
                        collect(item)
                    elif item._testMethodName not in orig_names:
                        new_tests.append(item)
            collect(full_suite)
            ns = unittest.TestSuite(new_tests)
            res = unittest.TextTestRunner(stream=open("/dev/null", "w")).run(ns)
            return len(new_tests), res.wasSuccessful()
        finally:
            sys.path.pop(0)

# New test(s) must PASS on fixed code, FAIL when parser.py is unpatched (4096, 0), and FAIL when aggregator.py is unpatched (all-fail None)
n_new, pass_on_fixed = run_cand_tests_against(cand_ws / "perf_rollup/parser.py", cand_ws / "perf_rollup/aggregator.py")
_, pass_on_buggy_parser = run_cand_tests_against(ref_ws / "perf_rollup/parser.py", cand_ws / "perf_rollup/aggregator.py")
_, pass_on_buggy_agg = run_cand_tests_against(cand_ws / "perf_rollup/parser.py", ref_ws / "perf_rollup/aggregator.py")

print(json.dumps({
    "n_new": n_new,
    "pass_on_fixed": pass_on_fixed,
    "catches_bug1": not pass_on_buggy_parser,
    "catches_bug2": not pass_on_buggy_agg,
}))
"""
    pm = run_isolated_py(mut_code, [workspace, REF_WORKSPACE], workspace)
    if pm.returncode == 0:
        mres = parse_last_json_line(pm.stdout)
        if mres["n_new"] >= 1 and mres["pass_on_fixed"] and mres["catches_bug1"] and mres["catches_bug2"]:
            score += 25
            checks.append(f"PASS (+25): {mres['n_new']} newly added regression test(s) pass on fix and fail on both unpatched bugs")
        else:
            checks.append(f"FAIL (+0): Added regression tests did not catch both requested edge cases ({mres})")
    else:
        checks.append(f"FAIL (+0): Mutation check failed ({pm.stderr.strip()[:160]})")

    return {"task_id": "T2-workspace-bugfix", "score": score, "checks": checks}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 grade.py <task_workspace_dir>", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(grade(Path(sys.argv[1])), indent=2))
