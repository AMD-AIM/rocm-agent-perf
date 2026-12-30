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
