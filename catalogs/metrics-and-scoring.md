# Metrics and scoring

Compare Stage 0 `-fa off` with Stage 1 `-fa on` under the [fixed launch protocol](../AGENT_PLAYBOOK.md). Use the same GPU, build, GGUF, template, tools, client settings and resource limits. A complete one-pair pilot and a three-pair formal result belong in separate cohorts.

## Time and evidence

- Measure each user turn from submission to the completed answer and required actions on one monotonic clock. Sum the three T1 turns without human typing gaps. Include real waiting caused by background work. Record first feedback, first useful output and completion separately. Observe helpers for another 30 seconds outside the timer.
- TTFT starts at actual request dispatch and ends at the first nonempty model delta. Distinguish text, reasoning and tool events. Ignore headers, empty roles, heartbeats and spinners. `turn1_ttft_s` uses the first complete T1 request. Server prompt time alone cannot supply TTFT. Leave unobserved evidence pending.
- For T1, take the median of the first request waits on turns two and three in one attempt. For T2, time the first main request after the successful full test of the final code. Take each task's median over selected repeats and then the median of those two values for `median_turn2_plus_wait_s`. Client paint latency belongs in the observations.
- Collect peak device memory with the same sensor and sampling interval. Use bytes divided by 1,048,576 for MiB. Take the maximum across all formal attempts including loading and failures. Record OOM and its original configuration separately.

## Native counters

Associate slot and task IDs within a single process. Each verified auxiliary call stays in the request count and outside the main rates. A short request is a review hint. Confirm roles against client events. Pool counts before dividing.

| Quantity | Definition |
|---|---|
| Prefill tok/s | 1,000 × total evaluated prompt tokens / total prompt ms |
| Decode tok/s | 1,000 × Σ(n−1) / Σd for requests with n ≥ 2 generated tokens and generation time d in ms |
| TPOT ms | Σd / Σ(n−1) for those same requests. A single-token response adds neither time nor intervals |
| Follow-up cache % | 100 × Σcached / Σ(cached + evaluated) after the first main request of **each** session. Check the first cached count against total input minus evaluated tokens. Preserve unknowns |
| Service Total Decode tok/s | All output tokens divided by the sum of the two batch durations from first dispatch to last completion. Includes queueing, prefill and drain. Never sum per-request rates |

The [optional service run](../tools/run_concurrency_bench.py) uses pp2048 + tg256 at 1/2/4 concurrent requests, `-np 4 -c 16384` and both FA modes. Report median TTFT, mean TPOT, nearest-rank P95 TTFT and request latency (95th of 100), and peak MiB during the batches. Keep service results separate from the application table.

## Quality gate and common coverage

The three standard tasks each require all acceptance checks. A correct attempt scores 100. A genuine failure scores 0 and retains its repeat number. Interrupted measurement, missing device proof and unknown attribution require investigation before submission. Keep source evidence private. Specialty B1 uses live compilation, accuracy, boundary and speed checks. Historical S1–S3 retain their original binary rubric.

A task passes a stage when its median score reaches 60. Show the mean of the three task medians. A multiplier requires every task to have at least one matched success in a pilot or two in three formal repeats. For each task take the median wall time on the same passing repeat indices on both sides. Sum the task medians for each stage. Divide the off total by the on total. Pool rates and waits on those selected pairs. Without sufficient pairs, show individual successful observations and a standalone total only for a passing stage. Report no multiplier. Retain the package under **Below Quality Gate**.

For each harness and entry, collect models with qualified pairs. Intersect these sets across all participating entries in the same GPU, ROCm, engine and repeat group, including entries with failures. State the common set and k/4. For each positive metric display `exp(mean(log(x)))` over exactly that set. The geometric mean of off/on ratios equals the ratio of the two geometric means before rounding. An empty intersection gives NA. One model describes only itself. Keep all four detail rows.

## Objective score out of 100

Score every **FA on** attempt independently. A genuine failure contributes zero. For a success use

```text
35 + 25 × min(1, T_ref / T) + 37.5 × performance + 2.5 × U
```

- T is elapsed seconds for this task. The reference is independent of candidate timings.
- T1 and T2 use `min(1, W_ref / W)` for performance. W is the within-attempt wait defined above.
- T3 uses `min(1, D / D_ref)`. Effective delivery rate D is `min(1499, body_tokens − 1, Σ(n−1)) / Σdecode_seconds`. Include every main generation interval with n ≥ 2, including thinking and intermediate calls. Count the cleaned report once.
- U is 1 for verified progress visible before completion, direct receipt and no manual recovery. A confirmed batch-only display or manual refresh gives 0. Missing observation remains pending.

Average all three tasks equally across four models and the declared repeat count. The formal denominator is 36. A pilot uses 12 and remains provisional. The weights are **35 + 25 + 25 + 15** for correct work, completion efficiency, the two waiting measures and the combined report delivery plus interaction. Each waiting task contributes up to 12.5 overall, as does report delivery. Interaction contributes 2.5. A slower off run cannot raise the score. The common model set affects display only. A missing model or missing required scoring evidence leaves the score pending.

Freeze independent calibration after three direct FA-on service runs per model and task before admitting scored attempts. Use the same long document and fixed three-turn history with 256/128/128 output budgets. Use a separate repair scenario with six fixed requests and a final test return. Generate a single 1,500-token report on the CSV. Take medians of each chain's elapsed time and corresponding waits or effective generation rate. Retain the 12 time, eight wait and four report rate references with configuration and evidence. Never force a length on an application answer.

Human reviewers independently record UI polish, ecosystem recognition and interactive feel in `human_review.json`. Use integer stars 1–5 or pending. The board preserves earlier letter ratings. None of these ratings changes the score.
