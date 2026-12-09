# Changelog

All notable changes to `poferraz/max-agent` are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) (`1.1.0`), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

_No unreleased changes yet._

## [4.0.0] - 2026-12-08

### Added
- Headless paired ablation harness (`benchmarks/live_ablation/runner.py`, `stats.py`, `lean_pre_tool_cmd.py`, `tasks_m9.json`, `benchmarks/results/live_ablation_m9.json`) executing `agy -p --sandbox --output-format stream-json` with `--resume` multi-turn support and Freehand Appendix G statistics (task-level sign-flip permutation, Wilcoxon signed-rank, 2-level cluster bootstrap CIs, and capability-by-harness DiD).
- `--profile {full,lean}` selector in `evals/checks/hooks_sync.py` backed by `<4 KB` uncompressed `evals/hooks_src/lean_pre_tool_cmd.py` (`3,892` B raw source; `PreToolUse[0]` only without `zlib`, `SessionStart`, `PostToolUse`, or `Stop` overhead for sandboxed deployments).
- Calibrated `estimate_gemini_tokens()` helper in `skills/max-agent/scripts/_audit/common.py` alongside `tests/test_m6_regressions.py`, `tests/test_live_ablation.py`, and `tests/test_m9_v4_pruning.py` (`214` stdlib unit tests across `14` modules).
- Provenance entries `SRC-048` (`Freehand`, `arXiv:2612.02442`) and `SRC-049` (M2–M9 `E1` empirical validation dataset), expanding `sources/registry.json` to `49` verified entries (zero `E0`).

### Changed
- Fixed read-only turn loop in `evals/hooks_src/stop_hook.py`: clean git worktrees (`git status --porcelain` empty) now return `{"decision": "stop"}` immediately instead of triggering 5 forced verification retries on read-only/diagnosis turns (cutting `gemini-4-neon-high` Track 2 `full` mean billed tokens `-25.0%` from `251,668.5` to `188,677.5`; `hooks.json` 3-way parity `61,318` B).
- Remediated M2–M6 empirical findings: tightened root `AGENTS.md` + `GEMINI.md` to `357t` (`<= 480t`), fixed `route-audit` regex leakage/substring clips (`session_route.py`), refined OOD prompt/autofix handling (`prompt_output.py`, `autofix.py`) from 10 uncurated public GitHub repos, and replaced `shell=True` with parameterized `argv` execution in `safety_impact.py`.
- Refreshed `benchmarks/results/latest.json` (`11,300.7` turns/s scale throughput, `86.53` ms p50 hook latency, `157/157` live hook compliance), deterministic SVGs (`fig-suite1-3-convergence.svg`, `fig-suite2-sensitivity.svg`, `hero-banner-{light,dark}.svg`), `1280x640` social card (`docs/assets/social-preview.png` / `site/og-card.png`), PaperOrchestra-revised `18`-page technical report (`docs/paper/max_agent_report.{tex,pdf}`, `288,539` B, `AgentReview 7/10 (Accept)`, `LitReviewQuality 85/100`, `Citation F1 = 1.0000`), and synced `README.md`, `site/`, and `map/` metadata.

### Previously in [Unreleased] before 4.0.0

### Security
- Hardened `PreToolUse` shell and file gates (`evals/hooks_src/{pre_tool_cmd,pre_tool_file}.py`, `shell_lex.py`) across Rounds 1–4 (`EV-012`, `EV-016`, `EV-019`, `EV-021`): added ANSI-C escape and NUL-byte decoding, arithmetic `$((...))` vs `=`/FD-prefixed heredocs, `time`/`coproc`/`function case` fallthroughs, leading unquoted redirection stripping, `{ (( 1 << 2 )); }` grouping, `xargs -a`/`--arg-file` and `strace` long value flags, depth-24/prefix-DP and 3-part stepped braces `{start..end..step}`, `*[.]env*`/`rg --type-add`/Git `<rev>:<path>` and `:(magic)`/`:/` pathspec secret checks, and prefixed/triple-quoted Python, Ruby `mode:`, and Perl pipe `open`/indirect `system` inspection while preserving `157/157` live hook compliance and `1.0000` clean-room `ood_public` F1 (`62 TP, 15 TN`).
- Added deterministic `zlib+base64` inline compression in `evals/checks/hooks_sync.py` when bodies exceed `24,000` B (`PreToolUse[0]` `138,260` B raw -> `31,903` B `< 32,767` B direct `execve`; 3-way `hooks.json` byte parity `60,947` B; `PreToolUse[1]` `12,105` B) paired with bounded `<= 2,000,000`-B static decompression in `skills/max-agent/scripts/_audit/safety_impact.py`.

### Changed
- Tightened always-on instructions (`AGENTS.md` + `GEMINI.md`) from `465t` to `423t` (`<= 480t`) and pruned L2 ICM routes to `4,776t` max cold walk (`<= 8,000t`) across `75` files and `603` link/input checks (`228` citation bounds, `0` broken, `EV-014`/`EV-018`/`EV-020`).
- Improved `agy_max_audit.py` throughput (`__slots__`-backed `Finding`, single-pass session autopsy/route caching: `5,233.7` turns/s, `382.14` ms scale median, `475.24` ms dogfood median) and autofix precision (span-preserving quiet-runner diffs, quote-aware `pytest.ini` `#` hoisting and multiline `addopts`, multiline TOML/YAML `>` paragraph handling, BOM/CRLF rules, `0` corruptions).
- Expanded provenance (`evals/checks/provenance_audit.py` opt-out `P0`, safe-span `E0` checks, `[M]-[N]`/`[N, M]`/link-def rules) and aligned the `15`-page PaperOrchestra technical report (`docs/paper/max_agent_report.{tex,pdf}`, Stage 6 `AgentReview 7/10`, `LitReviewQuality 79.70/100`), deterministic SVGs/TikZ, social cards, and `site/` showcase (`198` stdlib unit tests across `11` modules including `tests/test_r1_remediation.py`–`tests/test_r4_remediation.py`, ratcheting `evals/baseline_floors.json` `unit_tests_min = 198`).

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
