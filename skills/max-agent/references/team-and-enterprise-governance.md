# Failure-Mode Triage, Team Governance, and Local Session Autopsy

Sustaining high output quality across individual and team Antigravity usage depends on accurate failure triage, deterministic JSON-stdout verification hooks, enterprise policy alignment, and local `transcript.jsonl` telemetry audits.

---

## 1. Failure-Mode Triage Matrix

Separate **"Didn't know enough"** from **"Didn't try hard enough"** before burning quota on blind `xhigh` or `/swarm` escalations:

| Symptom | Root Cause Diagnosis | Exact Antigravity Action | Counterproductive Mistake |
| --- | --- | --- | --- |
| Misses subtle invariants, chooses wrong design, or misreads unfamiliar APIs | **"Didn't know enough"** (model capability or missing invisible context) | **Upgrade Model Tier:** `Hydrogen` -> `Neon`; or `Orchestrator` -> standalone `Neon`, `/boost`, or fresh-context `@verifier`. Attach missing context via `@file` or scoped `.agents/rules/*.md`. | Raising `/effort` on a smaller model or retrying in a dirty 150K thread |
| Plausible draft that skips edge cases, drops checks, or stops prematurely | **"Didn't try hard enough"** (effort or absent verification loop) | **Raise `/effort` or Enforce `Stop` Hook:** Use `agy --effort high` (or `xhigh` on hard evals), **or** commit `.agents/hooks.json` with a `Stop` test gate so failures loop automatically without paying `xhigh` across easy steps. | Spawning `/swarm` on a single coupled problem |
| Scans dozens of irrelevant files and bloats context past `150K` | **Unbounded exploration** (missing `@file` or subagent firewall) | Interrupt (`Esc`), `/rewind` onto warm prefix (commit first in CLI), target `@file`/`@dir`, or delegate to `research` / Flash `browser`. | Letting the loop continue at `0%` cache hit across swap cycles |
| Loops repeatedly on broken environment or missing dependency | **Uncapped retry loop** | Enforce `executionNum >= 5` + `AGY_STOP_HOOK_ACTIVE=1` circuit breaker in `Stop` hook. | Leaving `AI Credit Overages = Always` on an uncapped loop |

---

## 2. Deterministic Guardrails: Antigravity JSON-Stdout Hooks

Antigravity hooks live in `.agents/hooks.json` (workspace) or `~/.gemini/config/hooks.json` (global), never `settings.json` (inspect via `/hooks` or `Customizations > Hooks`). Unlike Claude Code's exit-code `2`, Antigravity hooks read event JSON on **stdin** and print **JSON on stdout** using active Antigravity tool names (`read_file`, `write_file`, `edit_file`, `replace_file_content`, `multi_replace_file_content`, `run_command`, `call_mcp_tool`):

| Hook Event | Matcher / Template Role (`assets/hooks.json`) | Exact Stdout Contract | Critical Pitfall to Avoid |
| --- | --- | --- | --- |
| **`SessionStart`** | Pre-flight fence (`max-agent-session-fence`) | Invokes `session_fence.py`; emits one plain-string `{"injectSteps": [{"ephemeralMessage": "..."}]}` only on routing leaks, else `{}` | Injecting unconditionally or emitting `metadata.user_markdown` |
| **`PreToolUse`** | `[0]` `run_command`; `[1]` file tools (`max-agent-safety-gate`) | `{"decision": "deny", "reason": "..."}` for destructive `rm`, `--force`/`+refspec`/`--mirror`, `git reset --hard`, `sudo`, `.git/` writes, `.env*` & `~/.ssh/`; explicit `{"decision": "allow"}` on safe commands/reads (`rm -rf ./build`, `--force-with-lease`, `.env.{example,sample,template}`, `view_file` `.git/HEAD`) | Printing `{}` in `PreToolUse` defaults to deny per `antigravity.google/docs/hooks/`; always return `{"decision": "allow"}` when safe |
| **`PostToolUse`** | `write_file\|write_to_file\|edit_file\|replace_file_content\|multi_replace_file_content` (`max-agent-post-edit`) | Fast quiet formatter/linter; **always prints `{}`** | `PostToolUse` **cannot** loop the agent back; exit code `2` is ignored |
| **`Stop`** | End-of-turn gate (`max-agent-stop-verify`) | Checks `executionNum >= 5` or `AGY_STOP_HOOK_ACTIVE=1` -> `{"decision": "stop"}`; runs quiet repo tests (`unittest`, `pytest -q --tb=short`, `npm test --silent`); on fail outputs `{"decision": "continue", "reason": "..."}` | Omitting the `executionNum >= 5` cap creates infinite quota-burning loops |
| **`PreInvocation`** | Turn start (avoid) | **Do NOT emit `systemMessage.metadata.user_markdown`** or unconditional `injectSteps` | `metadata.user_markdown` triggers a Go protobuf panic in `utils.ScrubInternalFields` (`proto_utils.go:33-34`, v1.4.12–v1.5.24 / v2.35.2–v2.38.0) and drops all `injectSteps`; `injectSteps` also persist in prefix history |

*(Pair hooks with `antigravity-optimizer` permissions: `Auto` preset or `Proceed in Sandbox` for Business/Enterprise, `Deny > Ask > Allow`, and local Terminal sandbox.)*

---

## 3. Gemini Enterprise & Team Governance

While Claude Code teams use `managed_settings.json` and OpenTelemetry, Antigravity teams govern spend, models, and safety across four controls:

### A. Gemini Enterprise (`Standard` / `Plus`) & PAYG
Managed via Google Cloud IAM (`roles/discoveryengine.agentspaceUser`, `roles/discoveryengine.agentspaceAdmin`) and:

```text
Google Cloud Console > Gemini Enterprise > Settings > AI developer tools
```

- Configure regional boundaries (`global`, `us`, `eu`), VPC Service Controls, and mTLS/Private Service Connect (`*.rep.googleapis.com`).
- Standard (`$10/mo`) and Plus (`$15/mo`) pool monthly AI credits across seats; optional admin opt-in governs third-party partner models (which generate lightweight first-party Gemini background context summaries).
- **Enterprise Orchestrator Lock:** Enterprise `gemini-pro-orchestrator` locks strictly to **`Gemini 4 Carbon (High) + Gemini 4 Hydrogen (High)`** — compact before `150K` to prevent expensive Carbon ↔ Hydrogen uncached swaps.

### B. `AI Credit Overages` (`Settings > Models`)
- Stored as `useG1Credits` in CLI `settings.json` (not available on business/enterprise accounts):
  - **`Never` (Recommended default):** Hard stop at 5-hour / weekly plan cap so runaway `/swarm`, `/goal`, or retry loops never consume paid AI credits unexpectedly.
  - **`Always`:** Spillover continuity for urgent release/incident windows (only when guarded by `Stop` `executionNum` caps).

### C. Hardening Remote Agents (`always-proceed (turbo)`)
Personal Pro/Ultra Remote Agents run in isolated cloud Linux VMs with proxy-injected `Network secrets` (`/opt/antigravity/tokens`, scoped to `allowed_hosts`) and no local `.env`/`~/.ssh` exposure—**but default to `always-proceed (turbo)`** without `Auto` mode. Harden every team repo by:
1. Committing `.agents/hooks.json` (`PreToolUse` safety gate + capped `Stop` verifier).
2. Configuring dedicated Remote `/permissions` `Deny` rules for irreversible remote side effects.
3. Committing pruned `AGENTS.md`/`GEMINI.md` (`<500` tokens), scoped `.agents/rules/*.md`, and quiet test scripts.

---

## 4. Local Telemetry & `transcript.jsonl` Session Autopsy

Individual Pro/Ultra plans do not export Anthropic-style 2-var OTel metrics; instead, audit local `transcript.jsonl` (and sibling `transcript_full.jsonl` when present) under `~/.gemini/jetski/brain` (and `antigravity*/brain`):

```bash
python3 <skill_dir>/scripts/agy_max_audit.py session-autopsy \
  --gemini-home ~/.gemini --transcripts ~/.gemini/jetski/brain --json
```

*(Pair with `npx ccusage@latest daily` when tracking daily `cache_read_tokens` and `cache_hit_pct`.)*

### Autopsy Metrics & Finding Thresholds (`agy_max_audit.py` v3)

| Metric / Finding ID | Threshold Flagged | Root Cause | Actionable Fix |
| --- | --- | --- | --- |
| **`ENDLESS_UNCOMPACTED_SESSION`** | `> 30` turns with `0` compaction resets (`monotonic: true`) | Un-`/clear`ed multi-task sessions growing linearly | `/clear` (`/new`) between unrelated tasks; warm `/compact <next-step>` at milestones |
| **`LARGE_UNDELEGATED_TOOL_OUTPUT`** | Tool outputs `> 4,000` chars or `> 1,000` est. tokens in main thread | Verbose test logs or broad file/grep reads without subagent isolation | Target `@file`/`StartLine`/`EndLine`, use quiet test flags, and delegate digs via `invoke_subagent` |
| **`MID_SESSION_MODEL_OR_EFFORT_SWAP`** | Harmful `model_or_effort_swaps > 0` (exempts `<120K` `10+`-turn `Orchestrator` bursts without effort toggle) | Model or `/effort` switch mid-thread busting KV prefix (`0%` cache hit) | Lock model & `/effort` at Turn 1, or run warm `/compact` before frontier return |
| **`HIGH_DEPTH_PING_PONG_SWAP`** | Model swaps at `>= 120,000` context tokens with `<= 3` turns between swaps | Deep `Orchestrator` Neon ↔ Hydrogen ping-ponging (`uncached_spike_ratio` ~10x) | Warm `/compact <next-step>` before `120K–150K`, or lock standalone `Gemini 4 Neon` |
| **`MID_SESSION_ALWAYS_ON_EDIT`** | Editing `AGENTS.md` / `GEMINI.md` after Turn 1 followed by model turns before compaction | Prefix root mutation wiping Turn `N+1` KV cache (`100%` miss) | Run warm `/compact <next-step>` right after editing always-on files |
| **Cache, Burst & Impact Telemetry** | `cache_hit_pct`, `healthy_orchestrator_bursts`, `uncached_spike_ratio`, `impact_estimate` | Tracks cache reuse vs. reclaimable 25-turn waste | Target `>=85%` cache hit and `0` `est_reclaimable_tokens_per_25_turn_session` |
