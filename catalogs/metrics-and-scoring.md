# Metrics, Timing Boundaries & Composite Scoring

This specification defines the **four core objective metric groups** ranked automatically in [`LEADERBOARD.md`](../LEADERBOARD.md) and the **decoupled human UX review fields** recorded from screen recordings.

---

## 1. Four Wall-Clock Timestamps per Task Turn

For every user turn inside a task (single-turn or multi-turn), record four monotonic timestamps (`seconds`):

```text
t0: Prompt submitted (Enter pressed / CLI command invoked)
 │
 ├── First Response Latency = t1 - t0   (UI/CLI shows first visible activity: spinner, thinking token, or tool call)
 ▼
t1: First visible client feedback
 │
 ├── Thinking & Tool-Loop Overhead = t2 - t1
 ▼
t2: First verified useful content or valid file edit appears
 │
 ├── Active Delivery Window = t3 - t2
 ▼
t3: Final answer & all tool actions complete (followed by a separate 30s idle watch for hidden background calls)
```

- **Total Task Wall Time (`e2e_wall_s`)**: Sum of `(t3 - t0)` across all required turns of the task (or single continuous session duration from Turn-1 `t0` to final `t3`, excluding human typing idle gaps between multi-turn prompts).
- **Turn-2+ Wait (`median_turn2_plus_wait_s`)**: Median user-perceived wait (`t2 - t0`, from prompt submission to first verified useful output/action) across follow-up turns (`T1` Turns 2 & 3). Server-side TTFT and tool-return-to-next-token latency may be noted additionally in `summary.md`, but never subtract timestamps taken from two unsynchronized clocks.
- If a CLI/headless runner emits only final response events without separate UI paint timestamps, set `t1` to `null` (`NA`) and measure `t2 - t0` and `t3 - t0`.

---

## 2. Native `llama-server` Backend Metrics (Zero Custom Proxy Required)

When `llama-server` runs with **`-lv 4 --log-timestamps --log-file <path>`**, `tools/parse_llama_log.py` pairs exact engine counters by `(slot_id, task_id)` directly from native server logs:

1. **`prefill_tok_per_s` (`PP tok/s`)**: `sum(prompt_eval_tokens) / sum(prompt_eval_seconds)` across main requests of the task.
2. **`decode_tok_per_s` (`TG tok/s`)**: `sum(eval_tokens) / sum(eval_seconds)` across main requests of the task (reflects effective token commitment rate, including MTP accepted tokens in `Stage 1`).
3. **`prefix_cache_hit_pct` (`%`)**: For all main requests **after the first main request of each session**, `100 × sum(cache_tokens) / sum(cache_tokens + prompt_eval_tokens)`.
   - In a healthy multi-turn `Stage 1` session, this typically reaches **`80%–97%`**.
   - When a background title request evicts a single-slot `Stage 0` cache, this drops near **`0%`**.
4. **`request_counts`**: `{ "main": N, "aux_or_background": M, "failed": F }`, capturing any extra requests arriving during execution or during the 30-second post-completion observation window.

---

## 3. Graded Task Quality Score (`0–100`, Partial Credit)

Binary all-or-nothing (`0` or `1`) grading hides real differences when a model completes 90% of an office or coding task. Every task in `standard-v1` (`T1`, `T2`, `T3`) and `rocm-backend-v1` (`B1+`) uses **four deterministic 25-point checkpoints (`0, 25, 50, 75, 100`)**:

- Keep each measured attempt, including failures. Use the median of the formal repeats for each task in each stage. Exclude admission smoke runs. Sum the three task wall-time medians for the stage and average the three task scores. Preserve the original attempts and report the number of matched pairs. One pair is a pilot. Three paired repeats are recommended.
- For `standard-v1`, each stage must include exactly T1, T2 and T3, with **each task score and the mean at least 60**. A single attempt earns 0, 25, 50, 75 or 100 points. A single-run score of 50 misses the gate even if the mean exceeds 60. Both stages must have measured follow-up wait and cache metrics.
- A complete measured submission below the threshold is listed under **Below Quality Gate** with its scores and no speed rank. Set its comparison multipliers to `null`. Preserve an unobservable wait or cache metric as `null`. An unrun task, missing device proof or unresolved request attribution is pending evidence. Never invent a zero or submit a placeholder.
- For each session remove only verified warmup and auxiliary requests. Compute the follow-up cache percentage over all remaining requests after the first main request of **each session**, pooling counts across the stage. Pool prompt and generation tokens and milliseconds separately across all main requests. Compute MTP acceptance from the sum of accepted tokens divided by the sum proposed. Use T1 turns 2 and 3 for the human-facing wait median, across all formal repeats. The server and client clocks have separate origins.
- Publish specialty suites separately. The kernel speedup for B1 is the naive kernel time divided by the optimized kernel time within the same verified executable. The two server presets still measure how long the agent spends solving the task. No kernel result contributes to the main speed rank.

---

## 4. Composite Objective Performance Score (`0–100`)

For qualified submissions (`Task Score ≥ 60`), `tools/build_leaderboard.py` computes a transparent 100-point objective score:

$$
\mathrm{ObjScore} = 0.40 \cdot S_{\mathrm{task}} + 0.30 \cdot S_{\mathrm{e2e}} + 0.15 \cdot S_{\mathrm{wait}} + 0.15 \cdot S_{\mathrm{engine}}
$$

Where each sub-score is clamped to `[0, 100]`:
- **$S_{\mathrm{task}}$ (`40%`)**: Mean `Stage 1` Task Score (`0–100`). Quality always carries the largest weight.
- **$S_{\mathrm{e2e}}$ (`30%`)**: Combines `Stage 1` absolute completion speed (`60 / max(10, e2e_s1_sec) × 70`, capped at 70) + `Stage 0 → Stage 1` speedup bonus (`min(30, max(0, (speedup - 1.0) × 15))`). Rewards both fast absolute completion and clear optimization uplift.
- **$S_{\mathrm{wait}}$ (`15%`)**: Multi-turn responsiveness (`100 × (1 / (1 + turn2_wait_s1_sec / 2.0))`; mandatory for `standard-v1` because `T1` has 3 turns—missing `null` values receive `0.0` and do not qualify for main ranking). A `0.25 s` Turn-2+ wait scores `~88.9`, whereas a `3.2 s` cache-evicted stall scores `~38.5`.
- **$S_{\mathrm{engine}}$ (`15%`)**: Backend ROCm efficiency (`min(70, decode_s1_tps / 2.0) + 0.30 × cache_hit_s1_pct`; missing `null` cache hit receives `0.0`).

---

## 5. Decoupled Human UX Review (`submissions/<harness>__<model>__<backend>__<gpu>/human_review.json`)

Visual presentation, brand familiarity, and interactive feel are inherently subjective and best judged by watching the `Stage 0` vs. `Stage 1` screen recordings. They live in `human_review.json` inside each submission folder and **never alter `ObjScore`**:

| Field | Allowed Values | What the Human Reviewer Evaluates from Video / Live Use |
|---|---|---|
| `ui_visual_polish` | Integer `1`–`5` or `pending` | Layout clarity, streaming text smoothness, readable tool-call / diff rendering, absence of flicker or garbled raw `<think>` tags. |
| `ecosystem_recognition` | Integer `1`–`5` or `pending` | Mainstream adoption & familiarity among target developers/office users (paired with automatic `*` tag for global platforms). |
| `interactive_feel` | Integer `1`–`5` or `pending` | Perceived responsiveness from `Stage 0 → Stage 1`: whether the optimization visibly transforms the tool from "sluggish/stalling" to "snappy daily driver". |
| `video_ref` | Filename or shared URL | Pointer to the recorded `Stage 0` and `Stage 1` screen captures reviewed. |
| `reviewer_notes` | Free text (`1–2` sentences) | Direct human takeaway (e.g., *"Stage 1 streaming diff in Roo Code feels instant; Stage 0 paused 4s after every pytest run"*). |

Use 1 for the weakest rating and 5 for the strongest. Existing letter grades remain readable. New reviews use JSON integers. Ratings never contribute to the ranking.
