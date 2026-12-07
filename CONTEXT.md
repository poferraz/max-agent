# poferraz/max-agent — Workspace Context

ICM form: **System Map + L2 Working Contracts** (`map/` + 9 `*/CONTEXT.md`).

## Factory vs. Product

- **Factory (specs & tools):** `plugin.json`, `skills/`, `agents/`, `rules/`, `sources/registry.json`, `evals/` (`hooks_src/`, `checks/`, `rules/`, `corpus/`, `adapters/`, `run_eval_loop.py`), `benchmarks/run_max_agent_benchmark.py`, `tests/`, `.impeccable/`, `PRODUCT.md`, `DESIGN.md`, `map/_meta/schema.md`, `_tools/`.
- **Product (verified outputs):** 3-way `hooks.json`, `SOURCES.md` / `CITATION.cff` / `docs/references.bib`, `evals/results/eval_latest.json`, `benchmarks/results/`, `docs/`, `site/`, `README.md`, `CHANGELOG.md`, `map/**/_index.md`.

## Status on Disk

- Map nodes use `status: stub | verified | stale` (`verified_date`, `verified_commit`, `path:line`). Rebuild `_index.md` via `python3 -IB _tools/index.py`.
- Gates: `hooks_sync.py --verify`, `unittest discover -s tests`, `agy_max_audit.py --isolated --verify-hooks-behavior --fail-on-warn`, `run_max_agent_benchmark.py --verify`, `_tools/links.py`, `release_hygiene.py --strict`, `run_eval_loop.py run --mode ci --verify`.

## Contracts

- [map/AGENTS.md](map/AGENTS.md) — System Map (nouns, verbs, change impact, schema)
- [skills/CONTEXT.md](skills/CONTEXT.md) — `max-agent`, `burnrate`, `antigravity-optimizer` & CLI
- [agents/CONTEXT.md](agents/CONTEXT.md) — read-only `flash` subagents
- [rules/CONTEXT.md](rules/CONTEXT.md) — `model_decision` guardrail rules
- [sources/CONTEXT.md](sources/CONTEXT.md) — registry rendering `SOURCES.md`, `.bib`, `.cff`
- [evals/CONTEXT.md](evals/CONTEXT.md) — 5-layer eval loop, hook sources & ratchet
- [tests/CONTEXT.md](tests/CONTEXT.md) — stdlib `unittest` suite (`198` tests, `11` files)
- [benchmarks/CONTEXT.md](benchmarks/CONTEXT.md) — 7-suite empirical benchmark harness
- [docs/CONTEXT.md](docs/CONTEXT.md) — reports, paper, SVGs & `README.md`
- [site/CONTEXT.md](site/CONTEXT.md) — zero-CDN GitHub Pages Three.js showcase
