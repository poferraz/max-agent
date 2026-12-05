---
name: max-agent
description: Optimize Google Antigravity (`agy`) token economics, KV-cache prefix reuse, cold-start pruning (`AGENTS.md`, `GEMINI.md`, `.agents/rules`, `/mcp`), quiet test outputs, JSON-stdout hooks, warm compaction, and `transcript.jsonl` session autopsies. Complements `burnrate` (model/effort selection) and `antigravity-optimizer` (permissions/sandbox/CI).
file_names:
  - scripts/agy_max_audit.py
  - assets/hooks.json
  - references/cacheonomics-and-prefix-mechanics.md
  - references/prompt-and-mcp-audit-playbook.md
  - references/team-and-enterprise-governance.md
---
# Max-Agent (Antigravity Cache & Context Optimizer)

Stretch 5-hour/weekly quotas and cut wasted prefill by protecting the KV-cache prefix, shrinking Turn-1 overhead, silencing sub-threshold output noise, and auditing local `transcript.jsonl` trajectories.

**Companion skills:** Pair with `burnrate` for pre-task effort multipliers (`low` `1x`, `medium` `2.5x`, `high` `5x`, `xhigh` `8.6x`) and `antigravity-optimizer` for `Auto`/Terminal sandbox permissions and CI pipelines.

---

## Workflow 1: Deterministic Cold-Start & Workspace Audit

Run the stdlib-only audit CLI before large tasks or CI checks:

```bash
python3 <skill_dir>/scripts/agy_max_audit.py all --workspace .
python3 <skill_dir>/scripts/agy_max_audit.py prompt-audit --workspace . --gemini-home ~/.gemini --json
python3 <skill_dir>/scripts/agy_max_audit.py output-audit --workspace . --fail-on-warn
```

1. **Prune `AGENTS.md` / `GEMINI.md` (`<500` est. tokens each, `<1,000` combined):** Delete repo maps, stack lists, and shouting directives (`IMPORTANT!`, `CRITICAL!`); keep only invisible invariants (e.g., exact quiet test command, legacy env quirks). Short pointer lines directing to `.agents/rules/` or `.agents/skills/` stay exempt from `SITUATIONAL_RULE_BLOAT`. Editing `AGENTS.md`/`GEMINI.md` mid-session without compacting wipes the next turn's KV cache (`MID_SESSION_ALWAYS_ON_EDIT`); warm-`/compact` first.
2. **Eliminate duplicate global `GEMINI.md` injection:** If both `~/.gemini/GEMINI.md` and `~/.gemini/config/GEMINI.md` exist and are non-empty, Antigravity can inject both on Turn 1 and every `0%`-cache swap. Merge enduring prefs into `~/.gemini/config/GEMINI.md` and delete the `~/.gemini/GEMINI.md` duplicate.
3. **Demote situational rules & cap skill size:** Move file/task guidance into `.agents/rules/<topic>.md` (`glob`, `model_decision`, `manual`; `24 KB` file cap, `20,000`-token combined budget -> `RULES_BUDGET_EXCEEDED`; `always_on` rules count toward the `1,000`-token always-on budget). Keep `SKILL.md` under `5,000` tokens (`<2,500` target) with key rules front-loaded in the top 120 lines to avoid `24 KB` bottom-truncation. Catalog budget (`<4,000` tokens) deduplicates active skills by `skill_name` (workspace overrides global) while still checking every `SKILL.md` for truncation and missing `file_names`.
4. **Swap heavy MCPs & disable eager custom schemas:** Check `/mcp` and `/context`. Disable CLI-replaceable MCPs (`github`, `aws`, `gcloud`, `git`, `filesystem`) and invoke `gh`, `aws`, `gcloud`, `git`, `gdrive`, or built-in file tools directly. Avoid `"eager": true` on custom MCPs (`MCP_EAGER_LOADING_ENABLED`) to preserve on-demand discovery.

## Workflow 2: Protect the Prompt Cache Prefix (Orchestrator & Mid-Session Rules)

- **Token physics:** Output tokens run autoregressively; cached input reads earn ~95% discounts (`0.05x` on Neon) only on a byte-exact prefix starting from token `0`. Mid-session model or `/effort` switches invalidate KV state (`0.0%` median cache hit, `10.2x` uncached spike in `107`-session logs).
- **Prevent `>=120K–150K` `Orchestrator (Neon)` ping-pong spikes:** Below **`120K`**, `Orchestrator (Neon)` saves `~24%` quota (`~19%` faster) across `10+`-turn Hydrogen execution bursts without effort toggles (`healthy_orchestrator_bursts`). Above **`120K–150K`**, `<=3`-turn Neon ↔ Hydrogen ping-ponging (`HIGH_DEPTH_PING_PONG_SWAP`) triggers `0%`-cache frontier re-prefills. **Rule:** run `/compact <next-step>` *before* frontier hand-back above `120K–150K`, or lock standalone **`Gemini 4 Neon`** (`high` `5x` or `medium` `2.5x`) for deep `>150K` threads.
- **Avoid `agy --agent` custom-agent overhead:** Prefer the default agent + `SKILL.md` (`1x` billing) over `agy --agent` profiles (subject to `4.00x` quota billing risk in CLI v1.5.17).

## Workflow 3: Eliminate Sub-Threshold Output Bloat & Firewall Exploratory Reads

Verbose outputs under the spill-to-disk threshold stay embedded inline and re-bill on every later turn.

1. **Target exact paths:** Attach `@file` or `@dir` upfront instead of broad repo scans.
2. **Commit quiet test reporters:** Enforce `vitest run --reporter=dot`, `jest --silent`, `pytest -q --tb=short`, `go test ./...` (no `-v`), `cargo test -q`, `npx playwright test --reporter=dot`, `mvn test -q`, and `./gradlew test -q` in manifests, `Makefile` (supports `\` continuations), `.github/workflows/*.yml|*.yaml` `run:` steps, `Stop` hooks, and `AGENTS.md` (negative prose like `never`/`avoid`/`bad:` and `PreToolUse` guards are exempt).
3. **Deploy Antigravity JSON-stdout hooks (`assets/hooks.json`):** Copy byte-identically to `.agents/hooks.json` (never exit-code `2`):
   - `PreToolUse` (`run_command`): outputs `{"decision": "deny", "reason": "..."}` on `rm -rf /` (including separated `-r -f` / `sudo rm -f -r /` / `~` / `$HOME`), `git push --force`, `git push origin +main` / `+HEAD:main` (`+refspec`), and `git reset --hard`; else explicit `{"decision": "allow"}` (allowing `rm -rf ./build`, `rm -r -f ./dist`, `git push --force-with-lease`).
   - `PostToolUse`: runs fast formatters and outputs `{}` (cannot force retries).
   - `Stop`: runs quiet tests; returns `{"decision": "continue", "reason": "..."}` on fail, capped at `executionNum >= 5` -> `{"decision": "stop"}`.
   - **Avoid `PreInvocation` `metadata.user_markdown`:** triggers a Go protobuf panic in `ScrubInternalFields` and drops `injectSteps`.
4. **Firewall noisy digs & side lookups:** Delegate broad reads/UI checks to isolated subagents (`research` read-only, `browser` on Gemini Flash, `self`). Use `/btw <question>` for zero-history side lookups (note: does not share parent KV cache; unavailable in `-p` or `--remote-agent`).

## Workflow 4: Session Lifecycle & Warm Compaction Timing

| Need | Command | Prefix & Workspace Effect |
| --- | --- | --- |
| **Unrelated task switch** | `/clear` (`/new`) | Resets prefix cleanly (`agy conversations clean\|compact` offline) |
| **Undo bad agent path** | `/rewind` (`/undo`) | Reverts onto warm cached prefix (**CLI unconditionally reverts files—commit first**) |
| **Parallel / risky path** | `/fork` + `/resume <id>` | Branches cleanly without polluting the main session |
| **Milestone / before break** | `/compact <next-step>` | Writes compact **Checkpoint buffer (`⊠`)** outside `/context`; run **warm** before TTL expiry |

## Workflow 5: Failure-Mode Triage & Team/Enterprise Governance

- **Diagnose before escalating:** *"Didn't know enough"* (missed subtlety/architecture) -> upgrade **Model tier** (`Hydrogen` -> `Neon` / `/boost` / `@verifier`); *"Didn't try hard enough"* (skipped edge cases/checks) -> raise **`/effort`** or add a deterministic **`Stop` hook**.
- **Enterprise & billing guardrails:** Configure regional models in `Google Cloud Console > Gemini Enterprise > Settings > AI developer tools` (`Standard`/`Plus`; Enterprise `gemini-pro-orchestrator` locks `Carbon High + Hydrogen High`). Set `Settings > Models > AI Credit Overages` to `Never` unless unattended `/goal` bursts need `Always`. Harden Remote Agents (`always-proceed (turbo)`) with committed `.agents/hooks.json` and Remote `/permissions`.
- **Run local `transcript.jsonl` autopsies & quantify waste (`impact_estimate`):**
  ```bash
  python3 <skill_dir>/scripts/agy_max_audit.py session-autopsy --transcripts ~/.gemini/jetski/brain
  ```
  Flags `>30`-turn monotonic uncompacted sessions, `>4,000`-char (`>1,000`-token) un-delegated tool outputs, harmful `model_or_effort_swaps` (`HIGH_DEPTH_PING_PONG_SWAP` with `uncached_spike_ratio`, distinguishing healthy `<120K` `10+`-turn bursts), `MID_SESSION_ALWAYS_ON_EDIT`, and quantifies `est_reclaimable_tokens_per_25_turn_session`.

---

## Reference Navigation

- `references/cacheonomics-and-prefix-mechanics.md` — Token physics, Claude Code -> `agy` map, `107`-session `>150K` swap telemetry, warm/cold TTL.
- `references/prompt-and-mcp-audit-playbook.md` — Cold-start pruning, duplicate global `GEMINI.md` fix, `.agents/rules/*.md` budgets, `/mcp` CLI/eager matrix, quiet test flags.
- `references/team-and-enterprise-governance.md` — Failure triage, JSON-stdout hooks contract, Gemini Enterprise, Remote `Turbo` hardening, `session-autopsy` rubric.
