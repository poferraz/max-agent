# poferraz/max-agent — Workspace Context

ICM form: **System Map + L2 Working Contracts**. Working folders keep their repo paths (`skills/`, `tests/`, `benchmarks/`, `docs/`) with an L2 `CONTEXT.md` each; `map/` holds the System Map.

## Factory vs. Product

- **Factory (stable tooling & rules):** `skills/max-agent/` (`SKILL.md`, `scripts/agy_max_audit.py`, `assets/hooks.json`, `references/`), `benchmarks/run_max_agent_benchmark.py`, `tests/test_agy_max_audit.py`, `map/_meta/schema.md`, `map/_templates/`, `_tools/`, and `.agents/hooks.json`.
- **Product (verified outputs & docs):** `benchmarks/results/latest.json`, `docs/benchmark-report.md`, `docs/hyperresearch-antigravity-adaptation.md`, `docs/improved-prompt.md`, `docs/assets/`, `README.md`, and generated `map/**/_index.md`.

## Status on Disk

- Map nodes declare `status: stub | verified | stale` with `verified_date`, `verified_commit`, and `path:line` citations.
- `_index.md` files are rebuilt via `python3 -I _tools/index.py` and never hand-edited.
- Repo health requires passing `unittest`, `agy_max_audit.py all --fail-on-warn`, `run_max_agent_benchmark.py --verify`, and `_tools/links.py`.

## Contracts

- [System Map](map/AGENTS.md) — nouns, verbs, change impact, and schema
- [skills/CONTEXT.md](skills/CONTEXT.md) — `max-agent` skill, CLI auditor, and hook template
- [tests/CONTEXT.md](tests/CONTEXT.md) — stdlib unit and hook subprocess suite
- [benchmarks/CONTEXT.md](benchmarks/CONTEXT.md) — 4-suite benchmark harness and `latest.json`
- [docs/CONTEXT.md](docs/CONTEXT.md) — reports, prompt spec, `README.md`, and CTA assets
