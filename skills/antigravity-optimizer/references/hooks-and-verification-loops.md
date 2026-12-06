# Hooks and Deterministic Verification Loops

Replace interactive line-by-line supervision with deterministic pass/fail checkpoints committed at workspace root (`.agents/hooks.json`) or global config (`~/.gemini/config/hooks.json`, never `settings.json`). Inspect active hooks with `/hooks` in CLI or `Customizations > Hooks` in IDE.

---

## 1. The Antigravity JSON Stdin/Stdout Contract

Unlike Claude Code (which uses exit code `2` to loop back), **Antigravity ignores exit code `2`**. Hooks receive event metadata as JSON on **stdin** and must emit valid **JSON on stdout** referencing active Antigravity tool names (`read_file`, `write_file`, `edit_file`, `replace_file_content`, `multi_replace_file_content`, `run_command`, `call_mcp_tool`).

| Lifecycle Event | Matcher Scope | Exact Stdin / Stdout Contract | Operational Role & Pitfalls |
| --- | --- | --- | --- |
| **`SessionStart`** | Session init | Receives session context; outputs setup/context JSON once | One-time environment checks or setup reminders without repeating across turns. |
| **`PreToolUse`** | `run_command` or `write_file\|replace_file_content` | Inspects `toolCall.args`; prints `{"decision": "deny", "reason": "..."}` **or** `{"decision": "allow"}` | **Critical:** Printing `{}` defaults to **deny**; always return explicit `{"decision": "allow"}` when safe. |
| **`PostToolUse`** | `write_file\|edit_file\|replace_file_content\|multi_replace_file_content` | Runs fast formatter/linter; **always prints `{}`** | **Cannot** force retries or loop the agent back; keep under `15s` and quiet. |
| **`Stop`** | Turn completion | Checks `executionNum` & `AGY_STOP_HOOK_ACTIVE`; prints `{"decision": "continue", "reason": "..."}` or `{"decision": "stop"}` | Enforces test/lint/typecheck gates; **must** cap retries (`executionNum >= 5`) to prevent infinite quota burn. |

---

## 2. Why `max-agent`'s Unified `hooks.json` Is Canonical

Avoid hand-rolling fragile regexes or duplicate hook definitions. Copy `skills/max-agent/assets/hooks.json` directly to `.agents/hooks.json`—it compiles from modular `evals/hooks_src/` scripts into a deterministic stdlib-only hook set:

1. **`max-agent-safety-gate` (`PreToolUse` on `run_command`, `timeout: 10`):**
   - Uses Python `shlex` parsing across shell segments (`&&`, `||`, `;`, `|`, `\n`), unwrapping `env`/`command`/`nohup`/`time`, `sudo` flags, and `sh -c`/`bash -c`/`zsh -c`.
   - Blocks `rm` with `-r`/`-R`/`--recursive` **and** `-f`/`--force` (including split `-r -f`) targeting `/`, `/*`, `~`, or `$HOME` (while allowing safe cleans like `rm -rf ./build` or `rm -r -f ./dist`).
   - Blocks `git reset --hard` and `git push` with `--force`, `-f`, or `+refspec` (`+main`, `+HEAD:main`), while allowing `--force-with-lease`.
   - Emits `{"decision": "allow"}` on all other commands.
2. **`max-agent-post-edit` (`PostToolUse` on edit tools, `timeout: 15`):**
   - Consumes stdin cleanly and prints `{}` (extend with quiet formatters like `ruff format --quiet` or `prettier --log-level error` if needed).
3. **`max-agent-stop-verify` (`Stop`, `timeout: 120`):**
   - Immediately returns `{"decision": "stop"}` if `executionNum >= 5` or `AGY_STOP_HOOK_ACTIVE == "1"` (circuit breaker against infinite loops and recursive sub-invocations).
   - Auto-detects repo test runner (`unittest`, `pytest -q --tb=short`, `npm test --silent`) inside `cwd` / `workspacePaths[0]`.
   - On failure, slices the trailing `1,200` chars of output into `{"decision": "continue", "reason": "Verification failed (executionNum=...):\n..."}` so the agent fixes errors automatically; on pass, prints `{"decision": "stop"}`.

*(For the full cross-language quiet test-reporter catalog and `output-audit` CI check, see `max-agent` `references/prompt-and-mcp-audit-playbook.md`.)*

---

## 3. Critical Hook Pitfalls (`PreInvocation`, `Stop`, and Exit Codes)

- **Do NOT emit `PreInvocation` `systemMessage.metadata.user_markdown`:**
  - In Antigravity CLI `1.4.12–1.5.24` and App `2.35.2–2.38.0`, returning `systemMessage.metadata.user_markdown` triggers a Go protobuf panic in `utils.ScrubInternalFields` (`proto_utils.go:33-34`: `type mismatch: cannot convert string to message`) and silently drops all `injectSteps`.
- **Avoid unconditional `PreInvocation` `injectSteps`:**
  - Steps injected via `PreInvocation` persist in conversation history on every turn and inflate context/prefix overhead. Use `SessionStart` for one-time initialization or inject steps only on genuine state transitions.
- **Keep `PostToolUse` & `Stop` outputs quiet:**
  - Sub-threshold verbose test logs (`50–400` passing lines) embedded inside `Stop` `reason` strings or tool outputs stay in turn history and re-bill on subsequent turns. Use quiet flags (`pytest -q --tb=short`, `vitest run --reporter=dot`, `cargo test -q`, `jest --silent`, `go test` without `-v`) and verify with `agy_max_audit.py output-audit`.
- **Always bound `Stop` retries (`executionNum >= 5`):**
  - An uncapped `Stop` hook paired with `AI Credit Overages = Always` or a broken test environment can drain 5-hour/weekly quota rapidly. Pair `executionNum >= 5` with `AI Credit Overages = Never` unless an urgent incident window explicitly requires spillover.
