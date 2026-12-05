---
type: object
title: Hooks Contract
description: 3-way byte-identical 4-event JSON stdin/stdout session, reversibility, post-edit, and Stop hooks.
cluster: engine
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: 9de2d34
entity: skills/max-agent/assets/hooks.json
---

# Hooks Contract (`hooks.json`, `.agents/hooks.json`, and `assets/hooks.json`)

The hooks contract enforces Antigravity 4-event JSON stdin/stdout gates identically across plugin root `hooks.json`, workspace `.agents/hooks.json`, and skill template `skills/max-agent/assets/hooks.json`.

## Why this shape

Antigravity ignores Claude Code's exit-code `2` retry convention, treats `{}` in `PreToolUse` as an implicit deny, loops indefinitely if `Stop` lacks `executionNum >= 5`, and panics in `utils.ScrubInternalFields` when `PreInvocation` emits `metadata.user_markdown`.

## Shape

- **3-way byte parity (`28,819` bytes):** `hooks.json`, `.agents/hooks.json`, and `skills/max-agent/assets/hooks.json` are verified byte-identical by `tests/test_agy_max_audit.py`, `agy_max_audit.py safety-audit` (`HOOKS_PARITY_DRIFT`), and Suite 4 (`cmp -s`).
- **`SessionStart` (`max-agent-session-fence`, `2-10`):** Python 3.12 one-liner (`timeout: 5`) locating `session_fence.py` (`./skills/max-agent/...`, `wd / skills/...`, `.agents/skills/...`, `wd / .agents/skills/...`, or `~/.gemini/{config/,}skills/...`), calling `evaluate_session`, and failing open (`{}`).
- **`PreToolUse` (`max-agent-safety-gate`, `11-34`):** Entry `[0]` (`run_command`, `13-22`) fails closed on malformed/non-dict JSON or non-string `CommandLine`; parses `$()`/backticks, `;`/`&&`/`||`/`|`/`&`/`\n`, quote-stripped fallback tokens, wrappers (`sudo`/`env`/`command`/`xargs` sticky pipe root/`nice`/`timeout`/`eval`), `sh/bash/zsh -c` (incl. `--`), piped shells (`echo ... | sh`, `| cat | sh`) & here-strings (`<<<`), inline `python`/`node`/`ruby`/`perl` code literals, list args & `.git/` mutation patterns, destructive `rm` (incl. `.git/`), `sed -i`/`truncate`/`chmod`/`chown` on `.git/`, `git reset --hard`, `git push` (`--force`/`-f`/`--mirror`/`+refspec`/`--delete`/`-d`/`:main`/`HEAD:+main`/`--force-with-lease=<main|master|:>`), `.git/` shell write redirects/`tee`/`dd`/`cp`/`mv`, case-insensitive `.env*`, and `~/.ssh/` (allowing `rm -rf ./build`, `--force-with-lease origin feat`, `.env.{example,sample,template}`, `cat .git/HEAD`, `echo "hello" | sh`, read-only `open(".git/HEAD").read()`); Entry `[1]` (`write_file|write_to_file|edit_file|replace_file_content|multi_replace_file_content|read_file|view_file`, `23-32`) fails closed on bad JSON, strips quotes (`".env"`), normalizes `..`, and blocks `.git/` writes + case-insensitive real `.env*`/`~/.ssh/` reads or writes.
- **`PostToolUse` (`max-agent-post-edit`, `35-48`) & `Stop` (`max-agent-stop-verify`, `49-57`):** `PostToolUse` (incl. `write_to_file`, `timeout: 15`) ignores malformed JSON and prints `{}`; `Stop` (`timeout: 120`, inner `subprocess.run(..., timeout=110)`) emits `{"decision": "stop"}` on `executionNum >= 5`, `AGY_STOP_HOOK_ACTIVE == "1"`, passing tests, negative/bool/string `executionNum`, or empty/malformed stdin, else runs quiet tests (`unittest`, `pytest -q --tb=short`, `npm test --silent`). Zero `exit 2` or `user_markdown`.

Citations: `hooks.json:1-58`, `.agents/hooks.json:1-58`, `skills/max-agent/assets/hooks.json:1-58`, `tests/test_agy_max_audit.py:490-618`, `tests/test_agy_max_audit.py:1079-1131`, `tests/test_agy_max_audit.py:2080-2225`, `tests/test_agy_max_audit.py:2345-2423`, `tests/test_agy_max_audit.py:2512-2568`, `tests/test_session_fence.py:206-263`, `tests/test_session_fence.py:406-443`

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
| `benchmarks/run_max_agent_benchmark.py` | Benchmarks `140` live hook payloads (`accuracy`, `p50`/`p95`/`max` ms) & Suite 4 parity |

## See

- Plugin Root: [hooks.json](../../../hooks.json)
- Template: [assets/hooks.json](../../../skills/max-agent/assets/hooks.json)
- Live: [.agents/hooks.json](../../../.agents/hooks.json)
