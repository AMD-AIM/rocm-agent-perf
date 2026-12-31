# Model Catalog (Single-GPU 48 GB ROCm Focus)

This catalog lists candidate **Mixture-of-Experts (MoE)** and **Dense** models deployable on a single **48 GB AMD Radeon GPU** (reference target: **Radeon PRO W7900D**, `gfx1100`, `49,136 MiB` ≈ `47.98 GiB` physical VRAM) via `llama.cpp` ROCm.

> **Unit & Capacity Convention:** File sizes are listed in decimal **`GB`** (`10^9` bytes, matching Hugging Face LFS metadata), while GPU VRAM and host RAM budgets are listed in binary **`GiB` / `MiB`** (`1 GiB = 1,024 MiB`). We explicitly distinguish **Measured W7900D Peak VRAM** (`1-slot 32K, FA=on, ub256, F16 KV`) from **Analytical `1-Slot / 2-Slot 32K` Planning Estimates** on unmeasured candidates.

## Locked-Core (4 Approved Shared Models)

| Model ID | Architecture | Main quantization | Main files |
|---|---|---|---:|
| `qwen4-35b-a3b` | MoE | `Q4_K_M` | 3 |
| `minicpm5-15b-a2.5b` | MoE | `Q4_K_M` | 1 |
| `glm-4.7-flash` | MoE | `Q4_K_M` | 1 |
| `qwen3.8-27b` | Dense | `Q4_K_M` | 1 |

Use all four in `standard-v1` and match the ordered main-file hashes in Section 3. All other models below are calibration or extension candidates. The optional MTP file is reserved for a separate study. Historical memory figures do not guarantee capacity at the full FA-off input.

## 1. Mainstream MoE Candidate Pool (Primary Focus)

| Model ID | Model Name | Total / Active Params | Routing & Architecture | Official / Standard GGUF (`GB`) | W7900D `32K` VRAM (`Measured` vs. `Est. 1S / 2S`) | MTP Speculative Head | Tier & Notes |
|---|---|---|---|---|---|---|
| `qwen4-35b-a3b` | **Qwen4-35B-A3B** | `35B / A3B` *(+20.5B PLE; 55.5B GGUF)* | `40` layers (`256→8` + shared); `30` GDN + `10` QSA sparse attn | [`ggml-org/Qwen4-35B-A3B-GGUF`](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF) `Q4_K_M` (`32.90 GB`, 3 shards) | **Measured 1S:** `20.98 GiB` (`22.05 GiB` w/ MTP)<br>**Est. 2S+MTP:** `~23.0–25.5 GiB` | Locked `Q4_0` (`1.09 GB`, `--spec-type draft-mtp`) | **Locked-Core** |
| `qwen3-30b-a3b` | **Qwen3-30B-A3B** | `30.5B / A3.3B` | `48` layers (`128→8`); standard GQA (`4` KV heads) + thinking toggle | [`Qwen/Qwen3-30B-A3B-GGUF`](https://huggingface.co/Qwen/Qwen3-30B-A3B-GGUF) `Q4_K_M` (`18.56 GB`) | **Est. 1S / 2S:** `~20.3 / ~23.3 GiB` *(unmeasured)* | None locked | **Extension (Tier 1 — Mainstream 30B MoE)** |
| `qwen3-coder-30b-a3b` | **Qwen3-Coder-30B-A3B-Instruct** | `30.5B / A3.3B` | `48` layers (`128→8`); non-thinking coding & tool-tuned template | [`unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF`](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF) `Q4_K_M` (`18.56 GB`) | **Est. 1S / 2S:** `~20.3 / ~23.3 GiB` *(unmeasured)* | None locked | **Extension (Tier 1 — Coding Variant)** |
| `glm-4.7-flash` | **GLM-4.7-Flash** | `~30B / A3B` | `47` layers (`46` routed `64→4` + shared); 47-layer full attention | [`unsloth/GLM-4.7-Flash-GGUF`](https://huggingface.co/unsloth/GLM-4.7-Flash-GGUF) `Q4_K_M` (`18.31 GB`) | **Measured 1S:** `19.19 GiB` (`19,653 MiB`) | Converter supports MTP; no MTP file in locked repo | **Locked-Core** |
| `minicpm5-15b-a2.5b` | **MiniCPM5-15B-A2.5B** | `15B / A2.5B` | `28` layers (`27` routed `160→16`); native tool use & thinking switch | [`openbmb/MiniCPM5-15B-A2.5B-GGUF`](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GGUF) `Q4_K_M` (`9.12 GB`) | **Measured 1S:** `9.93 GiB` (`10,168 MiB`; `121–153 tok/s` `tg128`) | None locked *(Stage-2 16-expert HIP fusion case)* | **Locked-Core** |
| `gemma-4-26b-a4b` | **Gemma-4-26B-A4B-IT** | `26B / A4B` | Cross-family Google MoE with official speculative MTP head | [`ggml-org/gemma-4-26B-A4B-it-GGUF`](https://huggingface.co/ggml-org/gemma-4-26B-A4B-it-GGUF) `Q4_0` (`14.62 GB` + `0.25 GB` MTP) | **Est. 1S:** `~18–21 GiB` *(verify MTP & tool template)* | Official `Q4_0` (`0.25 GB`) | **Tier 2 (Cross-Family MoE + MTP)** |
| `gpt-oss-20b` | **GPT-OSS-20B** | `~21B / A3.6B` | Open-weight MoE using Harmony message/tool format & `MXFP4` weights | [`ggml-org/gpt-oss-20b-GGUF`](https://huggingface.co/ggml-org/gpt-oss-20b-GGUF) `MXFP4` (`12.11 GB`) | **Est. 1S:** `~15–18 GiB` *(verify Harmony tool loop & HIP MXFP4)* | None locked | **Tier 2 (Cross-Family MXFP4 MoE)** |
| `nemotron-3-nano-30b-a3b` | **Nemotron-3-Nano-30B-A3B** | `30B / A3.5B` | Hybrid Mamba-Transformer MoE architecture | [`ggml-org/NVIDIA-Nemotron-3-Nano-30B-A3B-GGUF`](https://huggingface.co/ggml-org/NVIDIA-Nemotron-3-Nano-30B-A3B-GGUF) `Q4_K_M` (`22.42 GB`) | **Est. 1S:** `~23–26 GiB` *(unmeasured)* | None locked | **Tier 2 (Mamba-MoE Hybrid)** |
| `kimi-linear-48b-a3b` | **Kimi-Linear-48B-A3B-Instruct** | `48B / A3B` | Hybrid KDA linear attention + MLA + MoE | [`bartowski/moonshotai_Kimi-Linear-48B-A3B-Instruct-GGUF`](https://huggingface.co/bartowski/moonshotai_Kimi-Linear-48B-A3B-Instruct-GGUF) `IQ4_XS` (`26.47 GB`) | **Est. 1S:** `~29–32 GiB` *(unmeasured on `IQ4_XS`)* | None locked | **Tier 2 (Long-Context Hybrid MoE)** |
| `ernie-4.5-21b-a3b` | **ERNIE-4.5-21B-A3B-Thinking** | `21B / A3B` | Supported via `ernie4-5-moe.cpp` in `llama.cpp` | Community `Q4_K_M` (`13.25 GB`) | **Est. 1S:** `~16–19 GiB` *(verify tool template)* | None locked | **Tier 2 (Cross-Family MoE)** |

### Boundary / Hybrid-Offload MoE Reference (Near or Above Single-48 GB Pure-VRAM Limit at `Q4_K_M`)

- **Hunyuan-A13B-Instruct (`80B / A13B`):** Official [`tencent/Hunyuan-A13B-Instruct-GGUF`](https://huggingface.co/tencent/Hunyuan-A13B-Instruct-GGUF) `Q4_K_M` is `48.78 GB` (`45.43 GiB` before `~4 GiB` KV cache, exceeding single W7900D pure VRAM); requires community `IQ3_M` (`37.28 GB` ≈ `34.72 GiB`) or `--moe-cache` / partial offload.
- **Qwen3-Next-80B-A3B-Instruct (`80B / A3B`):** `Q4_K_M` is `48.73 GB` (`45.38 GiB`, borderline); historical W7900D `llama-bench` used `IQ2_XXS` (`19.30 GB`), where 2-bit quantization risks tool-calling degradation.
- **GLM-4.5-Air (`106B / A12B`):** `Q4_K_M` totals `72.98 GB` across 2 shards; multi-GPU or `--cpu-moe` host-RAM offload study only.

---

## 2. Dense reference and calibration candidates

| Model ID | Model Name | Params | Architecture Notes | Official / Standard GGUF (`GB`) | W7900D `32K` VRAM (`Measured` vs. `Est. 1S / 2S`) | Why Choose This Dense Baseline? |
|---|---|---|---|---|---|---|
| `qwen3.8-27b` | **Qwen3.8-27B** | `27.32B` | Dense FFN + `48` GDN / `16` Attn (`64` blocks; `66/66` in the layer-offload log) | [`bartowski/Qwen3.8-27B-GGUF`](https://huggingface.co/bartowski/Qwen3.8-27B-GGUF) `Q4_K_M` (`17.44 GB`) | **Measured 1S:** `18.36 GiB` (`18,804 MiB`) | **Locked-Core** |
| `qwen3-32b` | **Qwen3-32B** | `32.76B` | Pure Dense Transformer (`64` layers, `8` KV heads × `128` dim, `8 GiB` F16 KV/slot @ 32K) | [`Qwen/Qwen3-32B-GGUF`](https://huggingface.co/Qwen/Qwen3-32B-GGUF) `Q4_K_M` (`19.76 GB`) | **Est. 1S / 2S:** `~26.4 / ~34.4 GiB` *(fits 48 GB W7900D; too large for 24 GB cards at 2S)* | **Pure-Attention Dense Control:** 100% standard attention + dense FFN across all 64 layers. |
| `qwen2.5-coder-32b` | **Qwen2.5-Coder-32B-Instruct** | `32.5B` | Pure Dense (`64` layers, `8` KV heads; non-thinking coding template) | [`Qwen/Qwen2.5-Coder-32B-Instruct-GGUF`](https://huggingface.co/Qwen/Qwen2.5-Coder-32B-Instruct-GGUF) `Q4_K_M` (`19.85 GB` single file) | **Est. 1S / 2S:** `~26.5 / ~34.5 GiB` *(unmeasured)* | **Non-Thinking Coding Benchmark:** Eliminates variable `<think>` length when isolating pure coding tool loops. |
| `glm-4-32b-0414` | **GLM-4-32B-0414** | `32.6B` | Pure Dense (`61` layers, `2` KV heads × `128` dim → compact `~1.9 GiB` KV/slot) | [`unsloth/GLM-4-32B-0414-GGUF`](https://huggingface.co/unsloth/GLM-4-32B-0414-GGUF) `Q4_K_M` (`19.68 GB`) | **Est. 1S / 2S:** `~20.2 / ~22.1 GiB` *(unmeasured)* | **Non-Qwen Dense Reference:** Low GQA KV footprint leaves >25 GiB headroom on W7900D even at 2 slots. |
| `gemma-3-27b-it` | **Gemma-3-27B-IT** | `27.0B` | Sliding-window + global GQA Dense (load text GGUF only, omit `mmproj`) | [`ggml-org/gemma-3-27b-it-GGUF`](https://huggingface.co/ggml-org/gemma-3-27b-it-GGUF) `Q4_K_M` (`16.55 GB`) | **Est. 1S:** `~19–22 GiB` *(verify tool template)* | **Global Dense Control:** Tests non-Qwen/GLM sliding-window KV behavior. |
| `qwen3-14b` / `qwen3-4b` | **Qwen3-14B / Qwen3-4B** | `14.8B / 4.0B` | Standard Dense (`40` / `36` layers, `8` KV heads → `5.0` / `4.5 GiB` KV/slot @ 32K) | [`Qwen/Qwen3-14B-GGUF`](https://huggingface.co/Qwen/Qwen3-14B-GGUF) (`9.00 GB`) / [`Qwen/Qwen3-4B-GGUF`](https://huggingface.co/Qwen/Qwen3-4B-GGUF) (`2.50 GB`) | **Est. 14B 1S/2S:** `~13.4 / ~18.4 GiB`<br>**Measured 4B 1S:** `~6.86 GiB` (`2.32` model + `4.50` KV) | **Calibration & 16 GB Consumer GPU Tier:** Fast harness connectivity smoke tests (not substitutes for 27B–35B rankings). |
| `minicpm4.1-8b` | **MiniCPM4.1-8B** | `8B` class | Smaller dense candidate from a separate model family | [OpenBMB GGUF](https://huggingface.co/openbmb/MiniCPM4.1-8B-GGUF), file and quantization pending | Unmeasured. Check 32K per slot on the selected file. | Test tool round trips, context retention and the reasoning switch before selection. No MTP head is locked. |

---

## 3. File Lock Registry (SHA-256 Verification Table)

| Model ID | File Name | HF Revision | Exact Bytes | SHA-256 | Verification Level |
|---|---|---|---:|---|---|
| `qwen4-35b-a3b` | `Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf` | `3491e7cd686ae33d406931faf76db98fc6cb9c06` | `10,948,032` | `3541f3a49fa532033534566924d059f408365636fb0bb7e43743e3a1868e972c` | Disk + W7900D Verified |
| `qwen4-35b-a3b` | `Qwen4-35B-A3B-Q4_K_M-00002-of-00003.gguf` | `3491e7cd686ae33d406931faf76db98fc6cb9c06` | `27,989,660,224` | `5adee87dac6970b651dae0221d822f8ffbe99f3dbd49b9f654c750ae091a0634` | Disk + W7900D Verified |
| `qwen4-35b-a3b` | `Qwen4-35B-A3B-Q4_K_M-00003-of-00003.gguf` | `3491e7cd686ae33d406931faf76db98fc6cb9c06` | `4,897,230,240` | `70d8ede707bb6c36bdd91c3d728b76378e61a991177cdcc7b65bee70dde5f5e7` | Disk + W7900D Verified |
| `qwen4-35b-a3b` *(MTP)* | `mtp-Qwen4-35B-A3B-Q4_0.gguf` | `3491e7cd686ae33d406931faf76db98fc6cb9c06` | `1,087,188,640` | `a0ffbc982c16e9a51d47a1cd71259ee1aef68bcf37f1435b1d6df23949e2ae57` | Disk + W7900D Verified |
| `minicpm5-15b-a2.5b` | `MiniCPM5-15B-A2.5B-Q4_K_M.gguf` | `b88a7997e986940c7c55bb6f584ff73d2322ae66` | `9,115,883,936` | `658e7b698a9ad0a7bd061b9a676a48c5c6acc0cf8bb98e327d6b3c8b306cf523` | Disk + W7900D Verified |
| `glm-4.7-flash` | `GLM-4.7-Flash-Q4_K_M.gguf` | `0d32489ecb9db6d2a4fc93bd27ef01519f95474d` | `18,312,339,808` | `29837ed2c0fc5f51981adf8ac8083fcf80743c598381f13e9f06cbad0498b174` | Disk + W7900D Verified |
| `qwen3.8-27b` | `Qwen3.8-27B-Q4_K_M.gguf` | `87410e7b9a5c21e6ca70c0c9cc5237de909fe621` | `17,442,399,968` | `880a52af8317974f7b4b064a6bc29ff49e188b91aa218e08eea3078b6b1cc673` | Disk + W7900D Verified |
| `qwen3-4b` | `Qwen3-4B-Q4_K_M.gguf` | `bc640142c66e1fdd12af0bd68f40445458f3869b` | `2,497,280,256` | `7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5` | Disk + W7900D Verified |
| `qwen3-30b-a3b` | `Qwen3-30B-A3B-Q4_K_M.gguf` | `e4d4bafdfb96a411a163846265362aceb0b9c63a` | `18,556,685,824` | `0d003f6662faee786ed5da3e31b29c978de5ae5d275c8794c606a7f3c01aa8f5` | HF LFS Metadata *(Verify `sha256sum` on Download)* |
| `qwen3-32b` | `Qwen3-32B-Q4_K_M.gguf` | `938a7432affaec9157f883a87164e2646ae17555` | `19,762,149,024` | `efd971561896866f0e910cce52761ca77b1b138090c7f15fe284676d57d1f689` | HF LFS Metadata *(Verify `sha256sum` on Download)* |
