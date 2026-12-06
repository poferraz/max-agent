# agents - maintain read-only Flash subagents

One job: maintain clean-context `flash` subagents (`repo-scout.md`, `diff-reviewer.md`, `quota-auditor.md`, `provenance-reviewer.md`) for discovery, diff review, quota/cache audits, and provenance/hygiene checks.

## Inputs
- Working (this run): `repo-scout.md`, `diff-reviewer.md`, `quota-auditor.md`, `provenance-reviewer.md`
- Reference (every run): `../plugin.json`, `../skills/burnrate/SKILL.md`, `../skills/max-agent/SKILL.md`, `../skills/max-agent/scripts/agy_max_audit.py`

Do NOT load: `docs/`, `benchmarks/results/latest.json`, `tests/`, or raw `~/.gemini/jetski/brain` transcripts unless running `quota-auditor` or `provenance-reviewer`.

## Process
1. Pin all read-only scout, reviewer, and auditor subagents strictly to `model: flash` with `inheritMcp: false` and zero file-write tools (`write_file`, `edit_file`, `replace_file_content`, `multi_replace_file_content`).
2. Enforce `Files, not telephone` output contracts: write large findings to disk and return only exact file paths, line ranges, and compact summaries.
3. Keep `quota-auditor.md` aligned with [burnrate](../skills/burnrate/SKILL.md) and [max-agent](../skills/max-agent/SKILL.md), and `provenance-reviewer.md` / `diff-reviewer.md` aligned with [rules/provenance-and-hygiene-guardrails.md](../rules/provenance-and-hygiene-guardrails.md).

## Outputs
- Valid `agents/*.md` subagent definitions referenced by `plugin.json`

## Check
Run from repo root: `python3 -I _tools/links.py` and `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn`.
