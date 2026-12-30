# W7900D Engine Baselines: Flash Attention, `ubatch`, HIP Graph & KV Precision

**Hardware:** Single AMD Radeon PRO W7900D (`gfx1100`, 96 CUs, 48 GB VRAM) · **Model:** `Qwen3.8-27B` (`Q4_K_M`, SHA-256 `880a52af...`, 66/66 layers on GPU).

---

## 1. Long-Context Decode & ROCm Flash Attention (`2K → 8K → 32K`)

Measured on `llama.cpp` commit `5b90097e94a2` (ROCm 7.2.4, `batch=2048, ubatch=512`, 8 threads, two independent interleaved processes × 3 timed `tg128` samples, profiler disabled):

| Existing KV Depth (`-d`) | `FA=off` (`tok/s`) | `FA=on` (`tok/s`) | **ROCm Throughput Gain** | `tg128` Time `FA=off → FA=on` (`ms`) |
|---:|---:|---:|---:|---:|
| `2,048` | `34.53` | `36.19` | **`+4.81%`** | `3,706.71 → 3,536.65` |
| `8,192` | `30.16` | `35.34` | **`+17.19%`** | `4,244.71 → 3,621.98` |
| `32,768` | `19.93` | `32.92` | **`+65.15%`** | `6,422.03 → 3,888.65` |

### `rocprofv3` Kernel Attribution (8 Decode Steps at `d=8192`)

| GPU Kernel Group | `FA=off` Dispatches & Device Sum | `FA=on` Dispatches & Device Sum | Mechanism |
|---|---|---|---|
| Separate `QK`, `Softmax`, `PV` | `128` each, **`47.67 ms`** total | Replaced by fused kernel | Unfused path scales poorly with context depth and materializes intermediate scores |
| Fused Flash Attention + Merge | None | `128` each, **`8.37 ms`** total | **`5.7×`** less attention device time in the 8-step window |
| `Q4_K` MMVQ (weights) | `1,672` calls, `117.40 ms` | `1,672` calls, `117.22 ms` | Invariant to context depth |
| `Q6_K` MMVQ (weights) | `632` calls, `42.95 ms` | `632` calls, `43.11 ms` | Invariant to context depth |
| Gated DeltaNet (`GDN`) | `384` calls, `3.26 ms` | `384` calls, `3.36 ms` | Constant-size recurrent state update |

*(Earlier W7900D evaluation on `llama.cpp aa39d7a3` at `32K` `tg128` similarly showed Flash Attention improving ROCm throughput by `+61.19%` on ROCm 7.14.1 and `+64.00%` on ROCm 10.0. Note that ROCm 7.2.4 here was benchmarked in a later container study on newer `llama.cpp 5b90097e94a2`, not as an earlier software chronologically than the frozen 7.14.1/10.0 contest images.)*

---

## 2. Prefill Microbatch (`ubatch`), Matrix Path Switching & HIP Graph Updates

Fixed `pp4096`, `FA=on`, `Qwen3.8-27B Q4_K_M` (`llama.cpp 5b90097e94a2`, ROCm 7.2.4; dispatch counts from separate full-process `rocprofv3` trace including 1 warmup + 1 timed pass):

| `ubatch` (`-ub`) | Prefill (`tok/s`) | Mean Time (`ms`) | `Q6_K` MMQ vs. Dequant+BLAS Calls | `hipGraphExecUpdate` Calls |
|---:|---:|---:|---:|---:|
| `128` | `638.43` | `6,415.70` | `4,928` MMQ / `0` Dequant+BLAS | `225` |
| `192` | `705.83` | `5,803.10` | `308` MMQ / `3,080` Dequant+BLAS | `63` |
| `256` | **`783.66`** | **`5,226.77`** | `0` MMQ / `2,464` Dequant+BLAS | **`0`** |

**Three mechanisms shift simultaneously between `ub128` and `ub256` (`+22.75%` prefill throughput):**
1. **Chunk count halves:** `4,096` tokens split into `16` microbatches instead of `32`.
2. **RDNA3 `Q6_K` dispatch threshold (`M > 128`):** In `ggml-cuda/mmq.cu`, `gfx1100` switches `Q6_K` from direct quantized MMQ (`ub ≤ 128`) to dequantization + hipBLAS GEMM (`ub > 128`). Notice `ub=192`: logical `batch=2048` splits into ten `192`-token blocks (`→ Dequant+BLAS`) plus one `128`-token tail block (`→ MMQ`), explaining why both paths appear in the same trace!
3. **HIP Graph update overhead across builds:** At `ub=128`, repeated graph updates occur. In the earlier W7900D ROCm 10.0 vs. 7.14.1 audit on `llama.cpp aa39d7a3`, cumulative `hipGraphExecUpdate` host API time in a candidate phase rose from `~570 ms` to `~1,107 ms` across 13 updates, and disabling HIP graphs on ROCm 10.0 raised `pp4096/ub128` throughput by **`+16.44%`** (`529.03 → 616.02 tok/s`) while removing a `~102–105 ms` first-sample spike on post-warmup `pp128`. On the `llama.cpp 5b90097e94a2` + ROCm 7.2.4 build, the `225` full-process updates totaled `98.42 ms` (including warmup), `+9.06 ms` on first post-warmup `pp128`, and disabling graphs changed `pp4096/ub128` throughput by only **`+0.23%`** (`638.91 → 640.39 tok/s`)—showing why graph toggles must be re-verified per build.

---

## 3. Quantized KV Cache: Storage Footprint vs. Implicit Cast Kernels

Measured on `Qwen3.8-27B` at `d=8192, tg128, FA=on, ub=512` (ROCm 7.2.4):

| KV Cache Types (`K / V`) | Decode Throughput (`tok/s`) | `rocprofv3` Finding |
|---|---:|---|
| `f16 / f16` | **`35.38`** | Direct fused F16 Flash Attention; zero pre-FA conversion kernels |
| `q8_0 / q4_0` (Mixed) | `33.66` | Missing mixed-type HIP FA vector instance forces temporary `Q8/Q4 → F16` cast kernels right before all 128 vector FA launches (`5.32 ms` in 8-step window; `2,048` cast chains / `~82 ms` across 128 tokens in ROCm 7.14.1 audit) |
| `q8_0 / q8_0` (Homogeneous) | **`34.63`** (`+2.90%` vs. mixed) | Dispatches native `Q8/Q8` vector FA during decode, eliminating the 128 pre-decode cast chains in the 8-step window (prefill-stage conversions still occur, and `f16/f16` remains fastest) |

**Takeaway:** Smaller mixed KV cache formats do not guarantee lower decode latency on ROCm if the backend lacks a matching fused Flash Attention kernel instance and silently casts back to `F16` on every step.
