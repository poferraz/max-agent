---
name: max-agent
description: Optimize Google Antigravity (`agy`) token economics, KV-cache prefix reuse, cold-start pruning (`AGENTS.md`, `GEMINI.md`, `.agents/rules`, `/mcp`), quiet test outputs, 4-event JSON hooks, warm compaction, and `transcript.jsonl` telemetry. Complements `burnrate` and `antigravity-optimizer`.
file_names:
  - scripts/agy_max_audit.py
  - scripts/session_fence.py
  - scripts/_audit/__init__.py
  - scripts/_audit/common.py
  - scripts/_audit/prompt_output.py
  - scripts/_audit/session_route.py
  - scripts/_audit/safety_impact.py
  - scripts/_audit/shell_lex.py
  - scripts/_audit/autofix.py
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
python3 <skill_dir>/scripts/agy_max_audit.py cost-trend --transcripts ~/.gemini/jetski/brain
python3 <skill_dir>/scripts/agy_max_audit.py fix --workspace . --dry-run
```

1. **Prune `AGENTS.md` / `GEMINI.md` (`<500` est. tokens each, `<1,000` combined):** Delete repo maps, stack lists, and shouting directives (`IMPORTANT!`, `CRITICAL!`); keep only invisible invariants (e.g., exact quiet test command, legacy env quirks). Short pointer lines to `.agents/rules/` or `.agents/skills/` stay exempt from `SITUATIONAL_RULE_BLOAT`. Editing `AGENTS.md`/`GEMINI.md` mid-session without compacting wipes the next turn's KV cache (`MID_SESSION_ALWAYS_ON_EDIT`); warm-`/compact` first.
2. **Eliminate duplicate global `GEMINI.md` injection:** If both `~/.gemini/GEMINI.md` and `~/.gemini/config/GEMINI.md` exist and are non-empty, Antigravity can inject both on Turn 1 and every `0%`-cache swap. Merge enduring prefs into `~/.gemini/config/GEMINI.md` and delete `~/.gemini/GEMINI.md`.
3. **Demote situational rules & cap skill size:** Move scoped guidance into `.agents/rules/<topic>.md` or plugin `rules/*.md` (`glob`, `model_decision`, `manual`; `24 KB` cap, `20,000`-token rules budget -> `RULES_BUDGET_EXCEEDED`; `always_on` rules count against `1,000`-token budget). Keep `SKILL.md` `<5,000`t (`<2,400` target), front-loaded in top `120` lines (`24 KB` cap). Catalog budget (`<4,000`t) deduplicates active skills and validates truncation and `file_names`.
4. **Swap heavy MCPs & disable eager schemas:** Check `/mcp` and `/context`. Disable CLI-replaceable MCPs (`github`, `aws`, `gcloud`, `git`, `filesystem`) for direct CLIs/file tools; avoid `"eager": true` (`MCP_EAGER_LOADING_ENABLED`).

## Workflow 2: Protect the Prompt Cache Prefix (Orchestrator & Mid-Session Rules)

- **Token physics:** Output tokens run autoregressively; cached input reads earn ~95% discounts (`0.05x` on Neon) only on a byte-exact prefix starting from token `0`. Mid-session model or `/effort` switches invalidate KV state (`20.88x` modeled `R4` ping-pong cost vs `R6` under `E3-model`).
- **Prevent `>=120K–150K` `Orchestrator (Neon)` ping-pong spikes:** Below **`120K`**, `Orchestrator (Neon)` saves `~24%` (`~19%` faster) across `10+`-turn Hydrogen bursts (`healthy_orchestrator_bursts`). Above **`120K–150K`**, `<=3`-turn Neon ↔ Hydrogen ping-pong (`HIGH_DEPTH_PING_PONG_SWAP`) forces cold prefill. **Rule:** warm-`/compact <next-step>` before frontier hand-back above `120K–150K`, or lock **`Gemini 4 Neon`** (`high` `5x` or `medium` `2.5x`) for deep `>150K` threads.
- **Avoid `agy --agent` custom-agent overhead:** Prefer the default agent + `SKILL.md` (`1x`) over `agy --agent` profiles (`4.00x` quota risk in CLI v1.5.17).

## Workflow 3: Silence Sub-Threshold Outputs, Firewall Reads & Deploy 4-Event Hooks

Verbose outputs under the spill-to-disk threshold stay inline and re-bill on every later turn.

1. **Target exact paths:** Attach `@file` or `@dir` upfront instead of broad repo scans.
2. **Commit quiet test reporters:** Enforce `vitest run --reporter=dot`, `jest --silent`, `pytest -q --tb=short`, `go test ./...` (no `-v`), `cargo test -q`, `npx playwright test --reporter=dot`, `mvn test -q`, and `./gradlew test -q` in manifests, `Makefile` (`\` continuations), `.github/workflows/*.yml|*.yaml` `run:` blocks, `Stop` hooks, and `AGENTS.md` (negative prose and `PreToolUse` guards exempt).
3. **Deploy 4-event JSON-stdout hooks (`assets/hooks.json`):** Keep root `hooks.json`, `.agents/hooks.json`, and `assets/hooks.json` 3-way identical via `hooks_sync.py` (no exit-code `2` or `metadata.user_markdown`):
   - `SessionStart` (`scripts/session_fence.py`): Pre-flight routing fence emitting one plain-string `ephemeralMessage` on leaks (`xhigh` routine work, standalone frontier sweeps/trivial/`<120K` loops); silence via `MAX_AGENT_DISABLE_HOOK=1` / `BURNRATE_DISABLE_HOOK=1`.
   - `PreToolUse`: Entry `[0]` (`run_command`) denies destructive `rm` (`/`/`/*`/`~`/`$HOME`, split `-r -f`, wrappers), force push (`--force`, `-f`, `+refspec`), `git reset --hard`, `sudo`, `.env*` reads, and `PLAN.md` staging (allowing `.env.{example,sample,template}`, `git commit --no-verify`); Entry `[1]` denies `.git/` mutations, secret reads, and local `/home/`/UUID leaks; else `{"decision": "allow"}`.
   - `PostToolUse`: Emits an `ephemeralMessage` advising warm `/compact <next-step>` when editing root always-on prefix files (`AGENTS.md`, `GEMINI.md`, `CLAUDE.md`, `trigger: always_on` rules); prints `{}` on ordinary edits or `MAX_AGENT_DISABLE_HOOK=1`.
   - `Stop`: Runs quiet tests, `_tools/links.py`, `hygiene_audit.py --quick`; returns `{"decision": "continue"}` capped at `executionNum >= 5` or `AGY_STOP_HOOK_ACTIVE=1` -> `{"decision": "stop"}`.
4. **Firewall noisy digs & side lookups:** Delegate broad reads/reviews to Flash subagents (`@repo-scout`, `@diff-reviewer`, `@quota-auditor`, `@provenance-reviewer`) or `browser` (`flash`). Use `/btw <question>` for zero-history side lookups (un-cached parent fork; unavailable in `-p` / `--remote-agent`).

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

- [references/cacheonomics-and-prefix-mechanics.md](references/cacheonomics-and-prefix-mechanics.md) — Token physics, Claude Code -> `agy` map, `>150K` swap mechanics (`E3-model`), warm/cold TTL.
- [references/prompt-and-mcp-audit-playbook.md](references/prompt-and-mcp-audit-playbook.md) — Cold-start pruning, duplicate global `GEMINI.md` fix, `.agents/rules/*.md` budgets, `/mcp` CLI/eager matrix, quiet test flags.
- [references/team-and-enterprise-governance.md](references/team-and-enterprise-governance.md) — Failure triage, JSON-stdout hooks contract, Gemini Enterprise, Remote `Turbo` hardening, `session-autopsy` rubric.
