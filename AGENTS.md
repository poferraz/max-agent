# poferraz/max-agent

Unified Antigravity plugin (`max-agent`, `burnrate`, `antigravity-optimizer`) with Flash agents, scoped rules, 4-event hooks, sources, evals, and showcase.

## Where things live

| Path | Holds |
|---|---|
| `plugin.json`, `hooks.json` | v3.3.0 manifest & compiled 4-event hooks |
| `skills/`, `agents/`, `rules/` | 3 skills, 4 `flash` agents, 3 `model_decision` rules |
| `map/`, `sources/`, `evals/` | System Map, source registry, 5-layer eval loop |
| `tests/`, `benchmarks/` | Stdlib `unittest` suite & 7-suite benchmark |
| `docs/`, `site/`, `.impeccable/` | Paper/SVGs, Pages showcase, `PRODUCT.md`/`DESIGN.md` |
| `.agents/`, `_tools/` | Live `hooks.json`, ICM link/index/viz tools |

## Route by task

| Task | Open |
|---|---|
| Overview, map & impact | [CONTEXT.md](CONTEXT.md) / [map/AGENTS.md](map/AGENTS.md) / [map/effects/CONTEXT.md](map/effects/CONTEXT.md) |
| Skills, agents & rules | [skills/CONTEXT.md](skills/CONTEXT.md) / [agents/CONTEXT.md](agents/CONTEXT.md) / [rules/CONTEXT.md](rules/CONTEXT.md) |
| Sources & evals | [sources/CONTEXT.md](sources/CONTEXT.md) / [evals/CONTEXT.md](evals/CONTEXT.md) |
| Tests & benchmarks | [tests/CONTEXT.md](tests/CONTEXT.md) / [benchmarks/CONTEXT.md](benchmarks/CONTEXT.md) |
| Docs & Pages showcase | [docs/CONTEXT.md](docs/CONTEXT.md) / [site/CONTEXT.md](site/CONTEXT.md) |

## Workspace Invariants

- **Runtime & hooks:** Python 3.12 stdlib-only; 3-way `hooks.json` parity (`hooks_sync.py --verify`); JSON stdout (`Stop` `executionNum >= 5`).
- **Provenance & checks:** `sources/registry.json` (`E1`/`E2`/`E3`, zero `E0`); gitignore local/plan paths; run CI & ICM gates in [CONTEXT.md](CONTEXT.md).
