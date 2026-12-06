# sources - maintain canonical provenance registry

One job: maintain the machine-readable citation and evidence-tier ledger (`registry.json`) driving generated bibliography, citations, and strict anti-E0 checks.

## Inputs
- Working (this run): `registry.json`
- Reference (every run): `../AGENTS.md`, `../evals/checks/provenance_audit.py`, `../evals/model_constants.json`, `../plugin.json`

Do NOT load: `../docs/paper/build/`, `../benchmarks/results/latest.json`, or raw `~/.gemini/jetski/brain` transcripts.

## Process
1. Classify every empirical or bibliographic source strictly under `E1`, `E2-primary`, `E2-secondary`, `E2-community-unreproduced`, or `E3-model` with non-empty `scoped_claims` and `limitations` (**zero `E0` entries permitted**).
2. Keep unreproduced community posts (`SRC-007`) flagged `banned_from_headlines: true` and excluded from `README.md`, `SKILL.md`, and paper sections outside Limitations.
3. Regenerate downstream provenance outputs deterministically via `python3 evals/checks/provenance_audit.py --render` (`SOURCES.md`, `docs/references.bib`, `CITATION.cff`); never hand-edit generated files.

## Outputs
- Valid `sources/registry.json` synced via `--render` to `../SOURCES.md`, `../docs/references.bib`, and `../CITATION.cff`

## Check
Run from repo root: `python3 evals/checks/provenance_audit.py --strict-headlines --fail-on-warn` and `python3 -I _tools/links.py`.
