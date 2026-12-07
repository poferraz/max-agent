# poferraz/max-agent

Antigravity plugin (`max-agent`, `burnrate`, `antigravity-optimizer`): Flash agents, rules, 4 hooks.

## Where things live

| Path | Holds |
|---|---|
| `plugin.json`, `hooks.json` | v3.3.0 manifest & hooks |
| `skills/`, `agents/`, `rules/` | 3 skills, 4 `flash` agents, 3 rules |
| `map/`, `sources/`, `evals/` | System Map, registry, evals |
| `tests/`, `benchmarks/` | `unittest` & 7 benchmarks |
| `docs/`, `site/`, `.impeccable/` | Paper, showcase, design docs |
| `.agents/`, `_tools/` | Live hooks & ICM tools |

## Route by task

| Task | Open |
|---|---|
| Map & impact | [CONTEXT.md](CONTEXT.md) / [map/AGENTS.md](map/AGENTS.md) / [map/effects/CONTEXT.md](map/effects/CONTEXT.md) |
| Skills, agents | [skills/CONTEXT.md](skills/CONTEXT.md) / [agents/CONTEXT.md](agents/CONTEXT.md) / [rules/CONTEXT.md](rules/CONTEXT.md) |
| Sources, evals | [sources/CONTEXT.md](sources/CONTEXT.md) / [evals/CONTEXT.md](evals/CONTEXT.md) |
| Tests, bench | [tests/CONTEXT.md](tests/CONTEXT.md) / [benchmarks/CONTEXT.md](benchmarks/CONTEXT.md) |
| Docs, showcase | [docs/CONTEXT.md](docs/CONTEXT.md) / [site/CONTEXT.md](site/CONTEXT.md) |

## Workspace Invariants

- **Runtime:** Python 3.12 stdlib; 3-way `hooks.json` (`hooks_sync.py --verify`); JSON stdout (`Stop` `executionNum >= 5`).
- **Checks:** `sources/registry.json` (`E1`-`E3`, no `E0`); gitignore plans; run [CONTEXT.md](CONTEXT.md) gates.
