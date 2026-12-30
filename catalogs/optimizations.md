# Optimization Taxonomy & Three-Stage ROCm Playbook

Agent latency is governed by nine interacting layers (`L9 Agent Orchestration → L1 GPU/Host Hardware`). Jumping straight to a GPU kernel without checking upper layers risks optimizing a slice representing only ~4% of short-prefill GPU kernel time; conversely, tuning only client prompts leaves major ROCm engine and kernel speedups on the table.

We group all levers into **three reproducible ROCm stages** so contributors can measure an honest out-of-box baseline (`Stage 0`), immediately capture dramatic zero-code speedups (`Stage 1`), and trace remaining hotspots into `ggml`/HIP C++ source (`Stage 2`).

---

## Stage Summary

| Stage | Who Runs It | Allowed Changes | Evidence and scope |
|---|---|---|---|
| **`Stage 0` (Initial Speed)** | Every contributor | Full ROCm GPU offload (`-dev ROCm0 -ngl 99`), naive serving preset (`-c 32768 -np 1 -b 512 -ub 128 -fa off --cache-ram 0 --lazy-mode auto -lv 4`), no MTP, default Harness config. | `1.00×` (Baseline) |
| **`Stage 1` (Preliminary Optimized)** | Every contributor (1-command `llama-server` switch in [`AGENT_PLAYBOOK.md`](../AGENT_PLAYBOOK.md)) | Tuned serving flags (`-c 65536 -np 2 -b 2048 -ub 512 -fa on --cache-ram 4096 --lazy-mode auto -lv 4`) + official MTP draft model (`--spec-type draft-mtp -md <mtp.gguf> -ngld 99 --spec-draft-n-max 3`). | Target hypothesis under validation on `standard-v1` (single-variable W7900D anchors: `+65.15%` 32K FA decode, `1.83×` MTP replay, `13.68×` post-title TTFT) |
| **`Stage 2` (Deep Kernel / Graph)** | Backend performance engineers (independent build) | Numerically verified `ggml-hip` / ROCm C++ & HIP kernel patches (e.g., 16-expert MoE reduction fusion `32`-node matcher, small-`M` MMQ/BLAS dispatch, homogeneous KV kernel alignment). | `+2.9%` whole-model throughput (`3.68×` at fused reduction kernel) |

---

## Nine-Layer Optimization Catalog

| ID | Stack Layer | Bottleneck Symptom in Real Agent Runs | Optimization Lever | Stage | Verification Metric |
|---|---|---|---|---|---|
| `OPT-L9-01` | **L9 Agent Loop** | Helper LLM requests (auto session-title, summary, idle warmer) contend with active tool loop | Isolate via server dual-slot (`-np 2`) + `--cache-ram` in `Stage 1`; optionally disable client auto-title in a recorded client ablation | `Stage 1` | `aux_requests` count & Turn-2 `cache_n` retention |
| `OPT-L9-02` | **L9 Thinking Policy** | Model spends 4,000+ `<think>` tokens on trivial lookup, or fails hard constraint problem when thinking is turned off | Match reasoning budget to task complexity; never claim "disabling thinking" as an inference speedup if `Task Score` drops | Diagnostic | `Task Score (0–100)` + `predicted_n` |
| `OPT-L8-01` | **L8 Context & Schema** | First-turn latency differs by 3–5 seconds across Harnesses on identical task | Measure system + tool schema footprint (`726` tokens in lean CLI vs. `5,051+` tokens in 23-tool IDE/Web agents); trim unused MCP servers | Diagnostic / `Stage 1+` | Turn-1 `prompt_n` & `prompt_ms` |
| `OPT-L8-02` | **L8 Prefix Stability** | Dynamic clock/timestamp or shuffled tool order placed near top of system prompt invalidates entire KV cache every turn | Keep dynamic reminders at message tail; freeze tool schema ordering so common prefix stays identical across turns | Diagnostic / `Stage 2` | `cache_n / (cache_n + prompt_n)` across Turns 2..N |
| `OPT-L7-01` | **L7 Serving & Slots** | An unrelated helper inserted between two main calls can displace a single-slot prefix | Enable `-np 2` (prompt-similarity slot routing, `+~870 MiB` VRAM) and/or `--cache-ram 4096` (the separate 1,024 MiB replay restored a checkpoint in ~34 ms) | **`Stage 1`** | Post-helper TTFT (`3.21 s → 0.24 s` on W7900D) |
| `OPT-L7-02` | **L7 Transport Timeout** | Long initial Prefill (>60–90 s in `Stage 0` on 32K context) triggers client/proxy socket idle timeout | Ensure client request timeout `≥ 300 s` during `Stage 0` measurement; distinguish transport abort from model error | Protocol | `http_status` & server completion log |
| `OPT-L6-01` | **L6 KV Quantization** | Mixed KV quantization (`-ctk q8_0 -ctv q4_0`) triggers temporary F16 casts (128 chains in eight measured steps on the dense reference) when fused vector instance is absent | Prefer `f16/f16` when VRAM permits, or homogeneous `q8_0/q8_0` with native HIP FA instance | `Stage 1` / `Stage 2` | `rocprofv3` cast kernel count & `tg` `tok/s` |
| `OPT-L5-01` | **L5 Speculative Decode** | Memory-bandwidth-bound single-user MoE/Dense decode underutilizes RDNA3 compute units during long code/report generation | Attach official Multi-Token Prediction head (`--spec-type draft-mtp -md <mtp.gguf> -ngld 99 --spec-draft-n-max 3`) | **`Stage 1`** | Draft acceptance `%` (`88.20%` on frozen B; `91.2%–95.7%` on native A) & effective `Decode tok/s` (`67 → 145–150 tok/s`) |
| `OPT-L4-01` | **L4 Model Architecture** | Full-attention MoE (`GLM-4.7-Flash`) loses `42.05%` decode throughput from `2K → 32K`, whereas hybrid GDN+QSA (`Qwen4-35B`) loses only `5.8%` | Architecture-aware model selection & RDNA3 QSA sparse tile threshold verification (`>4,096` physical KV width) | Model / `Stage 2` | `tg128` slope across `2K / 8K / 32K` |
| `OPT-L3-01` | **L3 Batch & HIP Graph** | Small physical microbatch (`-ub 128`) causes 2× kernel launches, suboptimal `Q6_K` path, `225` `hipGraphExecUpdate` calls, and MoE reasoning drift | Raise `-b 2048 -ub 512` (or `-ub 256`) in `Stage 1`; investigate HIP Graph capture/update elimination in `Stage 2` | **`Stage 1`** & `Stage 2` | `Prefill tok/s` (`+23%–42%`), `hipGraphExecUpdate` time, and Task pass rate |
| `OPT-L2-01` | **L2 Flash Attention** | Unfused Attention (`-fa off`) launches separate `QK`, `Softmax`, `PV` kernels and intermediate copies, degrading severely at 8K–32K | Enable `-fa on` (`Stage 1`); profile RDNA3 tile occupancy & sparse selection overhead (`Stage 2`) | **`Stage 1`** & `Stage 2` | `32K` decode `+65.2%` (`Qwen3.8-27B`) |
| `OPT-L2-02` | **L2 MoE Fusion & GEMM** | 16-expert MoE (`MiniCPM5`) exceeds 15-way fusion limit in `ggml-cuda/fusion.cu`; post-tool `M≤16` expert groups hit `6%–14%` of theoretical SOL | Extend `fusion.cu` matcher to 16 experts with `-ffp-contract=off`; benchmark `MMVQ / MMQ / hipBLAS` thresholds across `M=1..256` | **`Stage 2`** | Kernel `μs` (`3.63×` fusion speedup), bitwise/PPL gate, full-model `tok/s` |
| `OPT-L1-01` | **L1 Memory Hierarchy** | `Qwen4` `10.73 GiB` per-layer N-gram embedding (`PLE`) bloats host RSS to `12.15 GiB` (`12,442 MiB`) when `--lazy-mode off` | Keep default `--lazy-mode auto` (`TENSOR_READ_LAZY` mmap) so active weights stay in 48 GB GDDR6 while PLE pages on demand (`1.72 GiB` / `1,766 MiB` RSS) | Diagnostic / Default | Startup ready `s`, host RSS `MiB` (`-10.43 GiB`) |
