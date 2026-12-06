# Changelog

All notable changes to `poferraz/max-agent` are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) (`1.1.0`), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

- GitHub visual identity (`docs/assets/logo.svg`, `hero-banner-{light,dark}.svg`, `1280x640` `social-preview.png`), harmonized ISOM benchmark figures, `DESIGN.md`, and `PRODUCT.md`.
- Interactive Three.js Orienteering Map landing site (`site/`), GitHub Pages deployment workflow (`.github/workflows/pages.yml`), and tag-driven SemVer release workflow (`.github/workflows/release.yml`).
- Automated `release_hygiene.py` verification check in Layer 1 (`evals/run_eval_loop.py`) and dry-run-first `evals/release_bump.py` SemVer helper.

## [3.1.0] - 2026-12-06

Commits: [`98e55b2`](https://github.com/poferraz/max-agent/commit/98e55b2) · PR [`#2`](https://github.com/poferraz/max-agent/pull/2) ([`6ca6818`](https://github.com/poferraz/max-agent/commit/6ca6818))

### Added

- Zero-`E0` provenance registry (`sources/registry.json`, `45` verified entries) generating `SOURCES.md`, `docs/references.bib`, and `CITATION.cff` via `evals/checks/provenance_audit.py --render`.
- Five-layer continuous evaluation loop (`evals/run_eval_loop.py`) combining hook parity checks, anti-slop prose scanning, metrics sync auditing, secret/path hygiene, SHA-256 immutable dev (`18`) + holdout (`15`) regression corpus, monotonic floor ratchets (`evals/baseline_floors.json`), and scheduled weekly CI (`deep-eval.yml`).
- Harmonized deterministic SVG and TikZ figure generator (`evals/render_figures.py`) plus PaperOrchestra-iterated 12-page technical report (`docs/paper/max_agent_report.pdf`).

### Changed

- Hardened PreToolUse nested subshell normalization via bounded recursive shell parsing (`157/157` live hook subprocesses passing vs `55/157` at baseline `ca6da4a`).
- Raised `agy_max_audit.py` detection across `50` synthetic workspaces and `33` rules to `1.0000` Rule F1 (`0` FP, `0` FN vs `0.5918` Rule F1 at `ca6da4a`).
- Expanded plugin parity to `3` skills, `4` read-only `flash` subagents, `3` `model_decision` rules (`< 600`t each), and `465t` always-on prefix within the `480t` cap.

## [3.0.0] - 2026-12-05

Commits: [`9de2d34`](https://github.com/poferraz/max-agent/commit/9de2d34), [`8d11339`](https://github.com/poferraz/max-agent/commit/8d11339)

### Added

- Unified Antigravity plugin (`max-agent`, `burnrate`, `antigravity-optimizer`) under root `plugin.json` with 3-way compiled `hooks.json` (`SessionStart`, `PreToolUse`, `PostToolUse`, `Stop`).
- Model-decision rules and `flash`-pinned subagents for risk-tiered routing and telemetry fencing (`Stop` loop bound at `executionNum >= 5`).

### Fixed

- Resolved `PreToolUse` bypass edges and safe-command false positives surfaced during dogfood self-audits (`8d11339`).

## [2.0.0] - 2026-12-05

Commits: [`9b0d207`](https://github.com/poferraz/max-agent/commit/9b0d207), [`b92fee8`](https://github.com/poferraz/max-agent/commit/b92fee8), [`e4cceae`](https://github.com/poferraz/max-agent/commit/e4cceae)

### Added

- Structured Interpretable Context Methodology (ICM) System Map across layered `CONTEXT.md` files, `map/` specifications (`architectures`, `objects`, `processes`, `effects`), and `_tools/links.py` validator.
- Reproducible multi-suite benchmark harness (`benchmarks/run_max_agent_benchmark.py`) comparing baseline commits against `HEAD`.

## [1.0.0] - 2026-12-04

Commits: [`a8ad07f`](https://github.com/poferraz/max-agent/commit/a8ad07f), [`d177415`](https://github.com/poferraz/max-agent/commit/d177415), [`ca6da4a`](https://github.com/poferraz/max-agent/commit/ca6da4a)

### Added

- Initial `max-agent` skill (`skills/max-agent/`), token-economics audit script (`agy_max_audit.py`), and initial repository visual baseline (`ca6da4a`).

[Unreleased]: https://github.com/poferraz/max-agent/compare/v3.1.0...HEAD
[3.1.0]: https://github.com/poferraz/max-agent/releases/tag/v3.1.0
[3.0.0]: https://github.com/poferraz/max-agent/compare/e4cceae...8d11339
[2.0.0]: https://github.com/poferraz/max-agent/compare/b92fee8...e4cceae
[1.0.0]: https://github.com/poferraz/max-agent/commit/a8ad07f
