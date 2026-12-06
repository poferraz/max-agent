# rules - maintain scoped Antigravity guardrails

One job: maintain `model_decision` guardrail rules (`quota-guardrails.md`, `reversibility-guardrails.md`, `provenance-and-hygiene-guardrails.md`) under the `24 KB` per-file and `20,000`-token combined ceiling.

## Inputs
- Working (this run): `quota-guardrails.md`, `reversibility-guardrails.md`, `provenance-and-hygiene-guardrails.md`
- Reference (every run): `../plugin.json`, `../skills/burnrate/SKILL.md`, `../skills/antigravity-optimizer/SKILL.md`, `../skills/max-agent/SKILL.md`

Do NOT load: `docs/`, `benchmarks/`, `tests/`, or `~/.gemini/jetski/brain` transcripts.

## Process
1. Keep every rule file under `trigger: model_decision` (never `always_on`), `< 600` est. tokens, and zero shouting directives.
2. Preserve single-home consistency across [max-agent](../skills/max-agent/SKILL.md), [burnrate](../skills/burnrate/SKILL.md), and [antigravity-optimizer](../skills/antigravity-optimizer/SKILL.md).
3. Keep `reversibility-guardrails.md` aligned with [hooks.json](../hooks.json), `.agents/hooks.json`, and `evals/hooks_src/*.py`, and `provenance-and-hygiene-guardrails.md` aligned with `evals/checks/` and `sources/registry.json`.

## Outputs
- Scoped `rules/*.md` files referenced by `plugin.json`

## Check
Run from repo root: `python3 -I _tools/links.py`, `python3 evals/checks/hooks_sync.py --verify`, and `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn`.
