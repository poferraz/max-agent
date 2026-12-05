# poferraz/max-agent — Workspace Context

ICM form: **System Map + L2 Working Contracts**. Working folders keep their repo paths (`skills/`, `agents/`, `rules/`, `tests/`, `benchmarks/`, `docs/`) with an L2 `CONTEXT.md` each; `map/` holds the System Map.

## Factory vs. Product

- **Factory (stable tooling & rules):** `plugin.json`, `hooks.json`, `.agents/hooks.json`, `skills/` (`max-agent`, `burnrate`, `antigravity-optimizer`, `scripts/agy_max_audit.py`, `scripts/session_fence.py`, `assets/hooks.json`, `references/`), `agents/` (`repo-scout.md`, `diff-reviewer.md`, `quota-auditor.md`), `rules/` (`quota-guardrails.md`, `reversibility-guardrails.md`), `benchmarks/run_max_agent_benchmark.py`, `tests/` (`test_agy_max_audit.py`, `test_session_fence.py`), `map/_meta/schema.md`, `map/_templates/`, and `_tools/`.
- **Product (verified outputs & docs):** `benchmarks/results/latest.json`, `docs/benchmark-report.md`, `docs/hyperresearch-antigravity-adaptation.md`, `docs/improved-prompt.md`, `docs/assets/`, `README.md`, and generated `map/**/_index.md`.

## Status on Disk

- Map nodes declare `status: stub | verified | stale` with `verified_date`, `verified_commit`, and `path:line` citations.
- `_index.md` files are rebuilt via `python3 -I _tools/index.py` and never hand-edited.
- Repo health requires passing 3-way hooks parity (`cmp -s`), `unittest`, `agy_max_audit.py all --fail-on-warn`, `run_max_agent_benchmark.py --verify`, and `_tools/links.py`.

## Contracts

- [System Map](map/AGENTS.md) — nouns, verbs, change impact, and schema
- [skills/CONTEXT.md](skills/CONTEXT.md) — `max-agent`, `burnrate`, `antigravity-optimizer` bundles, CLI tools, and hooks template
- [agents/CONTEXT.md](agents/CONTEXT.md) — read-only `flash` subagents (`repo-scout`, `diff-reviewer`, `quota-auditor`)
- [rules/CONTEXT.md](rules/CONTEXT.md) — scoped `model_decision` guardrail rules
- [tests/CONTEXT.md](tests/CONTEXT.md) — stdlib unit, `session_fence.py`, and 4-event hook subprocess suite
- [benchmarks/CONTEXT.md](benchmarks/CONTEXT.md) — 7-suite benchmark harness and `latest.json`
- [docs/CONTEXT.md](docs/CONTEXT.md) — reports, prompt spec, `README.md`, and CTA assets
