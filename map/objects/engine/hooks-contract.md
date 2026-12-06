---
type: object
title: Hooks Contract
description: 3-way byte-identical 4-event JSON stdin/stdout session, reversibility, post-edit, and Stop hooks.
cluster: engine
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: f93e906
entity: skills/max-agent/assets/hooks.json
---

# Hooks Contract (`hooks.json`, `.agents/hooks.json`, and `assets/hooks.json`)

The hooks contract enforces Antigravity 4-event JSON stdin/stdout gates identically across plugin root `hooks.json`, workspace `.agents/hooks.json`, and skill template `skills/max-agent/assets/hooks.json`.

## Why this shape

Antigravity ignores Claude Code's exit-code `2` retry convention, treats `{}` in `PreToolUse` as an implicit deny, loops indefinitely if `Stop` lacks `executionNum >= 5`, and panics in `utils.ScrubInternalFields` when `PreInvocation` emits `metadata.user_markdown`.

## Shape

- **Compiled 3-way byte parity (`evals/checks/hooks_sync.py:1-225`):** `evals/checks/hooks_sync.py --build` compiles `skills/max-agent/scripts/session_fence.py` and `evals/hooks_src/{pre_tool_cmd,pre_tool_file,post_tool_edit,stop_hook}.py` (with optional `.agents/max-agent.toml` `--policy`) into byte-identical `hooks.json`, `.agents/hooks.json`, and `skills/max-agent/assets/hooks.json` (`64,223` B); `--verify` and `cmp -s` enforce exact synchronization.
- **`SessionStart` (`max-agent-session-fence`, `hooks.json:2-10`):** Compiled inline `session_fence.py` (`timeout: 5`) inspecting `modelName`, `thinkingEffort`/`effort`, and `lastUserInput` with zero untrusted-workspace code execution, failing open (`{}`).
- **`PreToolUse` (`max-agent-safety-gate`, `hooks.json:11-34`):** Entry `[0]` (`run_command`, `evals/hooks_src/pre_tool_cmd.py:1-792`) fails closed on empty/invalid JSON, recursion depth `>6`, dynamic `argv0`, shell grouping/keywords, attached redirections, symlink/glob secret targets, destructive `rm -r`/`find -exec`/`git` mutations (while allowing scoped `find . -name '*.pyc' -delete` and `.env.{example,sample,template}`); Entry `[1]` (`evals/hooks_src/pre_tool_file.py:1-125`, covering file + search tools) blocks secret reads/writes, `.git/` writes, symlink escapes, and local `file:///` / devbox-UUID writes outside workspace-relative exempt paths. (Obfuscated `base64 | sh` payloads remain a `wontfix_boundary` delegated to OS Terminal Sandbox.)
- **`PostToolUse` (`evals/hooks_src/post_tool_edit.py:1-85`, `hooks.json:35-48`) & `Stop` (`evals/hooks_src/stop_hook.py:1-83`):** `PostToolUse` emits an `injectSteps[0].ephemeralMessage` warning to run warm `/compact <next-step>` when editing root always-on prefix files (`AGENTS.md`, `GEMINI.md`, `CLAUDE.md`, or `trigger: always_on` rules) and prints `{}` on ordinary edits, malformed JSON, or `MAX_AGENT_DISABLE_HOOK=1`; `Stop` (`executionNum < 5` guard, single shared `105s` monotonic deadline) detects `pytest`/`unittest`/`npm`/`go`/`cargo`, `_tools/links.py`, and `evals/checks/hygiene_audit.py --quick`. Zero `exit 2` or `user_markdown`.

Citations: `hooks.json:1-58`, `.agents/hooks.json:1-58`, `skills/max-agent/assets/hooks.json:1-58`, `evals/checks/hooks_sync.py:1-225`, `evals/hooks_src/pre_tool_cmd.py:1-792`, `evals/hooks_src/pre_tool_file.py:1-125`, `evals/hooks_src/post_tool_edit.py:1-85`, `evals/hooks_src/stop_hook.py:1-83`, `tests/test_agy_max_audit.py:2513-3014`, `tests/test_session_fence.py:229-504`

## Connected to

- **owns:** `max-agent-session-fence`, `max-agent-safety-gate`, `max-agent-post-edit`, `max-agent-stop-verify`
- **owned-by:** [Plugin Manifest](../plugin/plugin-manifest.md) (`hooks.json`), [Skill Package](../skill/skill-package.md) (`assets/hooks.json`), and workspace `.agents/`
- **joins:** [Session Fence](../plugin/session-fence.md), [Guardrail Rules](../plugin/guardrail-rules.md) (`reversibility-guardrails.md`), [Audit CLI](audit-cli.md) (`safety-audit` + `output-audit`), [Benchmark Harness](benchmark-harness.md) (Suites 3–4)
- **looks-like-but-is-not:** `.agents/settings.json` / `.agents/mcp_config.json` (permissions and MCP servers, never hook definitions)

## If you change this

- **Hits:** all 3 `hooks.json` copies (must remain byte-identical), `tests/test_agy_max_audit.py` + `tests/test_session_fence.py`, `agy_max_audit.py safety-audit`, [Benchmark Harness](benchmark-harness.md) Suites 3–4, and `~/.gemini/skills/max-agent/assets/hooks.json`.
- **Does not hit:** `prompt-audit` or `session-autopsy` logic, or [Evidence Vault](../docs/evidence-vault.md).

## Surfaces

| Surface | Role |
|---|---|
| Antigravity CLI / App / Remote Agents | Executes `.agents/hooks.json` or plugin `hooks.json` on 4 lifecycle events |
| `tests/test_agy_max_audit.py` & `test_session_fence.py` | Verifies subprocess JSON contracts and 3-way byte parity |
| `benchmarks/run_max_agent_benchmark.py` | Benchmarks `157` live hook payloads (`accuracy`, `p50`/`p95`/`max` ms) & Suite 4 parity |

## See

- Plugin Root: [hooks.json](../../../hooks.json)
- Template: [assets/hooks.json](../../../skills/max-agent/assets/hooks.json)
- Live: [.agents/hooks.json](../../../.agents/hooks.json)
