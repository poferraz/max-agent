# docs - publish verified reports, paper & SVG figures

One job: maintain technical reports, PaperOrchestra LaTeX/PDF publication, deterministic SVG charts, generated bibliography/citations, and root `README.md`.

## Inputs

- Working (this run): `benchmark-report.md`, `hyperresearch-antigravity-adaptation.md`, `paper/max_agent_report.tex`, `../README.md`, `../SOURCES.md`, `../DESIGN.md`
- Reference (every run): `../AGENTS.md`, `../sources/registry.json`, `../evals/model_constants.json`, `../benchmarks/results/latest.json`, `../evals/results/eval_latest.json`
- Do NOT load: `tests/test_agy_max_audit.py`, `benchmarks/run_max_agent_benchmark.py` internals, or `_tools/` scripts during doc authoring.

## Process

1. Render bibliography and registry views strictly via `python3 evals/checks/provenance_audit.py --render` from `sources/registry.json` (`SOURCES.md`, `docs/references.bib`, `CITATION.cff`).
2. Render deterministic figures via `python3 evals/render_figures.py` (`docs/assets/fig-*.svg`, `docs/paper/figures/*.tex`) and align visual branding assets (`docs/assets/logo{,-dark}.svg`, `hero-banner-{light,dark}.svg`, `social-preview.png`) to `../DESIGN.md`. Keep `E1` executable results distinct from `E3-model` sensitivity ratios and ban `E0` / `SRC-007` headline claims.
3. Keep all PaperOrchestra LaTeX intermediates (`.aux`, `.bbl`, `.log`, `.out`) inside gitignored `docs/paper/build/` and copy final PDF to `docs/paper/max_agent_report.pdf`.

## Outputs

- `docs/paper/max_agent_report.{tex,pdf}`, `docs/assets/{fig-*.svg,logo.svg,logo-dark.svg,hero-banner-light.svg,hero-banner-dark.svg,social-preview.png}`, `docs/references.bib`, `docs/benchmark-report.md`, `docs/hyperresearch-antigravity-adaptation.md`, `../SOURCES.md`, `../CITATION.cff`, and `../README.md`

## Check

Run from repo root: `python3 -I _tools/links.py`, `python3 evals/render_figures.py --verify`, `python3 evals/checks/release_hygiene.py --strict`, and `python3 evals/run_eval_loop.py run --mode ci --verify`.
