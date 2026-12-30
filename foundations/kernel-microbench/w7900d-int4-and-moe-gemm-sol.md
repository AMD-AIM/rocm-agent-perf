# W7900D Quantized GEMM & MoE Expert Down-Projection Speed-of-Light (SOL)

This reference combines two complementary microbenchmark suites on a single **AMD Radeon PRO W7900D (`gfx1100`, 48 GB VRAM, 864 GB/s peak memory bandwidth, 106 TOP/s INT4/FP16 peak)**:
1. **Suite A:** 24 real model layer shapes (`Qwen3-4B` Dense + `GLM-4.7-Flash` MoE) comparing `vLLM` symmetric INT4 (`group_size=128`) and `llama.cpp` `Q4_0` (`block_size=32`) across `M = 1, 16, 256` (ROCm 10.1).
2. **Suite B:** Actual GGUF `Q4_K / Q6_K` weights extracted directly from `Qwen4-35B-A3B`, `MiniCPM5-15B-A2.5B`, `GLM-4.7-Flash`, and `Qwen3.8-27B`, flushing L2/Infinity Cache across a `≥ 512 MiB` distinct-address pool (`llama.cpp 5b90097e94a2`, ROCm 7.2.4).

> **SOL Definition:** $\mathrm{SOL} = \max\left(\frac{\text{Weight \& Scale Bytes}}{864\text{ GB/s}}, \frac{2MNK}{106\text{ TOP/s}}\right)$ (for $M=1$, cold weight read dominates). `SOL / Measured` approaches `100%` as an implementation nears theoretical hardware limits; it is an analytical lower bound, not a guaranteed end-to-end speedup multiplier.

---

## 1. Suite A: `M = 16` Valley Across `vLLM` and `llama.cpp` (24 Shapes, μs)

All 8 layer shapes in `vLLM` hit their lowest `SOL / Measured` efficiency at **`M = 16`** (`9.7%–34.8%`), with `GLM-4.7-Flash` single-expert `down_proj` (`N=2048, K=1536`) dropping to **`9.7%`** (`19.26 μs` vs. `1.88 μs` SOL) in `vLLM` and **`12.6%`** (`16.30 μs` vs. `2.05 μs` SOL) in `llama.cpp`:

| `M` | `N` | `K` | `vLLM` FP16 (`SOL%`) | `llama.cpp` Quant (`SOL%`) | `llama.cpp` FP16 BLAS (`SOL%`) | Model / Layer |
|---:|---:|---:|---:|---:|---:|---|
| `1` | `2048` | `1536` | `12.05 (15.6%)` | `11.21 (18.3%)` | — *(uses MMVQ)* | `GLM-4.7-Flash` expert `down_proj` |
| `16` | `2048` | `1536` | **`19.26 (9.7%)`** | **`16.30 (12.6%)`** | — | `GLM-4.7-Flash` expert `down_proj` |
| `256` | `2048` | `1536` | `46.25 (32.9%)` | `63.87 (23.8%)` | — | `GLM-4.7-Flash` expert `down_proj` |
| `16` | `2048` | `10240` | `95.95 (13.0%)` | `69.52 (19.6%)` | `122.66 (11.1%)` | `GLM-4.7-Flash` dense `down_proj` |
| `256` | `2048` | `10240` | `206.52 (49.0%)` | `318.59 (31.8%)` | **`235.08 (43.1%)`** | `GLM-4.7-Flash` dense `down_proj` |
| `16` | `2560` | `9728` | `94.77 (15.7%)` | `67.00 (24.2%)` | `130.84 (12.4%)` | `Qwen3-4B` `down_proj` |
| `256` | `2560` | `9728` | `233.49 (51.5%)` | `305.14 (39.4%)` | **`250.32 (48.1%)`** | `Qwen3-4B` `down_proj` |

**Dispatch Crossover Proof:** At `M = 16`, dequantizing to FP16 + calling hipBLAS in `llama.cpp` is **~1.8×–2.4× slower** than direct quantized `MMQ`. At `M = 256`, switching `down_proj` to FP16 hipBLAS becomes **`18.0%` (`Qwen3-4B`) and `26.2%` (`GLM-4.7-Flash`) faster** than default `MMQ`.

---

## 2. Suite B: Real GGUF `Q4_K / Q6_K` Single-Expert Cold-Pool Timings

Measured over a `≥ 512 MiB` distinct-address weight pool with L2 cache flush before each captured HIP stream group (double-precision CPU reference verified):

| Model & Real GGUF Layer | `N × K` | Row Bytes | `M=1` (`μs`) | `M=16` (`μs`) | `M=256` (`μs`) | `M=16` Cold SOL (`μs`) | **`M=16` SOL / Measured** |
|---|---|---:|---:|---:|---:|---:|---:|
| `Qwen4-35B` `Q4_K` (L0) | `2048 × 512` | `288` | `7.402` | `11.079` | `25.837` | `0.683` | **`6.16%`** |
| `MiniCPM5-15B` `Q4_K` (L3) | `2048 × 512` | `288` | `7.410` | `11.085` | `25.831` | `0.683` | **`6.16%`** |
| `MiniCPM5-15B` `Q6_K` (L1) | `2048 × 512` | `420` | `8.352` | `11.415` | `26.015` | `0.996` | **`8.72%`** |
| `GLM-4.7-Flash` `Q4_K` (L5) | `2048 × 1536` | `864` | `9.291` | `19.362` | `72.400` | `2.048` | **`10.58%`** |
| `GLM-4.7-Flash` `Q6_K` (L1) | `2048 × 1536` | `1260` | `10.711` | `20.692` | `60.065` | `2.987` | **`14.43%`** |

Fine-grained sweep on `GLM-4.7-Flash` `Q4_K` (`2048 × 1536`) across `M = 1..256`:
- `M = 1`: `9.29 μs` (`22.04%` SOL) → `M = 8`: `15.60 μs` (`13.13%`) → `M = 16`: `19.36 μs` (`10.58%`) → `M = 17`: `21.58 μs` (`9.49%`) → `M = 32`: `22.04 μs` (`9.29%`) → `M = 256`: `72.40 μs` (`20.99%`).

---

## 3. Dense `Qwen3.8-27B` Discrete Dispatch Cliffs (`M = 16 → 17` and `M = 128 → 129`)

Standalone `ggml_mul_mat` timings (`μs`) on extracted `Qwen3.8-27B` Layer 0/1 matrices (`gate/up`: `17408 × 5120`; `down`: `5120 × 17408`):

| `M` (Input Tokens) | `gate_proj Q4_K` | `up_proj Q6_K` | `down_proj Q4_K` | `down_proj Q6_K` | Active HIP Kernel Path |
|---:|---:|---:|---:|---:|---|
| `1` | `80.9` | `74.9` | `82.2` | `71.2` | `MMVQ` (vector path) |
| `16` | `121.6` | `136.8` | `136.8` | `150.5` | Narrow-column `WMMA` MMQ |
| **`17`** *(+1 token!)* | **`186.0` (`+53%`)** | **`266.8` (`+95%`)** | **`245.8` (`+80%`)** | **`348.2` (`+131%`)** | General `MMQ` tile transition |
| `128` | `497.5` | `781.0` | `619.7` | `935.7` | `MMQ` (`tile=128` for `Q4_K`; direct MMQ for `Q6_K`) |
| **`129`** *(+1 token!)* | **`741.4` (`+49%`)** | **`929.4` (`+19%`)** | **`868.5` (`+40%`)** | **`908.9` (`-2.9%`)** | `Q4_K` switches to `tile=96`; `Q6_K` switches to Dequant + hipBLAS |
| `256` | `948.5` | `1,238.7` | `1,101.9` | `1,155.0` | `Q4_K` MMQ / `Q6_K` Dequant + hipBLAS |

**Why This Matters for Dense & MoE Layers:** On these dense `Qwen3.8-27B` matrices, crossing `M = 16 → 17` jumps latency by **`53%–131%`** for a single extra token, while crossing `M = 128 → 129` shifts `Q4_K` tile width (`+40%–49%`) and switches `Q6_K` to Dequant + hipBLAS (`+19%` on `up_proj`, `-2.9%` on `down_proj`).
