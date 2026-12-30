# W7900D MoE Scaling, Real Agent Expert Routing & Qwen4 Architecture Mechanisms

**Hardware:** Single AMD Radeon PRO W7900D (`gfx1100`, 48 GB VRAM), ROCm 7.2.4, `llama.cpp 5b90097e94a2`.

---

## 1. Why Context Scaling Reverses Model Rankings (`Qwen4` vs. `GLM-4.7-Flash` vs. `MiniCPM5`)

At short context (`2K`), `GLM-4.7-Flash` decodes faster than `Qwen4-35B-A3B` (`81.64` vs. `69.18 tok/s`). By `32K` context, their order **reverses** (`47.31` vs. `65.17 tok/s`).

`rocprofv3` device-kernel sums across 7 steady-state decode steps at `2K` vs. `32K` isolate the exact cause:

| Model (`Q4_K_M`) | FA Main Launches / 7 Steps | FA Main Kernel `2K → 32K` (`ms`) | FA Merge `2K → 32K` (`ms`) | Quantized MatVec (`MMVQ`) `2K → 32K` (`ms`) | All Device Kernels `2K → 32K` (`ms`) |
|---|---:|---:|---:|---:|---:|
| `Qwen4-35B-A3B` | `70` (10 QSA layers/step) | `1.285 → 1.539` | `0.415 → 0.428` | `38.093 → 38.155` | **`72.629 → 76.915`** (`+5.9%`) |
| `MiniCPM5-15B-A2.5B` | `196` (28 GQA layers/step) | `1.659 → 12.334` | `0.741 → 1.043` | `19.193 → 19.181` | **`32.914 → 44.012`** (`+33.7%`) |
| `GLM-4.7-Flash` | `329` (47 Attn layers/step, `576/512` head tile) | **`6.703 → 67.595`** | `1.578 → 1.825` | `42.181 → 42.099` | **`65.187 → 126.421`** (`+93.9%`) |

- In `GLM-4.7-Flash`, `MMVQ` expert/linear weight compute stays flat (`~42.1 ms`), while 47-layer full attention grows by **`+60.89 ms`** out of the `+61.23 ms` total increase.
- In `Qwen4-35B-A3B`, 30 layers use constant-state Gated DeltaNet and only 10 layers use QSA sparse attention, keeping attention kernel growth nearly flat up to `32K`.

---

## 2. Real Post-Tool MoE Expert Routing Shapes (`M ≤ 16` Dominates Tool Returns)

Two complementary measurements from Round-1 Task `S2` (B) coding sessions (`llama.cpp 5b90097e94a2`):
- **Server-level incremental prompt sizes (18 native runs across 3 MoEs × 2 Harnesses × 3 repetitions):** Out of `196` follow-up main requests after Turn 1, **`123` (`62.76%`) evaluated `≤ 256` uncached incremental tokens** thanks to Prefix Cache reuse.
- **Per-expert `MUL_MAT_ID` routing distribution (6 full trajectories totaling 71 requests, verified against rendered token counts; table below reports post-Turn-1 follow-up prefill blocks):** When `16` tail tokens in `Qwen4` (`top-8` across `256` experts) enter Layer 0, `128` expert assignments scatter across `79` distinct experts, with the busiest expert receiving only `M = 7` rows! (Note: group frequency does not equal total GPU time share, since grouped `MMQ` kernels batch multiple experts per launch.)

| Model | Routed Layers / Total Experts / Top-$k$ | Down-Proj `N × K` | Non-Empty Expert Groups (`M > 0`) | Groups with `M ≤ 16` | Total Rows Assigned to `M ≤ 16` | Exact `M = 16` Groups Observed |
|---|---|---|---|---:|---:|---:|
| `Qwen4-35B-A3B` | `40 / 256 / 8` | `2,048 × 512` | `225,173` | **`85.22%`** | `42.44%` | `2,677` |
| `MiniCPM5-15B-A2.5B` | `27 / 160 / 16` | `2,048 × 512` | `134,187` | **`62.00%`** | `18.05%` | `2,317` |
| `GLM-4.7-Flash` | `46 / 64 / 4` | `2,048 × 1,536` | `78,842` | **`73.39%`** | `35.83%` | `1,678` |

---

## 3. Three Verified `Qwen4-35B-A3B` Mechanisms on RDNA3 (`W7900D`)

### A. `10.73 GiB` Per-Layer N-Gram Embedding (`PLE`) & `--lazy-mode auto`

`per_layer_token_embd.weight` contains `160,003,584 × 128` elements stored in `IQ4_NL` (`11,520,258,048` bytes = **`10.73 GiB`**). Main model weights occupy `19,861 MiB` on GPU VRAM.

| `--lazy-mode` | Server Ready (`s`) | Post-Request Host RSS (`MiB`) | GPU VRAM (`MiB`) | First `pp4096` (`ms`) | Repeat `pp4096` (`ms`) |
|---|---:|---:|---:|---:|---:|
| `auto` *(default)* | **`4.36–4.38 s`** | **`1,531–2,000 MiB`** | `21,445 MiB` | `2,242 ms` | `1,924 ms` |
| `off` (Eager resident) | `5.50–14.94 s` *(OS page cache warm vs. colder)* | `12,436–12,448 MiB` | `21,445 MiB` | `2,254 ms` | `1,918 ms` |

**Recommendation:** Keep `--lazy-mode auto` enabled—it reduces post-request host RSS by **`~10.43 GiB`** (`12.15 → 1.72 GiB` mean) with matching steady-state `pp4096` latency.

### B. RDNA3 QSA Sparse Tile Switching Boundary (`Position 4,096 → 4,097`)

`Qwen4` groups KV history into blocks of 4 tokens and selects up to 512 blocks plus tail (`2,048–2,051` active KV positions). In `ggml-cuda/fattn.cu` (`lines 387–392`), the single-query RDNA3 dispatch rejects sparse compression when `2 * n_kv_max > n_kv` (alongside head-shape, minimum-width, and gather predicates).
- At KV length `4,089–4,096`, physical padded `n_kv` is `4,096` (`2 × 2,051 > 4,096` → **`0` sparse compressions/step**).
- At KV length **`4,097`**, physical padded `n_kv` steps up to `4,352` (`2 × 2,051 <= 4,352` → **`10` sparse compressions/step**, one per QSA layer), keeping unprofiled `tg64` latency nearly flat from `4K` (`950.0 ms`) to `16K` (`965.5 ms`).

### C. Multi-Token Prediction (`MTP Q4_0`) Speculative Decoding

Using official `mtp-Qwen4-35B-A3B-Q4_0.gguf` (`1.09 GB`, `+1,080.6 MiB ≈ 1.06 GiB` VRAM peak):
- **Frozen 11-request coding trajectory replay (`S2`/B):**
  - `MTP off`: `40.50 s` wall time
  - `--spec-draft-n-max 1`: `28.31 s` (`96.02%` acceptance: `2,314 / 2,410`, `2/22` strict output matches)
  - **`--spec-draft-n-max 3` (`Stage 1` preset):** **`22.13 s`** (`-45.36%` total wall time, `-52.80%` generation time; **`88.20%` acceptance**: `3,588 / 4,068`, ~`3.65` committed tokens per non-empty draft step, `12/22` strict request matches).
- **Live Native Agent Re-Verification (`24` fresh sessions):**
  - Multi-turn lookup (`S1`/A, `12/12` request pairs strictly matched on prompt, cache, token count & text): `Pi*` improved `10.39 s → 8.79 s` (`66.99 → 150.44 tok/s`), `DSH` improved `14.34 s → 12.91 s` (`66.62 → 144.71 tok/s`).
  - Heavy reasoning (`S3`/C, `Pi*`): Optimal solution delivered in **`32.91 s` vs. `52.94 s`** (`-20.03 s`, **`1.61×` faster**, accompanied by `289` fewer generated tokens per pass; `DSH` hit the 4,096-token cap on both arms).

---

## 4. `ubatch` Reasoning-Stability Trap on MoE Long Generation

Across 24 fresh native Agent sessions on `Task C` (`4,096` token generation budget, 3 MoE models × 2 Harnesses × 2 interleaved repetitions), changing **only** `-ub 256` to `-ub 128` reduced task pass rate from **`8 / 12` passing to `0 / 12` passing** (reproducing frozen replay 24/24 times: either hitting the 4,096-token limit before emitting final JSON or producing conflicting schedule slots). Always re-verify task accuracy—not just `tok/s`—after changing physical batch sizes.
