# Agent Harness Catalog

This catalog defines which AI applications qualify as **true Agent Harnesses** for `rocm-agent-perf`, how platforms are tagged in [`LEADERBOARD.md`](../LEADERBOARD.md), and how contributors split testing work without overlap.

## Admission Criteria (Two Mandatory Gates)

1. **Autonomous Workspace Agent Loop:** The application must execute multi-step `Plan/Think → Tool Call (file read/edit, shell/test execution, or workspace MCP) → Observe Result → Iterate` workflows without manual copy-pasting between turns.
2. **Self-Hosted OpenAI-Compatible Endpoint Support:** The application must connect cleanly to a local or LAN ROCm server endpoint (`http://127.0.0.1:8080/v1`) with structured tool/function calling verified on disk—without silently routing turns or sub-tasks to a commercial cloud model.

> **Region Tagging Rule:** Global / overseas platforms are suffixed with **`*`** in all leaderboards and reports (e.g., `OpenClaw*`, `Cline*`). Domestic platforms carry no asterisk (`WorkBuddy`, `DSH`, `CPM-o Desktop`).

---

## 1. Domestic Agent Harnesses (Unstarred)

| Harness ID | Display Name | Form Factor | Local Endpoint Configuration | Tool / Agent Architecture | Current Status |
|---|---|---|---|---|---|
| `workbuddy` | **WorkBuddy** | Desktop GUI (macOS / Windows / Linux) | Prefer GUI **Settings → Models → Custom** (`http://127.0.0.1:8080/v1` in standard mode; full `/v1/chat/completions` only in raw URL mode; `supportsToolCall: true`). Back up before appending to `~/.workbuddy/models.json`. | CodeBuddy-derived multi-agent desktop workspace with built-in file/command tools, MCP, and OpenClaw-compatible Skills | **Primary Co-Test Target** |
| `dsh` | **DSH** (DeepSeek Harness) | Headless CLI + Web UI (`0.2.3-alpha.4`) | Isolated Cordis profile / `PiAiAdapter` pointing at local endpoint (`timeout >= 300 s`) | 23 workspace tools (`5,051` tool-schema tokens in `0.2.3-alpha.4` Headless), session compaction, optional auto-title plugin | **Verified on W7900D (Headless)** |
| `cpm-o-desktop` | **CPM-o Desktop** | Desktop GUI ([GitHub](https://github.com/OpenBMB/CPM-o-Desktop)) | Background `brain` / task model supports custom OpenAI Chat Completions endpoint (`docs/config-reference.md`) | Decoupled foreground perception + background multi-step Agent loop with MCP & permission tiers; verify pure text-only routing without secondary model intervention | **Recommended Domestic Addition** |
| `qoder` | **Qoder / QoderWork** | Desktop IDE & Workspace Agent | Custom compatible model config exists; verify direct local loopback reachability & tool loop in target build | Execution-verification Agent loop covering code, terminal, and desktop file tasks | **Conditional (Verify Pure Local API)** |
| `trae` | **Trae / TraeWork** | Desktop AI IDE & Workspace | Distinguish Trae IDE vs. TraeWork custom model entry; verify whether Agent tool mode runs purely against local HTTP | Multi-file edit, terminal execution, and workspace indexing Agent loop | **Conditional (Verify Pure Local API)** |

> **Rule for Conditional Clients:** If a client restricts autonomous Agent tool loops to its own cloud gateway or invokes secondary cloud models mid-task, record the exact version and boundary and mark it `Access-Restricted / Skipped`—never use unsupported binary patches or account workarounds.

---

## 2. Global / Overseas Agent Harnesses (Tagged `*`)

| Harness ID | Display Name | Form Factor | Local Endpoint Configuration | Tool / Agent Architecture | Current Status |
|---|---|---|---|---|---|
| `openclaw` | **OpenClaw\*** | Self-hosted Desktop / CLI ([GitHub](https://github.com/openclaw/openclaw)) | JSON5 config (`models.providers`, `api: "openai-completions"`, `baseUrl: "http://127.0.0.1:8080/v1"`), external server mode, cloud fallback disabled | Full autonomous local Agent engine with Skill ecosystem, filesystem/shell tools, and MCP integration | **Top Global Addition** |
| `cline` | **Cline\*** | VS Code Extension ([GitHub](https://github.com/cline/cline)) | Provider: `OpenAI Compatible`, Base URL: `http://127.0.0.1:8080/v1`, context window `32768` | Active open-source VS Code Plan & Act autonomous file/terminal/MCP agent with live visual diff streaming | **Top Global Visual Addition** |
| `opencode` | **OpenCode\*** | Terminal TUI & Desktop ([GitHub](https://github.com/anomalyco/opencode)) | Isolated `opencode.json` provider (`baseURL: "http://127.0.0.1:8080/v1"`, explicit model selection including title/small-model slot) | Modern terminal/desktop coding agent (supports V2 `providers` and V1 legacy config) | **Recommended Global CLI/TUI** |
| `aider` | **Aider\*** | Terminal CLI ([GitHub](https://github.com/Aider-AI/aider)) | `OPENAI_API_BASE=http://127.0.0.1:8080/v1 aider --model openai/local-rocm-model` | Low-orchestration-overhead Git coding reference; verify autonomous file discovery & test-run parity on `T2` | **Recommended Lean Reference** |
| `pi` | **Pi\*** | CLI / JSON / RPC (`1.10.0`) | `models.json` OpenAI Completions adapter | Minimal 4-tool coding agent (`726` tool-schema tokens); evaluated alongside `DSH` across 248 Round-1 W7900D sessions | **Verified on W7900D (CLI JSON)** |
| `openhands` | **OpenHands\*** | Web UI + Sandbox ([GitHub](https://github.com/OpenHands/OpenHands)) | `LLM_BASE_URL` / Web settings custom OpenAI-compatible URL (mind container-vs-host loopback networking) | Sandboxed software-engineering agent with bash and editor actions | **Extended Global Pool** |
| `continue` | **Continue\*** | VS Code / JetBrains ([GitHub](https://github.com/continuedev/continue)) | `config.yaml` local `openai` / `llama.cpp` provider with explicit `tool_use` capability in Agent mode | IDE-integrated Agent mode with workspace & MCP tools | **Extended Global Pool** |
| `codex-cli` | **Codex CLI\*** | Terminal CLI ([GitHub](https://github.com/openai/codex)) | Uses `wire_api = "responses"`; `llama-server` exposes a native `/v1/responses` route—verify multi-turn streaming & tool-call ID roundtrip before scoring | Terminal coding agent; no third-party protocol-translation proxy allowed | **Conditional (Verify Native `/v1/responses`)** |
| `roo-code` | **Roo Code\*** | VS Code Extension ([GitHub](https://github.com/RooCodeInc/Roo-Code)) | OpenAI-Compatible provider (`http://127.0.0.1:8080/v1`) | **Legacy / Archived:** Official docs announced product sunset and repository archival on 2026-05-15; test only on pinned pre-existing installs, prefer `Cline*` for new setups | **Archived Legacy Reference** |

---

## 3. Scope Boundary on Conversational Frontends & Agent Wrappers

- **Pure Chat Modes Excluded:** Standard conversational / RAG modes of **Cherry Studio**, **Chatbox**, and **Open WebUI** are excluded because they do not run autonomous multi-turn workspace file-edit-and-test loops.
- **No Double-Counting Delegated Engines:** Some desktop portals (e.g., Cherry Studio's Local Agents tab or Chatbox Work Mode) can act as a UI wrapper launching or delegating to an external local coding agent. Always credit and benchmark the **actual underlying Agent Harness executing the tool loop** rather than double-counting a pass-through UI wrapper.
