# docs - publish verified reports and assets

One job: maintain truthful technical reports, prompt specs, Evolved Alien Noir CTA visual assets, and the root `README.md`.

## Inputs
- Working (this run): `benchmark-report.md`, `hyperresearch-antigravity-adaptation.md`, `improved-prompt.md`, `../README.md`
- Reference (every run): `../AGENTS.md`, `../benchmarks/results/latest.json`, `../benchmarks/results/loop-history.json`, `../skills/max-agent/SKILL.md`

Do NOT load: `tests/test_agy_max_audit.py`, `tests/test_session_fence.py`, `benchmarks/run_max_agent_benchmark.py` implementation details, or `_tools/` scripts.

## Process
1. Ground every benchmark, convergence, and dogfood number in `docs/benchmark-report.md` and `README.md` verbatim against `benchmarks/results/latest.json`, `benchmarks/results/loop-history.json`, and live `agy_max_audit.py all --workspace . --gemini-home ~/.gemini --json`.
2. Preserve Evolved Alien Noir CTA invariants in `README.md`: exact `6` `##` headings, `6` `<img src="docs/assets/01..06-*.png">` banners (`01-audit-cta.png`, `02-triad-cta.png`, `03-proof-cta.png`, `04-firewall-cta.png`, `05-deploy-cta.png`, `06-vault-cta.png`; `<=20` words/image) wrapped in exact `#<next-h2-slug>` anchors (`#run-the-10-second-full-stack-audit`, `#the-three-pillars-of-quota-and-autonomy`, `#empirical-loop-benchmark-and-proof`, `#inside-the-context-routing-and-safety-firewall`, `#deploy-plugin-skills-and-ci-in-15-seconds`, `#evidence-vault-and-icm-system-map`), zero `![]()` markdown images, zero `shields.io` badges, zero decorative emojis/Unicode icons, and zero Roman numeral prefixes.
3. Keep all relative markdown links and `docs/assets/01..06-*.png` references valid (`docs/assets/02-killers-cta.png` retired).

## Outputs
- Updated `docs/benchmark-report.md`, `docs/hyperresearch-antigravity-adaptation.md`, `docs/improved-prompt.md`, `docs/assets/01..06-*.png`, or `../README.md`

## Check
Run from repo root: `python3 -I _tools/links.py`, `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --gemini-home ~/.gemini --fail-on-warn`, and verify every number in `README.md` and `docs/benchmark-report.md` matches `benchmarks/results/latest.json` and `benchmarks/results/loop-history.json`.
