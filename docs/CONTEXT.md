# docs - publish verified reports and assets

One job: maintain truthful technical reports, prompt specs, visual CTA assets, and the root `README.md`.

## Inputs
- Working (this run): `benchmark-report.md`, `hyperresearch-antigravity-adaptation.md`, `improved-prompt.md`, `../README.md`
- Reference (every run): `../AGENTS.md`, `../benchmarks/results/latest.json`, `../skills/max-agent/SKILL.md`

Do NOT load: `tests/test_agy_max_audit.py`, `benchmarks/run_max_agent_benchmark.py` implementation details, or `_tools/` scripts.

## Process
1. Ground every benchmark number in `docs/benchmark-report.md` and `README.md` verbatim against `benchmarks/results/latest.json`, and every `SKILL.md` / `AGENTS.md` size metric against live `agy_max_audit.py prompt-audit --json`.
2. Preserve `README.md` Alien Noir CTA invariants: 5 `##` headings, 5 `<img src="docs/assets/01..05-*.png">` banners wrapped in `#<next-h2-slug>` anchors, zero `![]()` markdown images, zero shields.io badges, zero decorative emojis, and zero Roman numeral prefixes.
3. Keep all relative markdown links and `docs/assets/01..05-*.png` image references valid.

## Outputs
- Updated `docs/benchmark-report.md`, `docs/hyperresearch-antigravity-adaptation.md`, `docs/improved-prompt.md`, `docs/assets/`, or `../README.md`

## Check
Run from repo root: `python3 -I _tools/links.py`, `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --fail-on-warn`, and verify every number in `README.md` and `docs/benchmark-report.md` matches `benchmarks/results/latest.json`.
