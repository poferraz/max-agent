---
type: object
title: Hooks Contract
description: Byte-identical JSON stdin/stdout safety and Stop verification hooks.
cluster: engine
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: b92fee8
entity: skills/max-agent/assets/hooks.json
---

# Hooks Contract (`assets/hooks.json` and `.agents/hooks.json`)

The hooks contract enforces Antigravity JSON stdin/stdout gates via the distributable template `skills/max-agent/assets/hooks.json` and its byte-identical live copy `.agents/hooks.json`.

## Why this shape

Antigravity ignores Claude Code's exit-code `2` retry convention, treats `{}` in `PreToolUse` as an implicit deny, loops indefinitely if `Stop` lacks `executionNum >= 5`, and panics in `utils.ScrubInternalFields` when `PreInvocation` emits `metadata.user_markdown`.

## Shape

- **Byte parity:** `skills/max-agent/assets/hooks.json` and `.agents/hooks.json` are both `5,216` bytes and verified identical by `tests/test_agy_max_audit.py`.
- **`PreToolUse` (`max-agent-safety-gate`):** Matches `run_command` (`timeout: 10`); denies (`{"decision": "deny", "reason": ...}`) on destructive `rm` (`-rf` or split `-r -f` on `/`, `/*`, `~`, `$HOME`, including `sudo`/shell wrappers), `git reset --hard`, `git push --force`/`-f`, and `+refspec` pushes (`+main`), else prints `{"decision": "allow"}`.
- **`PostToolUse` (`max-agent-post-edit`):** Matches `write_file|edit_file|replace_file_content|multi_replace_file_content` (`timeout: 15`); prints `{}`.
- **`Stop` (`max-agent-stop-verify`):** `timeout: 120`; returns `{"decision": "stop"}` immediately when `executionNum >= 5` or `AGY_STOP_HOOK_ACTIVE == "1"`; else runs quiet tests (`unittest`, `pytest -q --tb=short`, `npm test --silent`) and emits `stop` or `continue`.
- **No `user_markdown`:** Zero `PreInvocation` or `user_markdown` keys exist.

Citations: `skills/max-agent/assets/hooks.json:1-39`, `.agents/hooks.json:1-39`, `tests/test_agy_max_audit.py:490-570`, `tests/test_agy_max_audit.py:1030-1076`

## Connected to

- **owns:** `max-agent-safety-gate`, `max-agent-post-edit`, `max-agent-stop-verify`
- **owned-by:** [Skill Package](../skill/skill-package.md) (`assets/hooks.json`) and workspace `.agents/`
- **joins:** [Benchmark Harness](benchmark-harness.md) (Suite 3 evaluates 30 payloads), [Audit CLI](audit-cli.md) (`output-audit` scans `Stop`/`PostToolUse`)
- **looks-like-but-is-not:** `.agents/settings.json` / `.agents/mcp_config.json` (permissions and MCP servers, never hook definitions)

## If you change this

- **Hits:** `.agents/hooks.json` (must stay byte-identical), `tests/test_agy_max_audit.py` (`test_hooks_json_*`), [Benchmark Harness](benchmark-harness.md) Suite 3, and `~/.gemini/skills/max-agent/assets/hooks.json`.
- **Does not hit:** [Audit CLI](audit-cli.md) `prompt-audit` / `session-autopsy` logic or [Evidence Vault](../docs/evidence-vault.md).

## Surfaces

| Surface | Role |
|---|---|
| Antigravity CLI / App / Remote Agents | Executes `.agents/hooks.json` on `PreToolUse`, `PostToolUse`, `Stop` |
| `tests/test_agy_max_audit.py` | Verifies subprocess JSON contracts and byte parity |
| `benchmarks/run_max_agent_benchmark.py` | Benchmarks 30 payloads (`accuracy`, `p50`/`p95`/`max` ms) |

## See

- Template: [hooks.json](../../../skills/max-agent/assets/hooks.json)
- Live: [.agents/hooks.json](../../../.agents/hooks.json)
