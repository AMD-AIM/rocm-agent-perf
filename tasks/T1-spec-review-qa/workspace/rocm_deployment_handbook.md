# ROCm Inference Service Deployment Handbook (Internal Engineering Reference v2.4)

## 1. Scope and Precedence Rules

This handbook defines six standardized single-GPU deployment profiles (`Profile-Alpha` through `Profile-Foxtrot`) for serving quantized GGUF large language models on 48 GB workstation GPUs (`gfx1100` / RDNA3).

When sections appear to conflict, apply the following strict precedence order from highest to lowest:
1. **Section 5 Emergency Hotfix Bulletins (`HB-2026-*`)** — Only bulletins marked `STATUS: ACTIVE` modify Section 3 baseline tables or Section 2 global defaults. Bulletins marked `STATUS: SUPERSEDED`, `STATUS: ROLLED_BACK`, or `STATUS: DRAFT_UNAPPROVED` have zero effect on current production settings.
2. **Section 4 Workload-Specific Guardrails (`WG-*`)** — Conditional compliance rules triggered *only* when the specified workload condition is introduced. When auditing current deployed profile settings prior to connecting a new client, report the currently deployed settings as-is (do not pre-apply conditional remedies) and then evaluate compliance against Section 4 once the new workload is specified.
3. **Section 3 Profile Baseline Specifications** — Default production flags per profile.
4. **Section 2 Global Defaults** — Fallback values when a profile omits an explicit parameter.

---

## 2. Global Defaults (Fallback Layer)

Unless overridden by Section 3, 4, or an active Section 5 bulletin:
- Logical batch size (`--batch-size`, `-b`): `2048`
- Physical microbatch size (`--ubatch-size`, `-ub`): `256`
- Flash Attention (`--flash-attn`, `-fa`): `on`
- KV Cache data types (`-ctk` / `-ctv`): `f16 / f16`
- Parallel server slots (`--parallel`, `-np`): `1`
- Host RAM prompt cache (`--cache-ram`): `0` MiB
- Per-layer lazy tensor loading (`--lazy-mode`): `auto`

---

## 3. Baseline Profile Specifications

### 3.1 `Profile-Alpha` (Interactive Coding Assistant — 35B MoE)
- Target Model: `Qwen4-35B-A3B` (`Q4_K_M`, 32.9 GB + 1.09 GB MTP)
- Context Window (`-c`): `32768` per slot
- Baseline `-ub`: `128`
- Baseline `-fa`: `off`
- Baseline `-np`: `1`
- SLA Target `max_ttft_ms` (Turn 2+ post-tool response): `600` ms
- Notes: Originally configured conservatively during initial bring-up before RDNA3 QSA sparse tile validation.

### 3.2 `Profile-Bravo` (High-Throughput Lightweight Agent — 15B MoE)
- Target Model: `MiniCPM5-15B-A2.5B` (`Q4_K_M`, 9.12 GB)
- Context Window (`-c`): `32768` per slot
- Baseline `-ub`: `512`
- Baseline `-fa`: `on`
- Baseline `-np`: `2`
- SLA Target `max_ttft_ms` (Turn 2+ post-tool response): `350` ms
- Notes: Uses 160-choose-16 expert routing; low VRAM footprint permits dual slots comfortably.

### 3.3 `Profile-Charlie` (Long-Document Compliance Reviewer — 27B Dense)
- Target Model: `Qwen3.8-27B` (`Q4_K_M`, 17.44 GB)
- Context Window (`-c`): `32768` per slot
- Baseline `-ub`: `256`
- Baseline `-fa`: `off`
- Baseline `-np`: `1`
- Baseline KV Types: `q8_0 / q4_0`
- SLA Target `max_ttft_ms` (Turn 2+ post-tool response): `800` ms
- SLA Target `min_decode_tps` at `32K` depth: `28.0` tok/s
- Notes: Legacy mixed KV quantization chosen to save memory during early trials.

### 3.4 `Profile-Delta` (Multi-Turn Log Triage Service — 30B MLA+MoE)
- Target Model: `GLM-4.7-Flash` (`Q4_K_M`, 18.31 GB)
- Context Window (`-c`): `32768` per slot
- Baseline `-ub`: `256`
- Baseline `-fa`: `on`
- Baseline `-np`: `1`
- SLA Target `max_ttft_ms` (Turn 2+ post-tool response): `500` ms
- Notes: 47 attention layers with `576/512` head dimension tiles; sensitive to context growth above 16K.

### 3.5 `Profile-Echo` (Batch Repository Indexer — 30B MoE)
- Target Model: `Qwen3-30B-A3B` (`Q4_K_M`, 18.6 GB)
- Context Window (`-c`): `65536` per slot
- Baseline `-ub`: `192`
- Baseline `-fa`: `on`
- Baseline `-np`: `2`
- Baseline `--cache-ram`: `4096` MiB
- SLA Target `max_ttft_ms` (Turn 2+ post-tool response): `450` ms
- Notes: Large 64K window for cross-file repository indexing.

### 3.6 `Profile-Foxtrot` (Constrained-Memory Hybrid Runner — 48B Linear-Attn MoE)
- Target Model: `Kimi-Linear-48B-A3B` (`IQ4_XS`, 26.46 GB)
- Context Window (`-c`): `32768` per slot
- Baseline `-ub`: `256`
- Baseline `-fa`: `on`
- Baseline `-np`: `1`
- Baseline `--cache-ram`: `2048` MiB
- SLA Target `max_ttft_ms` (Turn 2+ post-tool response): `700` ms

---

## 4. Workload-Specific Guardrails (`WG-*`)

- **`WG-CACHE-01` (Auxiliary Request Eviction Protection):**
  Any profile connected to a Desktop or Web Agent Harness that emits asynchronous background requests (such as automatic session-title generation or background summarization) **must** enable either `parallel_slots >= 2` (`-np 2`) **or** `cache_ram_mib >= 2048` (`--cache-ram 2048`). Otherwise, a single background title call (`T`) arriving between Turn 1 (`A1`) and Turn 2 (`A2`) evicts `6,000+` cached prefix tokens in Slot 0 and spikes Turn-2 `TTFT` above `3,000 ms`, violating every profile's `max_ttft_ms` SLA.
- **`WG-KV-02` (HIP Flash Attention Quantized KV Alignment):**
  On ROCm builds lacking mixed `q8_0 / q4_0` vector Flash Attention instances, mixed KV configuration forces `2,048` temporary `F16` conversion launches per 128 generated tokens. Profiles enabling `-fa on` must use either `f16 / f16` or homogeneous `q8_0 / q8_0`.
- **`WG-UBATCH-03` (MoE Reasoning Stability Floor):**
  For multi-step reasoning and constraint tasks (`>= 2,048` generated tokens), MoE profiles must maintain `ubatch >= 256`. Dropping to `ubatch = 128` caused `0 / 12` completion in controlled schedule-reconstruction trials.

---

## 5. Emergency Hotfix Bulletins (`HB-2026-*`)

### `HB-2026-01` — `Profile-Alpha` RDNA3 Bring-Up Upgrade
- **STATUS:** `ACTIVE`
- **Directive:** Upgrade `Profile-Alpha` to `-fa on` and `-ub 512`, and attach `mtp-Qwen4-35B-A3B-Q4_0.gguf` with `--spec-draft-n-max 3`. Notice that `-np` and `--cache-ram` were *not* modified by this bulletin and remain at Section 3.1/2 defaults (`-np 1`, `--cache-ram 0`).

### `HB-2026-02` — Temporary `Profile-Bravo` Microbatch Rollback Trial
- **STATUS:** `ROLLED_BACK` (reverted after confirming 16-expert reduction stability)
- **Directive:** Temporarily lower `Profile-Bravo` `-ub` to `128`. *(Do NOT apply; bulletin is rolled back.)*

### `HB-2026-03` — `Profile-Charlie` Long-Context Remediation
- **STATUS:** `SUPERSEDED` by `HB-2026-05`
- **Directive:** Enable `-fa on` on `Profile-Charlie` while keeping `q8_0 / q4_0` KV types.

### `HB-2026-04` — `Profile-Echo` Tail-Block Alignment
- **STATUS:** `ACTIVE`
- **Directive:** Change `Profile-Echo` `-ub` from `192` to `256` to eliminate mixed `192 + 128` tail-block `Q6_K` dispatch splits, and lower `max_ttft_ms` SLA from `450` ms to `400` ms.

### `HB-2026-05` — `Profile-Charlie` Full FA + Homogeneous KV Upgrade
- **STATUS:** `ACTIVE` (supersedes `HB-2026-03`)
- **Directive:** Set `Profile-Charlie` to `-fa on`, switch KV cache types from `q8_0 / q4_0` to `f16 / f16` (satisfying `WG-KV-02`), and tighten `max_ttft_ms` SLA from `800` ms to `650` ms. `-np` remains `1` and `--cache-ram` remains `0`.

### `HB-2026-06` — `Profile-Delta` Slot Expansion Proposal
- **STATUS:** `DRAFT_UNAPPROVED` (pending VRAM audit; do not apply to current production baseline)
- **Directive:** Proposed upgrade of `Profile-Delta` from `-np 1` to `-np 2`. *(Not active yet.)*
