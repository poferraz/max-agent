# rules - maintain scoped Antigravity guardrails

One job: maintain `model_decision` guardrail rules (`quota-guardrails.md`, `reversibility-guardrails.md`) under the `24 KB` per-file and `20,000`-token combined ceiling.

## Inputs
- Working (this run): `quota-guardrails.md`, `reversibility-guardrails.md`
- Reference (every run): `../plugin.json`, `../skills/burnrate/SKILL.md`, `../skills/antigravity-optimizer/SKILL.md`, `../skills/max-agent/SKILL.md`

Do NOT load: `docs/`, `benchmarks/`, `tests/`, or `~/.gemini/jetski/brain` transcripts.

## Process
1. Keep every rule file under `trigger: model_decision` (never `always_on`), `< 600` est. tokens, and zero shouting directives.
2. Preserve single-home consistency across [max-agent](../skills/max-agent/SKILL.md), [burnrate](../skills/burnrate/SKILL.md), and [antigravity-optimizer](../skills/antigravity-optimizer/SKILL.md).
3. Keep `reversibility-guardrails.md` aligned with [hooks.json](../hooks.json) and `.agents/hooks.json` contracts.

## Outputs
- Scoped `rules/*.md` files referenced by `plugin.json`

## Check
Run from repo root: `python3 -I _tools/links.py` and `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --fail-on-warn`.
