#!/usr/bin/env python3
"""Grade a stopped workspace in disposable copies. Run under an isolated OS account."""

import argparse
import ast
import json
import os
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from grading import snapshot, unique_json, verdict

SOURCE = {"perf_rollup/parser.py", "perf_rollup/aggregator.py"}
DIRECTORIES = {"perf_rollup", "tests"}
IMPORTS = {"csv", "dataclasses", "pathlib", "typing", "statistics", "math", "decimal",
           "collections", "itertools", "functools", "operator", "__future__", "perf_rollup",
           "perf_rollup.parser", "perf_rollup.aggregator", "parser", "unittest"}
FORBIDDEN = {"open", "exec", "eval", "compile", "print", "getattr", "setattr", "delattr",
             "vars", "globals", "locals", "breakpoint", "input", "exit", "quit", "help",
             "read_text", "read_bytes", "write_text", "write_bytes", "touch", "unlink",
             "chmod", "rename", "replace", "mkdir", "rmdir", "symlink_to", "hardlink_to",
             "skipTest", "expectedFailure", "load_tests", "mock", "patch", "TestLoader"}


def review(name, data):
    # Scope checks supplement OS isolation. They cannot sandbox arbitrary Python.
    tree = ast.parse(data.decode("utf-8"))
    if name == "perf_rollup/parser.py":
        # The CSV reader is the only starter function that opens a file.
        original = ast.parse((ROOT / "workspace" / name).read_bytes())
        allowed = next(n for n in original.body if isinstance(n, ast.FunctionDef) and n.name == "load_records")
        readers = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "load_records"]
        if len(readers) != 1 or ast.dump(readers[0]) != ast.dump(allowed):
            raise ValueError("CSV loader changed outside repair scope")
        tree.body.remove(readers[0])
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [x.name for x in node.names] if isinstance(node, ast.Import) else [node.module]
            if any(m not in IMPORTS or (m == "unittest" and name in SOURCE)
                   or (m == "pathlib" and name not in SOURCE) for m in mods):
                raise ValueError("unexpected import")
            if any(x.name in FORBIDDEN or x.name.startswith("_") for x in node.names):
                raise ValueError("unsafe import")
        if isinstance(node, ast.Attribute):
            if not isinstance(node.ctx, ast.Load):
                raise ValueError("attribute mutation")
            label = node.attr
        elif isinstance(node, ast.Name):
            label = node.id
        elif isinstance(node, (ast.ClassDef, ast.FunctionDef)):
            label = node.name
        else:
            continue
        if (label.startswith("__") and label != "__name__") or label in FORBIDDEN:
            raise ValueError("dynamic operation or test hook")


def changes(workspace):
    base = snapshot(ROOT / "workspace", DIRECTORIES)
    files = snapshot(workspace, DIRECTORIES)
    changed = {k for k in base if base[k] != files.get(k)}
    added = sorted(set(files) - set(base))
    if changed != SOURCE or not set(base) <= set(files):
        raise ValueError("missing repair or original tests and files changed")
    if not added or any(not re.fullmatch(r"tests/test_[a-zA-Z0-9_]+\.py", f) for f in added):
        raise ValueError("add only new regression test modules")
    for name in changed.union(added):
        review(name, files[name])
    return base, files, added


BOOT = """
import json, sys, io, os, unittest
from pathlib import Path
try:
    import resource
    resource.setrlimit(resource.RLIMIT_FSIZE, (1048576, 1048576))
    resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
except ImportError:
    pass

workspace = Path.cwd()
stdlib = Path(os.__file__).resolve().parent

def guard(event, args):
    if event == "open":
        path, _, flags = args
        if not isinstance(path, (str, bytes)) or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
            raise PermissionError("unsafe open")
        resolved = Path(os.fsdecode(path)).resolve()
        if workspace not in resolved.parents and stdlib not in resolved.parents:
            raise PermissionError("outside workspace")
    if event.startswith(("subprocess.", "socket.", "ctypes.", "os.exec", "os.spawn", "os.fork",
                         "os.remove", "os.rename", "os.symlink", "os.link", "os.system", "os.chdir")):
        raise PermissionError("unsafe operation")

sys.addaudithook(guard)
sys.path.insert(0, '.')
"""
SUITE = BOOT + """
pattern, fault = sys.argv[1:]
from perf_rollup import parser, aggregator
if fault == 'cache':
    original = parser.compute_cache_hit_pct
    def stale(c, p):
        return 0.0 if c > 0 and p == 0 else original(c, p)
    parser.compute_cache_hit_pct = aggregator.compute_cache_hit_pct = stale
elif fault == 'failure':
    original = aggregator.median_passing_wall_s
    def stale(rows, stage):
        value = original(rows, stage)
        return 1.0 if value is None and any(r.stage == stage for r in rows) else value
    aggregator.median_passing_wall_s = stale
suite = unittest.defaultTestLoader.discover('tests', pattern=pattern)
result = unittest.TextTestRunner(stream=io.StringIO()).run(suite)
print(json.dumps([result.testsRun, len(result.failures), len(result.errors), len(result.skipped),
                  len(result.expectedFailures), len(result.unexpectedSuccesses)]))
"""
PROBE = BOOT + """
from perf_rollup.parser import RunRecord, compute_cache_hit_pct
from perf_rollup.aggregator import summarize_stage, compute_stage_speedup
cases, sequences = json.load(sys.stdin)
out = []
for c, p in cases:
    try:
        out.append(compute_cache_hit_pct(c, p))
    except ValueError:
        out.append('invalid')
for rows in sequences:
    events = [RunRecord(*r) for r in rows]
    out.append([summarize_stage(events, stage) for stage in ('stage0', 'stage1')]
               + [compute_stage_speedup(events)])
print(json.dumps(out, allow_nan=False))
"""


def isolated(files, code, *args, payload=None):
    with tempfile.TemporaryDirectory() as directory:
        for name, data in files.items():
            path = Path(directory) / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
        with tempfile.TemporaryFile() as output:
            cmd = [sys.executable, "-I", "-B", "-S", "-c", code, *args]
            run = subprocess.run(cmd, input=json.dumps(payload).encode(), stdout=output,
                                 stderr=subprocess.DEVNULL, cwd=directory, timeout=8,
                                 env={"PATH": os.defpath}, start_new_session=True)
            if run.returncode or output.tell() > 1048576:
                raise ValueError("isolated check failed")
            output.seek(0)
            return unique_json(output.read())


def suite(files, pattern, fault="", red=False):
    count, failures, *other = isolated(files, SUITE, pattern, fault)
    if count <= 0 or any(other) or (failures > 0) != red:
        raise ValueError("expected assertion failure" if red else "expected green tests")
    return count


def percentage(c, p):
    if min(c, p) < 0:
        return "invalid"
    return round(100.0 * c / (c + p), 2) if c + p else 0.0


def reference(rows):
    result = []
    for stage in ("stage0", "stage1"):
        records = [r for r in rows if r[1] == stage]
        passing = [r for r in records if r[2]]
        mid = round(float(median(r[3] for r in passing)), 3) if passing else None
        result.append(dict(stage=stage, attempts=len(records), passes=len(passing),
                           median_pass_wall_s=mid,
                           cache_hit_pct=percentage(sum(r[4] for r in passing), sum(r[5] for r in passing))))
    before, after = [r["median_pass_wall_s"] for r in result]
    return result + [round(before / after, 3) if before is not None and after else None]


def verify_prefixes(files):
    rng = random.Random(18439)
    cases = [(-1, 3), (3, -1), (0, 0), (0, 4), (7, 0), (1, 2), (2**42, 7)]
    cases.extend((rng.randrange(10000), rng.randrange(10000)) for _ in range(48))
    sequences = [[]]
    for _ in range(24):
        events = []
        for i in range(12):
            events.append([str(i), rng.choice(["stage0", "stage1"]), rng.choice([True, False]),
                           rng.choice([0.0, 0.001, 1.75, 20.1234, 93.0]),
                           rng.choice([0, 5, 1024]), rng.choice([0, 3, 81]), 42.0])
            sequences.append(events.copy())
    expected = [percentage(*pair) for pair in cases] + [reference(rows) for rows in sequences]
    actual = isolated(files, PROBE, payload=[cases, sequences])
    if actual != expected or any(x in json.dumps(actual) for x in ("true", "false")):
        raise ValueError("hidden boundary or event prefix failed")
    return len(sequences)


def grade(workspace):
    try:
        base, files, added = changes(workspace)
        if suite(files, "test_rollup.py") != 4:
            raise ValueError("missing original tests")
        for name in added:
            pattern = Path(name).name
            red = suite({**base, name: files[name]}, pattern, red=True)
            if suite(files, pattern) != red:
                raise ValueError("test count changed after repair")
        only_new = {k: v for k, v in files.items() if k != "tests/test_rollup.py"}
        for fault in ("cache", "failure"):
            suite(only_new, "test_*.py", fault, red=True)
        count = suite(files, "test_*.py")
        return verdict(ROOT.name, tests=count, prefixes=verify_prefixes(files))
    except (ValueError, OSError, TypeError, SyntaxError, RuntimeError, subprocess.TimeoutExpired) as exc:
        return verdict(ROOT.name, exc)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace", type=Path)
    print(json.dumps(grade(parser.parse_args().workspace)))
