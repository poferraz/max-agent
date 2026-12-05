# poferraz/max-agent

Antigravity (`agy`) cache, prompt, hook, and telemetry optimizer (`skills/max-agent/`) with stdlib tests/benchmarks.

## Where things live

| Path | Holds |
|---|---|
| `map/` | System Map (nouns, verbs, impact, schema) |
| `skills/` | `max-agent` skill, CLI, and hook template |
| `tests/` | Stdlib unit and hook tests |
| `benchmarks/` | 4-suite runner and `results/latest.json` |
| `docs/` | Reports, prompt spec, CTA PNGs |
| `.agents/` | Live `hooks.json` |
| `_tools/` | ICM `links.py`, `index.py`, `viz.py` |

## Route by task

| Task | Open |
|---|---|
| Workspace overview | [CONTEXT.md](CONTEXT.md) |
| Map & name collisions | [map/AGENTS.md](map/AGENTS.md) |
| Change impact | [map/effects/CONTEXT.md](map/effects/CONTEXT.md) |
| Skill, CLI, or hooks | [skills/CONTEXT.md](skills/CONTEXT.md) |
| Unit & hook tests | [tests/CONTEXT.md](tests/CONTEXT.md) |
| 4-suite benchmark | [benchmarks/CONTEXT.md](benchmarks/CONTEXT.md) |
| Reports & CTA assets | [docs/CONTEXT.md](docs/CONTEXT.md) |

## Workspace Invariants

- **Runtime:** Python 3.12 stdlib-only (`skills/max-agent/scripts/agy_max_audit.py`, `benchmarks/run_max_agent_benchmark.py`, `_tools/*.py`; zero `pip` deps).
- **Hooks:** `.agents/hooks.json` matches `skills/max-agent/assets/hooks.json` byte-for-byte; JSON stdin/stdout (`PreToolUse` `allow`/`deny`; `PostToolUse` `{}`; `Stop` `continue`/`stop`, `executionNum >= 5` -> `stop`).
- **Checks:** `python3 -m unittest discover -s tests`, `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --fail-on-warn`, `python3 benchmarks/run_max_agent_benchmark.py --verify`, `python3 -I _tools/links.py`.
