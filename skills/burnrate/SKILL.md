---
name: burnrate
description: Route Antigravity tasks across Gemini 4 Neon, Hydrogen, Orchestrator (<120K), /run-workflow, Flash subagents (@repo-scout, @diff-reviewer, @quota-auditor), /boost, and /swarm; select effort (low–xhigh) and run 10-task quota audits. Complements max-agent (cache/CLI) and antigravity-optimizer (safety/CI).
file_names:
  - references/model-and-mode-matrix.md
  - references/cli-and-context-hygiene.md
  - references/quota-audit-rubric.md
---
# Burnrate (Antigravity Model, Effort & Mode Router)

Route Google Antigravity tasks to the right model, thinking effort, and execution mode to stretch 5-hour and weekly quotas without losing code quality.

**Companion skills:** Pair with `max-agent` (KV-cache prefix rules, `>120K–150K` `Orchestrator` swap cliff, cold-start pruning, quiet test flags, `session-autopsy`) and `antigravity-optimizer` (`Auto`/Reversibility `Deny` rules, Terminal/Remote sandboxes, `.agents/hooks.json`, `agy -p` CI tiers).

## Quick Decision Tree

1. **Small, well-specified edit, syntax check, or one-shot query?** -> **Gemini 4 Hydrogen** or **Neon (`low`)** via `agy -p "..." --effort low` (**`1x`** baseline). Never wrap trivial 1-step edits in a subagent from Neon (parent turns bill at the parent model).
2. **Quick interactive back-and-forth edits?** -> **Gemini 4 Neon (`medium`)** via `/effort medium` (**`2.5x`**).
3. **Broad read-only discovery or diff review inside Neon?** -> Offload to bundled **`flash`** subagents (**Two-Tier App Fence**) to prevent Context Rot:
   - **`@repo-scout` (`flash`):** Start-wide-then-narrow file/symbol mapping returning `file:line` pointers.
   - **`@diff-reviewer` (`flash`):** Clean-context git diff review before escalating to Neon or `/boost`.
   - **`@quota-auditor` (`flash`):** Read-only 10-task quota audits without burning Neon quota.
4. **Parallel read-only sweep, per-file review, multi-package audit, or scripted pipeline?** -> **`/run-workflow`** with `flash` or `flash_lite` workers (**all plans**). Runs Python `parallel()` / `pipeline()` in isolated contexts and returns JSON Schemas (~70–85% cheaper than `/swarm`).
5. **Multi-file implementation, refactoring, or edit-test loops (`<120K` context)?** -> **`Orchestrator (Neon)`** (**`~24%` less quota, `~19%` faster** in Google's Nov 2026 `Carbon+Hydrogen` Orchestrator benchmark): Neon plans read-only and recovers; Hydrogen edits and tests. *(Above `120K–150K`, warm-`/compact` before frontier hand-back or lock Neon per `max-agent`.)*
6. **Deep reasoning at every step (architecture, subtle bugs, complex review)?** -> **Standalone Gemini 4 Neon (`high`)** (**`5x`**, daily default). Escalate to **`xhigh`** (**`8.6x`**, `+72%` vs `high`) only for hard architecture, science, or evals (`+4.3` Terminal-Bench Science, `+2.9` HLE-Diamond vs. `+1.1` FrontierCode 2.0, `-5.4` `GDP.pdf`). Use **`/boost`** only for a single hard, coupled bug needing iterative challenge-and-verify.
7. **3–4+ genuinely independent slices requiring live peer coordination?** -> **`/swarm`** (never for coupled sequential edits). Reserve **`/teamwork`** for multi-milestone projects needing a scoping interview and milestone gates.

## `/run-workflow` vs. `/swarm` — The 15x Gate & Budgets

- **Pay `15x` only when it pays:** Single agents burn `~4x` chat tokens; multi-agent burns `~15x`. Parallel fan-out improves parallelizable reads by **`+80.8%` to `+90.2%`** (cutting research time up to `90%`) **but degrades sequential/coupled code by `-39%` to `-70%`** and amplifies errors (`17.2x` uncoordinated vs. `4.4x` centralized).
- **Parallel reads, single-threaded writes:** Fan out read-only scouting/reviews; keep coupled writes single-threaded (or strictly isolated by exclusive ownership / worktrees).
- **Explicit effort budgets in every brief** (objective, format, allowed tools/sources, out-of-bounds scope, call cap):
  - **Fact:** `1` agent, `3–10` tool calls
  - **Compare:** `2–4` subagents, `10–15` calls each
  - **Deep:** cap subagents `<=` independent angles (**never more agents than angles**)
- **Start wide, then narrow:** Run short broad queries first, prefer primary sources, drop dead leads early.
- **`Files, not telephone`:** Write large findings to disk (`research/<angle>.md`) and return **only the file path + a 3–5 line summary** (`/run-workflow` enforces via JSON Schema).

## Two-Tier App Fence & Session Controls

- **Two-Tier Fence:** Plugins cannot flip the App Model picker or `/effort`. Pair **Tier 1** (`@repo-scout`, `@diff-reviewer`, `@quota-auditor` on `flash`) with **Tier 2** (`SessionStart` pre-flight `scripts/session_fence.py`, inspecting `modelName` and `lastUserInput` once at startup without mutating KV prefix). Silence via `BURNRATE_DISABLE_HOOK=1` or `MAX_AGENT_DISABLE_HOOK=1` (or `Customizations > Installed` / `hooks.json`).
- **CLI & settings:** Check `/usage` (`/quota`) before heavy runs; override one run via `agy --effort <level>`; keep threads lean with `/compact <next-step>`, `/btw <question>`, `/context`, `@file`/`@dir`, `Esc`, `/rewind`, `/fork`; monitor `/tasks` (`Ctrl+T`), `/agents` (`Alt+J`), `/swarm board` (`Alt+S`); verify `Orchestrator Settings` (`Neon` + `Hydrogen`) and `AI Credit Overages` (`Never`).

## 10-Task Quota Audit Workflow

1. **Inventory tasks:** Record summary, model/mode/effort, scope shape, and `<120K`/`>120K` compaction state (pair with `max-agent` `agy_max_audit.py session-autopsy` on `transcript.jsonl` logs).
2. **Assign one primary tag per task:** `OK` (right-sized) · `DOWNGRADE_EFFORT` (`xhigh` -> `high` `~42%`) · `MOVE_TO_ORCHESTRATOR` (`<120K` loops `~24%`) · `MOVE_TO_HYDROGEN` (routine tasks) · `DROP_SWARM` (`<3` slices/coupled code, or move read sweeps to `/run-workflow` `~70–85%`) · `DROP_RUN_WORKFLOW` (trivial 1-step or coupled sequential work) · `OFFLOAD_TO_FLASH_SUBAGENT` (move discovery/reviews/audits to `@repo-scout`/`@diff-reviewer`/`@quota-auditor` `~60–80%`) · `TELEPHONE_BLOAT` (raw dumps vs. *Files, not telephone*) · `COMPACT_CONTEXT` (uncompacted threads / `>120K–150K` swap cliffs).
3. **Output report:** Compact table (`# | Task | Used | Recommended | Tag | Est. Quota Saved`), top 3 exact picker/`/effort`/mode changes, and estimated extra tasks per 5h/weekly window.

## Gotchas

- **Plugins cannot flip the App Model picker:** Use Two-Tier Fence + `scripts/session_fence.py`; silence with `BURNRATE_DISABLE_HOOK=1` / `MAX_AGENT_DISABLE_HOOK=1`.
- **`Orchestrator (Neon)` locks reasoning budget:** `/effort` and `--effort` are ignored; `<120K` saves `~24%`, while `>120K–150K` triggers `0%`-cache swap cliffs (see `max-agent`).
- **`/effort <level>` persists across CLI sessions:** Use `agy --effort <level>` for one-session overrides.
- **`/swarm` workers pause on quota exhaustion:** Each worker draws from your pool and pauses instead of auto-retrying after reset.
- **Browser subagents default to Flash:** Avoid overriding to Neon unless complex visual reasoning is strictly required.
- **Free & Google AI Plus plans:** Lack Neon and `Orchestrator (Neon)`; use Hydrogen + `/run-workflow` (`flash`/`flash_lite`) + Flash subagents + `/compact` / `/btw`.

## Examples

- *"Rename variable `foo` across one file"* -> **`Hydrogen` (`low`)** direct edit (`1x`); skip subagents/workflows.
- *"Audit every module across `src/`"* -> **`/run-workflow`** with `flash` workers + `Files, not telephone` summaries.
- *"Refactor auth across 6 files (under 120K)"* -> **`Orchestrator (Neon)`** (`~24%` saved); reserve **`Neon (xhigh)`** for deep architecture or race conditions.

## References

- [references/model-and-mode-matrix.md](references/model-and-mode-matrix.md) — Effort benchmarks, mode matrix, Two-Tier Fence (`session_fence.py`), plan availability, and 15x scaling laws.
- [references/cli-and-context-hygiene.md](references/cli-and-context-hygiene.md) — `/usage`, `/effort`, `Files, not telephone`, `session_fence.py` controls, and monitoring shortcuts.
- [references/quota-audit-rubric.md](references/quota-audit-rubric.md) — All 9 audit tags, report template, grounded multipliers, and 3-step checklist.
