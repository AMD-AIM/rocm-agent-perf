# Round 1 · Native agent work on one W7900D

**23 of 72 controlled attempts passed all checks.** Qwen4-35B-A3B with `Pi*` produced a valid delivery on each of the three exercises at least once. Only Qwen4 on S1 and MiniCPM5 on S3 provided matched successful client timings. There was no matched success on S2. A broken repair that finishes early earns no speedup.

[72 individual attempts](core_72runs.csv) · [480 measurements from separate experiments](ablation.csv) · [Original task materials](../../tasks/README.md) · [Leaderboard](../../LEADERBOARD.md)

## What was measured

The study ran on a single Radeon PRO W7900D, 49,136 MiB, 96 compute units, `gfx1100`, ROCm 7.2.4, HIP 7.2.53211. The HIP build of llama.cpp used commit `5b90097e94a23f164010a16d061eb2eb60646785`. Runs were serial. Clocks were not locked. About 10.6 hours elapsed from approval to final reconciliation, including setup, diagnostics and analysis. The 72 controlled client attempts occupied 3,044.40 seconds of that window. The wider collection included 248 non-smoke native attempts across conditions and 80 main frozen replays. Those counts overlap with the controlled cohort.

| Code | Main model, Q4_K_M | Model structure | Layer offload log |
|---|---|---|---|
| M3 | Qwen4-35B-A3B | 256 routed experts, 8 selected, plus a shared expert | 41/41 |
| M4 | MiniCPM5-15B-A2.5B | 160 routed experts, 16 selected | 29/29 |
| MG | GLM-4.7-Flash | 64 routed experts, 4 selected, 46 routed layers | 48/48 |
| M1 | Qwen3.8-27B | Dense feed-forward reference, 48 recurrent and 16 attention blocks | 66/66 |

The [model registry](../../catalogs/models.md) gives file revisions, sizes and digests. The layer count reported during offload includes backend-specific units. Some tensors, including the large Qwen4 embedding table, can still be mapped on the host.

- **Clients.** Pi Coding Agent 1.10.0 in JSON mode with 4 tools and DeepSeek Harness 0.2.3-alpha.4 in Headless mode with 23 tools. Each retained its own system messages, tool definitions and tool execution path. The controlled matrix disabled background titles and used the same filesystem limits for both clients. Earlier calibration attempts remain outside this matrix.
- **Serving.** Each attempt had a fresh, identically warmed server. One slot, 32,768 context, batch 2,048, ubatch 256, 8 prompt and generation threads, Flash Attention on, f16 keys and values, in-slot reuse, no RAM prompt backup, no disk backup, no speculative decoding. The chat route, temperature 0, top-p 1 and seed 1229 were fixed. The model template requested thinking off for S1/S2 and low for S3. The new benchmark defines different presets. There is no retrospective Stage 0 or Stage 1 score for these trials.
- **Protocol.** Four models × two clients × three exercises × three independent attempts. The order of the two clients alternated. Within a task the session continued across turns. A new CLI invocation on each user turn is part of the observed delay. All prompts were synthetic, local and in the original language. The timed interval includes client work, inference and tools. Loading, experimental resets and the separate 30-second observation period are excluded. Event times describe the command-line clients. Screen paint was not measured.
- **Scope.** 373 main requests, 0 auxiliary requests, 30 further attempts rejected at the budget boundary, 547,090 evaluated prompt tokens, 147,069 generated tokens and 2,197,766 reused prefix tokens. Reuse can count the same prefix repeatedly. Tool calls and model requests are different units. The 72 attempts contain 401 tool calls. No infrastructure failure or 720-second timeout is recorded in this cohort.

## Complete native matrix

All times below are seconds. Min, median and max refer to fully passing attempts. The range in the next column includes failures. The last column locates the row in the original aggregate table, counting its header as line 1. Each cell repeats the same exercise three times. The percentages describe that fixture only.

| Model | Task | Client | Passed | Pass min | Pass median | Pass max | All attempts range | Source line |
|---|---|---|---:|---:|---:|---:|---:|---:|
| M3 | S1 | `Pi*` | 3/3 (100.0%) | 10.282 | 10.303 | 10.580 | 10.282–10.580 | 2 |
| M3 | S1 | DSH | 3/3 (100.0%) | 13.981 | 14.103 | 14.243 | 13.981–14.243 | 3 |
| M3 | S2 | `Pi*` | 2/3 (66.7%) | 40.976 | 41.904 | 42.832 | 40.976–42.832 | 4 |
| M3 | S2 | DSH | 0/3 (0.0%) | — | — | — | 35.662–35.777 | 5 |
| M3 | S3 | `Pi*` | 3/3 (100.0%) | 52.649 | 52.768 | 53.056 | 52.649–53.056 | 6 |
| M3 | S3 | DSH | 0/3 (0.0%) | — | — | — | 65.904–66.462 | 7 |
| M4 | S1 | `Pi*` | 0/3 (0.0%) | — | — | — | 5.664–5.697 | 8 |
| M4 | S1 | DSH | 0/3 (0.0%) | — | — | — | 7.305–7.319 | 9 |
| M4 | S2 | `Pi*` | 0/3 (0.0%) | — | — | — | 14.792–17.385 | 10 |
| M4 | S2 | DSH | 0/3 (0.0%) | — | — | — | 16.143–21.625 | 11 |
| M4 | S3 | `Pi*` | 3/3 (100.0%) | 23.757 | 23.816 | 23.828 | 23.757–23.828 | 12 |
| M4 | S3 | DSH | 3/3 (100.0%) | 27.552 | 27.670 | 27.690 | 27.552–27.690 | 13 |
| MG | S1 | `Pi*` | 0/3 (0.0%) | — | — | — | 13.762–13.767 | 14 |
| MG | S1 | DSH | 0/3 (0.0%) | — | — | — | 25.953–25.980 | 15 |
| MG | S2 | `Pi*` | 0/3 (0.0%) | — | — | — | 26.639–26.739 | 16 |
| MG | S2 | DSH | 0/3 (0.0%) | — | — | — | 51.326–52.421 | 17 |
| MG | S3 | `Pi*` | 0/3 (0.0%) | — | — | — | 54.651–54.769 | 18 |
| MG | S3 | DSH | 3/3 (100.0%) | 41.490 | 41.559 | 41.610 | 41.490–41.610 | 19 |
| M1 | S1 | `Pi*` | 0/3 (0.0%) | — | — | — | 35.280–35.405 | 20 |
| M1 | S1 | DSH | 0/3 (0.0%) | — | — | — | 28.508–28.693 | 21 |
| M1 | S2 | `Pi*` | 0/3 (0.0%) | — | — | — | 70.402–70.643 | 22 |
| M1 | S2 | DSH | 0/3 (0.0%) | — | — | — | 118.297–118.667 | 23 |
| M1 | S3 | `Pi*` | 3/3 (100.0%) | 100.690 | 100.718 | 100.756 | 100.690–100.756 | 24 |
| M1 | S3 | DSH | 0/3 (0.0%) | — | — | — | 126.508–126.854 | 25 |

**Paired differences.** For each common successful repetition, subtract Pi client time from DSH client time and then take the median. Require at least two common successes. M3 S1 had three pairs and a median difference of +3.678 s. M4 S3 had three pairs and +3.842 s. Subtracting two independently calculated medians gives a different statistic.

### What limited delivery

**[S1 · policy revision](../../tasks/S1-policy-revision-strict/turn1.txt) (A), 6/24.** The assistant had to identify current values and paragraph references for eight components, resolve an exception and apply a correction in the same session. Each turn allowed 768 generated tokens and disallowed tool use. Both M3 clients passed all three attempts. M4 and M1 attempted tools in all 12 attempts. MG answered three turns but missed required values or citations in six attempts. For one M3 pair, the first input was 9,428 vs. 13,995 tokens, yet both evaluated only 41 and 79 new tokens on turns two and three. Tool declarations explained 4,325 of the 4,567 extra initial tokens. In the middle pair, DSH took 2.574 s more before request arrival and 2.202 s more in prompt processing, while its shorter generation saved 1.257 s.

**[S2 · retry handling](../../tasks/S2-event-queue-strict/prompt.txt) (B), 2/24.** The cap was 12 model requests, 1,536 generated tokens per request and 8,192 across the session. The assistant had to reproduce the defect, fix two implementation files, add a regression that failed on the old version, rerun tests and deliver a final response. Additional checks covered 56 sequences and 2,069 prefixes per fully tested patch. The complete operation history mattered.

- All three M3 Pi patches passed functional checks. One attempt used an out-of-scope directory, leaving two strict passes. DSH encountered patch-context issues and exhausted the request budget without the required regression.
- Both M4 and MG clients exhausted their request budgets without full delivery. High decode throughput alone did not resolve the tool loop. Across M3, M4 and MG, 123 of 196 follow-up requests actually evaluated at most 256 tokens.
- M1 Pi retained stale sequence state and passed only 33/56 additional checks. All three M1 DSH patches passed functional checks but attempted backups outside the workspace. The OS denied those writes. An attempted scope violation still failed the rubric.
- Across clients, the primary failure labels account for 15 incomplete deliveries at the request cap, three failed event-prefix checks and four failed scope checks. Several constraints can fail together. See the individual flags before assigning a cause.

**[S3 · schedule repair](../../tasks/S3-schedule-repair-strict/prompt.txt) (C), 15/24.** The single request allowed 4,096 generated tokens including reasoning. A valid response identified conflicts, proposed a feasible schedule and achieved both optimization objectives. M3 and M1 passed only on Pi, MG only on DSH, M4 on both. The nine failures exhausted generation without a complete answer. The structural check accepted one JSON fence. MG's three successful DSH answers used it. A bare-JSON consumer should treat those separately.

## Five findings from separate controls

The row numbers below refer to [ablation.csv](ablation.csv), including its header. The mechanism tests have their own repetitions and matching rules. Keep them separate from the 72 client trials.

1. **Real expert shapes and the GLM performance limit.** Six S2 traces, one per MoE/client combination, produced 71 requests with verified input and output. For MG, 1,678 nonempty downstream expert groups after tool returns had exactly 16 rows, split between 867 Q4_K and 811 Q6_K groups. For the measured Q4_K matrix, N=2,048 and K=1,536, a cold-weight pool gave 19.362 μs at M=16. The simplified lower bound was 2.048 μs, or 10.58% of measured time. Grouped execution prevents multiplying that time by the expert count. Between 2K and 32K history, attention explained 60.89 of the 61.23 additional device milliseconds in a seven-step window. See [matrix details](../kernel-microbench/w7900d-int4-and-moe-gemm-sol.md) and rows 343–356.
2. **Qwen4 sparse attention and MTP.** Two single-query traces first showed sparse compression at logical position 4,097, where physical KV width grew from 4,096 to 4,352. The selection retained 2,048–2,051 positions. In a different native S1 test, enabling the matched Q4_0 MTP head with a three-token proposal limit reduced Pi from 10.394 to 8.795 s and DSH from 14.340 to 12.908 s. Each client had two passing pairs. All 12 request pairs matched input, reuse, evaluated and generated counts, observable content and stop conditions. Frozen S2 accepted 3,588/4,068 draft tokens, 88.20%. Native S2 had no matched passing comparison in this test. See [Qwen4 controls](../engine-baselines/w7900d-moe-scaling-and-qwen4.md), rows 84–105 and 154–171.
3. **A background title can change the next call.** In a live default DSH session, a title ran first, delayed the main work by about 1.85 s and left 6,244 tokens reusable for the follow-up. A separate replay placed the captured title between two S2 main calls. With a single slot and no backup, reuse dropped from 6,227 to zero and the follow-up's first generation moved from 251.00 to 3,207.34 ms. Two slots without RAM backup restored 6,227 tokens and took 234.45 ms. One slot with 1,024 MiB RAM also restored 6,227 and took 297.33 ms. The new two-slot plus 4,096 MiB preset still needs its own end-to-end measurement. See [cache controls](../engine-baselines/w7900d-serving-and-cache.md), rows 14–18 and 36–45.
4. **Changing the microbatch can change the answer.** In 24 new native S3 sessions on the three MoEs, the only server change was `ubatch 256 → 128`. Passes fell from 8/12 to 0/12. All 24 inputs, outputs, stop conditions and scores agreed with the corresponding replay. At 128, eight hit the length limit and four schedules overlapped. A change in numerical path can affect subsequent generation, but these observations do not identify the first divergent operation. The effect applies to this build and fixture. Rows 74–79, 205–210 and 303–308.
5. **MiniCPM5 weighted reduction.** The stock matcher capped fusion at 15 experts. The 16-expert, single-weight FP32 graph has 32 nodes. The first experimental build changed rounding. Version 2 kept the full dependency checks and disabled multiply-add contraction only in the reduction translation unit. All 690,176 checked values matched the reference. The isolated width-256 path took 101.11 → 27.46 μs, while whole-model prefill and decode throughput rose 2.91% and 2.90%. In two successful native S3 pairs per client, Pi saved 0.720 s and DSH 0.763 s. The eight new native S2 attempts all failed. See the [Stage 2 study](../patches/minicpm5-16expert-fusion.md), rows 241–258. Experimental library SHA-256 `95c5983329b9d8ff3189ab9ece3ef25662c9a9892c87473bb6fb5c14e7bb2cee`.

## Reading and reproducing the tables

- `core_72runs.csv` contains 72 unique attempts. The original `core.csv` had 116 aggregate rows. The 24 `guarded` rows were selected by variant and joined to the recorded attempts by their explicit evidence IDs. Each group of three was checked against all 38 original fields with the published rounding. No per-run timing was inferred from a median. Original aggregate SHA-256 `4354e4b81bf2b4c9708a723514c2eed7e2fae5734d4fb5f9f7c935fac97f2b10`.
- Each row retains the old A/B/C code, the new fixture ID, the model code and name, the provider revisions, the main shard digests in order, the attempt ID and repetition. `passed` is the final gate. `output_pass_before_scope` is an intermediate check. `client_ms` includes attempts that failed, while `pass_ms` and `first_useful_ms` use NA on failures. `paired_pass` is repeated on both members of a successful pair. Count unique model/task/repetition keys. Entry rejects did not reach the model. `think_tok` is unknown throughout. VRAM is a sampled lower bound.
- `ablation.csv` preserves all 480 rows and 21 fields byte for byte. SHA-256 `2d10c4afafb05a7aba6b773eb93e761d48db29842b0fc4cc9150b7149cddc526`. It includes early controls, failures, frozen replays, individual kernels and other models. Filter by workload, build, evidence ID and both gates before interpreting a delta. A smaller time and a higher throughput have opposite signs. `n_inner` does not increase the count of independent experiments.
- To check the native table with Python, group by `source_core_line`, retain rows with `passed == "1"` for the time distribution and divide summed token counts by summed seconds for each serving rate. The following check runs from this directory and requires only the standard library.

```python
import csv
from collections import Counter, defaultdict
from statistics import median

with open("core_72runs.csv", encoding="utf-8", newline="") as stream:
    rows = list(csv.DictReader(stream))
assert len(rows) == len({r["evidence_id"] for r in rows}) == 72
assert Counter(r["source_core_line"] for r in rows) == {str(i): 3 for i in range(2, 26)}
assert sum(int(r["passed"]) for r in rows) == 23
assert sum(int(r["main_req"]) for r in rows) == 373
pairs = defaultdict(dict)
for r in rows:
    if r["passed"] == "1":
        pairs[r["model_id"], r["case_id"], r["rep"]][r["harness"]] = float(r["pass_ms"])
deltas = defaultdict(list)
for (model, case, rep), times in pairs.items():
    if set(times) == {"Pi", "DSH"}:
        deltas[model, case].append(times["DSH"] - times["Pi"])
assert {k: (len(v), round(median(v) / 1000, 3)) for k, v in deltas.items()} == {
    ("M3", "A"): (3, 3.678), ("M4", "C"): (3, 3.842)
}
```

### Cross-check of the native log format

Across the wider 248-attempt collection, the native log reader recovered all 1,327 initial cache counts using slot and task IDs. They agreed with the saved service counters. All 248 servers showed full device offload (260 model loads including the side heads). All 62 requests with draft proposals matched the individual acceptance counters. The automatic short-request rule alone missed eight auxiliary calls. After identifying roles from recorded client events, all 140 sessions with follow-up main calls matched the reference cache percentage. Always verify roles before pooling counts.

## Why the team uses a different suite

The strict tests exposed defects, but 16 of 24 client/model/task cells had no passing attempt. A failed patch can hide successful diagnosis, and an incomplete report can hide correct arithmetic. [The new exercises](../../tasks/README.md) score four independent checkpoints worth 25 points each. T1 measures reuse during a three-turn review, T2 checks actual edits and regression behavior, and T3 separates arithmetic from a written diagnosis. B1 remains a separate GPU exercise. These tasks let a reviewer see what was delivered even when the speed comparison is ineligible. Only a new paired submission can enter the main board.
