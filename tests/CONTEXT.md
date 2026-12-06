# tests - verify audit CLI, session fence, and hooks

One job: verify `agy_max_audit.py` v3 rules, `session_fence.py` pre-flight routing fences, and 4-event `hooks.json` subprocess contracts using isolated stdlib `unittest` fixtures.

## Inputs
- Working (this run): `test_agy_max_audit.py`, `test_session_fence.py`, `test_icm_tools.py`, `test_eval_loop.py`
- Reference (every run): `../AGENTS.md`, `../plugin.json`, `../hooks.json`, `../.agents/hooks.json`, `../skills/max-agent/scripts/agy_max_audit.py`, `../skills/max-agent/scripts/session_fence.py`, `../skills/max-agent/assets/hooks.json`, `../evals/run_eval_loop.py`, `../_tools/links.py`, `../_tools/index.py`

Do NOT load: `docs/`, `benchmarks/results/latest.json`, `skills/max-agent/references/`, `skills/burnrate/references/`, `skills/antigravity-optimizer/references/`, or real `~/.gemini/jetski/brain` transcripts.

## Process
1. Keep `tests/test_*.py` Python 3.12 stdlib-only (`unittest`, `tempfile`, `subprocess`, `json`, `ast`) with zero writes to real `~/.gemini/` paths.
2. Cover all `prompt-audit`, `output-audit`, `session-autopsy`, `route-audit`, `safety-audit`, and `impact_estimate` rules, negative-prose/pointer exemptions, CLI flags (`--json`, `--fail-on-warn`, `--prompt`, `--model`), all `session_fence.py` fences + kill switches + fail-open `{}`, eval loop layers + monotonic ratchets, and ICM tools + map schema conformance.
3. Test `skills/max-agent/assets/hooks.json` (`SessionStart`, `PreToolUse[0]` `run_command`, `PreToolUse[1]` file tools, `PostToolUse`, `Stop` `executionNum >= 5`) as real subprocesses over JSON stdin/stdout, stripping `AGY_STOP_HOOK_ACTIVE` and `*_DISABLE_HOOK` from test `env`, assert 3-way hooks parity, and assert `agy_max_audit.py` and `session_fence.py` are executable (`chmod +x`) with `#!/usr/bin/env python3` and stdlib-only imports.
4. Remove temporary `__pycache__` directories before creating commits.

## Outputs
- Verified `tests/test_agy_max_audit.py` (`74` tests), `tests/test_session_fence.py` (`25` tests), `tests/test_icm_tools.py` (`6` tests), and `tests/test_eval_loop.py` (`8` tests) stdlib test suite

## Check
Run from repo root: `python3 -m unittest discover -s tests` (must exit `0` with all `113` tests passing) and `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --fail-on-warn` (must exit `0`).
