# sources - maintain canonical provenance registry

One job: maintain the machine-readable citation and evidence-tier ledger (`registry.json`) and canonically render `SOURCES.md`, `docs/references.bib`, and `CITATION.cff`.

## Inputs
- Working (this run): `registry.json` (read targeted `SRC-*` entries or schema header `L1-40` rather than loading all `1,040` lines on single-entry updates)
- Reference (every run): `../AGENTS.md`, `../evals/model_constants.json`, `../plugin.json`

Do NOT load: full `../evals/checks/provenance_audit.py` (`7.8k`t — run as CLI; read `L16-146` only for schema changes), `../SOURCES.md`, `../docs/references.bib`, `../docs/paper/build/`, `../benchmarks/results/latest.json`, or raw `~/.gemini/jetski/brain` transcripts.

## Process
1. Classify every empirical or bibliographic source strictly under `E1`, `E2-primary`, `E2-secondary`, `E2-community-unreproduced`, or `E3-model` with non-empty `scoped_claims` and `limitations` (**zero `E0` entries permitted**).
2. Keep unreproduced community posts (`SRC-007`) flagged `banned_from_headlines: true` and excluded from `README.md`, `SKILL.md`, and paper sections outside Limitations.
3. Regenerate downstream provenance outputs deterministically from repo root via `python3 evals/checks/provenance_audit.py --render`; never hand-edit generated files.

## Outputs
- Canonical `registry.json` plus rendered `../SOURCES.md`, `../docs/references.bib`, and `../CITATION.cff` (single-owner `--render` deliverables)

## Check
Run from repo root: `python3 evals/checks/provenance_audit.py --strict-headlines --fail-on-warn` and `python3 -I _tools/links.py`.
