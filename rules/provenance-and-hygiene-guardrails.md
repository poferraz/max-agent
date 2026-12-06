---
trigger: model_decision
description: Apply when editing docs, papers, benchmarks, rules, skills, or source registries to enforce evidence provenance, anti-slop prose quality, and repository hygiene.
---
- **Evidence Tiers (Zero Unverified `E0`):** Every metric and architectural claim must cite a verifiable evidence tier (recorded in `sources/registry.json` when present in the workspace):
  - `E1`: Directly reproducible via local tests, benchmarks (`benchmarks/results/latest.json` when present), or evals.
  - `E2-primary` / `E2-secondary`: Verified vendor documentation or peer-reviewed papers.
  - `E2-community-unreproduced`: Third-party telemetry lacking independent reproduction (permitted with explicit caveats; omitted from `README.md` and `SKILL.md` headlines).
  - `E3-model`: Declared parametric or heuristic sensitivity model (`evals/model_constants.json` when present); report relative ratios and label clearly as modeled.
- **Single Source & Generated Bibliography:** When `sources/registry.json` exists, update references there and regenerate `SOURCES.md`, `docs/references.bib`, and `CITATION.cff` via `evals/checks/provenance_audit.py --render`. Report numbers directly from verified results rather than hand-typing estimates.
- **Anti-Slop & Restraint:** Write factual, active prose with explicit bounds, assumptions, and limitations. Omit hype adjectives, promotional filler, fabricated console transcripts, and undocumented escape hatches (`<!-- eval:allow RULE_ID reason="..." -->` requires a concrete reason).
- **Hygiene & Pre-Commit Checks:** Keep local `file:///` links, `/home/<user>` paths, devbox UUIDs, `.gemini/jetski/brain` paths, secrets, and personal/plan files (`PLAN.md`, `*.plan.md`, `NOTES.md`, `scratch/`, `drafts/`) untracked and gitignored. Before finishing changes, run workspace tests and any present repo verifiers (`hooks_sync.py --verify`, `agy_max_audit.py --isolated --verify-hooks-behavior`, `_tools/links.py`, `evals/run_eval_loop.py`).
