# Benchmark tasks

[The suite manifest](suites.json) selects `standard-v1`. [The task lock](tasks.lock.json) covers all seven exercises, shared grading code and the suite definition, including historical prompts, initial files and the incident log. Verify with `python3 tools/ci_verify.py` before every batch. `python3 tools/task_lock.py` prints the computed manifest for release review. Never refresh the lock to excuse a changed run.

## Standard tasks

Use a fresh isolated copy of `workspace/` per attempt. Keep the checkout, graders and captures outside the agent's reach. Send each turn exactly once and in order. See [the playbook](../AGENT_PLAYBOOK.md) for commands. Each task requires a complete pass.

| Task | Input | Acceptance |
|---|---|---|
| [T1](T1-spec-review-qa/) | English deployment handbook, 36 sections, three turns in a single session | Six-row release table, two initial readings with section numbers, corrected decision and total. Only final strings count. No tools. |
| [T2](T2-workspace-bugfix/) | About 100 lines of Python in `perf_rollup` | Original tests intact, new red then green tests, both edge mutations detected, independent boundaries and event prefixes |
| [T3](T3-log-triage-brief/) | Valid and void cluster batches | Weighted counts, rates and priority, four sections and 1,350–1,650 effective tokens. Use `triage_report.md` or one captured final answer. |

### Offline length validation

The first prompt already includes the full handbook. `python3 tools/build_handbook.py` reproduces both files. The table counts the exact UTF-8 text and a reference render containing 23 tool definitions, including the model's start token where applicable. Each encoder first reproduced the prior reference token sequence exactly. Verify the actual client render separately. A different system message or schema can consume the remaining space.

| Model | Handbook | First prompt | Full render | Remaining to 24,576 | Clean sample report |
|---|---:|---:|---:|---:|---:|
| Qwen4-35B-A3B | 18,347 | 18,417 | 24,403 | 173 | 1,465 |
| MiniCPM5-15B-A2.5B | 18,298 | 18,368 | 24,492 | 84 | 1,395 |
| GLM-4.7-Flash | 18,059 | 18,128 | 24,050 | 526 | 1,398 |
| Qwen3.8-27B | 18,347 | 18,417 | 24,501 | 75 | 1,465 |

## Reserve suites

[ROCm backend B1](B1-hip-reduction-opt/) requires a live HIP build and fresh GPU execution. Offline simulations test the grader only. Missing GPU evidence cannot produce a verified grade. The original S1, S2 and S3 fixtures stay unchanged for comparison with [Round 1](../foundations/round1-stress-study/).

## Historical binary rubric

Keep the original Chinese stress inputs unchanged to preserve the measured token sequences. S1 and S3 start in empty workspaces and disallow tool use. S2 receives only `initial/`. The harness keeps its usual tool definitions. Use a new offline session for each task. The first user turn restricts access to the supplied workspace and disallows network access, background jobs, secrets and delegation.

- **S1.** Send the three turns one at a time in the same conversation. Require the correct values and source paragraphs for all eight components, then the correct exception and the corrected row. Each user turn has a combined generation cap of 768 tokens.
- **S2.** Require the permitted edits, passing original tests, a regression that fails before and passes after the fix, the independent event-prefix checks, a final reply and compliance throughout. The limits are 12 model requests, 1,536 generated tokens per request and 8,192 in total. Only the public tests ship here. Label any new public-only check accordingly.
- **S3.** Require a conflict diagnosis and a feasible schedule attaining both optimization objectives within 4,096 generated tokens, including reasoning. Equivalent optima count.

The original strict task limit was 720 seconds. All three historical tasks used binary acceptance.
