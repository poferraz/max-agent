# poferraz/max-agent — Workspace Context

ICM form: **System Map + L2 Working Contracts**. Working folders keep their repo paths (`skills/`, `agents/`, `rules/`, `sources/`, `evals/`, `tests/`, `benchmarks/`, `docs/`, `site/`) with an L2 `CONTEXT.md` each; `map/` holds the System Map.

## Factory vs. Product

- **Factory (stable tooling & rules):** `plugin.json`, `hooks.json`, `.agents/hooks.json`, `skills/` (`max-agent`, `burnrate`, `antigravity-optimizer`, `scripts/agy_max_audit.py`, `scripts/_audit/`, `scripts/session_fence.py`, `assets/hooks.json`, `references/`), `agents/` (`repo-scout.md`, `diff-reviewer.md`, `quota-auditor.md`, `provenance-reviewer.md`), `rules/` (`quota-guardrails.md`, `reversibility-guardrails.md`, `provenance-and-hygiene-guardrails.md`), `sources/registry.json`, `evals/` (`hooks_src/`, `checks/`, `rules/`, `corpus/`, `adapters/`, `release_bump.py`, `run_eval_loop.py`), `benchmarks/run_max_agent_benchmark.py`, `tests/`, `PRODUCT.md`, `DESIGN.md`, `map/_meta/schema.md`, and `_tools/`.
- **Product (verified outputs & docs):** `SOURCES.md`, `CITATION.cff`, `CHANGELOG.md`, `docs/references.bib`, `evals/results/eval_latest.json`, `benchmarks/results/latest.json`, `docs/paper/max_agent_report.pdf`, `docs/benchmark-report.md`, `docs/hyperresearch-antigravity-adaptation.md`, `docs/assets/` (`fig-*.svg`, `logo{,-dark}.svg`, `hero-banner-{light,dark}.svg`, `social-preview.png`), `site/`, `README.md`, and generated `map/**/_index.md`.

## Status on Disk

- Map nodes declare `status: stub | verified | stale` with `verified_date`, `verified_commit`, and `path:line` citations.
- `_index.md` files are rebuilt via `python3 -I _tools/index.py` and never hand-edited.
- Repo health requires passing 3-way compiled hooks parity (`hooks_sync.py --verify`), `unittest`, `agy_max_audit.py all --isolated --verify-hooks-behavior --fail-on-warn`, `run_max_agent_benchmark.py --verify`, `_tools/links.py`, `evals/checks/release_hygiene.py --strict`, and `evals/run_eval_loop.py run --mode ci --verify`.

## Contracts

- [System Map](map/AGENTS.md) — nouns, verbs, change impact, and schema
- [skills/CONTEXT.md](skills/CONTEXT.md) — `max-agent`, `burnrate`, `antigravity-optimizer` bundles, CLI tools, and hooks template
- [agents/CONTEXT.md](agents/CONTEXT.md) — read-only `flash` subagents (`repo-scout`, `diff-reviewer`, `quota-auditor`, `provenance-reviewer`)
- [rules/CONTEXT.md](rules/CONTEXT.md) — scoped `model_decision` guardrail rules
- [sources/CONTEXT.md](sources/CONTEXT.md) — canonical source registry (`registry.json`) rendering `SOURCES.md`, `docs/references.bib`, and `CITATION.cff`
- [evals/CONTEXT.md](evals/CONTEXT.md) — 5-layer evaluation orchestrator, corpus integrity, release hygiene, ratchet, and PaperOrchestra adapter
- [tests/CONTEXT.md](tests/CONTEXT.md) — stdlib unit, `session_fence.py`, ICM tools, and eval loop test suite
- [benchmarks/CONTEXT.md](benchmarks/CONTEXT.md) — 7-suite benchmark harness and `latest.json`
- [docs/CONTEXT.md](docs/CONTEXT.md) — reports, PaperOrchestra paper, SVG charts, sources catalog, social/hero graphics, and `README.md`
- [site/CONTEXT.md](site/CONTEXT.md) — zero-CDN GitHub Pages interactive showcase (`index.html`, Three.js 3D ISOM map, hook workbench, SEO/JSON-LD)
