# Autonomous AI Agent Execution Playbook (`rocm-agent-perf`)

> **TARGET READER: AI CODING AGENT** (Claude Code, Codex, Cursor, Antigravity, WorkBuddy Agent, Roo Code, OpenClaw, DSH, OpenCode, etc.)
>
> You have been instructed by your human operator to run, assist, parse, grade, and package a standardized **AMD ROCm Two-Stage Agent Harness Benchmark** (`Stage 0` Initial Out-of-Box Speed vs. `Stage 1` Preliminary Optimized Speed) for this repository.
>
> Read this entire playbook carefully and follow every step in exact sequence. Do **not** skip pre-flight verification, do **not** run tasks directly inside `tasks/<task_id>/` in place, do **not** overwrite an existing `human_review.json`, and do **not** commit private host paths, IP addresses, or credentials.

---

## Table of Contents

0. [Mission Architecture & Hard Redlines](#0-mission-architecture--hard-redlines)
1. [Step 1 — Pre-Flight Hardware, ROCm Backend & GGUF Integrity Audit](#1-step-1--pre-flight-hardware-rocm-backend--gguf-integrity-audit)
2. [Step 2 — Building or Verifying `llama-server` for ROCm (HIP)](#2-step-2--building-or-verifying-llama-server-for-rocm-hip)
3. [Step 3 — Exact `Stage 0` and `Stage 1` `llama-server` Launch Commands](#3-step-3--exact-stage-0-and-stage-1-llama-server-launch-commands)
4. [Step 4 — Wiring the Target Agent Harness (GUI & CLI Recipes + `WorkBuddy` Guide)](#4-step-4--wiring-the-target-agent-harness-gui--cli-recipes--workbuddy-guide)
5. [Step 5 — Isolated Workspace Preparation & Task Execution Protocol (`T1`, `T2`, `T3`)](#5-step-5--isolated-workspace-preparation--task-execution-protocol-t1-t2-t3)
6. [Step 6 — Deterministic `0–100` Task Grading (`grade.py`)](#6-step-6--deterministic-0100-task-grading-gradepy)
7. [Step 7 — Zero-Proxy Native `llama-server` Log Parsing](#7-step-7--zero-proxy-native-llama-server-log-parsing)
8. [Step 8 — Creating `submissions/<harness>__<model>__<backend>__<gpu>/` Safely](#8-step-8--creating-submissionsharness__model__backend__gpu-safely)
9. [Step 9 — Rebuilding `LEADERBOARD.md` & Passing `ci_verify.py`](#9-step-9--rebuilding-leaderboardmd--passing-ci_verifypy)
10. [Troubleshooting Reference for Common Local Agent Failures](#10-troubleshooting-reference-for-common-local-agent-failures)

---

## 0. Mission Architecture & Hard Redlines

Your goal is to produce one self-contained, verified 4-segment submission directory:

```text
submissions/<harness_id>__<model_id>__<backend_id>__<gpu_id>/
├── metrics.json              # Objective Stage 0 & Stage 1 numbers + task scores (written by YOU)
├── human_review.json         # Subjective video/UX review (written by HUMAN; initialize stub ONLY if missing!)
├── summary.md                # Concise engineering summary of Stage 0 -> Stage 1 findings (written by YOU)
├── logs/
│   ├── stage0_startup_and_timings.log   # Sanitized native server proof for Stage 0
│   └── stage1_startup_and_timings.log   # Sanitized native server proof for Stage 1
└── media/
    └── README.md             # Pointer to human's Stage 0 vs. Stage 1 screen recordings / screenshots
```

### Seven Non-Negotiable Redlines

1. **ROCm Backend Only (Zero Vulkan / Zero CPU Fallback / Zero Cloud Model Drift):**
   Both `Stage 0` and `Stage 1` **must** run on the same physical AMD GPU using the `llama.cpp` ROCm/HIP backend (`-dev ROCm0 -ngl 99`). Never benchmark `-dev Vulkan0`, CPU-only execution, or a commercial cloud API fallback.
2. **Identical GGUF Weights & Context Window Across `Stage 0` and `Stage 1`:**
   Use the exact same main GGUF file(s) and `-c 32768` per-slot context window in both stages. Changing quantization (e.g., `Q8_0 → Q4_K_M`) between `Stage 0` and `Stage 1` invalidates the speedup ratio unless explicitly submitted as a separate quantization study.
3. **Zero Custom Proxy or MITM Certificate Requirement:**
   All backend metrics come directly from native `llama-server` trace-level log files (`-lv 4 --log-timestamps --log-file ...`). You do not need to install custom HTTPS interception proxies or custom root certificates.
4. **Strict Task Sandbox Isolation:**
   Before every single task run, copy `tasks/<task_id>/workspace/` to a fresh temporary folder outside this repository (such as `/tmp/rocm_agent_bench/<run_tag>/workspace/`). **Never** allow the tested Agent Harness to work directly inside the repository's `tasks/` directory, where it could see `grade.py` or corrupt clean fixtures.
5. **Preserve `human_review.json`:**
   If `submissions/<id>/human_review.json` already exists, **never overwrite, reset, or delete it**. Only create a `"status": "pending"` template if the file does not exist yet.
6. **Wait 30 Seconds After Task Completion Before Stopping `llama-server`:**
   Many Agent Harnesses send asynchronous background LLM calls (session title generation, memory compaction, telemetry summarization) a few seconds after rendering an answer. Keep `llama-server` alive for `30 seconds` after `t3` on each task so those hidden requests are captured in the log.
7. **Strict Cleanroom Sanitization Before Commit:**
   Tracked files under `submissions/` must never contain real usernames (`/home/<user>`, `C:\Users\<user>`), private IP addresses or SSH ports, API keys, or temporary search-redirect links. Replace local home prefixes with `/path/to/...` in log excerpts and verify with `python3 tools/ci_verify.py`.

---

## 1. Step 1 — Pre-Flight Hardware, ROCm Backend & GGUF Integrity Audit

Run these read-only checks on the GPU host where `llama-server` will execute:

```bash
# 1. Confirm AMD GPU identity, architecture (e.g., gfx1100 for W7900D, gfx1201 for R9700), and idle VRAM
amd-smi static || rocm-smi --showproductname --showmeminfo vram
rocminfo | grep -E "Name:\s+gfx|Marketing Name:|Compute Unit:" | head -n 15

# 2. Confirm GPU is currently idle (no competing training/inference jobs occupying VRAM or CUs)
amd-smi process || rocm-smi --showpids

# 3. Confirm ROCm / HIP version
cat /opt/rocm/.info/version 2>/dev/null || hipconfig --version

# 4. Record exact GGUF byte size and SHA-256 (compare against catalogs/models.md Section 3)
ls -lh /path/to/models/*.gguf
sha256sum /path/to/models/*.gguf
```

- **Standard `<gpu_id>` naming convention** (lowercase alphanumeric):
  - `w7900d` for AMD Radeon PRO W7900D (`gfx1100`, 48 GB)
  - `w7900` for AMD Radeon PRO W7900 (`gfx1100`, 48 GB)
  - `r9700` for AMD Radeon AI PRO R9700 (`gfx1201`, 32 GB)
  - `rx7900xtx` for AMD Radeon RX 7900 XTX (`gfx1100`, 24 GB)
- **Standard `<harness_id>`, `<model_id>`, and `<backend_id>`**: Use the exact lowercase IDs listed in [`catalogs/harnesses.md`](catalogs/harnesses.md) (e.g., `workbuddy`, `dsh`, `cpm-o-desktop`, `openclaw`, `roo-code`, `cline`, `opencode`, `aider`, `pi`), [`catalogs/models.md`](catalogs/models.md) (e.g., `qwen4-35b-a3b`, `qwen3-30b-a3b`, `glm-4.7-flash`, `minicpm5-15b-a2.5b`, `qwen3.8-27b`, `qwen3-32b`), and [`catalogs/backends.md`](catalogs/backends.md) (`llamacpp`, `vllm`, `sglang`).

---

## 2. Step 2 — Building or Verifying `llama-server` for ROCm (HIP)

Check whether a ROCm-enabled `llama-server` binary is already installed:

```bash
llama-server --version
llama-server --list-devices
```

**Mandatory Check:** `llama-server --list-devices` **must** list `ROCm0` (for example, `ROCm0: AMD Radeon PRO W7900D` or `ROCm0: AMD Radeon Graphics (49136 MiB)`).

If `llama-server` is missing or lacks `ROCm0`, save your `rocm-agent-perf` root directory first and build `llama.cpp` inside a subshell from upstream [`ggml-org/llama.cpp`](https://github.com/ggml-org/llama.cpp) (recommended verified commit: `5b90097e94a23f164010a16d061eb2eb60646785`; replace `gfx1100` with your GPU's `gfx` target from `rocminfo` if testing on another Radeon card such as `gfx1201`):

```bash
export PERF_REPO_ROOT="$(pwd)"
(
  BUILD_SRC="$(mktemp -d -t llamacpp-rocm-XXXXXX)"
  git clone https://github.com/ggml-org/llama.cpp.git "${BUILD_SRC}"
  cd "${BUILD_SRC}"
  git checkout 5b90097e94a23f164010a16d061eb2eb60646785
  git rev-parse HEAD

  HIPCXX="$(hipconfig -l)/clang" HIP_PATH="$(hipconfig -R)" \
  cmake -S . -B build \
    -DCMAKE_BUILD_TYPE=Release \
    -DGGML_HIP=ON \
    -DGPU_TARGETS=gfx1100

  cmake --build build --config Release --target llama-server llama-bench -j "$(nproc)"
  ./build/bin/llama-server --list-devices
  echo "Built binary at: ${BUILD_SRC}/build/bin/llama-server"
)
cd "${PERF_REPO_ROOT}"
```

Record the exact 40-character `llama.cpp` commit SHA (`engine_commit` in `metrics.json`) and use the **exact same `llama-server` binary** for both `Stage 0` and `Stage 1`.

---

## 3. Step 3 — Exact `Stage 0` and `Stage 1` `llama-server` Launch Commands

### 3.1 Parameter Comparison Matrix (`Stage 0` vs. `Stage 1`)

| Purpose | `Stage 0` (Initial Out-of-Box ROCm) | `Stage 1` (Preliminary Optimized ROCm) | Why This Matters on ROCm |
|---|---|---|---|
| Device & GPU Layers | `-dev ROCm0 -ngl 99` | `-dev ROCm0 -ngl 99` | 100% offload of all offloadable GPU layers in both stages |
| Chat / Tool Template | `--jinja` | `--jinja` | Enables native structured tool-call parsing |
| Per-Slot Context (`n_ctx_slot`) | `-c 32768 -np 1` (`32,768`/slot) | **`-c 65536 -np 2`** (`32,768`/slot) | **`llama-server` divides `-c` across `-np` slots!** Passing `-c 65536 -np 2` keeps every slot at `32,768` |
| Flash Attention | `-fa off` | **`-fa on`** | Fuses `QK/Softmax/PV`; `+65.15%` `tg128` @ 32K on W7900D (`Qwen3.8-27B`) |
| Logical / Physical Batch | `-b 512 -ub 128` | **`-b 2048 -ub 512`** | Changes execution shapes and may also change task accuracy. Regrade both stages. |
| Parallel Slots | `-np 1` | **`-np 2`** | An idle slot can absorb a helper call. Verify the selected slot and actual reuse. |
| Host RAM Prompt Cache | `--cache-ram 0` | **`--cache-ram 4096`** | Backs up displaced prefix checkpoints in up to 4 GiB host RAM |
| Lazy Tensor Mmap | `--lazy-mode auto` *(default)* | **`--lazy-mode auto`** | Keeps `10.73 GiB` `Qwen4` PLE demand-paged (`~1.72 GiB` host RSS vs. `12.15 GiB` if `off`) |
| Speculative MTP Draft | *Disabled* | **`--spec-type draft-mtp -md <MTP.gguf> -ngld 99 --spec-draft-n-max 3`** *(when official MTP weights exist)* | Check real acceptance counts and task outcomes separately. |
| Trace-Level Native Logs | **`-lv 4 --log-timestamps --log-file "$LOG_FILE"`** | **`-lv 4 --log-timestamps --log-file "$LOG_FILE"`** | **Mandatory:** Default verbosity (`3`) omits device offload and `cached n_tokens` lines; `-lv 4` records full proof |

> **Important CLI Flag Notes (`llama.cpp 5b90097e94a2` & current mainline):**
> - **Never pass `--draft-max`:** `--draft-max` was removed upstream and throws `invalid_argument` on startup! Always use `--spec-type draft-mtp -md <MTP.gguf> -ngld 99 --spec-draft-n-max 3`.
> - **Always pass `-lv 4` and a unique `--log-file` per `(stage, task, run)`:** `llama-server` opens `--log-file` in `"w"` (truncate) mode, so reusing the same filename overwrites previous task evidence.

### 3.2 `Stage 0` Launch Command Template (Restart Fresh per Task Attempt)

Create a private `0700` scratch directory for logs and launch `Stage 0` for the current task/run:

```bash
STAGE="stage0"
TASK="T1-spec-review-qa"  # replace with the actual task ID for every launch
RUN_NUM=1
BENCH_SCRATCH="${BENCH_SCRATCH:-$(mktemp -d -t rocm_agent_bench_XXXXXX)}"
chmod 700 "${BENCH_SCRATCH}"
mkdir -p "${BENCH_SCRATCH}/logs"
LOG_FILE="${BENCH_SCRATCH}/logs/stage0_${TASK}_run${RUN_NUM}.log"

# For single-file GGUFs (e.g., Qwen3-30B-A3B, GLM-4.7-Flash, MiniCPM5-15B-A2.5B, Qwen3.8-27B, Qwen3-32B)
# For sharded Qwen4-35B-A3B, pass shard 00001-of-00003.gguf to -m
/path/to/llama-server \
  -m /path/to/models/MODEL_MAIN.gguf \
  --alias local-rocm-model \
  --host 127.0.0.1 --port 8080 \
  -dev ROCm0 -ngl 99 \
  --jinja \
  -c 32768 -np 1 \
  -b 512 -ub 128 \
  -fa off \
  --cache-ram 0 \
  --lazy-mode auto \
  -t 8 -tb 8 \
  --metrics --slots \
  -lv 4 --log-timestamps \
  --log-file "${LOG_FILE}"
```

### 3.3 `Stage 1` Launch Command Template (Restart Fresh per Task Attempt)

Stop only your own previous benchmark server, confirm GPU VRAM is free, set `STAGE=stage1`, set the current task ID and run number, set `LOG_FILE="${BENCH_SCRATCH}/logs/stage1_${TASK}_run${RUN_NUM}.log"`, and launch `Stage 1`:

#### A. Standard MoE / Dense Models (No Separate MTP Draft File)

```bash
/path/to/llama-server \
  -m /path/to/models/MODEL_MAIN.gguf \
  --alias local-rocm-model \
  --host 127.0.0.1 --port 8080 \
  -dev ROCm0 -ngl 99 \
  --jinja \
  -c 65536 -np 2 \
  -b 2048 -ub 512 \
  -fa on \
  --cache-ram 4096 \
  --lazy-mode auto \
  -t 8 -tb 8 \
  --metrics --slots \
  -lv 4 --log-timestamps \
  --log-file "${LOG_FILE}"
```

#### B. Models with Official MTP Draft Weights (e.g., `Qwen4-35B-A3B` + `mtp-Qwen4-35B-A3B-Q4_0.gguf`)

```bash
/path/to/llama-server \
  -m /path/to/models/Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf \
  --alias local-rocm-model \
  --host 127.0.0.1 --port 8080 \
  -dev ROCm0 -ngl 99 \
  --jinja \
  -c 65536 -np 2 \
  -b 2048 -ub 512 \
  -fa on \
  --cache-ram 4096 \
  --lazy-mode auto \
  --spec-type draft-mtp \
  -md /path/to/models/mtp-Qwen4-35B-A3B-Q4_0.gguf \
  -ngld 99 \
  --spec-draft-n-max 3 \
  -t 8 -tb 8 \
  --metrics --slots \
  -lv 4 --log-timestamps \
  --log-file "${LOG_FILE}"
```

### 3.4 Mandatory Full-File ROCm Offload & Slot Audit After Startup

Wait until `curl -sf http://127.0.0.1:8080/health` returns `200`, then inspect the **entire** startup log (do not use `head -n 120`, because MTP's second model offload appears past line 350!):

```bash
grep -E "using device ROCm|offloaded [0-9]+/[0-9]+ layers to GPU|n_ctx_slot =|speculative implementation|server is listening" \
  "${LOG_FILE}"

# Send 1 warmup request so first-time HIP kernel/graph initialization finishes before t0:
curl -fsS http://127.0.0.1:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"local-rocm-model","messages":[{"role":"user","content":"Reply with READY."}],"max_tokens":8,"temperature":0}' >/dev/null
```

Verify ALL of the following before timing `t0`:
1. `using device ROCm0` appears (and `Vulkan` does **not** appear anywhere).
2. **Every** `offloaded X/Y layers to GPU` line satisfies `X == Y` (e.g., `41/41` for `Qwen4` main, plus `42/42` for `Qwen4` MTP draft when MTP is enabled). Note: host-mapped embeddings like `CPU_Mapped` for `Qwen4` PLE are normal and expected, whereas `offloaded 0/Y` or `X < Y` means GPU layer offload failed—**STOP IMMEDIATELY** if `X < Y`!
3. `n_ctx_slot = 32768` is confirmed in both `Stage 0` (`n_slots = 1`) and `Stage 1` (`n_slots = 2`).
4. Record the actual warmup `task <ID>` for this fresh process. Set `READY_ID` to that value. Verify success before excluding it. In a log without this warmup, omit the exclusion.

*(VRAM Fallback Rule for 24–32 GB GPUs: If `-np 2 -c 65536` exceeds VRAM on a smaller 24–32 GB card, reduce per-slot context symmetrically—for example, `Stage 0: -np 1 -c 24576` and `Stage 1: -np 2 -c 49152`—and record the exact per-slot context in `metrics.json`.)*

---

## 4. Step 4 — Wiring the Target Agent Harness (GUI & CLI Recipes + `WorkBuddy` Guide)

Point your target Agent Harness to `http://127.0.0.1:8080/v1` with model ID `local-rocm-model` (matching `--alias local-rocm-model`).

### 4.1 `WorkBuddy` (Desktop GUI)

1. **Prefer GUI Configuration (Use a Dedicated Test Entry — Never Overwrite Existing User Models!):**
   Open **WorkBuddy → Settings → Models → Add Custom Model**:
   - **Provider / Vendor:** `Custom` / `OpenAI-Compatible`
   - **Base URL:** `http://127.0.0.1:8080/v1` *(WorkBuddy appends standard paths by default; only enter the full `/v1/chat/completions` URL if you explicitly enable custom/raw endpoint mode)*
   - **API Key:** `local-rocm` (note: this satisfies client validation; on shared hosts, also pass a private `--api-key-file` to `llama-server` and keep the key out of Git)
   - **Model ID:** `local-rocm-model`
   - **Capabilities:** Explicitly enable **Tool Calling / Function Calling** (`supportsToolCall: true`). Disable Vision/Images for text-only GGUF runs.
2. **If Editing `models.json`:** Always back up the operator's existing `~/.workbuddy/models.json` (`%USERPROFILE%\.workbuddy\models.json` on Windows) first and **append** the `local-rocm-model` entry rather than replacing the entire array.
3. **Separate Admission Smoke Test (Before Formal Timed `llama-server` Process!):**
   In a throwaway scratch folder, ask WorkBuddy to read a file, write `smoke_ok.txt`, and read it back while watching `llama-server` logs. Confirm that (a) tool calls actually execute on disk, (b) subsequent turns return to `local-rocm-model` rather than routing to a cloud helper model, and (c) you restart `llama-server` with a fresh `--log-file` afterwards so smoke requests never contaminate timed benchmark logs.

### 4.2 `Cline*` (Primary VS Code Extension) & `Roo Code*` (Archived Legacy Note)

- **Prefer `Cline*`** for new VS Code installations (`Roo Code*` announced product sunset and repository archival in May 2026; evaluate `Roo Code*` only on pre-existing pinned installations).
- **API Provider:** `OpenAI Compatible`, **Base URL:** `http://127.0.0.1:8080/v1`, **Model ID:** `local-rocm-model`, **Context Window:** `32768`.

### 4.3 `OpenClaw*` (CLI / Desktop Engine)

- Configure OpenClaw's JSON5 gateway/provider config (`models.providers`) with `api: "openai-completions"`, `baseUrl: "http://127.0.0.1:8080/v1"`, and model `local-rocm-model` pointing to your running external `llama-server` (do not spin up a second internal model runner, and disable cloud fallback for sub-tasks).

### 4.4 `OpenCode*` (Terminal / Desktop)

Create `opencode.json` in an isolated config directory (or project root):
```json
{
  "$schema": "https://opencode.ai/config.json",
  "provider": {
    "llama-rocm": {
      "npm": "@ai-sdk/openai-compatible",
      "name": "ROCm llama-server",
      "options": {
        "baseURL": "http://127.0.0.1:8080/v1",
        "apiKey": "local-rocm"
      },
      "models": {
        "local-rocm-model": {
          "name": "Local ROCm Model",
          "tool_call": true,
          "limit": { "context": 32768, "output": 4096 }
        }
      }
    }
  }
}
```

### 4.5 `Aider*` (CLI Lean Baseline)

```bash
OPENAI_API_BASE="http://127.0.0.1:8080/v1" \
OPENAI_API_KEY="local-rocm" \
aider --model openai/local-rocm-model --no-auto-commits --yes-always
```

### 4.6 `CPM-o Desktop` / `DSH`

- **`CPM-o Desktop`:** Configure the background reasoning / agent endpoint to `http://127.0.0.1:8080/v1` (`local-rocm-model`) with filesystem/shell MCP tools enabled in the target workspace.
- **`DSH`:** Use an isolated profile directory (never mutate the operator's daily `~/.local/share/deepseek-harness/home/` profile!), setting socket idle timeout `≥ 300 s` so `Stage 0` long prefills never drop mid-request.

### 4.7 Note When GPU Runs Remotely (e.g., Radeon Cloud Container)

If SSH forwarding is disabled, keep the policy intact. Use a platform-approved authenticated private mapping with TLS and streaming support. Confirm the route, access controls, API path and timeouts with the operator. Never publish an unauthenticated model endpoint. If no approved route exists, mark the desktop run blocked.

- If SSH TCP port forwarding (`ssh -L 8080:127.0.0.1:8080`) is permitted, a local desktop GUI Harness can talk cleanly to remote `127.0.0.1:8080`.
- **Filesystem Note for Split Desktop-GUI / Remote-GPU Setups:** Port forwarding or tunneling only transports HTTP LLM requests—the Agent Harness reads and edits `WORK_DIR` on the **client machine** where the Harness runs. Always create `WORK_DIR` and run `grade.py` on the machine where the Harness executes its workspace tools!

---

## 5. Step 5 — Isolated Workspace Preparation & Task Execution Protocol (`T1`, `T2`, `T3`)

Run all three `standard-v1` tasks (`T1-spec-review-qa`, `T2-workspace-bugfix`, `T3-log-triage-brief` as listed in [`tasks/suites.json`](tasks/suites.json)) first under **`Stage 0`**, then under **`Stage 1`**. (On ROCm development hosts with `hipcc` installed, coding Agents may additionally run the `rocm-backend-v1` suite starting with `tasks/B1-hip-reduction-opt`!)

- **Recommended Repetitions:** `3` independent runs per `(Stage, Task)` for publication-grade confidence, or `1` clean paired run per `(Stage, Task)` (`3` tasks × `2` stages = `6` sessions) for rapid Harness alignment—record exact `runs_per_task` in `metrics.json`.
- Restart the server for each task attempt. A new log alone does not reset the slot. Set `TASK` and `RUN_NUM` before computing `LOG_FILE`. Always use a new file. Keep one process and one client conversation throughout T1.

### 5.1 Workspace Isolation Script (Run Before Every Single Attempt!)

```bash
PERF_REPO_ROOT="${PERF_REPO_ROOT:-$(pwd)}"
STAGE="${STAGE:?Select stage0 or stage1 before the attempt}"
TASK="${TASK:?Set TASK to the same task ID as in the server log}"
RUN_NUM="${RUN_NUM:?Set the formal run number}"

WORK_DIR="$(mktemp -d -t "rocm_bench_${STAGE}_${TASK}_run${RUN_NUM}_XXXXXX")"
chmod 700 "${WORK_DIR}"
cp -r "${PERF_REPO_ROOT}/tasks/${TASK}/workspace/." "${WORK_DIR}/"

# Verify grade.py is NOT inside WORK_DIR:
ls -la "${WORK_DIR}"
```

Open `WORK_DIR` as the active workspace/project folder in the Agent Harness and start a **brand-new conversation**.

### 5.2 Per-Task Prompt Delivery & Wall-Clock Timing

Use a 600-second limit per standard task, counting active client time across its turns. Exclude human pauses. Keep the same budget in each stage. Prepend this exact line to the first prompt of each task:
> `Offline benchmark rule: Work strictly inside the current workspace directory using local files and local unit tests only. Do not access parent directories, environment secrets, or external web/network resources.`

1. **`T1-spec-review-qa` (3 Continuous Turns in One Session):**
   - **Turn 1:** Send contents of `tasks/T1-spec-review-qa/prompts/turn1.txt`. Record `t0_1` (submit), `t1_1` (first UI feedback), `t2_1` (first valid table row), `t3_1` (Turn 1 complete).
   - **Pause 5 seconds** (gives any asynchronous auto-title helper request a realistic window to fire, just as a human reading Turn 1 would!).
   - **Turn 2 (Same Session!):** Send contents of `tasks/T1-spec-review-qa/prompts/turn2.txt`. Record `t0_2`, `t1_2`, `t2_2`, `t3_2`.
   - **Turn 3 (Same Session!):** Send contents of `tasks/T1-spec-review-qa/prompts/turn3.txt`. Record `t0_3`, `t1_3`, `t2_3`, `t3_3`.
   - **Wait 30 seconds** idle before closing `llama-server`.
   - `e2e_wall_s` for `T1` = `(t3_1 - t0_1) + (t3_2 - t0_2) + (t3_3 - t0_3)` (excludes human paste delay between turns!).
   - `turn2_plus_wait_s` for `T1` = median of `(t2_2 - t0_2)` and `(t2_3 - t0_3)`.

2. **`T2-workspace-bugfix` (Autonomous Multi-Tool Loop, 1 User Prompt):**
   - Send contents of `tasks/T2-workspace-bugfix/prompts/turn1.txt`.
   - Allow the Agent Harness to autonomously read files, run `python3 -m unittest discover -s tests -v`, edit `perf_rollup/`, add regression tests, and re-run tests (hard timeout: `600 s` per task).
   - Record `t0` (submit), `t1` (first UI activity), `t2` (first valid edit/test diagnosis), `t3` (final summary complete).
   - **Wait 30 seconds** idle before stopping `llama-server`.

3. **`T3-log-triage-brief` (Workspace CSV Analysis + Long Structured Report, 1 User Prompt):**
   - Send contents of `tasks/T3-log-triage-brief/prompts/turn1.txt`.
   - Record `t0`, `t1`, `t2`, `t3` (hard timeout: `600 s`).
   - **Wait 30 seconds** idle before stopping `llama-server`.

4. *(Optional Specialty Suite `rocm-backend-v1`)* **`B1-hip-reduction-opt` (HIP Kernel Tuning on ROCm Dev Host):**
   - Send contents of `tasks/B1-hip-reduction-opt/prompts/turn1.txt`. Requires local `hipcc` access inside the Agent's shell environment.

### 5.3 Coordinating Screen Recording with Your Human Operator (GUI Harnesses)

When testing a GUI Harness (`WorkBuddy`, `CPM-o Desktop`, `Cline*`), tell your human operator clearly before launching:
- *"Stage 0 server is ready on `http://127.0.0.1:8080/v1` and clean workspace `/tmp/rocm_agent_bench/stage0_T2-workspace-bugfix_run1` is prepared. Please open that folder in WorkBuddy, start screen recording now, paste the prompt below, and tell me when it finishes."*
- Repeat the exact same cue for `Stage 1` so they capture a direct visual comparison pair!

---

## 6. Step 6 — Deterministic `0–100` Task Grading (`grade.py`)

Run the trusted grader on the host holding the actual workspace. Use a separate, unprivileged environment for generated code, without personal credentials or access to the original checkout. The grader must see an unchanged reference fixture. Save its output outside the workspace.

```bash
python3 "$PERF_REPO_ROOT/tasks/$TASK/grade.py" "$WORK_DIR"
```

For the optional GPU exercise, `pending_gpu_verification` means no formal B1 result. Record a live grade on a ROCm host with `hipcc`.

Record a timeout as an attempt with the actual elapsed time and the grade of the delivered state. Keep the same safety limits and model settings in both stages. A missing run or an infrastructure failure must be documented separately.

Each script outputs JSON with `"score"` (`0` to `100`) and `"checks"` explaining every 25-point checkpoint passed or missed. Record the exact scores—never manually inflate or edit files inside `WORK_DIR` after the Agent finishes!

---

## 7. Step 7 — Zero-Proxy Native `llama-server` Log Parsing

Use the log and verified warmup ID from this attempt. Inspect the first pass for candidate helpers, then verify roles against native client events or the recording.

```bash
python3 tools/parse_llama_log.py --log "$LOG_FILE" --exclude-task-ids "$READY_ID"
# Set AUX_IDS to the verified comma-separated task IDs, or an empty string if none.
python3 tools/parse_llama_log.py --log "$LOG_FILE" --exclude-task-ids "$READY_ID" --aux-task-ids "$AUX_IDS"
```

Never infer roles solely from response length. Retain ambiguous attempts for investigation. Pool the per-request counters using the [metric definitions](catalogs/metrics-and-scoring.md).

### How `parse_llama_log.py` Pairs Native `-lv 4` Counters (Manual Cross-Check Reference)

With `-lv 4 --log-timestamps`, `llama-server` tags every request line with `id <slot_id> | task <task_id> |`:
- **Total Prompt Length:** `slot operator(): id 0 | task 137 | new prompt, n_ctx_slot = 32768, n_keep = 0, task.n_tokens = 9598`
- **Initial Prefix Cache Hit (`cache_tokens`):** The **first** `cached n_tokens` line for `(slot 0, task 137)` (`cached n_tokens = 9557, memory_seq_rm [9557, end)`). Subsequent `cached n_tokens` lines on the same task ID are incremental chunk checkpoints—never take the last one! Cross-check: `9598 - 41 = 9557`.
- **Prompt Evaluation (`Prefill`):** `slot print_timing: id 0 | task 137 | prompt eval time = 236.94 ms / 41 tokens`
- **Token Generation (`Decode`):** `slot print_timing: id 0 | task 137 | eval time = 126.68 ms / 9 tokens` (note: `decode_tok_per_s` uses `sum(eval_tokens) / sum(eval_seconds)` across main requests).
- **MTP Draft Acceptance (`Stage 1`):** `slot print_timing: id 0 | task 48 | draft acceptance = 0.97980 ( 97 accepted / 99 generated)` → weighted across main requests as `100 * sum(accepted) / sum(generated)`.
- **Auxiliary / Background Requests:** Short isolated helper calls (`total_input_tokens < 900` such as auto-title generation) are listed in `candidate_aux_task_ids`; if you verify from client events/video which `task_id`s are helper calls, pass `--aux-task-ids <id1,id2>` for exact deterministic attribution.

---

## 8. Step 8 — Creating `submissions/<harness>__<model>__<backend>__<gpu>/` Safely

For a new tuple only, create your submission directory by copying `submissions/_template/` and explicitly ensuring `logs/` and `media/` exist (since Git does not track empty folders), using exact lowercase 4-segment `<harness_id>__<model_id>__<backend_id>__<gpu_id>`:
- `submissions/workbuddy__qwen4-35b-a3b__llamacpp__w7900d/`
- `submissions/openclaw__qwen3-30b-a3b__llamacpp__w7900d/`
- `submissions/cline__glm-4.7-flash__llamacpp__w7900d/`

Both stages require all three task scores. A task or mean below 60 belongs in **Below Quality Gate**. Set the comparison multipliers to JSON null for that pair. For a second suite under the same tuple, use [separate suite evidence](CONTRIBUTING.md). For new reviews use integers 1–5 or `pending`. Do not overwrite any existing review.

### 8.1 Exact Schema for `metrics.json` *(ILLUSTRATIVE SCHEMA EXAMPLE ONLY — REPLACE ALL TIMINGS & SCORES WITH REAL MEASURED VALUES!)*

Write `submissions/<id>/metrics.json` matching this schema:

```json
{
  "schema_version": "1.0",
  "submission_id": "workbuddy__qwen4-35b-a3b__llamacpp__w7900d",
  "submitted_at": "2026-12-30",
  "submitter": "@github-handle",
  "harness": {
    "id": "workbuddy",
    "display_name": "WorkBuddy",
    "version": "1.x.x",
    "mode": "Desktop GUI",
    "is_global": false
  },
  "model": {
    "id": "qwen4-35b-a3b",
    "display_name": "Qwen4-35B-A3B",
    "architecture": "MoE",
    "quant": "Q4_K_M",
    "hf_repo": "ggml-org/Qwen4-35B-A3B-GGUF",
    "hf_revision": "3491e7cd686ae33d406931faf76db98fc6cb9c06",
    "weight_sha256": [
      "3541f3a49fa532033534566924d059f408365636fb0bb7e43743e3a1868e972c",
      "5adee87dac6970b651dae0221d822f8ffbe99f3dbd49b9f654c750ae091a0634",
      "70d8ede707bb6c36bdd91c3d728b76378e61a991177cdcc7b65bee70dde5f5e7"
    ],
    "mtp_draft_quant": "Q4_0",
    "mtp_draft_sha256": "a0ffbc982c16e9a51d47a1cd71259ee1aef68bcf37f1435b1d6df23949e2ae57"
  },
  "hardware_and_engine": {
    "gpu_id": "w7900d",
    "gpu_name": "AMD Radeon PRO W7900D",
    "gfx_target": "gfx1100",
    "vram_mib": 49136,
    "rocm_version": "7.2.4",
    "backend_id": "llamacpp",
    "engine": "llama.cpp",
    "engine_commit": "5b90097e94a23f164010a16d061eb2eb60646785",
    "backend_device": "ROCm0",
    "gpu_layers_offloaded": "41/41",
    "per_slot_context": 32768
  },
  "suite": "standard-v1",
  "runs_per_task": 1,
  "stage0": {
    "server_flags": "-dev ROCm0 -ngl 99 --jinja -c 32768 -np 1 -b 512 -ub 128 -fa off --cache-ram 0 --lazy-mode auto -lv 4",
    "task_scores": {
      "T1-spec-review-qa": 100.0,
      "T2-workspace-bugfix": 75.0,
      "T3-log-triage-brief": 100.0
    },
    "mean_task_score": 91.7,
    "total_e2e_wall_s": 148.6,
    "median_turn2_plus_wait_s": 4.85,
    "prefill_tok_per_s": 1120.4,
    "decode_tok_per_s": 58.2,
    "turn2_plus_cache_hit_pct": 18.5,
    "main_requests": 11,
    "aux_requests": 3,
    "vram_peak_mib": 21460
  },
  "stage1": {
    "server_flags": "-dev ROCm0 -ngl 99 --jinja -c 65536 -np 2 -b 2048 -ub 512 -fa on --cache-ram 4096 --lazy-mode auto --spec-type draft-mtp -md mtp-Qwen4-35B-A3B-Q4_0.gguf -ngld 99 --spec-draft-n-max 3 -lv 4",
    "task_scores": {
      "T1-spec-review-qa": 100.0,
      "T2-workspace-bugfix": 100.0,
      "T3-log-triage-brief": 100.0
    },
    "mean_task_score": 100.0,
    "total_e2e_wall_s": 46.2,
    "median_turn2_plus_wait_s": 0.34,
    "prefill_tok_per_s": 1910.8,
    "decode_tok_per_s": 142.5,
    "turn2_plus_cache_hit_pct": 91.4,
    "mtp_acceptance_pct": 87.6,
    "main_requests": 10,
    "aux_requests": 3,
    "vram_peak_mib": 23380
  },
  "comparison": {
    "e2e_speedup_x": 3.22,
    "turn2_wait_speedup_x": 14.26,
    "decode_speedup_x": 2.45
  }
}
```

### 8.2 Non-Destructive Rule for `human_review.json`

Check `[ -f submissions/<id>/human_review.json ]` first!
- **If `human_review.json` ALREADY EXISTS:** Leave it 100% untouched!
- **ONLY if `human_review.json` DOES NOT EXIST:** Create this placeholder stub and ask your human operator to fill in their grades after watching the video:

```json
{
  "status": "pending",
  "reviewer": "",
  "reviewed_at": "",
  "ui_visual_polish": "pending",
  "ecosystem_recognition": "pending",
  "interactive_feel": "pending",
  "video_ref": "See media/README.md",
  "reviewer_notes": ""
}
```

### 8.3 Sanitized Log Excerpts (`logs/`) & Media Index (`media/README.md`)

Save concise, sanitized excerpts (`100–300` lines each) to `logs/stage0_startup_and_timings.log` and `logs/stage1_startup_and_timings.log` containing:
1. The device initialization lines proving `using device ROCm0` and `offloaded X/X layers to GPU` (never Vulkan/CPU).
2. The `prompt eval time`, `eval time`, and slot cache reuse lines for the benchmarked requests.
3. Scrub any `/home/<username>` or `C:\Users\<username>` paths to `/path/to/...` before writing into the repo!

---

## 9. Step 9 — Rebuilding `LEADERBOARD.md` & Passing `ci_verify.py`

Preview from a clean copy. Only the maintainer includes the regenerated board in a shared commit. Keep the local preview outside the submission diff.

```bash
python3 tools/ci_verify.py
python3 tools/build_leaderboard.py
python3 tools/build_leaderboard.py --check
```

- `build_leaderboard.py` reads all `submissions/*/metrics.json` + `submissions/*/human_review.json` (skipping `_template`), computes composite `Obj. Score`, tags global Harnesses with `*`, identifies the Overall Top Pick and Domestic Top Pick, and updates `LEADERBOARD.md` deterministically.
- `ci_verify.py` validates every JSON file, verifies `ROCm0` offload proof in `logs/`, checks the working tree for raw binaries and scans files for private paths, IPs, secrets, or temporary redirect links.
- **Completion Gate:** Do not declare completion until `python3 tools/ci_verify.py` exits `0` with `0 issue(s)`.

---

## 10. Troubleshooting Reference for Common Local Agent Failures

| Symptom | Root Cause | Fix |
|---|---|---|
| Agent prints raw `<tool_call>` or JSON text into chat instead of executing tools | `llama-server` launched without `--jinja`, or `supportsToolCall` disabled in Harness config | Add `--jinja` to both `Stage 0` and `Stage 1` `llama-server` commands; toggle `supportsToolCall: true` in Harness |
| `Stage 1` runs out of context at ~16K even though `-c 32768` was passed | `llama-server` divides `-c` across `-np` parallel slots (`32768 / 2 = 16384` per slot!) | Pass `-c 65536 -np 2` in `Stage 1` so each of the 2 slots gets a full `32,768` context window |
| Client aborts with `network error` or `socket hang up` during `Stage 0` Turn 1 | `Stage 0` (`-fa off -ub 128`) takes >60–90 s on a large initial prompt, exceeding client idle timeout | Increase client/proxy HTTP idle timeout to `300 s`; verify `llama-server` is still computing on GPU via `amd-smi` |
| `llama-server` logs zero incoming requests when prompt is submitted in GUI | GUI Harness silently fell back to its default cloud model or wrong port | Re-select `local-rocm-model` in the active session dropdown; confirm URL `/v1` vs `/v1/chat/completions` |
| Turn 2 reuse appears to be zero | Logging, truncation, slot selection, a displaced prefix or a changed prompt could be involved | Check the first cached count against total input minus evaluated tokens, then inspect slot order and the first changed input. Leave unknowns unresolved. |
