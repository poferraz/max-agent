# docs - publish verified reports, paper & SVG figures

One job: maintain technical reports, PaperOrchestra LaTeX/PDF publication, visual brand SVGs/cards, and root `README.md`.

## Inputs
- Working (this run): target deliverable under `benchmark-report.md`, `hyperresearch-antigravity-adaptation.md`, `paper/max_agent_report.tex`, or `../README.md`
- Reference (every run): `../AGENTS.md`, `../evals/model_constants.json`, `../evals/results/eval_latest.json`, `../PRODUCT.md`

Do NOT load: `../benchmarks/results/latest.json` (`58.5k`t; query Suite 1–7 metrics via Python/jq), `paper/max_agent_report.pdf` (`70k`t binary), `assets/social-preview.png` (`16.5k`t binary), `paper/build/`, `../sources/registry.json` (`11.3k`t; inspect targeted `SRC-*` entries or rendered `../SOURCES.md` when verifying citations), `../tests/test_agy_max_audit.py`, `../benchmarks/run_max_agent_benchmark.py` internals, or `../_tools/` scripts during doc authoring.

## Process
1. Consume `../SOURCES.md`, `references.bib`, and `../CITATION.cff` read-only from `../sources/CONTEXT.md` (`provenance_audit.py --render`); never hand-edit generated provenance files.
2. Verify/render deterministic plots via `python3 evals/render_figures.py --verify` (`assets/fig-*.svg`, `paper/figures/*.tex`) and align visual branding assets (`assets/logo{,-dark}.svg`, `assets/hero-banner-{light,dark}.svg`, `assets/social-preview.png`) to `../DESIGN.md` (loaded on visual edits). Keep `E1` executable results distinct from `E3-model` sensitivity ratios and ban `E0` / `SRC-007` headline claims.
3. Keep all PaperOrchestra LaTeX intermediates (`.aux`, `.bbl`, `.log`, `.out`) inside gitignored `paper/build/` and copy final PDF to `paper/max_agent_report.pdf`.

## Outputs
- `paper/max_agent_report.{tex,pdf}`, `paper/figures/*.tex`, `assets/{fig-*.svg,logo.svg,logo-dark.svg,hero-banner-light.svg,hero-banner-dark.svg,social-preview.png}`, `benchmark-report.md`, `hyperresearch-antigravity-adaptation.md`, and `../README.md`

## Check
Run from repo root: `python3 -I _tools/links.py`, `python3 evals/render_figures.py --verify`, `python3 evals/checks/provenance_audit.py --strict-headlines`, `python3 evals/checks/release_hygiene.py --strict`, and `python3 evals/run_eval_loop.py run --mode ci --verify`.
