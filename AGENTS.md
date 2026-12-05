# Workspace Invariants

- **Runtime:** `skills/max-agent/scripts/agy_max_audit.py` is Python 3.12 standard-library only (zero third-party `pip` packages).
- **Hooks Contract:** Antigravity `.agents/hooks.json` reads event JSON from stdin and prints JSON to stdout (`PreToolUse` prints `{"decision": "allow"}` or `{"decision": "deny"}`; `PostToolUse` prints `{}`; `Stop` gates `{"decision": "continue"}` with `executionNum >= 5` -> `{"decision": "stop"}`).
- **Checks:** Run `python3 -m unittest discover -s tests` and `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --fail-on-warn` before committing.
