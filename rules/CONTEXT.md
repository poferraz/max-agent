# rules - maintain scoped Antigravity guardrails

One job: maintain `model_decision` guardrail rules (`quota-guardrails.md`, `reversibility-guardrails.md`, `provenance-and-hygiene-guardrails.md`) under the `24 KB` per-file and `20,000`-token combined ceiling.

## Inputs
- Working (this run): target rule under `quota-guardrails.md`, `reversibility-guardrails.md`, `provenance-and-hygiene-guardrails.md`
- Reference (every run): `../AGENTS.md`, `../plugin.json`

Do NOT load: `../docs/`, `../benchmarks/`, `../tests/`, compiled `../hooks.json` or `../.agents/hooks.json`, all three `../skills/*/SKILL.md` bundles at once, or `~/.gemini/jetski/brain` transcripts.

## Process
1. Keep every rule file under `trigger: model_decision` (never `always_on`), `< 600` est. tokens, and zero shouting directives.
2. Cross-check only the matching companion skill when editing a rule: `quota-guardrails.md` with [burnrate](../skills/burnrate/SKILL.md), `reversibility-guardrails.md` with [antigravity-optimizer](../skills/antigravity-optimizer/SKILL.md) and `../evals/hooks_src/`, and `provenance-and-hygiene-guardrails.md` with [max-agent](../skills/max-agent/SKILL.md) and `../evals/checks/provenance_audit.py`.

## Outputs
- Scoped `quota-guardrails.md`, `reversibility-guardrails.md`, or `provenance-and-hygiene-guardrails.md` files referenced by `../plugin.json`

## Check
Run from repo root: `python3 -I _tools/links.py`, `python3 evals/checks/hooks_sync.py --verify`, and `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn`.
