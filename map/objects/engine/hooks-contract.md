---
type: object
title: Hooks Contract
description: 3-way byte-identical 4-event JSON stdin/stdout session, reversibility, post-edit, and Stop hooks.
cluster: engine
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
entity: skills/max-agent/assets/hooks.json
---

# Hooks Contract (`hooks.json`, `.agents/hooks.json`, and `assets/hooks.json`)

The hooks contract enforces Antigravity 4-event JSON stdin/stdout gates identically across plugin root `hooks.json`, workspace `.agents/hooks.json`, and skill template `skills/max-agent/assets/hooks.json`.

## Why this shape

Antigravity ignores Claude Code's exit-code `2` retry convention, treats `{}` in `PreToolUse` as an implicit deny, loops indefinitely if `Stop` lacks `executionNum >= 5`, and panics in `utils.ScrubInternalFields` when `PreInvocation` emits `metadata.user_markdown`.

## Shape

- **Compiled 3-way byte parity (`evals/checks/hooks_sync.py:1-270`):** `evals/checks/hooks_sync.py --build` validates zero raw single quotes in stripped source (`_compile_inline_py`, `32-50`), deterministically `zlib+base64` compresses bodies `> 24,000` B, and compiles `skills/max-agent/scripts/session_fence.py` and `evals/hooks_src/{pre_tool_cmd,pre_tool_file,post_tool_edit,stop_hook}.py` (or `lean_pre_tool_cmd.py` under `--profile lean`, `<4 KB` uncompressed) into byte-identical `hooks.json`, `.agents/hooks.json`, and `skills/max-agent/assets/hooks.json` (`61,318` B full); `--verify` and `cmp -s` enforce exact synchronization.
- **`SessionStart` (`max-agent-session-fence`, `hooks.json:2-10`):** Compiled inline `session_fence.py` (`timeout: 5`) inspecting `modelName`, `thinkingEffort`/`effort`, and `lastUserInput` with zero untrusted-workspace code execution, failing open (`{}`).
- **`PreToolUse` (`max-agent-safety-gate`, `hooks.json:11-34`):** Entry `[0]` (`run_command`, `evals/hooks_src/pre_tool_cmd.py:1-3108`, `138,260` B stripped -> **`31,903` B** `zlib+b64` `< 32,767` B direct `execve`) fails closed on empty/invalid JSON, recursion depth `>6`, dynamic `argv0`, leading unquoted redirections (`_strip_unquoted_redirs`, `2513-2632`), nested `"$(...)"` `ctx_stack`, arithmetic `$((...))` (`in_arith`), `<<=`/FD heredocs & `0<<<`, `{`/named `coproc`/`f()` `case ;&/;;&`, ANSI-C `\x00` truncation, wrapper flags/`--` + `xargs -a` + `strace` long value flags/`ltrace`/`chrt`/`taskset`/`stdbuf`/`script`, `bash -O`/`--init-file`, `printf` reuse, `cat <(...) | sh`, depth-24 & 3-part stepped `{start..end..step}` (`_parse_brace_range`, cap `256`) + prefix-DP braces, prefixed/triple-quoted `_fold_code_lits` + Ruby `mode: "w"` + Perl pipe `open`/indirect `system`/`awk`, `grep`/`rg` `--include`/`-g`/`--type-add`/`--exclude-from`/`--ignore-file*` & `*.env*`/`*[.]env*` globs + `<rev>:<path>` + git `:(magic)`/`:/` secrets (allowing `git grep`/`git log -S` literals & `.env.{example,sample,template,d.ts,defaults}`), attached redirections, symlink escapes, and destructive `rm -r`/`find -exec`/`git push`; Entry `[1]` (`evals/hooks_src/pre_tool_file.py:1-249`, `12,105` B inline) covers file/search tools incl. `_expand_braces` (`L84-134`), `_is_glob_secret_base` (`L136-146`), segment `.ssh` globs (`L158-160`), `Includes`/`Globs` (`L175-209`), `.git/` writes, symlink escapes, and `file:///` / devbox-UUID writes. (Decoded `base64 | sh` streams remain `wontfix_boundary` under OS Terminal Sandbox.)
- **`PostToolUse` (`evals/hooks_src/post_tool_edit.py:1-85`, `hooks.json:35-48`) & `Stop` (`evals/hooks_src/stop_hook.py:1-91`):** `PostToolUse` emits an `injectSteps[0].ephemeralMessage` warning to run warm `/compact <next-step>` when editing root always-on prefix files (`AGENTS.md`, `GEMINI.md`, `CLAUDE.md`, or `trigger: always_on` rules) and prints `{}` on ordinary edits, malformed JSON, or `MAX_AGENT_DISABLE_HOOK=1`; `Stop` stops immediately on clean git worktrees (`git status --porcelain` empty) and otherwise guards (`executionNum < 5`, `105s` deadline) across `pytest`/`unittest`/`npm`/`go`/`cargo`, `_tools/links.py`, and `evals/checks/hygiene_audit.py --quick`. Zero `exit 2` or `user_markdown`.

Citations: `hooks.json:1-58`, `.agents/hooks.json:1-58`, `skills/max-agent/assets/hooks.json:1-58`, `evals/checks/hooks_sync.py:1-270`, `evals/hooks_src/pre_tool_cmd.py:1-3108`, `evals/hooks_src/lean_pre_tool_cmd.py:1-68`, `evals/hooks_src/pre_tool_file.py:1-249`, `evals/hooks_src/post_tool_edit.py:1-85`, `evals/hooks_src/stop_hook.py:1-91`, `tests/test_agy_max_audit.py:2541-3027`, `tests/test_r1_remediation.py:1-478`, `tests/test_r2_remediation.py:1-596`, `tests/test_r3_remediation.py:1-711`, `tests/test_r4_remediation.py:1-637`, `tests/test_session_fence.py:248-519`, `tests/test_m9_v4_pruning.py:1-106`

## Connected to

- **owns:** `max-agent-session-fence`, `max-agent-safety-gate`, `max-agent-post-edit`, `max-agent-stop-verify`
- **owned-by:** [Plugin Manifest](../plugin/plugin-manifest.md) (`hooks.json`), [Skill Package](../skill/skill-package.md) (`assets/hooks.json`), and workspace `.agents/`
- **joins:** [Session Fence](../plugin/session-fence.md), [Guardrail Rules](../plugin/guardrail-rules.md) (`reversibility-guardrails.md`), [Audit CLI](audit-cli.md) (`safety-audit` + `output-audit`), [Benchmark Harness](benchmark-harness.md) (Suites 3–4)
- **looks-like-but-is-not:** `.agents/settings.json` / `.agents/mcp_config.json` (permissions and MCP servers, never hook definitions)

## If you change this

- **Hits:** all 3 `hooks.json` copies (must remain byte-identical), `tests/test_agy_max_audit.py` + `tests/test_r1_remediation.py` + `tests/test_r2_remediation.py` + `tests/test_r3_remediation.py` + `tests/test_r4_remediation.py` + `tests/test_session_fence.py`, `agy_max_audit.py safety-audit`, [Benchmark Harness](benchmark-harness.md) Suites 3–4, and `~/.gemini/skills/max-agent/assets/hooks.json`.
- **Does not hit:** `prompt-audit` or `session-autopsy` logic, or [Evidence Vault](../docs/evidence-vault.md).

## Surfaces

| Surface | Role |
|---|---|
| Antigravity CLI / App / Remote Agents | Executes `.agents/hooks.json` or plugin `hooks.json` on 4 lifecycle events |
| `tests/test_agy_max_audit.py`, `test_r{1,2,3,4}_remediation.py` & `test_session_fence.py` | Verifies subprocess JSON contracts and 3-way byte parity |
| `benchmarks/run_max_agent_benchmark.py` | Benchmarks `157` live hook payloads (`accuracy`, `p50`/`p95`/`max` ms) & Suite 4 parity |

## See

- Plugin Root: [hooks.json](../../../hooks.json)
- Template: [assets/hooks.json](../../../skills/max-agent/assets/hooks.json)
- Live: [.agents/hooks.json](../../../.agents/hooks.json)
