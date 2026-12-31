# Execution playbook

Use this protocol for `standard-v1`. Keep the grader, fixtures, evidence collector and agent in separate trust domains. A model must never read the repository, other attempts, hidden checks or reference answers. Do not use a daily profile. Use a dedicated low-privilege account and an isolated filesystem with no external network, secrets or access to other workspaces. Permit only the designated model service.

## 1. Freeze inputs

- Verify `python3 tools/ci_verify.py` before copying any task. Pin the revision and `tasks/tasks.lock.json` digest for the entire comparison. [Tasks](tasks/README.md) defines the exact inputs.
- Use `rocminfo`, `amd-smi` and the device allocation to confirm one idle physical GPU, its architecture, available memory and ROCm version. Record the client and the HIP build revision. Check all GGUF files with `sha256sum` against [the registry](catalogs/models.md). Pass the first shard for a split model.
- Verify the HIP build of `llama-server` locally. Use a single pinned build for all clients and both stages. Confirm support for every flag. Hold templates, tool order, background settings, sampling, reasoning policy, temperature, seeds, budgets, timeouts, warm work and actual model routing constant. Disable external fallback on all calls.
- Perform a short practice run covering a real edit, test and tool return, a continued session and streaming. Retain evidence of the request destination. Do not count practice runs. Arrange independent service calibration before formal attempts.

## 2. Run one fresh process for each attempt

The following Bash function accepts the FA mode and a new private log destination. Set `MODEL` to the selected GGUF. Invoke one stage at a time. Use a new process after each task or repeat.

```bash
launch_benchmark_server() {
  llama-server -m "$MODEL" -dev ROCm0 -ngl 99 --jinja --lazy-mode auto \
    -c 32768 -np 1 -b 2048 -ub 512 --cache-ram 0 -ctk f16 -ctv f16 \
    -t 8 -tb 8 -lv 4 --log-timestamps -fa "$1" --log-file "$2"
}
# Stage 0
launch_benchmark_server off "$OFF_LOG"
# Stage 1, after completing the attempt and stopping its server
launch_benchmark_server on "$ON_LOG"
```

Record `-fa off` for Stage 0 and `-fa on` for Stage 1 in `server_flags`. Only the log destination may also differ. The model file is recorded by digest. Never submit its private path. Record a full off/512 OOM near 24K input on a 48 GB device before using `-ub 256` for both sides of that model. Set `ubatch_fallback` to `fa-off-512-oom` and document the failure in the summary. All harnesses must use the same choice. Failed settings earn no ratio.

Wait for health and verify the active model in the native client. Check the full log for `using device ROCm0`, X/X offload, one slot with 32,768 context, final FA state and device buffers. Inspect unexpected CPU placement. A layer count alone cannot prove kernel selection. Send the same short warm request before timing. Identify that request in the private ledger.

## 3. Connect the entry under test

Use the assigned private endpoint. A compatible client normally takes `<service>/v1` as its base. Use the full chat route only if the client expects it. Confirm the active model and each tool result by request ID. See the [individual client catalog](catalogs/harnesses.md). In WorkBuddy, use the isolated custom model, enable structured tool calls and verify the selected workspace. In CLI or IDE clients, capture the exact mode and session continuity. Never transfer observed UI behavior from another entry mode.

Alternate the order of the two configurations. Before each attempt, copy only the assigned `workspace/` to a new private directory outside this checkout. Give the client access only to that copy. Keep the question, grading commands and capture files under evaluator control. Archive the event sequence before grading. Reject unauthorized reads, writes, delegation or human repairs. Filesystem inspection after the run cannot establish the complete access history.

## 4. Deliver and grade

Run these commands from the evaluator checkout after the agent stops. `WORK` refers to the isolated workspace. `ANSWERS` is a trusted JSON array of three final response strings in chronological order. `ANSWER` is a trusted plain-text capture of a single final report. Neither capture is writable by the client.

```bash
python3 -B tasks/T1-spec-review-qa/grade.py "$WORK" --answers "$ANSWERS"
python3 -B tasks/T2-workspace-bugfix/grade.py "$WORK"
python3 -B tasks/T3-log-triage-brief/grade.py "$WORK" --answer "$ANSWER" --tokenizer "$TOKENIZER"
```

- T1 sends `prompts/turn1.txt` verbatim, including the entire handbook exactly once. Confirm the actual rendered input is at most 24,576 tokens with the full native schema. No tool calls, attachments, summaries or session switches. Retain the first answer before sending turn two and repeat for turn three. Validate the intact history separately. The grader also accepts an evaluator-created `answers.json` in the copy.
- T2 sends `prompts/turn1.txt` once. Observe the original failure, implementation edits, new tests, full rerun, test feedback and final summary. Use `python3 -B` to keep bytecode out of the workspace. The grader executes the submitted code in subprocesses. Run it inside a disposable OS sandbox without network or private data. A Python process flag alone provides no security boundary.
- T3 requires an observed CSV read. If the agent wrote `triage_report.md`, omit `--answer`. Count the delivered body once. Provide the matching local tokenizer JSON, with `tokenizers` or the `regex` fallback for the four byte-level BPE formats installed offline. No template or special tokens are added. A pending tokenizer check cannot earn a pass.

Record the actual submission and completion times, first nonempty deltas, cache evidence and peak device usage. Stop the task timer when the answer and requested actions are complete. Keep observing background work for 30 seconds. Preserve timeouts, scope violations, wrong answers and missing evidence as separate outcomes.

## 5. Prepare evidence

Copy [the template](submissions/_template/) to the assigned package directory. Preserve existing reviews. Give each attempt a dedicated sanitized native excerpt, such as `logs/stage0_T1_1.log`. Use the stage, task prefix and one-based repeat number. Include device, offload, slot initialization, final FA status and all measured requests in order. Retain `new prompt`, the first `cached n_tokens`, `prompt eval time` and `eval time` with slot and task IDs. Exclude only the verified warm request from the excerpt. Keep helpers in it and list their confirmed IDs in `aux_task_ids`. Unknown attribution requires review.

```bash
python3 tools/parse_llama_log.py --log "$EXCERPT" --aux-task-ids "$AUX_IDS" --client "$PRIVATE_COUNTERS"
python3 tools/metrics.py "$PACKAGE" > "$PRIVATE_REVIEW_FILE"
```

The optional client JSON supplies `turn1_ttft_s`, `followup_ttft_s` (two values), `post_test_wait_s`, `vram_peak_mib` and `runs_per_task` where observed. Omit unobserved keys. The log parser never infers a client time from prompt evaluation. Review the recomputed metrics before replacing only the package's `metrics.json`. Follow [the contribution checklist](CONTRIBUTING.md).

## 6. Optional service appendix

Run once per model on an idle host. The driver starts and stops both servers itself. Choose an unused private loopback port and the matching device's `mem_info_vram_used` sysfs file. Keep batch diagnostics in a private file.

```bash
python3 tools/run_concurrency_bench.py --server "$SERVER" --model "$MODEL" \
  --port "$BENCH_PORT" --vram-file "$VRAM_FILE" > "$RESULT" 2> "$BATCH_LOG"
```

Use `-np 4 -c 16384`, four 4,096-token slots, continuous batching, separate KV, disabled prompt reuse and context shift, fixed `-b 2048 -ub 512` and f16 K/V. Each FA mode runs one warm group, then two batches of 50 requests per level in forward and reverse order. Maintain 1, 2 or 4 requests in flight with distinct tokenized headers. Verify pp2048 + tg256 per request. Preserve failed batches and rerun the whole comparison if incomplete. Attach the optional `concurrency_1_2_4` object as shared hardware evidence. It never enters the client score.
