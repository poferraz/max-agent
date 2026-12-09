# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Plain static HTML/CSS/JS + deterministic SVG figures deployed via GitHub Pages Actions (`site/` -> `https://poferraz.github.io/max-agent/`), paired with GitHub-native repository marketing surfaces (`README.md`, social preview card, community health files, SemVer releases).

## Users

Software engineers, developer-platform leads, and AI-coding power users running Google Antigravity (`agy`) on production repositories who need predictable context budgets, safe autonomous shell/file execution, and verifiable evaluation loops.

## Product Purpose

`poferraz/max-agent` (`v4.0.0`) is a zero-dependency Python 3.12 plugin for Google Antigravity that unifies KV-cache prefix discipline and workspace auditing (`max-agent`), model-tier and effort routing (`burnrate`), and reversibility hooks and sandboxing (`antigravity-optimizer`). Success means a visiting engineer immediately verifies real engineering proof within seconds, installs or audits a workspace in one command, cites or reads the technical report, and trusts the project's continuous verification and release discipline.

## Positioning

Unlike generic prompt packs or unverified AI tooling repos, every claim in `max-agent` is backed by a zero-`E0` provenance registry (`sources/registry.json`, `49` entries), a deterministic 7-suite benchmark comparing baseline `ca6da4a` against `v4.0.0`, `157/157` live subprocess hook assertions, `108` paired live `agy -p` ablation trials, `214` stdlib unit tests across `14` modules, a 5-layer continuous eval loop with monotonic ratchet floors (`unit_tests_min = 198`), and a PaperOrchestra-iterated technical report (`docs/paper/max_agent_report.{tex,pdf}`) — all enforced in CI with zero third-party Python runtime dependencies.

## Operating Context

- GitHub repository discovery (`github.com/poferraz/max-agent`), `README.md` first impression, GitHub Releases/tags, social sharing previews (`1280x640` Open Graph / Twitter cards), and GitHub Pages showcase (`poferraz.github.io/max-agent`).
- Local CLI evaluation (`agy_max_audit.py`, `evals/run_eval_loop.py`, `benchmarks/run_max_agent_benchmark.py`, `_tools/links.py`) and GitHub Actions CI/release workflows.
- Academic and engineering reference workflows (`CITATION.cff`, `docs/references.bib`, `SOURCES.md`, `docs/paper/max_agent_report.pdf`).

## Capabilities and Constraints

- **Runtime invariant:** Python 3.12 stdlib-only across `skills/`, `benchmarks/`, `evals/`, `_tools/`, and `tests/`.
- **Always-on budget ceiling:** `AGENTS.md` + `GEMINI.md` strictly `<= 480` estimated tokens (currently `357`t).
- **3-way hooks parity:** `hooks.json`, `.agents/hooks.json`, and `skills/max-agent/assets/hooks.json` compiled byte-identically (`61,318` bytes via deterministic `zlib+base64` compression shrinking `PreToolUse[0]` `138,260` B -> `31,903` B `< 32,767` B, plus `--profile lean` `<4 KB` uncompressed option) from `evals/hooks_src/*.py` and `skills/max-agent/scripts/session_fence.py`.
- **Zero-slop & zero-`E0` invariant:** Every marketing surface must pass `evals/checks/prose_audit.py --strict`, `evals/checks/metrics_sync.py --strict`, `evals/checks/provenance_audit.py --strict-headlines`, `evals/checks/hygiene_audit.py`, and `_tools/links.py` (no hype superlatives, no clickbait star CTAs, no decorative hype emojis, no `SRC-007` in headlines, no invented testimonials or billing claims).
- **ICM conformance:** All L0–L2 `CONTEXT.md` contracts, `map/` object/process schemas, and `tests/test_icm_tools.py` invariants must stay green (`36` cold-walk routes `<= 4,710t < 8,000t`).
- **Live GitHub updates approved by user:** Updating repo metadata/topics/homepage and creating `v4.0.0` annotated tag/release as part of the full marketing & release package.

## Brand Commitments

- Voice & Identity: Monolithic Instrument Workbench — evidence-first systems engineering, concise, falsifiable, transparent about boundaries (`E1` vs `E2` vs `E3-model`), zero SaaS hype, paired with warm charcoal & Mineral Bone instrument aesthetics.
- Canonical identity: `poferraz/max-agent`, MIT License, Google Antigravity (`agy`) unified plugin.

## Evidence on Hand

- Executable benchmarks: [benchmarks/results/latest.json](benchmarks/results/latest.json) (`Suite 1` rule F1 `0.5918 -> 1.0000` across `50` in-repo fixture repos / `33` rules; `Suite 3` live hooks `35.0% -> 100.0%` on `157/157` payloads, `86.53` ms p50 / `130.13` ms p95 / `142.51` ms max / `76.81` ms mean / `Stop` `61.34` ms p50; `Suite 5` ICM `75` files / `602` link/input checks `0` broken, `228` citation bounds, `<= 4,710`t max cold walk across `36` routes; `Suite 6` `32` polyglot fuzz repos [`18` rule TPs across `17` traps + `15` clean TNs] `1.00` recall / `0` FP / `0` crashes; `Suite 7` `11,300.7` turns/s / `176.98` ms median / `41,184` KB RSS and `239.48` ms dogfood median; clean-room `ood_public` `0.7603 -> 1.0000` F1 [`62 TP, 15 TN, 0 corruptions`]; `Suite 2` `E3-model` parameterized via [evals/model_constants.json](evals/model_constants.json)) and [benchmarks/results/live_ablation_m9.json](benchmarks/results/live_ablation_m9.json) (`108` paired live `agy -p` ablation trials across `Hydrogen-low` and `Neon-high`).
- Source registry & bibliography: [sources/registry.json](sources/registry.json) (`49` sources, zero `E0`), [SOURCES.md](SOURCES.md), [docs/references.bib](docs/references.bib), [CITATION.cff](CITATION.cff).
- Technical report & deterministic SVGs: [docs/paper/max_agent_report.pdf](docs/paper/max_agent_report.pdf) (`18` pages), [docs/benchmark-report.md](docs/benchmark-report.md), [docs/assets/fig-suite1-3-convergence.svg](docs/assets/fig-suite1-3-convergence.svg), [docs/assets/fig-suite2-sensitivity.svg](docs/assets/fig-suite2-sensitivity.svg).
- Explicit absences (must not fabricate): no third-party customer logos, no fabricated user testimonials, no unverified subscription dollar savings, and no live SWE-bench trajectory scores.

## Product Principles

1. Show executable proof before claims; separate `E1` measured ground truth from `E3-model` parametric sensitivity visibly.
2. Keep every surface reproducible, synchronized, and guarded in CI so marketing and versioning never drift from code.
3. Respect engineer attention: fast scanning, real commands, zero clickbait or filler prose.
4. Treat open-source governance (SemVer, changelog, security policy, issue forms, citation metadata) as first-class engineering craft.
