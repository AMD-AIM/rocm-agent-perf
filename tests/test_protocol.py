"""Synthetic packages exist only in temporary directories."""

import copy
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import build_leaderboard as board
from tools import ci_verify as ci
from tools import run_concurrency_bench as service
from tools.metrics import recompute
from tools.parse_llama_log import parse_log
from tools.protocol import MODELS, ROOT, STAGES, TASKS, check_flags, objective, selected


def trace(task_id, total, cached, generated, duration):
    prefix = f"id 0 | task {task_id} |"
    return (f"slot operator(): {prefix} new prompt task.n_tokens = {total}\n"
            f"slot operator(): {prefix} cached n_tokens = {cached}\n"
            f"slot print_timing: {prefix} prompt eval time = 500 ms / {total-cached} tokens\n"
            f"slot print_timing: {prefix} eval time = {duration} ms / {generated} tokens\n")


def evidence(task, stage):
    state = "disabled" if stage == "stage0" else "enabled"
    header = ("using device ROCm0\noffloaded 41/41 layers to GPU\n"
              f"flash_attn = {state}\ninitializing, n_slots = 1, n_ctx_slot = 32768\n")
    if task == TASKS[0]:
        return header + trace(1, 24300, 0, 121, 1200) + trace(2, 24500, 24300, 31, 300) + trace(3, 24600, 24500, 61, 600)
    if task == TASKS[1]:
        return header + trace(1, 2000, 0, 101, 1000) + trace(2, 2150, 2000, 101, 1000)
    return header + trace(1, 1000, 0, 1501, 15000)


def fixture(directory, repeats):
    template = ROOT / "submissions/_template"
    m = json.loads((template / "metrics.json").read_bytes())
    mid = MODELS[0]
    rev, hashes = ci.locked_weights(mid)
    m.update(submission_id=directory.name, runs_per_task=repeats)
    m["model"].update(id=mid, hf_revision=rev, weight_sha256=hashes)
    m["harness"].update(id="fixture", mode="CLI")
    for stage in STAGES:
        for task in TASKS:
            rows = m[stage]["attempts"][task]
            row = rows[0]
            row.update(score=100, wall_s=40 if stage == "stage0" else 20,
                       interaction=True, vram_peak_mib=23333)
            if task == TASKS[0]:
                row.update(turn1_ttft_s=3, followup_ttft_s=[1, 3])
            if task == TASKS[1]:
                row.update(post_test_wait_s=2)
            if task == TASKS[2]:
                row.update(body_tokens=1500)
            for key in m["references"][task]:
                m["references"][task][key] = 100 if key == "report_tok_per_s" else 20
            for i in range(repeats):
                if i:
                    rows.append(row.copy())
                (directory / "logs" / f"{stage}_{task[:2]}_{i+1}.log").write_text(evidence(task, stage))
    return recompute(m, directory)


class Packages(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "submissions").mkdir()
        self.package = self.root / "submissions" / f"fixture__{MODELS[0]}__llamacpp__w7900d"
        shutil.copytree(ROOT / "submissions/_template", self.package)
        (self.package / "logs").mkdir(exist_ok=True)
        self.m = fixture(self.package, 3)
        self.suites = ci.verify_tasks_manifest([])
        self.metrics = self.package / "metrics.json"

    def verify(self, m):
        self.metrics.write_text(json.dumps(m))
        ci.check_package(self.package, self.package, self.suites, {})

    def test_complete(self):
        for n in (3, 1):
            if n == 1:
                shutil.rmtree(self.package / "logs")
                (self.package / "logs").mkdir(exist_ok=True)
            m = fixture(self.package, n)
            self.verify(m)
            self.assertEqual(m["comparison"]["e2e_speedup_x"], 2)
            self.assertEqual(m["stage0"]["decode_tok_per_s"], 100)
            self.assertAlmostEqual(objective(m), 100 - 12.5/1500)
            old = (self.package / "human_review.json").read_bytes()
            with patch.object(board, "SUBMISSIONS_DIR", self.package.parent):
                result = board.render_block(*board.load_submissions())
            self.assertIn("1/4", result)
            self.assertIn("2.000×", result)
            self.assertEqual(old, (self.package / "human_review.json").read_bytes())

    def test_flag_matrix(self):
        for a, b in (("-fa on", "-fa auto"), ("-fa on", "-fa on -fa off"),
                     ("-fa on", "-fa on --model-draft unit"), ("-fa on", "-fa on -md unit"),
                     ("-ub 512", "-ub 256"), ("-np 1", "-np 2"), ("-b 2048", "-b 512"),
                     ("--cache-ram 0", "--cache-ram 1"), ("-c 32768", "-c 65536"),
                     ("-ctk f16", "-ctk q8_0"), ("-ctv f16", "-ctv q8_0"), ("-lv 4", "-lv 2"),
                     ("-dev ROCm0", "-dev Vulkan0"), ("-ngl 99", "-ngl 0"),
                     ("-t 8", "-t 3"), ("-tb 8", "-tb 2"), ("--jinja", ""), ("--log-timestamps", "")):
            m = copy.deepcopy(self.m)
            m["stage1"]["server_flags"] = m["stage1"]["server_flags"].replace(a, b)
            with self.subTest(change=b), self.assertRaises(ValueError):
                self.verify(m)
        for s in STAGES:
            self.m[s]["server_flags"] += f" --log-file {s}.log"
        self.verify(self.m)
        for s in STAGES:
            self.m[s]["server_flags"] = self.m[s]["server_flags"].replace("-ub 512", "-ub 256")
        with self.assertRaises(ValueError):
            check_flags(self.m)
        self.m["ubatch_fallback"] = "fa-off-512-oom"
        self.verify(self.m)
        for s in STAGES:
            self.m[s]["server_flags"] += " --spec-type draft-mtp"
        with self.assertRaises(ValueError):
            self.verify(self.m)

    def test_native_rejections(self):
        path = self.package / "logs/stage1_T1_1.log"
        raw = path.read_text()
        for old, new in (("41/41", "0/0"), ("41/41", "0/41"), ("41/41", "40/41"), ("ROCm0", "Vulkan0"),
                         ("enabled", "disabled"), ("n_slots = 1", "n_slots = 2"),
                         ("eval time", "missing"), ("= 24300\nslot print", "= 7\nslot print")):
            path.write_text(raw.replace(old, new))
            with self.subTest(change=new), self.assertRaises(ValueError):
                self.verify(self.m)
        path.unlink()
        with self.assertRaises(ValueError):
            self.verify(self.m)

    def test_tampered_fields(self):
        for field, key, value in (("stage0", "mean_task_score", 99), ("stage1", "tpot_ms", True),
                                  ("stage1", "total_e2e_wall_s", -1), ("comparison", "e2e_speedup_x", 7),
                                  ("comparison", "decode_speedup_x", 2.5), ("comparison", "turn2_wait_speedup_x", 5),
                                  ("stage0", "turn2_plus_cache_hit_pct", 110), ("stage1", "vram_peak_mib", 0),
                                  ("model", "weight_sha256", ["bad"]), ("model", "quant", "Q8_0"),
                                  ("hardware_and_engine", "backend_device", "CPU"), ("harness", "id", "other")):
            m = copy.deepcopy(self.m)
            m[field][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.verify(m)
        for content in ('{"k":1,"k":2}', '{"k":NaN}', '{"k":1e999}'):
            with self.assertRaises(ValueError):
                ci.strict_json(content)

    def test_one_matching_repeat(self):
        for s, i in zip(STAGES, (0, 2)):
            self.m[s]["attempts"][TASKS[1]][i].update(score=0, failure="timeout")
        m = recompute(self.m, self.package)
        self.verify(m)
        self.assertFalse(selected(m)[0])
        self.assertTrue(all(x is None for x in m["comparison"].values()))
        self.assertLess(objective(m), 89)
        with patch.object(board, "SUBMISSIONS_DIR", self.package.parent):
            result = board.render_block(*board.load_submissions())
        self.assertIn("Unpaired", result)
        self.assertIn("No common qualified model", result)
        m["comparison"]["e2e_speedup_x"] = 2
        with self.assertRaises(ValueError):
            self.verify(m)

    def test_intersection(self):
        entries = []
        for harness, subset in (("large", MODELS), ("small", MODELS[:2])):
            for i, model in enumerate(subset):
                m = copy.deepcopy(self.m)
                m["harness"]["id"] = harness
                m["model"]["id"] = model
                m["stage0"]["total_e2e_wall_s"] = (30, 120, 900, 10000)[i]
                entries.append(dict(metrics=m, review={"status": "pending"}, eligible=True, path="example"))
        rendered = board.render_block(entries, [], [])
        self.assertIn("**2/4**", rendered)
        self.assertEqual(rendered.count("1.000×"), 2)
        self.assertIn("4/4 | 2/4", rendered)
        self.assertIn("2/4 | 2/4", rendered)
        self.assertIn("100.0 |", rendered)
        self.assertAlmostEqual(board.geomean([0.5, 2]), 1)
        self.m["stage1"]["attempts"][TASKS[0]][0]["interaction"] = None
        self.assertIsNone(objective(self.m))


class Safety(unittest.TestCase):
    def test_pinned_action_privacy(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(ci, "REPO_ROOT", Path(tmp)):
            workflow = Path(tmp) / ".github/workflows/ci.yml"
            workflow.parent.mkdir(parents=True)
            pin = "- uses: actions/checkout" + "@" + "a" * 40
            for path, line, flagged in (
                (workflow, pin, False),
                (workflow, pin + " # sample" + "@" + "example.invalid", True),
                (Path(tmp) / "report.md", pin, True),
            ):
                path.write_text(line)
                issues = []
                ci.verify_cleanroom_file(path, issues)
                self.assertEqual(bool(issues), flagged)

    def test_privacy_categories(self):
        slash = "/"
        target = ".".join(["127", "0", "0", "1"])
        for value in (slash + "home" + slash + "sample", "C:" + "\\Users" + "\\sample",
                      slash + "mnt" + "/c/staging", target, "10" + ".2.3.4", "[" + "::" + "1]",
                      "localhost" + ":4321", "--port " + "1234", "ssh " + "-p 1234",
                      "user" + "name" + ": example", "full " + "name" + ": Example Account", "@" + "handle",
                      "sample" + "@" + "example.invalid", "Bearer " + "X"*18, "sk-" + "x"*22,
                      "ghp_" + "Y"*32, "api_" + "key=samplevalue", "https://" + "bit." + "ly/sample",
                      "grounding-" + "api-redirect", "https://google." + "com/url?q=test"):
            with self.subTest(kind=value[:3]):
                self.assertIsNotNone(ci.privacy(value))

    def test_lock_pinning(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            shutil.copytree(ROOT / "tasks", base / "tasks")
            shutil.copytree(ROOT / "submissions/_template", base / "submissions/_template")
            with patch.object(ci, "REPO_ROOT", base):
                self.assertTrue(ci.verify_tasks_manifest([]))
                path = base / "tasks" / TASKS[0] / "prompts/turn2.txt"
                path.write_text("changed")
                self.assertFalse(ci.verify_tasks_manifest([]))
                lock = base / "tasks/tasks.lock.json"
                lock.write_text(json.dumps(ci.manifest(base / "tasks")))
                self.assertFalse(ci.verify_tasks_manifest([]))

    def test_per_request_intervals(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "counter.log"
            path.write_text(trace(1, 2200, 0, 101, 1000) + trace(2, 20, 0, 1, 90)
                            + trace(3, 2400, 2000, 21, 200))
            p = parse_log(path)
            self.assertEqual((p["main_requests"], p["decode_intervals"], p["tpot_ms"]), (3, 120, 10))
            self.assertEqual(p["candidate_aux_task_ids"], [2])
            self.assertIsNone(p["turn1_ttft_s"])
            p = parse_log(path, aux_task_ids={2}, client=dict(turn1_ttft_s=4, followup_ttft_s=[1, 2]))
            self.assertEqual((p["main_requests"], p["median_turn2_plus_wait_s"]), (2, 1.5))


class Service(unittest.TestCase):
    def test_stream_and_counters(self):
        class Stream(io.BytesIO):
            status = 200

        raw = (b'data: {"content":""}\n\ndata: {"content":"a"}\n\n'
               b'data: {"stop":true,"timings":{"prompt_n":2048,"predicted_n":256,"predicted_ms":2550}}\n')
        with patch.object(service.http.client, "HTTPConnection") as conn:
            conn.return_value.getresponse.return_value = Stream(raw)
            with patch.object(service.time, "monotonic", side_effect=[0, 1, 4]):
                self.assertEqual(service.request(1, "/completion", {"stream": True}, True), (0, 4, 1, 10))
            for old, new in ((b"2048", b"2047"), (b"256", b"255"), (b'"a"', b'""')):
                conn.return_value.getresponse.return_value = Stream(raw.replace(old, new))
                with self.assertRaises(ValueError):
                    service.request(1, "/completion", {"stream": True}, True)

    def test_batch_totals(self):
        batches = [[(0, i, 0.2, 8) for i in range(1, 51)], [(0, i, 0.3, 12) for i in range(51, 101)]]
        result = service.summarize(batches, 100)
        self.assertEqual(result["requests"], 100)
        self.assertEqual(result["p95_latency_s"], 95)
        self.assertEqual(result["tpot_ms"], 10)
        self.assertAlmostEqual(result["total_decode_tok_per_s"], 25600/150)
        rows = {s: {k: result for k in ("1", "2", "4")} for s in ("off", "on")}
        ci.check_concurrency(rows)
        result["total_decode_tok_per_s"] += 1
        with self.assertRaises(ValueError):
            ci.check_concurrency(rows)

    def test_paired_driver_offline(self):
        commands, sizes = [], []

        class Process:
            def __init__(self, cmd, **kw):
                commands.append(cmd)
                kw["stdout"].write(b"using device ROCm0\noffloaded 41/41 layers to GPU\n"
                                   b"initializing, n_slots = 4, n_ctx_slot = 4096\n")
                self.running = True

            def poll(self):
                return None if self.running else 0

            def terminate(self):
                self.running = False

            def wait(self, timeout=None):
                return 0

        def local(port, route, body=None, stream=False):
            if route == "/health":
                return {}
            if route == "/tokenize":
                return {"tokens": list(body["content"].encode())}
            self.assertEqual(route, "/completion")
            self.assertTrue(stream and body["ignore_eos"] and not body["cache_prompt"])
            self.assertEqual(body["n_predict"], 256)
            sizes.append(len(body["prompt"]))
            return 0, 4, 1, 10

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "used"
            path.write_text(str(8*1024**2))
            args = service.argparse.Namespace(server="server", model="model", port=None, vram_file=path)
            with patch.object(service.subprocess, "Popen", Process), patch.object(service, "request", local), \
                    patch.object(service.sys, "stderr", io.StringIO()):
                off, inputs = service.stage(args, "off", None)
                on, _ = service.stage(args, "on", inputs)
        self.assertEqual(off, on)
        self.assertEqual([2048] * 608, sizes)
        self.assertEqual([c[c.index("-fa") + 1] for c in commands], ["off", "on"])
        self.assertEqual([x for x in commands[0] if x != "off"], [x for x in commands[1] if x != "on"])
        ci.check_concurrency(dict(off=off, on=on))
