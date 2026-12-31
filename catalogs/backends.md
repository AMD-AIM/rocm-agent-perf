# Inference Backend Catalog (`<backend_id>`)

Every submission folder uses a **four-segment key**:

```text
submissions/<harness_id>__<model_id>__<backend_id>__<gpu_id>/
```

Including `<backend_id>` as a first-class identifier ensures that future evaluations across **`llama.cpp`**, **`vLLM`**, or **`SGLang`** on AMD ROCm never collide in Git.

---

## ROCm Inference Backends & Current Verification Readiness

| Backend ID | Engine | Weight Formats | Submission Status | `Stage 0 → Stage 1` Scope & RDNA3 (`gfx1100`) Boundaries |
|---|---|---|---|---|
| **`llamacpp`** | [llama.cpp](https://github.com/ggml-org/llama.cpp) HIP | GGUF `Q4_K_M` | Active | [Fixed flags](../AGENT_PLAYBOOK.md) with `-fa off` and `-fa on`, one 32K slot, `-lv 4` and full ROCm0 offload. No draft. |
| **`vllm`** | [**`vLLM`**](https://github.com/vllm-project/vllm) (`vllm serve` on ROCm) | `Safetensors` (verify specific AMD quantization support; note upstream vLLM marks standard AWQ/GPTQ/Marlin unsupported on ROCm) | **Reserved ID (Pending Log Adapter & RDNA3 Serving Gate)** | `gfx1100` is listed in vLLM's ROCm matrix and custom symmetric INT4 GEMM microbenchmarks were verified on W7900D, but full-model `vllm serve` tool-calling + native log parser must be validated before opening formal leaderboard submissions. |
| **`sglang`** | [**`SGLang`**](https://github.com/sgl-project/sglang) (`sglang.launch_server`) | `Safetensors` (`BF16`, `FP8`, supported quant layouts) | **Reserved ID (Pending RDNA3 Enablement & Log Adapter)** | Upstream ROCm docs primarily target Instinct (CDNA); RDNA3 (`gfx1100` wavefront-32) kernel coverage and accuracy must be verified per release before accepting formal packages. |

---

## Cross-Backend Comparison Rule

All contributors in the current round must use **`llamacpp`**. Once a `vllm` or `sglang` adapter and log verifier are added to `tools/`, cross-backend runs with different weight formats (e.g., `GGUF Q4_K_M` vs. `Safetensors INT4/FP8`) are evaluated as **complete deployment-stack comparisons** rather than single-variable kernel comparisons.
