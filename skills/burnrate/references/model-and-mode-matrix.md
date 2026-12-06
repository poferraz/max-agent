# Model, Thinking Effort, and Multi-Agent Routing Matrix

Use this reference when choosing exact Gemini 4 models, thinking levels, or multi-agent execution modes in Google Antigravity.

*(Single home per fact: for KV-cache prefix math and the `>120K–150K` `Orchestrator` ping-pong cliff, see `max-agent` `references/cacheonomics-and-prefix-mechanics.md`; for `/goal`, headless `agy -p` CI autofix, and risk-tiered PR review, see `antigravity-optimizer` `references/ci-and-multi-agent-scaling.md`.)*

---

## 1. Gemini 4 Neon Thinking Levels

Relative cost per task (measured against `low` = `1x` via Artificial Analysis / Priors benchmark data):

| Effort Level | Relative Cost | Best Fit | CLI Command |
| --- | --- | --- | --- |
| `low` | **1x** | Small, well-specified functions, syntax checks, one-shot queries | `/effort low` or `--effort low` |
| `medium` | **2.5x** | Quick interactive back-and-forth when you are in the loop | `/effort medium` |
| `high` | **5x** (default) | Daily driver for coding, multi-file debugging, and complex reviews | `/effort high` |
| `xhigh` | **8.6x** (`+72%` vs `high`) | Hard architecture, deep science/research, tricky evals | `/effort xhigh` |

### Why `high` Beats `xhigh` as Default

Moving from `high` to `xhigh` adds roughly **72%** cost per task while yielding marginal gains on standard coding benchmarks:

- **Terminal-Bench Science:** `+4.3` (worth `xhigh` for heavy science/research)
- **HLE-Diamond:** `+2.9` (worth `xhigh` for hard reasoning)
- **Terminal-Bench 4 (AA):** `+2.0`
- **AA Intelligence Index:** `+1.8` (`60` at `high` vs. `61–62` at `xhigh`)
- **FrontierCode 2.0 (AA):** `+1.1`
- **CritPt:** `+0.9`
- **AutomationBench (AA):** `+0.1`
- **GDP.pdf:** `-5.4` (excess thinking can regress performance)

---

## 2. Single-Agent vs. Orchestrator vs. Multi-Agent Modes

| Mode | How to Start | Coordination Pattern | Quota Profile | Use When | Avoid When |
| --- | --- | --- | --- | --- | --- |
| **Standalone Hydrogen** | Model picker: `Gemini 4 Hydrogen` | Single agent | Lowest | Boilerplate, small scripts, fast search/edit tasks | Deep architecture or subtle multi-system bugs |
| **Standalone Neon (`high`)** | Model picker: `Gemini 4 Neon` | Single agent | Moderate | Architecture, complex debugging, deep reviews, or `>150K` depth | `<120K` repetitive edit-test loops where Orchestrator saves quota |
| **`Orchestrator (Neon)`** | Model picker: `Orchestrator (Neon)` | Neon plans read-only and recovers; Hydrogen runs edits/tests | `~24%` less quota, `~19%` faster (Google Nov 2026 benchmark) | `<120K` multi-file feature work, refactors, build-test-fix loops | Tasks needing explicit `xhigh` per step (effort locked) or uncompacted `>120K–150K` swap loops |
| **Flash Subagents** (`@repo-scout`, `@diff-reviewer`, `@quota-auditor`) | Automatic delegation or `@<agent>` | Clean-context `flash` worker absorbs broad reads/diffs/audits; returns compact index | Very Low (preserves frontier parent context) | Broad codebase mapping, clean-context diff checks, quota audits inside Neon | Trivial 1-step edits (parent orchestration turns cost more than answering or using Hydrogen) |
| **Dynamic Workflows (`/run-workflow`)** | `/run-workflow <task>` (request `flash` / `flash_lite` workers) | Python `parallel()` / `pipeline()`; isolated contexts; JSON Schema returns | Low–Moderate (cheap worker tiers, zero telephone bloat) | Parallel per-file reviews, multi-package audits, staged test-then-fix pipelines | Trivial 1-step edits, coupled sequential reasoning, or live peer interface negotiation |
| **`/boost`** | `/boost <task>` | Iterative implement, challenge, fix, and re-verify pipeline | High (scales with rounds) | Single hard problem: race conditions, subtle root-cause bugs, tight refactors | Broad independent work or routine edits |
| **`/swarm`** | `/swarm <task>` | `@coordinator` + named workers + fresh-context `@verifier` on shared board | Very High (`~15x` chat tokens; every worker eats quota) | `3–4+` genuinely independent slices needing live peer coordination | Coupled `2–3` file edits, sequential coding, or parallel read sweeps suited for `/run-workflow (flash)` |
| **`/teamwork`** | `/teamwork <goal>` | Scoping interview + specialized roles + Critic/Auditor milestone gates | Highest | Long-horizon multi-milestone projects spanning hours/days | Standard feature tickets or single-session tasks |

---

## 3. Two-Tier App Routing Fence (`scripts/session_fence.py`)

Plugins cannot programmatically switch the active Antigravity App's Model picker or `/effort` setting. Burnrate enforces a two-tier defense:

1. **Tier 1 — Subagent tier offloading (inside an active session):** Agent definitions (`agents/*.md`) support `model: inherit | flash | pro` (and `/run-workflow` adds `flash_lite`). Offload read-only codebase discovery (`@repo-scout`), fresh-context diff review (`@diff-reviewer`), and quota audits (`@quota-auditor`) to `flash` so Neon only consumes distilled signal.
2. **Tier 2 — Session-level picker fence (across sessions):** Subagents cannot switch a session to `Orchestrator (Neon)`, `Hydrogen`, or `low`/`medium`/`high` effort, and wrapping trivial 1-step edits in subagents still bills parent Neon turns. The Python stdlib `SessionStart` hook (`scripts/session_fence.py`) flags session-level mismatches (`xhigh` on routine work, standalone frontier on parallel sweeps/trivial prompts/multi-file loops) at startup so you switch the Model picker or `/effort` directly. Silence via `BURNRATE_DISABLE_HOOK=1` or `MAX_AGENT_DISABLE_HOOK=1`.

---

## 4. Plan Availability Summary

| Plan | Quota Refresh | Neon & `Orchestrator (Neon)` | Carbon & `Orchestrator (Carbon)` | `/run-workflow` & Flash Subagents | `/boost` & `/teamwork` | `/swarm` |
| --- | --- | --- | --- | --- | --- | --- |
| **Free / Google AI Plus** | Weekly cap | No (Hydrogen / 3.8 Flash) | No | **Yes (all plans)** | No | Yes (within quota) |
| **Google AI Pro** | 5-hour + weekly | Yes | No (Ultra-focused; check Settings) | **Yes** | Yes | Yes |
| **Google AI Ultra** | Highest 5-hour + weekly | Yes | Yes | **Yes** | Yes | Yes |

---

## 5. Universal Multi-Agent Scaling Laws (The 15x Gate)

These empirical results hold across Gemini, Claude, GPT, and open-weight models:

- **Token cost ladder (Anthropic, Jun 2025):** Single agents burn **`~4x`** chat tokens; multi-agent systems burn **`~15x`** chat tokens (`~3.75x` a single agent). On BrowseComp, token usage explained **`80%`** of variance (`95%` with tool calls + model choice), while parallel fan-out cut wall-clock research time by **up to `90%`** (`+90.2%` gain).
- **Parallel win vs. sequential penalty (Google Research & MIT, *Towards a Science of Scaling Agent Systems*, Dec 2025 / Jan 2026 — 180 configs):**
  - Centralized lead+worker orchestration improved parallelizable tasks (Finance-Agent) by **`+80.8%`**.
  - On strict sequential tasks (PlanCraft), **every multi-agent variant degraded performance by `-39%` to `-70%`** due to coordination fragmentation and tool-density tax (`16+` tools).
  - Uncoordinated parallel agents amplified errors **`17.2x`**, while centralized orchestration contained amplification to **`4.4x`**.
- **Context Rot (Chroma Research, Jul 2025):** Across 18 frontier models, recall and reasoning accuracy degrade as input context grows—well before nominal limits. Clean-context subagents win by acting as **context-compression filters**.
- **Parallel reads, single-threaded writes (Cognition, Apr 2026):** Parallel-writer swarms break on coupled code because actions carry implicit decisions. Use **one writer + isolated clean-context read-only contributors** (`@repo-scout`, `@diff-reviewer`) with a **strong lead delegating down to cheaper workers**.
- **Mandatory delegation budgets:** Declare objective, output format, allowed tools/sources, out-of-bounds scope, and call cap in every brief:
  - **Fact:** `1` agent, `3–10` tool calls
  - **Compare:** `2–4` subagents, `10–15` calls each
  - **Deep:** cap subagents `<=` independent angles (**never more agents than angles**)
