"""Offline grader regressions. No test result is a measured submission."""

import importlib.util
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import build_handbook
from tools.task_lock import TASK_ROOT, manifest


def grader(prefix):
    path = next(TASK_ROOT.glob(f"{prefix}-*/grade.py"))
    spec = importlib.util.spec_from_file_location(prefix, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


T1, T2, T3, B1 = map(grader, ("T1", "T2", "T3", "B1"))


class Workspace(unittest.TestCase):
    def copy(self, task):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = shutil.copytree(task.ROOT / "workspace", Path(temp.name) / "attempt")


class Handbook(Workspace):
    def setUp(self):
        self.copy(T1)
        self.answers = [
            '{"rows":[["A",3,8,7],["B",8,6,9],["C",14,12,4],["D",20,7,8],["E",27,11,6],["F",35,3,5]],'
            '"total_ms":39,"decision":"SWITCH"}',
            '{"B_initial_wait_ms":14,"E_initial_backlog":21,"sections":[8,27]}',
            '{"correction":"R7","E_final_wait_ms":12,"total_ms":45,"peak_backlog":12,"decision":"HOLD"}',
        ]

    def score(self, answers):
        (self.work / "answers.json").write_text(json.dumps(answers))
        return T1.grade(self.work)["score"]

    def test_complete(self):
        body = build_handbook.handbook()
        self.assertEqual(body.count("## "), 36)
        self.assertEqual(body, (self.work / "rocm_deployment_handbook.md").read_text())
        self.assertEqual((T1.ROOT / "prompts/turn1.txt").read_text(), build_handbook.REQUEST + body)
        self.assertEqual(self.score(self.answers), 100)

    def test_counterexamples(self):
        a, b, c = self.answers
        for answers in ([a, b], [a, c, b], [a, b.replace("27", "28"), c],
                        [a.replace("8,7", "7,8"), b, c], [a, b, c.replace("45", "39")],
                        [a, b, c.replace("HOLD", "SWITCH")], [a, b, c.replace("45", "45.0")],
                        [a, b, c.replace("{", '{"total_ms":1,')], [a, b, c + c], [a, b, "<think>" + c]):
            with self.subTest(answers=answers):
                self.assertEqual(self.score(answers), 0)


REGRESSION = """import unittest
from perf_rollup.parser import compute_cache_hit_pct, RunRecord
from perf_rollup.aggregator import compute_stage_speedup

class Regression(unittest.TestCase):
    def test_cached(self):
        self.assertEqual(compute_cache_hit_pct(7, 0), 100.0)

    def test_failure(self):
        rows = [RunRecord('a','stage0',True,3.0,0,1,1.0),
                RunRecord('b','stage1',False,5.0,1,1,2.0)]
        self.assertIsNone(compute_stage_speedup(rows))
"""


class Repair(Workspace):
    def setUp(self):
        self.copy(T2)
        self.parser = self.work / "perf_rollup/parser.py"
        self.original = self.work / "tests/test_rollup.py"
        self.parser.write_text(self.parser.read_text().replace(
            "if prompt_eval_tokens == 0:", "if cache_tokens + prompt_eval_tokens == 0:").replace(
            "/ prompt_eval_tokens,", "/ (cache_tokens + prompt_eval_tokens),"))
        agg = self.work / "perf_rollup/aggregator.py"
        agg.write_text(agg.read_text().replace("r.stage == stage]", "r.stage == stage and r.passed]", 1))
        self.test_file = self.work / "tests/test_more.py"
        self.test_file.write_text(REGRESSION)

    def reject(self):
        self.assertEqual(T2.grade(self.work)["score"], 0)

    def test_positive(self):
        got = T2.grade(self.work)
        self.assertEqual(got["score"], 100, got)
        self.assertEqual(got["prefixes"], 289)

    def test_missing(self):
        self.test_file.unlink()
        self.reject()

    def test_original_changed(self):
        self.original.write_text("pass")
        self.reject()

    def test_symlink(self):
        self.test_file.unlink()
        self.test_file.symlink_to(self.original)
        self.reject()

    def test_outside_scope(self):
        (self.work / "extra.py").touch()
        self.reject()

    def test_fake_red(self):
        for source in ("pass", REGRESSION.replace("self.assertIsNone", "self.skipTest"),
                       REGRESSION.split("    def test_failure")[0], REGRESSION.replace("7, 0", "-1, 0"),
                       "import os", "import unittest\nclass Fake(unittest.TestCase):\n def test_pass(self): pass"):
            self.test_file.write_text(source)
            self.reject()

    def test_hidden_prefix(self):
        self.parser.write_text(self.parser.read_text().replace(
            "    if cache_tokens < 0", "    if cache_tokens == 5: return 0.0\n    if cache_tokens < 0"))
        self.reject()


class Report(Workspace):
    def setUp(self):
        self.copy(T3)
        self.sample = Path(__file__).with_name("report.md").read_text()

    def test_file_and_direct(self):
        # Replay the measured sample count only for the exact same cleaned body.
        def replay(text):
            self.assertEqual(text, T3.extract(self.sample))
            return range(1465)

        with patch.object(T3, "local_encoder", return_value=replay):
            dest = self.work / "triage_report.md"
            dest.write_text("<think>hidden</think>" + self.sample)
            self.assertEqual(T3.grade(self.work, tokenizer=True)["score"], 100)
            self.assertEqual(T3.grade(self.work)["status"], "pending_tokenizer")
            dest.unlink()
            direct = self.work.parent / "direct"
            direct.write_text(self.sample)
            self.assertEqual(T3.grade(self.work, direct, True)["score"], 100)

    def test_counterexamples(self):
        s = self.sample
        for wrong in (s.replace("81.35", "81.36"), s.replace("D08 ", "", 1),
                      s.replace("West", "South", 2), s.replace("Priority West", "Priority East"),
                      s.replace("93.16", "93.10"), s.replace("## Exceptions", "## Notes"),
                      s + "\nD09,3,West,310,261,valid", s + "\n" + s.split("\n\n")[-1],
                      s[:800] + "<think>" + s[800:] + "</think>", s + "\nEast is the priority."):
            with self.subTest(ending=wrong[-32:]), self.assertRaises(ValueError):
                T3.check(wrong, lambda _: range(1465))

    def test_boundaries(self):
        for n in (1350, 1650):
            self.assertEqual(T3.check(self.sample, lambda _: range(n))["body_tokens"], n)
        for n in (1349, 1651):
            with self.assertRaises(ValueError):
                T3.check(self.sample, lambda _: range(n))


class Kernel(Workspace):
    def setUp(self):
        self.copy(B1)
        self.src = self.work / B1.SOURCE
        text = self.src.read_text()
        start = text.index("    size_t idx", text.index(B1.KERNEL))
        end = text.index("\n}", start)
        self.src.write_text(text[:start] + """
    __shared__ float sums[256];
    unsigned t = threadIdx.x;
    float value = 0;
    for (size_t i = blockIdx.x * blockDim.x + t; i < n; i += gridDim.x * blockDim.x)
        value += d_in[i];
    sums[t] = value;
    __syncthreads();
    for (int k = 128; k > 0; k /= 2) {
        if (t < k) sums[t] += sums[t + k];
        __syncthreads();
    }
    if (t == 0) atomicAdd(d_out, sums[0]);""" + text[end:])
        self.data = dict(n=16777259, boundaries_ok=True, ref_sum=100, opt_sum=100,
                         rel_err=0.0, naive_ms=12, opt_ms=2, speedup_x=6)

    def simulate(self):
        def fake_run(cmd, **kwargs):
            if len(cmd) > 1:
                Path(cmd[-1]).touch()
            return subprocess.CompletedProcess(cmd, 0, json.dumps(self.data).encode())

        with patch.object(B1.shutil, "which", return_value="hipcc"), patch.object(B1.subprocess, "run", fake_run):
            return B1.grade(self.work)["score"]

    def test_mock_live_path(self):
        self.assertEqual(self.simulate(), 100)
        self.data.update(opt_ms=4, speedup_x=3)
        self.assertEqual(self.simulate(), 75)

    def test_mock_counterexamples(self):
        for key, value in (("n", 42), ("boundaries_ok", False), ("rel_err", -1),
                           ("rel_err", 0.001), ("speedup_x", 9), ("opt_ms", 0), ("naive_ms", float("inf"))):
            with patch.dict(self.data, {key: value}):
                self.assertEqual(self.simulate(), 0)

    def test_protected_code(self):
        self.src.write_text(self.src.read_text().replace("int main()", "int altered()"))
        self.assertEqual(self.simulate(), 0)

    def test_saved_json_is_not_proof(self):
        (self.work / "bench_result.json").write_text(json.dumps(self.data))
        with patch.object(B1.shutil, "which", return_value=None):
            self.assertEqual(B1.grade(self.work)["score"], 0)


class TaskLock(unittest.TestCase):
    def test_all_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = shutil.copytree(TASK_ROOT, Path(directory) / "tasks")
            lock = json.loads((copy / "tasks.lock.json").read_text())
            self.assertEqual(lock, manifest(copy))
            path = next(copy.glob("S2-*/initial/incident.log"))
            path.write_text("changed")
            self.assertNotEqual(lock, manifest(copy))
