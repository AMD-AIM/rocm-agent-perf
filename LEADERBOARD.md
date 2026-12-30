# ROCm Agent & LLM Performance Leaderboard

> **Hardware Reference:** Single AMD Radeon PRO W7900D (`gfx1100` / RDNA3, 96 CUs, 49,136 MiB VRAM) · **Backend:** ROCm (`llama.cpp` HIP backend; all speedups measure **ROCm Optimized vs. ROCm Baseline** on identical weights).
> **Platform Tagging:** Global / overseas Agent Harnesses are marked with **`*`**. Domestic platforms carry no asterisk.

## Reading the board

Use [the benchmark guide](BENCHMARK_GUIDE.md) to collect the two presets on the same hardware. Compare the delivered work first. The speed column covers the complete three-task suite. The [scoring rules](catalogs/metrics-and-scoring.md) describe the quality gate, timing boundaries and independent human ratings.

## Metric & Stage Definitions

| Term | Exact Definition |
|---|---|
| **`Stage 0` (Initial Speed)** | Explicit initial ROCm preset: `-dev ROCm0 -ngl 99 --jinja -c 32768 -np 1 -b 512 -ub 128 -fa off --cache-ram 0 --lazy-mode auto -lv 4`, no MTP draft model, default Harness settings. |
| **`Stage 1` (Preliminary Optimized)** | Zero-code tuned ROCm preset: `-dev ROCm0 -ngl 99 --jinja -c 65536 -np 2 -b 2048 -ub 512 -fa on --cache-ram 4096 --lazy-mode auto -lv 4` (`32,768` context/slot) + `--spec-type draft-mtp -md <MTP.gguf> -ngld 99 --spec-draft-n-max 3` when a matching head is locked. |
| **`Stage 2` (Deep Kernel Optimized)** | Source-level `ggml-hip` / ROCm kernel or graph patches verified for numerical equivalence (`PPL` + greedy token match). Document the patch, build and independent checks separately. |
| **`Task Score (0–100)`** | Arithmetic mean across all three `standard-v1` tasks (`T1`, `T2`, `T3`), where each task awards `4 × 25 = 100` deterministic checkpoints. Both stages must cover T1–T3. Each task and each mean must reach 60, with verified follow-up metrics. |
| **`E2E Speedup (×)`** | `Stage 0 Total E2E Wall Time / Stage 1 Total E2E Wall Time` derived directly from complete `standard-v1` runs. |
| **`Turn-2+ Wait (s)`** | Median user-perceived wait (`t2 - t0`, prompt submission to first verified useful output/action) across follow-up turns (`T1` Turns 2 & 3). |
| **`Objective Score (0–100)`** | Composite index for qualified `standard-v1` runs: `0.40 × Stage1TaskScore + 0.30 × E2ESpeedScore + 0.15 × TurnWaitScore + 0.15 × EngineEfficiencyScore`. |
| **`Human UX (UI / Pop / Feel)`** | Manually graded (`1–5` stars per field or `pending`) from screen recordings in `submissions/<id>/human_review.json`; decoupled from `Objective Score`. |

---

## 1. Master `Harness × Model` Leaderboard (`standard-v1`: `Stage 0 → Stage 1` on ROCm)

<!-- LEADERBOARD:START -->
### Top Picks (Auto-Updated from Complete `standard-v1` Submissions)

- **Overall Top Pick (All Harnesses):** *Awaiting initial `standard-v1` (`T1 + T2 + T3`) paired Stage 0 → Stage 1 submissions.*
- **Domestic Top Pick (Unstarred Harnesses):** *Awaiting initial domestic `standard-v1` (`WorkBuddy`, `DSH`, `CPM-o Desktop`) submissions.*

| Rank | Harness (`*` = Global) | Model (Quant, Arch) | Backend | GPU | Task Score `S0 → S1` | E2E Time `S0 → S1` (`s`) | **E2E Speedup** | Turn-2+ Wait `S0 → S1` (`s`) | Decode `S0 → S1` (`tok/s`) | Cache Hit `S0 → S1` | **Obj. Score** | Human UX (`UI / Pop / Feel`) | Package |
|---:|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| — | *No qualifying `standard-v1` packages yet* | — | — | — | — | — | — | — | — | — | — | — | See [`BENCHMARK_GUIDE.md`](BENCHMARK_GUIDE.md) |

## 2. Specialty results (unranked)

Awaiting verified `rocm-backend-v1` submissions. B1 needs a live GPU check.
<!-- LEADERBOARD:END -->

## 3. Round 1 on W7900D · unranked `stress-v1` evidence

[Study design, outcomes and failure analysis](foundations/round1-stress-study/README.md) · [All 72 attempts](foundations/round1-stress-study/core_72runs.csv) · [480 ablation measurements](foundations/round1-stress-study/ablation.csv) · [Engine and kernel notes](foundations/README.md)

**23 of 72 controlled attempts passed.** Qwen4 with `Pi*` delivered a passing result on each of S1, S2 and S3 at least once. Only two task/model cells support a paired comparison of native client completion times. A positive difference means DSH took longer. The first study already used Flash Attention and `ub256`. These trials have no weight in the Stage 0 / Stage 1 ranking.

| Native task | Model | `Pi*` median | DSH median | Both passed | Median of paired DSH minus Pi times |
|---|---|---:|---:|---:|---:|
| S1 · three-turn review | Qwen4-35B-A3B | 10.30 s | 14.10 s | 3/3 | +3.678 s |
| S2 · offline repair | All four models | — | — | 0/12 | Unavailable |
| S3 · schedule repair | MiniCPM5-15B-A2.5B | 23.82 s | 27.67 s | 3/3 | +3.842 s |

### Matched mechanism studies

The following experiments used fresh native pairs (R1-A and R1-C) or controlled replay of recorded requests (R1-B). The inserted title tests a particular ordering. In a separate default session the title queued first and the next main call reused 6,244 tokens.

| Case | Harness & Mode | Model (`Q4_K_M`) | Workload & Mode | Single Variable Changed | Before → After (`Wall / Latency`) | **Verified Delta** | Engine / Equivalence Proof |
|---|---|---|---|---|---|---|---|
| **R1-A** | `Pi*` (JSON) & `DSH` (Headless) | `Qwen4-35B-A3B` | `S1` (Task A) 3-turn native lookup (`2/2` pairs passed on each client) | `MTP off` → `MTP Q4_0` (`--spec-draft-n-max 3`) | `Pi*`: `10.39 s → 8.79 s`<br>`DSH`: `14.34 s → 12.91 s` | **`-1.60 s` (`-15.4%`)**<br>**`-1.43 s` (`-10.0%`)** | `12/12` request pairs matched prompt, cache, output tokens & text; effective decode `67.0 → 150.4` (`Pi*`) and `66.6 → 144.7 tok/s` (`DSH`, `91.2%` accept) |
| **R1-B** | `DSH` recorded main calls around a tool result | `Qwen4-35B-A3B` | `S2` (Task B) controlled `A₁ → T → A₂` replay (`6,227` prefix + `57` new tok) | Single slot (`-np 1 --cache-ram 0`) → Dual slot (`-np 2`) or RAM cache (`1024 MiB`) | Turn-2 TTFT: `3,207.3 ms` → **`234.4 ms`** (`-np 2`) / **`297.3 ms`** (`RAM`) | **`13.68×` faster** (`-np 2`)<br>**`10.79×` faster** (`RAM`) | Cache reuse restored from `0 / 6,284` (`0%`) to `6,227 / 6,284` (**`99.09%`**); prompt eval dropped `3,115.5 ms → 142.3 ms` |
| **R1-C** | `Pi*` (JSON) & `DSH` (Headless) | `MiniCPM5-15B-A2.5B` | `S3` (Task C) native reasoning (`2/2` pairs passed on each client) | Stock `ggml-hip` → **Stage 2 `v2` 16-expert fusion** (`libggml-hip` `95c59833…`) | `Pi*`: `23.84 s → 23.12 s`<br>`DSH`: `27.68 s → 26.91 s` | **`-0.72 s` (`-3.02%`)**<br>**`-0.76 s` (`-2.76%`)** | `690,176/690,176` FP32 value match, `1.7443` PPL unchanged, whole-model `pp4096` `+2.91%` and `tg128 @ 8K` `+2.90%` *(native S2/B was `0/8` across both builds)* |

---

### Engine and kernel attribution

Each row isolates a lever under its stated build and workload. Tier labels identify where the setting belongs. None of these rows measures the entire new preset change.

| Lever Tier | Stack Layer | Single Variable Tested | Model & Build Scope | Measured Backend Metric (`Control → Treatment`) | **Verified Gain** | Workload Boundary & Caveat | Evidence |
|---|---|---|---|---|---:|---|---|
| Serving | L6/L7 Slot & RAM Cache | `-np 1 --cache-ram 0` → `-np 2` (or `--cache-ram 1024`) under `A₁ → T → A₂` title insertion | `Qwen4-35B` (`5b90097e`, ROCm 7.2.4, frozen 2-turn B trace) | Turn-2 TTFT: `3,207.3 ms → 234.4 ms` (`-np 2`) / `297.3 ms` (`RAM`) | **`13.68×` / `10.79×` faster Turn-2 TTFT** | Controlled title-between-turns replay (without `T`, baseline Turn-2 TTFT was `251.0 ms`, so `T` caused a `12.78×` penalty) | [serving-cache](foundations/engine-baselines/w7900d-serving-and-cache.md) |
| Serving | L2 Flash Attention | `-fa off → -fa on` at `d=32768` existing KV depth (`tg128`) | `Qwen3.8-27B` (`5b90097e`, ROCm 7.2.4, `llama-bench`) | `tg128`: `19.93 → 32.92 tok/s` (`6,422.0 → 3,888.7 ms`) | **`+65.15%` decode tok/s** | Pure generation at `32K` depth (`+4.81%` @ `2K`, `+17.19%` @ `8K`; earlier `aa39d7a3` ROCm 7.14.1/10.0 gave `+61.19%`/`+64.00%`) | [attn-ubatch](foundations/engine-baselines/w7900d-attention-and-ubatch.md) |
| Serving | L5 Speculative MTP | `MTP off → --spec-type draft-mtp --spec-draft-n-max 3` (`Q4_0` head) | `Qwen4-35B` (`5b90097e`, ROCm 7.2.4) | Frozen B replay (`11` req): `40.50 → 22.13 s` (`88.20%` accept); Native A: `-1.60 s` / `-1.43 s`; Native C (`Pi*`): `52.94 → 32.91 s` | **`1.83×` replay wall** (`2.12×` gen); **`1.61×` native C** | Replay matched `12/22` outputs strictly; native A matched `12/12` strictly; native C generated `289` fewer tokens per pass | [moe-qwen4](foundations/engine-baselines/w7900d-moe-scaling-and-qwen4.md) |
| Serving | L3/L2 `ubatch` Size | `-ub 128 → -ub 256` (`FA=on`) | `Qwen4-35B`, `MiniCPM5-15B`, `GLM-4.7-Flash`, `Qwen3.8-27B` (`5b90097e`, ROCm 7.2.4) | `pp4096`: `+40.48%`, `+42.00%`, `+27.02%`, `+22.75%` (`-455` to `-1,189 ms`); MoE native S3 (C) pass `0/12 → 8/12` | **`+22.8%` to `+42.0%` prefill** | On `Qwen3.8-27B`, `Q6_K` switches MMQ → Dequant+BLAS and `hipGraphExecUpdate` drops `225 → 0`; MoE `ub128` failures included both length caps and slot overlaps | [attn-ubatch](foundations/engine-baselines/w7900d-attention-and-ubatch.md) |
| Diagnostic | L3 HIP Graph Toggle | Graphs ON → Graphs OFF at `pp4096, ub128, FA=on` | `Qwen3.8-27B` across two builds (`aa39d7a3` ROCm 10.0 vs. `5b90097e` ROCm 7.2.4) | `aa39d7a3` (ROCm 10.0): `529.03 → 616.02 tok/s` (`+16.44%`); `5b90097e` (ROCm 7.2.4): `638.91 → 640.39 tok/s` (`+0.23%`) | **`+16.44%`** (old build) vs. **`+0.23%`** (new build) | Demonstrates why engine/ROCm upgrades must re-verify graph overhead rather than hardcoding global graph-off flags | [attn-ubatch](foundations/engine-baselines/w7900d-attention-and-ubatch.md) |
| Diagnostic | L1 PLE Lazy Mmap | `--lazy-mode off` (eager) → `--lazy-mode auto` (default mmap) | `Qwen4-35B` (`10.73 GiB` `IQ4_NL` PLE table, `5b90097e`) | Post-request host RSS: `12,442 MiB → 1,766 MiB` (`12.15 → 1.72 GiB`) | **`-10.43 GiB` host RSS** | Both `Stage 0` and `Stage 1` keep `auto` enabled so 55 GiB containers avoid unnecessary RSS bloat; little change on repeat `pp4096` | [moe-qwen4](foundations/engine-baselines/w7900d-moe-scaling-and-qwen4.md) |
| Stage 2 | L2 HIP Subgraph Fusion | Extend `ggml-cuda/fusion.cu` for 16-expert FP32 reduction (`2k=32` nodes) + `-ffp-contract=off` (`v2`) | `MiniCPM5-15B-A2.5B` (`160→16` MoE, `5b90097e` + library `95c59833…`) | Isolated `v2` kernel (`w=256`): `101.11 → 27.46 μs` (`3.68×`); full-model `pp4096` `+2.91%`, `tg128 @ 8K` `+2.90%` | **`3.68×` kernel** / **`+2.9%` model** | Reduction is `~4.0%` of short-prefill kernel sum (`16.30 → 6.16 ms`), matching Amdahl's Law; native S3 (C) saved `0.72–0.76 s` | [patch study](foundations/patches/minicpm5-16expert-fusion.md) |
| Diagnostic | L6 KV Type Alignment | Mixed `q8_0/q4_0` → Homogeneous `q8_0/q8_0` (`d=8192, tg128, FA=on`) | `Qwen3.8-27B` (`5b90097e` ROCm 7.2.4 & `aa39d7a3` ROCm 7.14.1) | `33.66 → 34.63 tok/s` (`+2.90%`, `f16/f16` remains fastest at `35.38 tok/s`) | **`+2.90%` vs. mixed KV** | Eliminates pre-decode `Q8/Q4 → F16` vector-FA cast chains (`128` chains / `5.32 ms` per 8 steps on `5b90097e`); prefill casts still exist | [attn-ubatch](foundations/engine-baselines/w7900d-attention-and-ubatch.md) |

---

### Single-Card W7900D Scaling Reference Across Model Architectures

Measured with profiler disabled (`llama.cpp 5b90097e94a2`, ROCm 7.2.4, `FA=on`, `F16` KV, 8 threads; `pp16/64/256` use `ub256`, `tg128` uses `ub512`):

| Model (`Q4_K_M`) | Architecture & Active Routing | GPU Model Buffer | `pp16` (`tok/s`) | `pp256` (`tok/s`) | `pp4096 ub128` | `pp4096 ub256` | `tg128 @ 2K` | `tg128 @ 8K` | `tg128 @ 32K` | **`2K → 32K` Decode Change** |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Qwen4-35B-A3B` | MoE (`256→8`) + 30 GDN + 10 QSA + PLE | `19,861 MiB` | `420.5` | `2,188.6` | `1,667.8` | **`2,342.9`** | `69.18` | `67.02` | **`65.17`** | **`-5.79%`** *(QSA sparse ≥ 4,097)* |
| `MiniCPM5-15B-A2.5B` | MoE (`160→16`, 27 routed / 28 layers) | `8,545 MiB` | `768.0` | `4,002.9` | `2,661.5` | **`3,779.1`** | `152.67` | `144.72` | **`120.95`** | `-20.77%` |
| `GLM-4.7-Flash` | MoE (`64→4`, 46 routed / 47 layers) + Full Attn | `17,285 MiB` | `416.7` | `2,290.0` | `1,134.6` | **`1,441.2`** | `81.64` | `70.59` | **`47.31`** | `-42.05%` *(47-layer Attn growth)* |
| `Qwen3.8-27B` | Dense FFN + 48 GDN / 16 Attn (`64` blocks) | `15,714 MiB` | `NA` | `NA` | `638.4` | **`783.7`** | `36.19` | `35.34` | **`32.92`** | `-9.04%` (`-42.28%` when `FA=off`) |

---

### Harness Tool-Schema Footprint & Auxiliary Request Comparison

Measured on Round-1 Task `S2` (B) initial requests (`Qwen4-35B-A3B` tokenizer, `llama.cpp 5b90097e94a2`):

| Harness (`*` = Global) | Mode & Version Tested | Built-In Tools | Tool-Schema Block Tokens | Task `S2` Turn-1 Total Input & Median Prefill | Observed Auxiliary LLM Calls | Single-Slot Eviction Risk |
|---|---|---:|---:|---:|---|---|
| `Pi*` | `1.10.0` CLI (`JSON` mode) | `4` | `726` tokens | `1,610` tokens (`1.25 s`) | None observed without prompt-cache TTL | Low |
| `DSH` | `0.2.3-alpha.4` (`Headless` mode) | `23` | `5,051` tokens | `6,177` tokens (`3.40 s`) | Default profile fires 1 session-title request on `B`/`C` (`8` observed in 12 default runs. In one measured run the title queued first) | **High if inserted between turns on `-np 1 --cache-ram 0`**; mitigated by `-np 2` / `--cache-ram` |
| `WorkBuddy` | Desktop GUI *(Pending `standard-v1` run)* | Multi-tool + MCP / Skills | *Pending measurement* | *Pending measurement* | Inspect `-lv 4` log including 30s post-task window | Record observed behavior in `summary.md` |
