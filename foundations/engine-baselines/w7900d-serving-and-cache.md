# W7900D Serving & Prefix Cache Foundations: Helper-Call Eviction & Prefix Mutations

**Hardware:** Single AMD Radeon PRO W7900D (`gfx1100`, 48 GB VRAM), ROCm 7.2.4, `llama.cpp 5b90097e94a2`.

---

## 1. How Background Auto-Title Requests Evict Single-Slot Prefix Cache (`12.78×` Spike)

Many desktop/web Agent Harnesses (including default `DSH` and several IDE assistants) fire an asynchronous background LLM call (`T`) after the user's first message (`A₁`) to generate a short session title.

In a controlled two-turn replay on `Qwen4-35B-A3B` (`A₁` establishes `6,227` prefix tokens; `A₂` appends `57` new tokens after a tool return), inserting the captured real title request (`A₁ → T → A₂`) reveals a stark serving bottleneck and two zero-code `Stage 1` fixes:

| Control Arm (`llama-server` Flags) | `A₂` Cached Tokens (`No Title → With Title`) | `A₂` Re-Evaluated Tokens | `A₂` Prompt Eval (`ms`) | **`A₂` Time to First Token (`ms`)** | Peak VRAM (`MiB`) |
|---|---|---|---|---:|---:|
| **Control (Single slot, no RAM backup):** `-np 1 --cache-ram 0` | `6,227 → 0` *(100% evicted!)* | `57 → 6,284` | `158.79 → 3,115.50` | **`251.00 → 3,207.34`** (**`12.78×` penalty**) | `21,446` |
| **Dual-Slot Isolation:** `-np 2 --cache-ram 0` | `6,227 → 6,227` *(100% preserved)* | `57 → 57` | `149.88 → 142.33` | **`241.80 → 234.45`** (**`13.68×` faster vs. evicted**) | `22,314` (`+868 MiB`) |
| **Single-Slot RAM Backup:** `-np 1 --cache-ram 1024` | `6,227 → 6,227` *(restored in `34.4 ms`, save `~127.2 ms`)* | `57 → 57` | `144.95 → 136.43` | **`236.80 → 297.33`** (**`10.79×` faster vs. evicted**) | `21,447` (`+1 MiB`) |

*(Note: In a live default `DSH` session where the title request arrived ~1.95 ms after Turn 1 and executed first on Slot 0 (`~1.85 s` queueing delay), Turn 1 subsequently established the slot history and Turn 2 still hit `6,244` cached tokens. Eviction occurs specifically when an auxiliary request runs **between** two turns of the main conversation on a single slot without RAM backup—which is why `Stage 1` combines `-np 2` and `--cache-ram 4096` as defense-in-depth.)*

---

## 2. Prefix Mutation Position Sensitivity (`8,192`-Token Context Control)

Tested on `Qwen3.8-27B` (`8,192`-token prompt established in slot, followed by a second request predicting 1 token):

| Second Request Pattern | Shared Prefix Tokens | Restored Checkpoint (`cache_n`) | Newly Computed (`prompt_n`) | Prompt Eval Time (`ms`) |
|---|---:|---:|---:|---:|
| Identical 8,192 tokens | `8,192` | `8,188` | `4` | **`115.06 ms`** |
| Mutate **9th token from start** (e.g., header clock) | `8` | `0` | `8,192` | **`10,820.51 ms`** (`94×` slower!) |
| Mutate **16th token from tail** (e.g., tail reminder) | `8,176` | `7,932` | `260` | **`528.30 ms`** |

**Design Lesson for Harness Authors:** Never inject per-turn dynamic timestamps, git status diffs, or shuffled MCP tool lists into the top of the System Prompt. Keep the system instructions and sorted tool schemas immutable across a session, and append dynamic reminders only to the latest user/tool turn at the tail.
