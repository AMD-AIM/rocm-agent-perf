# Stage 2 Case Study: 16-Expert MoE Weighted Reduction Fusion on ROCm (`MiniCPM5-15B-A2.5B`)

**Target Model:** `MiniCPM5-15B-A2.5B` (`Q4_K_M`, 27 routed layers, `160` experts choose **`k = 16`** per token)
**Engine Baseline:** `llama.cpp` commit `5b90097e94a2` on **AMD Radeon PRO W7900D (`gfx1100`, ROCm 7.2.4)**

---

## 1. Hotspot Discovery from `rocprofv3` Timelines

While profiling `Qwen4-35B-A3B` (`k = 8`) and `GLM-4.7-Flash` (`k = 4`), expert outputs at the end of each MoE layer were combined by a single fused weighted-sum kernel (`moe_weighted_reduction`).

On **`MiniCPM5-15B-A2.5B` (`k = 16`)**, however, every MoE layer instead launched **three separate GPU kernels**: one broadcast multiplication followed by two tree-addition kernels (`549` aggregation nodes during a short prefill trace and `567` nodes across 7 decode steps).

### Root Cause in `ggml-cuda/fusion.cu`

Inspecting `ggml/src/ggml-cuda/fusion.cu` (`lines 934–950` and `1010–1017`):
- The generic short-list subgraph matcher uses a fixed node-index buffer requiring `< 32` nodes, computing `node_count = 2*k + mul_count - 1` (reaching `2k + 1` on multi-multiply variants).
- For `MiniCPM5`'s single-multiply FP32 weighted reduction (`mul_count = 1`, `k = 16`), the subgraph has **`2(16) + 1 - 1 = 32` nodes**—which fails `< 32` by a single node (`k = 15` gives `30 < 32` and fuses cleanly) and silently falls back to 3 unfused kernel dispatches per layer!

---

## 2. Microbenchmark & Numerical Equivalence Trap (`v1` vs. `v2`)

Testing 2,048-channel synthetic FP32 expert activations across batch widths `1, 16, 64, 256` (two interleaved processes × 31 captured HIP event groups; left shows direct call to existing fused kernel vs. unfused graph, right shows isolated `v2` matcher build `libggml-hip` SHA-256 `95c5983329b9d8ff3189ab9ece3ef25662c9a9892c87473bb6fb5c14e7bb2cee`):

| Input Width (`tokens`) | Unfused → Direct Fused (`μs`) | Isolated `v2` Build (`Control → Fused μs`) | **`v2` Kernel Speedup** |
|---:|---|---:|---:|
| `1` (Decode step) | `10.70 → 5.54` | `10.67 → 5.57` | **`1.92×`** |
| `16` (Small tool return) | `15.12 → 5.68` | `15.10 → 5.72` | **`2.64×`** |
| `64` | `31.86 → 10.73` | `31.86 → 10.60` | **`3.01×`** |
| `256` (`ubatch=256`) | `100.96 → 27.78` (`3.63×`) | `101.11 → 27.46` | **`3.68×`** |

### Why Patch `v1` Failed Strict Equivalence—and How `v2` Fixed It

- **Patch `v1` (Scoped `k = 16` matcher with default compiler flags):**
  Passed standard relative-error tolerance checks (`PPL` shifted slightly from `1.7443 → 1.7422`), **but** on a 21,665-token greedy retrieval test, one output value changed (`90 → 78`)! Across `690,176` standalone FP32 outputs, **`406,271` values were floating-point unequal** to the unfused `mul + add` reference (`208,555` by exactly `1 ULP` and `197,716` by `> 1 ULP`) because `amdclang++` contracted `a * w + acc` into hardware FMA (`fmaf`) inside the fused kernel.
- **Patch `v2` (Scoped `k = 16` single-multiply FP32 matcher using existing full `ggml.c` graph checks + `-ffp-contract=off` on the reduction compilation unit + intermediate-user safety guard):**
  1. Preserves unfused 3-node execution whenever any intermediate weighted product is referenced by another graph node or marked as a graph output (verified via buffer-poisoning negative test).
  2. Disables FMA contraction on the reduction compilation unit so floating-point rounding matches separate `mul` then `add`.
  3. **Result:** **`690,176 / 690,176` (`100%`) floating-point value equality**, identical `1.7443` perplexity, and **`4 / 4` byte-for-byte identical greedy readbacks** at `7,265` and `21,665` tokens! (Note: changing compilation flags on the reduction unit affects other $k$-way reductions in that unit and requires cross-model validation before upstreaming.)

---

## 3. End-to-End Model & Live Agent Verification (`v2` vs. Stock)

Because the reduction step accounted for `~4%` of total prefill GPU kernel time (`16.30 ms → 6.16 ms` in profiled trace), Amdahl's Law predicts a `~2.5%–3.0%` whole-model gain—which matched live unprofiled measurements almost exactly:

| Verification Level | Workload | Stock ROCm | Patched `v2` ROCm | **Measured Delta** | Equivalence Gate |
|---|---|---|---|---:|---|
| `llama-bench` | `pp4096` Prefill | `3,762.77 tok/s` | **`3,872.08 tok/s`** | **`+2.91%`** (`-30.73 ms`) | Unprofiled interleaved processes (`n=2×5`) |
| `llama-bench` | `tg128 @ d=8192` Decode | `145.20 tok/s` | **`149.40 tok/s`** | **`+2.90%`** (`-24.83 ms`) | Unprofiled interleaved processes (`n=2×5`) |
| Frozen Agent Replay | `Pi*` 12-request Task B trace | `14.146 s` | **`13.774 s`** | **`-2.64%`** (`-372.8 ms`) | `24 / 24` requests exact token match |
| Frozen Agent Replay | `DSH` 12-request Task B trace | `19.750 s` | **`19.282 s`** | **`-2.37%`** (`-468.0 ms`) | `24 / 24` requests exact token match |
| **Live Native Agent** | `Pi*` Task C reasoning | `23.843 s` | **`23.123 s`** | **`-3.02%`** (`-0.72 s`) | Both pairs passed; identical output & work |
| **Live Native Agent** | `DSH` Task C reasoning | `27.677 s` | **`26.914 s`** | **`-2.76%`** (`-0.76 s`) | Both pairs passed; identical output & work |

**Pedagogical Takeaway:** This case illustrates the complete ROCm performance engineering loop—from a real multi-turn Agent trace (`rocprofv3`) to a concrete C++ fusion-matcher boundary (`32` nodes vs. `< 32` in `fusion.cu`), an FMA rounding divergence, a value-verified fix, and an honest Amdahl's-Law end-to-end validation (noting also that 8 native runs on the harder `S2`/B task did not pass on either stock or `v2`, so application-level speedup is claimed only on passing `S3`/C pairs).

**Scope of delivery.** All eight additional native S2 repair attempts across the two clients and two builds failed the complete rubric. The matched replay timings in this table describe server work only. The [Round 1 archive](../round1-stress-study/README.md) reports the passing S3 comparisons separately.
