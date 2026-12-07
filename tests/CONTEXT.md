# tests - verify audit CLI, session fence, and hooks

One job: verify `agy_max_audit.py` v3 rules, `session_fence.py` pre-flight routing fences, `_audit/*.py` helpers, ICM tools, and 4-event `hooks_src/` subprocess contracts using isolated stdlib `unittest` fixtures.

## Inputs
- Working (this run): target file under `test_agy_max_audit.py`, `test_session_fence.py`, `test_icm_tools.py`, `test_eval_loop.py`, `test_autofix.py`, `test_shell_lex_parity.py`, `test_wave2d_trend_packaging.py`, `test_r1_remediation.py`, `test_r2_remediation.py`, `test_r3_remediation.py`, `test_r4_remediation.py`, plus its target under `../skills/max-agent/scripts/agy_max_audit.py`, `../skills/max-agent/scripts/session_fence.py`, `../skills/max-agent/scripts/_audit/common.py`, `../skills/max-agent/scripts/_audit/shell_lex.py`, `../skills/max-agent/scripts/_audit/autofix.py`, `../skills/max-agent/scripts/_audit/prompt_output.py`, `../skills/max-agent/scripts/_audit/session_route.py`, `../skills/max-agent/scripts/_audit/safety_impact.py`, `../evals/hooks_src/pre_tool_cmd.py`, `../evals/hooks_src/pre_tool_file.py`, `../evals/hooks_src/post_tool_edit.py`, `../evals/hooks_src/stop_hook.py`, `../evals/run_eval_loop.py`, `../_tools/links.py`, or `../_tools/index.py`
- Reference (every run): `../AGENTS.md`, `../plugin.json`, `../evals/checks/hooks_sync.py`

Do NOT load: compiled `../hooks.json`, `../.agents/hooks.json`, or `../skills/max-agent/assets/hooks.json`, `../docs/`, `../benchmarks/results/latest.json`, `../skills/*/references/`, or real `~/.gemini/jetski/brain` transcripts.

## Process
1. Keep `test_*.py` Python 3.12 stdlib-only (`unittest`, `tempfile`, `subprocess`, `json`, `ast`) with zero writes to real `~/.gemini/` paths; read large files (`test_agy_max_audit.py` `3,027`L, `hooks_src/pre_tool_cmd.py` `3,108`L, `_audit/prompt_output.py` `2,488`L, `_audit/shell_lex.py` `2,021`L, `_audit/session_route.py` `1,634`L) by targeted section/line range.
2. Cover all `prompt-audit`, `output-audit`, `session-autopsy`, `cost-trend`, `route-audit`, `safety-audit`, `fix`, `init`, `shell_lex.py` AST parity, Round-1/2/3/4 lexer/autofix/provenance regressions, `impact_estimate` rules, negative-prose exemptions, `session_fence.py` fences + kill switches + fail-open `{}`, eval loop layers + ratchets, and ICM tools + map schema conformance.
3. Test compiled `hooks.json` (`SessionStart`, `PreToolUse[0]` `run_command`, `PreToolUse[1]` file/search tools, `PostToolUse`, `Stop` `executionNum >= 5`) over JSON stdin/stdout, stripping `AGY_STOP_HOOK_ACTIVE` and `*_DISABLE_HOOK` from test `env`, and assert 3-way hooks parity plus executable `chmod +x` stdlib-only scripts.
4. Run Python with `PYTHONDONTWRITEBYTECODE=1 python3 -B` and remove any `__pycache__` directories before committing.

## Outputs
- Verified `11`-module stdlib suite (`198` tests: `test_agy_max_audit.py` `83`, `test_session_fence.py` `27`, `test_eval_loop.py` `18`, `test_r2_remediation.py` `12`, `test_r4_remediation.py` `12`, `test_r1_remediation.py` `11`, `test_r3_remediation.py` `11`, `test_icm_tools.py` `8`, `test_autofix.py` `6`, `test_shell_lex_parity.py` `6`, `test_wave2d_trend_packaging.py` `4`)

## Check
Run from repo root: `python3 evals/checks/hooks_sync.py --verify`, `python3 -m unittest discover -s tests` (must exit `0` with all `198` tests passing), `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn`, and `python3 -I _tools/links.py`.
