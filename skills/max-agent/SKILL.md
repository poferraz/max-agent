---
name: max-agent
description: Optimize Google Antigravity (`agy`) token economics, KV-cache prefix reuse, cold-start pruning (`AGENTS.md`, `GEMINI.md`, `.agents/rules`, `/mcp`), quiet test outputs, 4-event JSON hooks, warm compaction, and `transcript.jsonl` telemetry. Complements `burnrate` and `antigravity-optimizer`.
file_names:
  - scripts/agy_max_audit.py
  - scripts/session_fence.py
  - assets/hooks.json
  - references/cacheonomics-and-prefix-mechanics.md
  - references/prompt-and-mcp-audit-playbook.md
  - references/team-and-enterprise-governance.md
---
# Max-Agent (Antigravity Cache & Context Optimizer)

Stretch 5-hour/weekly quotas and cut wasted prefill by protecting the KV-cache prefix, shrinking Turn-1 overhead, silencing sub-threshold output noise, and auditing local `transcript.jsonl` trajectories.

**Companion skills:** Pair with [burnrate](../burnrate/SKILL.md) for effort multipliers (`low` `1x`, `medium` `2.5x`, `high` `5x`, `xhigh` `8.6x`), `/run-workflow` vs `/swarm` (**15x Gate**), and Flash subagents (`@repo-scout`, `@diff-reviewer`, `@quota-auditor`), and with [antigravity-optimizer](../antigravity-optimizer/SKILL.md) for `Auto`/Terminal sandbox permissions, Reversibility Test `Deny` rules, and `agy -p` CI pipelines.

---

## Workflow 1: Deterministic Cold-Start, Route & Safety Audits

Run the stdlib-only v3 audit CLI before large tasks or CI checks:

```bash
python3 <skill_dir>/scripts/agy_max_audit.py all --workspace . --fail-on-warn
python3 <skill_dir>/scripts/agy_max_audit.py prompt-audit --workspace . --gemini-home ~/.gemini --json
python3 <skill_dir>/scripts/agy_max_audit.py output-audit --workspace . --fail-on-warn
python3 <skill_dir>/scripts/agy_max_audit.py route-audit --workspace . --model "gemini-4-neon-xhigh" --prompt "Rename foo"
python3 <skill_dir>/scripts/agy_max_audit.py safety-audit --workspace . --fail-on-warn
```

1. **Prune `AGENTS.md` / `GEMINI.md` (`<500` est. tokens each, `<1,000` combined):** Delete repo maps, stack lists, and shouting directives (`IMPORTANT!`, `CRITICAL!`); keep only invisible invariants (e.g., exact quiet test command, legacy env quirks). Short pointer lines to `.agents/rules/` or `.agents/skills/` stay exempt from `SITUATIONAL_RULE_BLOAT`. Editing `AGENTS.md`/`GEMINI.md` mid-session without compacting wipes the next turn's KV cache (`MID_SESSION_ALWAYS_ON_EDIT`); warm-`/compact` first.
2. **Eliminate duplicate global `GEMINI.md` injection:** If both `~/.gemini/GEMINI.md` and `~/.gemini/config/GEMINI.md` exist and are non-empty, Antigravity can inject both on Turn 1 and every `0%`-cache swap. Merge enduring prefs into `~/.gemini/config/GEMINI.md` and delete `~/.gemini/GEMINI.md`.
3. **Demote situational rules & cap skill size:** Move scoped guidance into `.agents/rules/<topic>.md` or plugin `rules/*.md` (`glob`, `model_decision`, `manual`; `24 KB` cap, `20,000`-token combined budget -> `RULES_BUDGET_EXCEEDED`; `always_on` rules count toward the `1,000`-token always-on budget). Keep `SKILL.md` under `5,000` tokens (`<2,450` target) with key workflows front-loaded in the top 120 lines to avoid `24 KB` bottom-truncation. Catalog budget (`<4,000` tokens) deduplicates active skills by `skill_name` while checking every `SKILL.md` for truncation and missing `file_names`.
4. **Swap heavy MCPs & disable eager custom schemas:** Check `/mcp` and `/context`. Disable CLI-replaceable MCPs (`github`, `aws`, `gcloud`, `git`, `filesystem`) and invoke `gh`, `aws`, `gcloud`, `git`, or built-in file tools directly. Avoid `"eager": true` on custom MCPs (`MCP_EAGER_LOADING_ENABLED`).

## Workflow 2: Protect the Prompt Cache Prefix (Orchestrator & Mid-Session Rules)

- **Token physics:** Output tokens run autoregressively; cached input reads earn ~95% discounts (`0.05x` on Neon) only on a byte-exact prefix starting from token `0`. Mid-session model or `/effort` switches invalidate KV state (`0.0%` median cache hit, `10.2x` uncached spike in `107`-session logs).
- **Prevent `>=120K–150K` `Orchestrator (Neon)` ping-pong spikes:** Below **`120K`**, `Orchestrator (Neon)` saves `~24%` quota (`~19%` faster) across `10+`-turn Hydrogen execution bursts without effort toggles (`healthy_orchestrator_bursts`). Above **`120K–150K`**, `<=3`-turn Neon ↔ Hydrogen ping-ponging (`HIGH_DEPTH_PING_PONG_SWAP`) triggers `0%`-cache frontier re-prefills. **Rule:** run `/compact <next-step>` *before* frontier hand-back above `120K–150K`, or lock standalone **`Gemini 4 Neon`** (`high` `5x` or `medium` `2.5x`) for deep `>150K` threads.
- **Avoid `agy --agent` custom-agent overhead:** Prefer the default agent + `SKILL.md` (`1x` billing) over `agy --agent` profiles (`4.00x` billing risk in CLI v1.5.17).

## Workflow 3: Silence Sub-Threshold Outputs, Firewall Reads & Deploy 4-Event Hooks

Verbose outputs under the spill-to-disk threshold stay embedded inline and re-bill on every later turn.

1. **Target exact paths:** Attach `@file` or `@dir` upfront instead of broad repo scans.
2. **Commit quiet test reporters:** Enforce `vitest run --reporter=dot`, `jest --silent`, `pytest -q --tb=short`, `go test ./...` (no `-v`), `cargo test -q`, `npx playwright test --reporter=dot`, `mvn test -q`, and `./gradlew test -q` in manifests, `Makefile` (`\` continuations), `.github/workflows/*.yml|*.yaml` `run:` blocks, `Stop` hooks, and `AGENTS.md` (negative prose and `PreToolUse` guards are exempt).
3. **Deploy 4-event JSON-stdout hooks (`assets/hooks.json`):** Keep root `hooks.json`, `.agents/hooks.json`, and `assets/hooks.json` byte-identical (never exit-code `2` or `PreInvocation` `metadata.user_markdown`):
   - `SessionStart` (`scripts/session_fence.py`): Pre-flight routing fence emitting one plain-string `ephemeralMessage` only on leaks (`xhigh` routine work, standalone frontier sweeps/trivial/`<120K` loops); silence via `MAX_AGENT_DISABLE_HOOK=1` or `BURNRATE_DISABLE_HOOK=1`.
   - `PreToolUse`: Entry `[0]` (`run_command`) denies destructive `rm` (`/`/`/*`/`~`/`$HOME`, split `-r -f`, `sudo`/`env`/`command`), force push (`--force`, `-f`, `+refspec`), `git reset --hard`, `sudo`, and real `.env` shell reads/writes (allowing `.env.example`/`.env.sample`/`.env.template`, `rm -rf ./build`, `--force-with-lease`); Entry `[1]` (file tools) denies writes into `.git/` internals and reads/writes of real `.env` / `~/.ssh/`; else explicit `{"decision": "allow"}`.
   - `PostToolUse`: Fast quiet formatter stub printing `{}`.
   - `Stop`: Runs quiet tests; returns `{"decision": "continue", "reason": "..."}` on fail, capped at `executionNum >= 5` or `AGY_STOP_HOOK_ACTIVE=1` -> `{"decision": "stop"}`.
4. **Firewall noisy digs & side lookups:** Delegate broad reads/reviews to Flash subagents (`@repo-scout`, `@diff-reviewer`, `@quota-auditor` per `burnrate`) or `browser` (`flash`). Use `/btw <question>` for zero-history side lookups (does not share parent KV cache; unavailable in `-p` / `--remote-agent`).

## Workflow 4: Session Lifecycle & Warm Compaction Timing

| Need | Command | Prefix & Workspace Effect |
| --- | --- | --- |
| **Unrelated task switch** | `/clear` (`/new`) | Resets prefix cleanly (`agy conversations clean\|compact` offline) |
| **Undo bad agent path** | `/rewind` (`/undo`) | Reverts onto warm cached prefix (**CLI unconditionally reverts files—commit first**) |
| **Parallel / risky path** | `/fork` + `/resume <id>` | Branches cleanly without polluting the main session |
| **Milestone / before break** | `/compact <next-step>` | Writes compact **Checkpoint buffer (`⊠`)** outside `/context`; run **warm** before TTL expiry |

## Workflow 5: Failure-Mode Triage, Routing/Safety Audits & Enterprise Governance

- **Diagnose before escalating:** *"Didn't know enough"* -> upgrade **Model tier** (`Hydrogen` -> `Neon` / `/boost` / `@verifier`); *"Didn't try hard enough"* -> raise **`/effort`** or add a **`Stop` hook**.
- **Enterprise & billing guardrails:** Configure regional models in `Google Cloud Console > Gemini Enterprise > Settings > AI developer tools` (`Standard`/`Plus`; Enterprise `gemini-pro-orchestrator` locks `Carbon High + Hydrogen High`). Set `Settings > Models > AI Credit Overages` to `Never` unless unattended `/goal` bursts need `Always`. Harden Remote Agents (`always-proceed (turbo)`) with committed `.agents/hooks.json` and Remote `/permissions`.
- **Audit local transcripts, routing & safety:** `session-autopsy` flags `>30`-turn monotonic sessions, `>4,000`-char undelegated tool outputs, `HIGH_DEPTH_PING_PONG_SWAP`, and `MID_SESSION_ALWAYS_ON_EDIT`; `route-audit` flags `xhigh` overprovisioning, `<120K` standalone Neon loops, unneeded `/swarm` (`<3` slices), telephone bloat, and frontier scout agents; `safety-audit` flags exit-code-`2`, `user_markdown`, uncapped `Stop`, parity drift, and missing reversibility gates alongside `est_reclaimable_tokens_per_25_turn_session`.

---

## Reference Navigation

- [references/cacheonomics-and-prefix-mechanics.md](references/cacheonomics-and-prefix-mechanics.md) — Token physics, Claude Code -> `agy` map, `107`-session `>150K` swap telemetry, warm/cold TTL.
- [references/prompt-and-mcp-audit-playbook.md](references/prompt-and-mcp-audit-playbook.md) — Cold-start pruning, duplicate global `GEMINI.md` fix, `.agents/rules/*.md` budgets, `/mcp` CLI/eager matrix, quiet test flags.
- [references/team-and-enterprise-governance.md](references/team-and-enterprise-governance.md) — Failure triage, JSON-stdout hooks contract, Gemini Enterprise, Remote `Turbo` hardening, `session-autopsy` rubric.
