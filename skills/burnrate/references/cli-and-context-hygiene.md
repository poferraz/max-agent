# Antigravity CLI Commands, Delegation Hygiene, and Pre-Flight Controls

Use these commands, delegation rules, and settings across Antigravity App, IDE, and CLI (`agy`) to enforce Burnrate routing without bloated trajectories.

*(Single home per fact: for KV-cache prefix mechanics, `>120K–150K` swap cliffs, `AGENTS.md`/`GEMINI.md` pruning, `/mcp` CLI swaps, quiet test reporters, and `session-autopsy`, see `max-agent` `references/cacheonomics-and-prefix-mechanics.md` and `references/prompt-and-mcp-audit-playbook.md`. For `Auto` permissions, Reversibility Test `Deny` rules, Terminal Sandbox, Remote Agents, and 4-event `.agents/hooks.json` loops, see `antigravity-optimizer` `references/permissions-and-reversibility.md` and `references/hooks-and-verification-loops.md`.)*

---

## 1. Essential Quota & Effort Commands

- **Check remaining quota:** Run `/usage` (alias `/quota`) in the CLI TUI to refresh model config and inspect remaining 5-hour and weekly pools before launching `/swarm`, `/boost`, or `xhigh` sessions.
- **Adjust effort interactively (persists default):** Run `/effort` to open the timeline gauge and press `Enter`, or set directly with `/effort low`, `/effort medium`, `/effort high`, or `/effort xhigh`.
- **Override effort for one session only (leaves default untouched):**
  - Interactive session: `agy --effort low`
  - Headless one-shot query: `agy -p "Summarize the last commit" --effort low`
- **Inspect active effort programmatically:** `agy -p "/effort" --output-format json`

Note: `/effort` and `--effort` do not apply when `Orchestrator (Neon)` is active because Orchestrator locks its reasoning budget.

---

## 2. Active Session Hygiene Checklist

Keep active sessions short, scoped, and easy to interrupt:

- **`/context`:** Inspect token distribution across conversation history, rules, skills, subagents, workflows, and plugins.
- **`/compact [next-step]`:** Summarize completed exploration or milestones into the Checkpoint buffer (`⊠`) before moving phases or approaching `120K–150K` (see `max-agent` for warm vs. cold TTL rules).
- **`/btw <question>`:** Keep tangential side questions out of the main trajectory (`0` history tokens added; note per `max-agent` it does not share parent KV cache and is unavailable in `-p` / `--remote-agent`).
- **`@file` and `@dir` mentions:** Point directly to target paths (or delegate to `@repo-scout`) instead of broad exploratory scans inside Neon.
- **`Esc`, `/rewind` (`/undo`), `/fork` + `/resume`:** Stop drifting agents immediately with `Esc`, rewind broken tangents (commit first in CLI—`/rewind` reverts edited files), and fork risky experiments off the main trajectory.

---

## 3. Subagent & `/run-workflow` Delegation Hygiene

Long trajectories suffer **Context Rot** well before the nominal context window fills and re-bill accumulated history every turn. Enforce these four rules whenever delegating:

1. **Files, not telephone:** Instruct subagents to write large findings to disk (e.g., `research/<angle>.md` or scratch artifacts) and return **only the file path + a 3–5 line summary**. Never copy raw file dumps or multi-hundred-line grep outputs back through the lead agent. (`/run-workflow` enforces this via JSON Schema return contracts.)
2. **Start wide, then narrow:** Have `@repo-scout` and research workers run short, broad queries (`find_by_name`, `list_dir`, `grep_search`) first to map the landscape, then narrow to primary sources or exact symbol definitions—dropping dead leads early.
3. **Write explicit effort budgets into every delegation brief:** Declare objective, output format, allowed tools/sources, out-of-bounds scope, and call cap:
   - **Fact / single lookup:** `1` agent, `3–10` tool calls
   - **Compare / multi-area audit:** `2–4` subagents, `10–15` calls each
   - **Deep parallel investigation:** cap subagents `<=` exact count of genuinely independent angles (**never more agents than angles**)
4. **Clean-context verification:** Delegate pre-commit diff reviews to **`@diff-reviewer`** (`flash`) rather than asking a long, context-rotted coding session to audit its own diff.

---

## 4. App Settings, Pre-Flight Fence (`scripts/session_fence.py`) & Monitoring

- **Orchestrator defaults:** Open `Settings > Models > Orchestrator Settings` to confirm `Gemini 4 Neon` is planner and `Gemini 4 Hydrogen` is executor.
- **AI Credit Overages:** Under `Settings > Models`, set `AI Credit Overages` to **`Never`** by default so baseline exhaustion hits a hard stop instead of consuming paid credits (`useG1Credits`; see `max-agent` `references/team-and-enterprise-governance.md` for Gemini Enterprise controls).
- **Pre-flight `SessionStart` fence (`scripts/session_fence.py`):** Python 3.12 stdlib hook inspecting `modelName` and `lastUserInput` once at conversation startup (preserving prompt caching) and emitting a single plain-string `ephemeralMessage` (never `metadata.user_markdown`) only when a likely quota leak is detected (`xhigh` on routine work, standalone frontier on parallel sweeps / trivial prompts / multi-file loops). Emits `{}` when right-sized or silenced.
  - **Disable temporarily:** `export BURNRATE_DISABLE_HOOK=1` or `export MAX_AGENT_DISABLE_HOOK=1` in your shell, or toggle the hook off under `Customizations > Installed` / `hooks.json` (`"enabled": false`).
  - **Enforcement hooks:** Pair pre-flight routing alerts with `max-agent`'s unified `.agents/hooks.json` (`PreToolUse`, `PostToolUse`, capped `Stop` `executionNum >= 5`) and `antigravity-optimizer` permissions.
- **CLI workflow & swarm monitors:** Inspect `/run-workflow` trees and background tasks with `/tasks` (`Ctrl+T`), active subagents with `/agents` (`Alt+J`), and Swarm boards with `/swarm board` (`Alt+S`).
- **Explicit pass/fail checks:** Always include a quiet local verification command (cross-linked to `max-agent` `output-audit`) so Hydrogen or `@verifier` validates changes in one pass.
