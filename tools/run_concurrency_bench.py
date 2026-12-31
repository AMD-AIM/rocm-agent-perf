#!/usr/bin/env python3
"""Optional independent ROCm service benchmark. Standard library only."""

import argparse
import concurrent.futures
import http.client
from contextlib import closing
import json
import math
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

if __package__:
    from .protocol import FLAGS, LEVELS
    from .parse_llama_log import parse_log
else:
    from protocol import FLAGS, LEVELS
    from parse_llama_log import parse_log

PP, TG, BATCH = 2048, 256, 50
COMMON = (FLAGS.replace("-np 1", "-np 4").replace("-c 32768", "-c 16384")
          + " --no-kv-unified --cont-batching --no-cache-prompt --no-context-shift")


def request(port, route, body=None, stream=False):
    # Direct loopback HTTP. Do not follow redirects or use system proxy settings.
    conn = http.client.HTTPConnection("localhost", port, timeout=300)
    try:
        start = time.monotonic()
        conn.request("POST" if body else "GET", route, json.dumps(body) if body else None,
                     {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"service status {response.status}")
        if not stream:
            return json.load(response)
        first, timing = None, None
        for line in response:
            if not line.startswith(b"data:"):
                continue
            data = line[5:].strip()
            if data == b"[DONE]":
                break
            event = json.loads(data)
            if first is None and event.get("content"):
                first = time.monotonic()
            if event.get("stop"):
                timing = event.get("timings")
                break
        end = time.monotonic()
        if (not timing or first is None or timing.get("prompt_n") != PP
                or timing.get("predicted_n") != TG or timing.get("cache_n", 0) != 0
                or not 0 < timing["predicted_ms"] < math.inf):
            raise ValueError("short, cached or incomplete response")
        return start, end, first - start, timing["predicted_ms"] / (TG - 1)
    finally:
        conn.close()


def percentile(values):
    return sorted(values)[math.ceil(0.95 * len(values)) - 1]


def summarize(batches, peak):
    rows = [row for batch in batches for row in batch]
    seconds = sum(max(r[1] for r in batch) - min(r[0] for r in batch) for batch in batches)
    return dict(requests=len(rows), elapsed_s=seconds, total_decode_tok_per_s=len(rows) * TG / seconds,
                ttft_s=statistics.median(r[2] for r in rows), p95_ttft_s=percentile([r[2] for r in rows]),
                tpot_ms=statistics.mean(r[3] for r in rows), p95_latency_s=percentile([r[1] - r[0] for r in rows]),
                vram_peak_mib=peak)


def run_batch(port, prompts, level, sensor):
    stop = threading.Event()
    samples = []

    def monitor():
        while True:
            value = int(sensor.read_text()) / (1024 * 1024)
            if value <= 0:
                raise ValueError("invalid VRAM reading")
            samples.append(value)
            if stop.wait(0.05):
                return

    def complete(tokens):
        return request(port, "/completion", dict(prompt=tokens, n_predict=TG, temperature=0,
                       seed=1229, stream=True, ignore_eos=True, cache_prompt=False), stream=True)

    with concurrent.futures.ThreadPoolExecutor(max_workers=level + 1) as pool:
        future = pool.submit(monitor)
        try:
            rows = list(pool.map(complete, prompts))
        finally:
            stop.set()
            future.result()
    return rows, max(samples)


def inputs(port):
    text = " Each queue records the arrival time and the number of jobs completed on time." * 220
    ids = request(port, "/tokenize", {"content": text, "add_special": False})["tokens"]
    if len(ids) < PP:
        raise ValueError("insufficient input tokens")
    # Fixed headers in token space, generated before timing on each build.
    prompts = []
    for i in range(2 * BATCH):
        header = request(port, "/tokenize", {"content": f"{chr(65+i%26)} request {i}\n",
                                               "add_special": True})["tokens"]
        prompts.append((header + ids)[:PP])
    if len({tuple(p) for p in prompts}) != len(prompts):
        raise ValueError("non-unique prompts")
    return prompts


def stage(args, mode, previous):
    with tempfile.TemporaryDirectory() as directory:
        log = Path(directory) / "server.log"
        cmd = [args.server, "-m", args.model, *COMMON.split(), "-fa", mode, "--port", str(args.port)]
        with log.open("wb") as out:
            proc = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT)
            try:
                for _ in range(600):
                    if proc.poll() is not None:
                        raise ValueError("server stopped during startup")
                    try:
                        request(args.port, "/health")
                        break
                    except (OSError, http.client.HTTPException, ValueError):
                        time.sleep(0.5)
                else:
                    raise TimeoutError("server readiness")
                prompts = inputs(args.port)
                if previous is not None and previous != prompts:
                    raise ValueError("input IDs changed")
                batches = {key: [] for key in LEVELS}
                peaks = dict.fromkeys(LEVELS, 0.0)
                run_batch(args.port, prompts[:4], 4, args.vram_file)
                for i, order in enumerate((LEVELS, LEVELS[::-1])):
                    for key in order:
                        rows, peak = run_batch(args.port, prompts[i*BATCH:(i+1)*BATCH], int(key), args.vram_file)
                        batches[key].append(rows)
                        peaks[key] = max(peaks[key], peak)
                        print(json.dumps(dict(fa=mode, in_flight=int(key), batch=i+1,
                                              **summarize([rows], peak))), file=sys.stderr, flush=True)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
        proof = parse_log(log)
        if not proof["rocm_device_verified"] or (proof["n_slots"], proof["n_ctx_slot"]) != (4, 4096):
            raise ValueError("unverified ROCm offload or slot size")
        return {k: summarize(batches[k], peaks[k]) for k in LEVELS}, prompts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--server", default="llama-server")
    p.add_argument("--model", required=True)
    p.add_argument("--vram-file", type=Path, required=True, help="ROCm card mem_info_vram_used in bytes")
    p.add_argument("--port", type=int, required=True, help="unused private loopback port")
    args = p.parse_args()
    with closing(http.client.HTTPConnection("localhost", args.port, timeout=1)) as probe:
        try:
            probe.connect()
        except ConnectionRefusedError:
            pass
        else:
            p.error("port already in use")
    results, prompts = {}, None
    for mode in ("off", "on"):
        results[mode], prompts = stage(args, mode, prompts)
    print(json.dumps({"concurrency_1_2_4": results}, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
