---
name: antigravity-optimizer
description: Configure Google Antigravity for safe, autonomous, multi-agent workflows. Use when pruning AGENTS.md/.agents/rules/, setting Auto/Sandbox or Deny>Ask>Allow rules, isolating Terminal sandbox or Remote Agents, writing 4-event .agents/hooks.json loops, or scaling agy -p CI, risk-tiered review, Orchestrator, /goal, /swarm, and /teamwork.
file_names:
  - references/permissions-and-reversibility.md
  - references/hooks-and-verification-loops.md
  - references/ci-and-multi-agent-scaling.md
---
# Antigravity Optimizer

Modernize Google Antigravity (`agy`) setups from supervised single-session prompting to safe, verifiable, autonomous, and multi-agent development.

**Companions:** Pair with `burnrate` for effort multipliers (`low 1x`, `medium 2.5x`, `high 5x`, `xhigh 8.6x`) and the `/swarm` **15x Gate**, and with `max-agent` for KV-cache mechanics, `agy_max_audit.py` audits, and `skills/max-agent/assets/hooks.json`.

## 1. Friction Triage

Map manual "in-the-loop" bottlenecks (mid-run steering, routine approvals, manual tests, parallel threads) to the right layer:

- **Model & Mode:** Steering, intent, and planning (`Gemini 4 Neon`, `Orchestrator (Neon)`, `/plan`, `/grill-me`).
- **Harness:** Permission presets (`Auto` / `Default`), `Deny > Ask > Allow` rules, and `.agents/hooks.json` loops.
- **Environment:** Local **Terminal sandbox**, **Remote Agents** cloud VMs, `allowed_hosts`, and CI (`agy -p`).

## 2. Upgrade Defaults, Rules, and `Auto` Permissions

- **Modern model defaults:** Route multi-file edit-test loops (`<120K`) to **`Orchestrator (Neon)`** and deep reasoning/reviews to standalone **`Gemini 4 Neon`** (`burnrate` for multipliers; `max-agent` for `>120K–150K` swap guard).
- **Enable `Auto` permissions:** App `Settings > General > Global Permissions > Permission Preset` (or composer picker) -> **`Auto`**; CLI `Shift+Tab` -> **`auto`** (default since v1.5.7 where sandbox exists). Safe edits and sandboxed commands run automatically while risky host actions pause. *(Business/Enterprise accounts use legacy `Proceed in Sandbox`.)*
- **Prune always-on files & demote situational rules:** Strip repo maps, stack lists, and shouting (`IMPORTANT!`, `NEVER DO THIS!`) from `AGENTS.md`/`GEMINI.md`; keep only invisible invariants. Move scoped rules to `.agents/rules/<name>.md` (`glob`, `model_decision`, `manual`; inspect via `/agy-customizations`). Run `agy_max_audit.py prompt-audit` (`max-agent`) for `<500`-token budgets and duplicate `~/.gemini/GEMINI.md` cleanup.
- **Eliminate repeat prompts:** Add targeted `Allow` rules in `Settings > Permissions` / `/permissions` (e.g., `command(npm test)`, `read_url(docs.example.com)`) and browser domain allowlists.

## 3. Reversibility Test, Deny Rules, and Isolation

Classifiers and `Auto` are probabilistic—enforce deterministic boundaries:

- **Reversibility Test:** *"If the agent gets this wrong once, can I take it back?"* Let Git absorb bad edits; block irreversible damage with standing **`Deny` rules** (`Deny > Ask > Allow` overrides `Auto` and `Turbo`):
  - `command(rm -rf)` — destructive deletions (`rm -rf /|~|$HOME`, split `-r -f`, `sudo` wrappers)
  - `command(git push --force*)` & `+refspec` (`+main`, `+HEAD:main`) — shared history protection
  - `command(git reset --hard*)` & `command(sudo)` — uncommitted work & privilege escalation
  - `write_file(.git/)`, `read_file(.env*)`, `write_file(~/.ssh)` — Git internals, secrets, SSH keys
- **Local Terminal Sandbox vs. Remote Agents:**
  - **Terminal sandbox** (auto in `Default`/`Auto`; `agy --sandbox` / `"enableTerminalSandbox": true`): OS-level isolation (Linux namespaces, macOS `sandbox-exec`, Windows 11 24H2+) isolating parent/host filesystem access, `~/.ssh`, and `.git/` writes; pair with `PreToolUse` / `Deny` rules to block workspace-local `.env*` secret reads and tighten network controls (`allowed_hosts` / `read_url`).
  - **Remote Agents:** Disposable cloud Linux VM with a fresh clone—zero local `.env`, `~/.ssh`, or host FS; proxied plugin tokens in `/opt/antigravity/tokens`; traffic outside `Turbo` limited to plugin hosts and `allowed_hosts`. **Defaults to `always-proceed (turbo)`**: harden with Remote `/permissions` and committed `.agents/hooks.json`.

See [references/permissions-and-reversibility.md](references/permissions-and-reversibility.md).

## 4. 4-Event Verification Loops (`.agents/hooks.json`)

Prompt for manifest-grounded milestones (`package.json`, `pyproject.toml`), real command output, and `/browser` UI checks. Enforce gates via `.agents/hooks.json` or `~/.gemini/config/hooks.json` (`/hooks` or `Customizations > Hooks`) using **JSON stdin/stdout**:

- **`SessionStart`:** One-time setup/context without repeating prefix steps every turn.
- **`PreToolUse`** (`run_command`, `write_file|replace_file_content`): Emit `{"decision": "deny", "reason": "..."}` or explicit `{"decision": "allow"}` (`{}` defaults to deny).
- **`PostToolUse`** (edit tools): Run fast formatters (`prettier`, `eslint --fix`, `ruff format`) and print `{}` (cannot force retries).
- **`Stop`:** Run quiet tests (`max-agent` `output-audit`); return `{"decision": "continue", "reason": "..."}` on failure or `{"decision": "stop"}` on pass, capped at `executionNum >= 5` + `AGY_STOP_HOOK_ACTIVE=1`.

Deploy `skills/max-agent/assets/hooks.json` to `.agents/hooks.json`. Details and `PreInvocation` bug notes: [references/hooks-and-verification-loops.md](references/hooks-and-verification-loops.md).

## 5. Headless CI, Risk-Tiered Review, and Mode Scaling

- **CI universal gate:** Every autonomous session opens a PR; run headless `agy -p "..."` (or streaming JSON) for CI autofix, and allow GitHub auto-merge only on low risk.
- **`@verifier` + `0 / 1 / 2` review:** Run fresh-context `@verifier` (optionally a different model) for weakened tests/edge cases, inspect test diffs first (`/diff` or Review pane, plus `/browser` for UI), then match human review to risk: **Low (docs/copy) = `0`**; **Standard = `1`**; **High-risk = `2`**.
- **Mode matching:** `Orchestrator (Neon)` (multi-file edit-test loops, `<120K`), `/goal` (single-agent loop until criteria pass), `/swarm` (`3+` independent slices + `@verifier`; check `burnrate` **15x Gate**), `/teamwork` (multi-hour/day projects with scoping & milestone gates).

See [references/ci-and-multi-agent-scaling.md](references/ci-and-multi-agent-scaling.md).

## 6. Gotchas

- **No exit-code `2` in hooks:** Antigravity ignores exit code `2`; `PostToolUse` prints `{}` and only `Stop` (`{"decision": "continue"}`, `executionNum >= 5`) loops back.
- **`PreInvocation` panic & bloat:** Never emit `systemMessage.metadata.user_markdown` (panics `ScrubInternalFields`, drops `injectSteps`); prefer `SessionStart` over repeated `injectSteps`.
- **Empty `{}` in `PreToolUse` denies:** Always print `{"decision": "allow"}` on permitted calls.
- **Remote `Turbo` & sandbox scope:** Terminal sandbox does not isolate MCP servers, hooks, or Antigravity files; Remote VMs default to `always-proceed (turbo)`, so guard pushes/connectors via Remote `/permissions` and `.agents/hooks.json`.
- **Single-home rule:** Offload KV-cache/audits to `max-agent` and quota/effort routing to `burnrate`.
