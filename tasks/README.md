# Benchmark Task Library & Extensible Suites

All tasks live as **flat, self-contained directories** under `tasks/<task_id>/`—just like `apps/<name>/` in `AMD-AIM/creative-factory-apps`. Adding a new task in the future never requires moving existing folders or invalidating historical submissions.

Instead of hardcoding a rigid `core/` directory, **[`suites.json`](suites.json)** groups tasks into versioned suites with backward compatibility and forward extensibility:

---

## 1. Suite Taxonomy (`tasks/suites.json`)

| Suite ID | Role | Included Tasks | Who Runs It? |
|---|---|---|---|
| **`standard-v1`** | **Primary Cross-Harness Shared Baseline** | [`T1-spec-review-qa`](T1-spec-review-qa/), [`T2-workspace-bugfix`](T2-workspace-bugfix/), [`T3-log-triage-brief`](T3-log-triage-brief/) | **Every contributor & every Harness** (Desktop GUIs like `WorkBuddy` & `CPM-o Desktop`, IDE extensions like `Roo Code*`, and CLIs like `DSH`, `OpenClaw*`, `OpenCode*`, `Aider*`). |
| **`rocm-backend-v1`** | **ROCm Backend & HIP Kernel Specialty Suite** *(Forward-Extensible)* | [`B1-hip-reduction-opt`](B1-hip-reduction-opt/) *(extensible to `B2` GEMM tiling, `B3` `ggml-hip` dispatch, `B4` ROCm packaging fixes)* | Coding / terminal Agent Harnesses executing on a ROCm development host with `hipcc`. Evaluates how well a local ROCm-powered Agent can optimize ROCm/HIP code itself. |
| **`stress-v1`** | **High-Constraint Stress & Regression Suite** | [`S1-policy-revision-strict`](S1-policy-revision-strict/), [`S2-event-queue-strict`](S2-event-queue-strict/), [`S3-schedule-repair-strict`](S3-schedule-repair-strict/) | Preserves the Round-1 72-session W7900D strict stress benchmarks (`A/B/C`) for backward compatibility and upper-bound reasoning stress tests. |

---

## 2. Flat Task Directory Index

| Task ID | Suite | Domain | Turns & Tool Loop | Primary ROCm Mechanism Stressed | Automated Grader (`0–100`) |
|---|---|---|---|---|---|
| **`T1-spec-review-qa`** | `standard-v1` | Office & Tech Spec Audit | 3 user turns + file write | Long Turn-1 Prefill (measure actual input) + Turn 2/3 Prefix Cache retention vs. single-slot eviction | `python3 tasks/T1-spec-review-qa/grade.py <ws>` |
| **`T2-workspace-bugfix`** | `standard-v1` | Software Engineering | 1 prompt → multiple tool turns (`read → unittest → edit → unittest`) | Multi-turn tool-return small-`M` MoE routing (`50–250` incremental tokens) & Prefix Cache reuse | `python3 tasks/T2-workspace-bugfix/grade.py <ws>` |
| **`T3-log-triage-brief`** | `standard-v1` | Performance Ops & Reporting | 1 prompt → CSV reads + a structured report | Long-output Decode `tok/s` (check output length and the visible stream separately) | `python3 tasks/T3-log-triage-brief/grade.py <ws>` |
| **`B1-hip-reduction-opt`** | `rocm-backend-v1` | **ROCm / HIP Kernel Tuning** | 1 prompt → `hipcc` build → baseline run → LDS/wavefront optimization → verify | End-to-end AI-assisted GPU kernel engineering (`global atomic → coalesced LDS/wavefront reduction`) | `python3 tasks/B1-hip-reduction-opt/grade.py <ws>` |
| **`S1-policy-revision-strict`** | `stress-v1` | Strict Long-Text Lookup | 3 turns, strict no-tool cap | Long-context accuracy & strict budget compliance (formerly `v1` Task `A`) | Historical binary rubric below |
| **`S2-event-queue-strict`** | `stress-v1` | Strict State-Machine Fix | Up to 12 requests, 56 hidden sequence checks | Multi-step debugging under tight token budget (formerly `v1` Task `B`) | Historical binary rubric below |
| **`S3-schedule-repair-strict`** | `stress-v1` | Combinatorial Reasoning | Single turn, 4,096-token budget | Exposed MoE `ubatch 256 → 128` reasoning degradation (`8/12 → 0/12` pass; formerly `v1` Task `C`) | Historical binary rubric below |

---

## 3. Mandatory Sandbox Isolation Rule

Always copy `tasks/<task_id>/workspace/` (or `initial/` for `S2`) to a fresh temporary directory **outside** this repository (e.g., `/tmp/rocm_agent_bench/<run_id>/`) before starting a run. Never point an Agent directly at `tasks/<task_id>/` inside the repository where `grade.py` resides.

## 4. Historical binary rubric

Keep the original Chinese stress inputs unchanged to preserve the measured token sequences. S1 and S3 start in empty workspaces and disallow tool use. S2 receives only `initial/`. The harness keeps its usual tool definitions. Use a new offline session for each task. The first user turn restricts access to the supplied workspace and disallows network access, background jobs, secrets and delegation.

- **S1.** Send the three turns one at a time in the same conversation. Require the correct values and source paragraphs for all eight components, then the correct exception and the corrected row. Each user turn has a combined generation cap of 768 tokens.
- **S2.** Require the permitted edits, passing original tests, a regression that fails before and passes after the fix, the independent event-prefix checks, a final reply and compliance throughout. The limits are 12 model requests, 1,536 generated tokens per request and 8,192 in total. Only the public tests ship here. Label any new public-only check accordingly.
- **S3.** Require a conflict diagnosis and a feasible schedule attaining both optimization objectives within 4,096 generated tokens, including reasoning. Equivalent optima count.

The original strict task limit was 720 seconds. All three historical tasks used binary acceptance. The 4 × 25 checkpoints apply to the new T and B exercises.
