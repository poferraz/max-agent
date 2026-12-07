# skills - develop unified max-agent, burnrate, and antigravity-optimizer skills

One job: maintain the three companion skill bundles (`max-agent/`, `burnrate/`, `antigravity-optimizer/`), Python 3.12 stdlib CLI/hook scripts, and compiled hook assets outside any skill subdirectory.

## Inputs
- Working (this run): target skill under `max-agent/SKILL.md`, `burnrate/SKILL.md`, `antigravity-optimizer/SKILL.md`, target `*/references/*.md`, `max-agent/scripts/agy_max_audit.py`, `max-agent/scripts/session_fence.py`, `max-agent/scripts/_audit/common.py`, `max-agent/scripts/_audit/shell_lex.py`, `max-agent/scripts/_audit/autofix.py`, `max-agent/scripts/_audit/prompt_output.py`, `max-agent/scripts/_audit/session_route.py`, `max-agent/scripts/_audit/safety_impact.py`, or hook sources `../evals/hooks_src/pre_tool_cmd.py`, `../evals/hooks_src/pre_tool_file.py`, `../evals/hooks_src/post_tool_edit.py`, `../evals/hooks_src/stop_hook.py`
- Reference (every run): `../AGENTS.md`, `../plugin.json`, `../evals/checks/hooks_sync.py`

Do NOT load: compiled `../hooks.json`, `../.agents/hooks.json`, or `max-agent/assets/hooks.json`, unrelated `*/references/*.md`, full `prompt_output.py` / `session_route.py` / `pre_tool_cmd.py` unless editing them, `../docs/`, `../benchmarks/results/latest.json`, `~/.gemini/jetski/brain` transcripts (unless running `session-autopsy`/`route-audit`), or unrelated skills under `~/.gemini/skills/`.

## Process
1. Read [map/effects/CONTEXT.md](../map/effects/CONTEXT.md) before modifying `agy_max_audit.py`, `session_fence.py`, `evals/hooks_src/`, or any `SKILL.md`; read large modules (`_audit/prompt_output.py` `2,488`L, `evals/hooks_src/pre_tool_cmd.py` `3,108`L) by targeted section/line range.
2. Keep `max-agent/scripts/agy_max_audit.py`, `_audit/*.py`, and `session_fence.py` (`chmod +x`) Python 3.12 stdlib-only (`sys.stdlib_module_names`, zero `.mjs`/Node deps) and keep single-home facts consistent across all 3 skills.
3. Keep each `SKILL.md` under `2,500` est. tokens (`< 24,000` bytes), front-loaded in the top 120 lines, with every `file_names:` entry existing under its skill directory and zero `CONTEXT.md` inside skill subdirs.
4. Whenever `evals/hooks_src/` or `session_fence.py` changes, recompile byte-identical 3-way parity via `python3 evals/checks/hooks_sync.py --build`, preserving 4-event JSON stdout contracts (`SessionStart`, `PreToolUse` `[0]`/`[1]` allow/deny, `PostToolUse` `{}`, `Stop` `executionNum >= 5`), zero exit-code-`2`, and zero `user_markdown`.

## Outputs
- Updated `max-agent/`, `burnrate/`, or `antigravity-optimizer/` bundles (plus compiled `../hooks.json`, `../.agents/hooks.json`, and `max-agent/assets/hooks.json` when `evals/hooks_src/` or `session_fence.py` changes)

## Check
Run from repo root: `python3 evals/checks/hooks_sync.py --verify && cmp -s hooks.json .agents/hooks.json && cmp -s hooks.json skills/max-agent/assets/hooks.json`, `python3 -m unittest discover -s tests`, `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn`, `python3 benchmarks/run_max_agent_benchmark.py --verify`, and `python3 -I _tools/links.py`.
