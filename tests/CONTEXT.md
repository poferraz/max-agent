# tests - verify audit CLI and hooks

One job: verify `agy_max_audit.py` rules and `assets/hooks.json` subprocess behavior using isolated stdlib `unittest` fixtures.

## Inputs
- Working (this run): `test_agy_max_audit.py`
- Reference (every run): `../AGENTS.md`, `../skills/max-agent/scripts/agy_max_audit.py`, `../skills/max-agent/assets/hooks.json`, `../.agents/hooks.json`

Do NOT load: `docs/`, `benchmarks/results/latest.json`, `skills/max-agent/references/`, or real `~/.gemini/jetski/brain` transcripts.

## Process
1. Keep `tests/test_agy_max_audit.py` Python 3.12 stdlib-only (`unittest`, `tempfile`, `subprocess`, `json`) with zero writes to real `~/.gemini/` paths.
2. Cover all `prompt-audit`, `output-audit`, `session-autopsy`, and `impact_estimate` rules, negative-prose/pointer exemptions, and CLI flags (`--json`, `--fail-on-warn`).
3. Test `skills/max-agent/assets/hooks.json` as real subprocesses over JSON stdin/stdout, stripping `AGY_STOP_HOOK_ACTIVE` from test subprocess `env`, and assert `agy_max_audit.py` is executable (`chmod +x`) with `#!/usr/bin/env python3`.
4. Remove temporary `__pycache__` directories before creating commits.

## Outputs
- Verified `tests/test_agy_max_audit.py` test suite (30+ deterministic stdlib tests)

## Check
Run from repo root: `python3 -m unittest discover -s tests -v` (must exit `0` with all tests passing) and `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --fail-on-warn` (must exit `0`).
