# poferraz/max-agent

Unified Antigravity plugin (`max-agent`, `burnrate`, `antigravity-optimizer`) with Flash subagents, rules, 4-event hooks, and stdlib tests.

## Where things live

| Path | Holds |
|---|---|
| `plugin.json`, `hooks.json` | v3.0.0 manifest and canonical 4-event hooks |
| `skills/` | `max-agent`, `burnrate`, and `antigravity-optimizer` bundles |
| `agents/`, `rules/` | Read-only `flash` subagents and `model_decision` guardrails |
| `map/` | System Map (nouns, verbs, impact, schema) |
| `tests/`, `benchmarks/` | Stdlib `unittest` suite and 7-suite benchmark runner |
| `docs/`, `.agents/`, `_tools/` | Reports/CTAs, live `hooks.json`, ICM `links.py`/`index.py` |

## Route by task

| Task | Open |
|---|---|
| Workspace overview | [CONTEXT.md](CONTEXT.md) |
| Map & name collisions | [map/AGENTS.md](map/AGENTS.md) |
| Change impact | [map/effects/CONTEXT.md](map/effects/CONTEXT.md) |
| Skills & CLI tools | [skills/CONTEXT.md](skills/CONTEXT.md) |
| Subagents & rules | [agents/CONTEXT.md](agents/CONTEXT.md) / [rules/CONTEXT.md](rules/CONTEXT.md) |
| Unit & hook tests | [tests/CONTEXT.md](tests/CONTEXT.md) |
| Benchmark & docs | [benchmarks/CONTEXT.md](benchmarks/CONTEXT.md) / [docs/CONTEXT.md](docs/CONTEXT.md) |

## Workspace Invariants

- **Runtime:** Python 3.12 stdlib-only (`skills/max-agent/scripts/*.py`, `benchmarks/run_max_agent_benchmark.py`, `_tools/*.py`; zero `pip`/Node deps).
- **Hooks:** 3-way parity (`hooks.json == .agents/hooks.json == skills/max-agent/assets/hooks.json`); JSON stdout (`SessionStart` `session_fence.py`, `PreToolUse` `allow`/`deny`, `PostToolUse` `{}`, `Stop` `executionNum >= 5`).
- **Checks:** `python3 -m unittest discover -s tests`, `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --fail-on-warn`, `python3 benchmarks/run_max_agent_benchmark.py --verify`, `python3 -I _tools/links.py`.
