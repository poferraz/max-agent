# agents - maintain read-only Flash subagents

One job: maintain clean-context `flash` subagents (`repo-scout.md`, `diff-reviewer.md`, `quota-auditor.md`) for discovery, diff review, and quota/cache audits.

## Inputs
- Working (this run): `repo-scout.md`, `diff-reviewer.md`, `quota-auditor.md`
- Reference (every run): `../plugin.json`, `../skills/burnrate/SKILL.md`, `../skills/max-agent/SKILL.md`, `../skills/max-agent/scripts/agy_max_audit.py`

Do NOT load: `docs/`, `benchmarks/results/latest.json`, `tests/`, or raw `~/.gemini/jetski/brain` transcripts unless running `quota-auditor`.

## Process
1. Pin all read-only scout, reviewer, and auditor subagents strictly to `model: flash` with `inheritMcp: false` and zero file-write tools (`write_file`, `edit_file`, `replace_file_content`, `multi_replace_file_content`).
2. Enforce `Files, not telephone` output contracts: write large findings to disk and return only exact file paths, line ranges, and compact summaries.
3. Keep `quota-auditor.md` aligned with both [burnrate](../skills/burnrate/SKILL.md) routing tags and [max-agent](../skills/max-agent/SKILL.md) `agy_max_audit.py` subcommands.

## Outputs
- Valid `agents/*.md` subagent definitions referenced by `plugin.json`

## Check
Run from repo root: `python3 -I _tools/links.py` and `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --fail-on-warn`.
