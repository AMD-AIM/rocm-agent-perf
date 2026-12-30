# rocm-agent-perf

End-to-end AI Agent Harness benchmarks, layered inference optimization playbooks, and GPU kernel foundations on **AMD ROCm**.

Compare how much time a user spends waiting for an AI agent to complete a task on a single AMD Radeon GPU. The benchmark records the quality of the delivered work alongside native ROCm engine counters. Reviewers can compare screen recordings independently.

## Quick Navigation

| Document / Directory | Audience | Purpose |
|---|---|---|
| [**`LEADERBOARD.md`**](LEADERBOARD.md) | **Decision Makers & Reviewers** | Master `Harness × Model` leaderboard (`Stage 0 → Stage 1` speedup), Top Overall & Domestic picks, and layer-by-layer ROCm optimization attribution tables. |
| [**`BENCHMARK_GUIDE.md`**](BENCHMARK_GUIDE.md) | **Human Contributors** | 5-minute overview of how teammates split work by Harness, align models & tasks, record screen videos, and fill subjective UX ratings. |
| [**`AGENT_PLAYBOOK.md`**](AGENT_PLAYBOOK.md) | **AI Coding Agents** | Comprehensive, step-by-step autonomous execution specification. Feed this file directly to your AI agent to run `Stage 0` & `Stage 1`, parse native `llama-server` logs, grade tasks, and package a valid submission. |
| [`catalogs/`](catalogs/) | All | Structured master lists: [Agent Harnesses](catalogs/harnesses.md) (`*` = Global), [MoE & Dense Models](catalogs/models.md), [Inference Backends](catalogs/backends.md) (`llama.cpp`, `vLLM`, `SGLang`), [Layered Optimizations](catalogs/optimizations.md), and [Metrics & Scoring](catalogs/metrics-and-scoring.md). |
| [`tasks/`](tasks/) | Evaluators & Agents | Flat, extensible task library organized by [`tasks/suites.json`](tasks/suites.json): universal shared suite (`standard-v1`: `T1–T3`), ROCm/HIP backend engineering suite (`rocm-backend-v1`: `B1`+), and high-constraint stress suite (`stress-v1`: `S1–S3`). |
| Engine studies | Performance engineers | See the [optimization catalog](catalogs/optimizations.md) for questions to investigate after a measured change in the end-to-end benchmark. |
| [`submissions/`](submissions/) | Contributors | Self-contained 4-segment packages `submissions/<harness>__<model>__<backend>__<gpu>/` (`metrics.json` + `human_review.json` + `summary.md` + sanitized `logs/` + `media/`). |
| [`tools/`](tools/) | Automation & CI | Zero-dependency Python 3 stdlib scripts: `parse_llama_log.py`, `build_leaderboard.py`, and `ci_verify.py`. |

## Core Methodology: Three ROCm Optimization Stages

Each pair uses the same physical GPU, client, main GGUF shards, quantization, task and per-slot context. Both presets are explicit benchmark configurations. Check all logs against the pinned build.

1. **`Stage 0` — Initial Out-of-Box Speed (Naive ROCm Baseline)**
   Use `-ngl 99 -dev ROCm0 -c 32768 -np 1 -fa off -b 512 -ub 128 --cache-ram 0 --lazy-mode auto -lv 4 --log-timestamps` with no draft. Keep the same native tools and background settings across stages.
2. **`Stage 1` — Preliminary Optimized Speed (Zero-Code Serving, Cache & Model Tuning)**
   Use `-c 65536 -np 2 -fa on -b 2048 -ub 512 --cache-ram 4096`, keeping 32K per slot and `--lazy-mode auto -lv 4 --log-timestamps`. Only add a verified, matching MTP head where the shared plan calls for it. Each result describes the whole preset.
3. **`Stage 2` — Deep Kernel & Graph Optimization (`ggml` / HIP Source Level)**
   Targeted backend patches verified for numerical equivalence (perplexity + greedy token match), such as extending `ggml-cuda/fusion.cu` for 16-expert MoE weighted reduction, tuning small-`M` quantized GEMM dispatch, and aligning homogeneous quantized KV cache kernels.

## Collaboration Workflow (Split by Harness, Aligned on Models & Tasks)

```bash
# 1. Pick your assigned Agent Harness from catalogs/harnesses.md
#    and use the shared models (catalogs/models.md) + shared standard-v1 tasks (tasks/suites.json).

# 2. Point your AI coding agent at AGENT_PLAYBOOK.md to execute Stage 0 & Stage 1,
#    parse native server logs, and create submissions/<harness>__<model>__<backend>__<gpu>/.

# 3. Watch your Stage 0 vs. Stage 1 screen recording and fill in
#    submissions/<harness>__<model>__<backend>__<gpu>/human_review.json.

# 4. Verify the package, preview the board and check its consistency.
python3 tools/ci_verify.py
python3 tools/build_leaderboard.py
python3 tools/build_leaderboard.py --check
```

Model weights, runtime virtual environments, and raw screen-recording videos remain on the test host and are never committed to Git. See [CONTRIBUTING.md](CONTRIBUTING.md).

Submit only your four-part folder. A maintainer regenerates the shared board after merging packages. A completed suite with any task below 60 in either stage goes under **Below Quality Gate**. Keep missing evidence pending. The ranked suite is `standard-v1`. GPU engineering and historical stress results remain separate.
