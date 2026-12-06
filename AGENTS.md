# poferraz/max-agent

Unified Antigravity plugin (`max-agent`, `burnrate`, `antigravity-optimizer`) with Flash agents, scoped rules, 4-event hooks, sources, and evals.

## Where things live

| Path | Holds |
|---|---|
| `plugin.json`, `hooks.json` | v3.3.0 manifest & compiled 4-event hooks |
| `skills/`, `agents/`, `rules/` | 3 skills, 4 `flash` agents, 3 `model_decision` rules |
| `map/`, `sources/`, `evals/` | System Map, source registry, 5-layer eval loop |
| `tests/`, `benchmarks/` | Stdlib `unittest` suite & 7-suite benchmark |
| `docs/`, `.agents/`, `_tools/` | Paper/SVGs, live `hooks.json`, ICM tools |

## Route by task

| Task | Open |
|---|---|
| Workspace overview & map | [CONTEXT.md](CONTEXT.md) / [map/AGENTS.md](map/AGENTS.md) |
| Change impact | [map/effects/CONTEXT.md](map/effects/CONTEXT.md) |
| Skills, agents & rules | [skills/CONTEXT.md](skills/CONTEXT.md) / [agents/CONTEXT.md](agents/CONTEXT.md) / [rules/CONTEXT.md](rules/CONTEXT.md) |
| Sources & evals | [sources/CONTEXT.md](sources/CONTEXT.md) / [evals/CONTEXT.md](evals/CONTEXT.md) |
| Tests, benchmarks & docs | [tests/CONTEXT.md](tests/CONTEXT.md) / [benchmarks/CONTEXT.md](benchmarks/CONTEXT.md) / [docs/CONTEXT.md](docs/CONTEXT.md) |

## Workspace Invariants

- **Runtime:** Python 3.12 stdlib-only (`skills/max-agent/scripts/*.py`, `evals/`, `benchmarks/`, `_tools/`).
- **Hooks:** 3-way parity (`evals/checks/hooks_sync.py`); JSON stdout (`SessionStart`, `PreToolUse` allow/deny, `PostToolUse` `{}`, `Stop` `executionNum >= 5`).
- **Provenance:** Ground claims in `sources/registry.json` (`E1`/`E2`/`E3`, zero `E0`/slop); gitignore plan/personal/local paths.
- **Checks:** `hooks_sync.py --verify`, `unittest discover -s tests`, `agy_max_audit.py --isolated --verify-hooks-behavior --fail-on-warn`, `run_max_agent_benchmark.py --verify`, `_tools/links.py`.
