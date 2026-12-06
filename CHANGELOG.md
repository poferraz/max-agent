# Changelog

All notable changes to `poferraz/max-agent` are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) (`1.1.0`), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

_No unreleased changes yet._

## [3.3.0] - 2026-12-06

### Security
- Unified POSIX/PowerShell command tokenization in `shell_lex.py` across runtime hooks, preflight rules, and audit checks (PR `#18`).
- Added `PostToolUse` KV-cache prefix-wipe detection for instruction files and `.agents/rules/` reloads, expanding the trigger/holdout evaluation corpus to `48/48` (PR `#20`).

### Added
- Added deterministic `fix` autofix subcommand (`agy_max_audit.py fix`) for safe hygiene remediation (PR `#19`).
- Added `cost-trend` telemetry reporting, `windows-latest` CI matrix coverage, PEP 621 `pyproject.toml`, and `_tools/build_zipapp.py` for `agy-max-audit.pyz` release packaging (PR `#21`).
- Graduated `EV-011` with primary provenance entries (`SRC-046`, `SRC-047`) bringing `sources/registry.json` to `47` verified sources (zero `E0`), ratcheted `evals/baseline_floors.json` to `150` unit tests, and refreshed the `13`-page PaperOrchestra technical report (PR `#23`).

### Changed
- Executed Option 1 freshness and hygiene alignment across scripts, rules, evals, and ICM docs (PR `#16`).
- Shipped Option 4 Monolithic Instrument Workbench brand overhaul (`site/index.html`, `P15` palette SSOT, Pipeline Chevron & Gate SVG mark, and Three.js context-budget heap & lock hero) with Wave 2E `latest.json` metric parity (`64,223`-B 3-way compiled `hooks.json`) (PR `#22`, PR `#24`).

### Fixed
- Escaped unescaped `%` (`"cache-hit %,"` -> `"cache-hit %%,"`) in `agy_max_audit.py` argparse epilog so `--help` exits `0`, with regression coverage in `tests/test_wave2d_trend_packaging.py`.

## [3.2.0] - 2026-12-06

PRs: [`#3`](https://github.com/poferraz/max-agent/pull/3), [`#9`](https://github.com/poferraz/max-agent/pull/9), [`#10`](https://github.com/poferraz/max-agent/pull/10), [`#11`](https://github.com/poferraz/max-agent/pull/11), [`#12`](https://github.com/poferraz/max-agent/pull/12), [`#13`](https://github.com/poferraz/max-agent/pull/13), [`#14`](https://github.com/poferraz/max-agent/pull/14)

### Security

- Hardened `PreToolUse` command and file firewalls (`evals/hooks_src/{pre_tool_cmd,pre_tool_file}.py`) to fail closed on empty stdin, missing/non-dict args, recursion depth `> 6`, dynamic `argv0`, shell grouping/keywords (`{ }`, `( )`, `!`, `if/then`, `while`), quote-unaware `$(...)`/`<(...)`, attached redirections, symlink escapes (`realpath`), globbed secret dotfiles (`.e?v`), `rm -r` dangerous targets, `find -exec`, extended wrappers/shells, `git add .gemini/`, and `git push -du` while allowing scoped `find . -name '*.pyc' -delete`.
- Compiled `session_fence.py` directly inline into `SessionStart` via `hooks_sync.py` (eliminating untrusted-workspace code execution and fixing external plugin installs) and enforced a single shared `105s` monotonic deadline in `Stop`.
- Upgraded `verify_hooks_behavior` to probe all 4 lifecycle events without `shell=True` on compiled Python hooks and un-gated it from the static keyword check.

### Added

- `agy_max_audit.py init [--dry-run] [--force]` workspace bootstrapper (`.agents/hooks.json` + starter `.agyauditignore`), `.agyauditignore` rule/glob suppressions (`--no-ignore`), `--since`/`--session`/`--limit` transcript filters, and strict single-file `--transcript` support.
- Standards-compliant SARIF 2.1.0 output (`--sarif`), reusable composite GitHub Action (`action.yml`), and stdlib `tomllib` hook policy compiler (`hooks_sync.py --policy .agents/max-agent.toml`).
- GitHub visual identity (`docs/assets/logo.svg`, `hero-banner-{light,dark}.svg`, `1280x640` `social-preview.png`), `DESIGN.md`, `PRODUCT.md`, interactive Three.js GitHub Pages showcase (`site/`) with orienteering motion pass, `fwidth()` contour AA, mobile nav drawer, and reduced-motion support.
- Cross-platform CI matrix (`macos-latest` Python 3.12 + `ubuntu-latest` Python 3.13), `_tools/links.py --check-staleness`, `map/objects/docs/pages-showcase.md`, `evals/checks/release_hygiene.py`, and `evals/release_bump.py`.

### Changed

- Fixed `.github/workflows/deep-eval.yml` job-level `HAS_GEMINI` secret syntax, hardened least-privilege permissions/concurrency/timeouts across all 4 workflows, grouped GitHub Actions in `dependabot.yml`, and updated all Actions to `v7`.
- Made `evals/run_eval_loop.py` ratchets fail closed on missing metrics, made `--verify` strictly read-only (`--write-report` opt-in), expanded the dev corpus (`25` cases), and ratcheted `unit_tests_min` to `129`.
- Wired `compute_impact_estimate` to `evals/model_constants.json`, generalized `rules/provenance-and-hygiene-guardrails.md` and `agents/*.md` for external repositories, and scrubbed remaining `SRC-007` headline leaks.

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

[Unreleased]: https://github.com/poferraz/max-agent/compare/v3.3.0...HEAD
[3.3.0]: https://github.com/poferraz/max-agent/compare/v3.2.0...v3.3.0
[3.2.0]: https://github.com/poferraz/max-agent/compare/v3.1.0...v3.2.0
[3.1.0]: https://github.com/poferraz/max-agent/releases/tag/v3.1.0
[3.0.0]: https://github.com/poferraz/max-agent/compare/e4cceae...8d11339
[2.0.0]: https://github.com/poferraz/max-agent/compare/b92fee8...e4cceae
[1.0.0]: https://github.com/poferraz/max-agent/commit/a8ad07f
