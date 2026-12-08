---
type: object
title: Public README
description: Root README.md landing page with adaptive light/dark SVG hero banners, shields.io badges, deterministic SVG benchmark charts, Mermaid diagram, BibTeX citation, and verified v4.0.0 metrics.
cluster: docs
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
entity: README.md
---

# Public README (`README.md` and `docs/assets/`)

`README.md` presents the unified v4.0.0 plugin overview with a `<picture>` light/dark Monolithic Instrument Workbench hero banner switcher (`hero-banner-light.svg` / `hero-banner-dark.svg`), shields.io release/CI/Pages/zero-`E0` badges, five core principles, Mermaid architecture flowchart, verified convergence and live `agy -p` ablation table, deterministic vector SVG charts (`fig-suite1-3-convergence.svg`, `fig-suite2-sensitivity.svg`), CLI quickstart and verification gates, collapsible BibTeX citation, repository layout, and community/governance links.

## Why this shape

Pairing deterministic Python-rendered vector SVG charts (`benchmarks/results/latest.json`) with theme-aware vector hero banners, synced social cards (`docs/assets/social-preview.png` / `site/og-card.png`), and strict CI enforcement (`release_hygiene.py`, `prose_audit.py`, `metrics_sync.py`, `provenance_audit.py`) eliminates stale graphic or version drift across GitHub, Pages, and LaTeX outputs.

## Shape

- **Header, Badges & Core Principles (`README.md:1-47`):** Adaptive `<picture>` hero banner switcher (`hero-banner-light.svg` / `hero-banner-dark.svg`), shields.io telemetry strip (`49` sources, zero-`E0`), quick-nav links to [`site/index.html`](../../../site/index.html), `15`-page [`docs/paper/max_agent_report.pdf`](../../../docs/paper/max_agent_report.pdf), [`docs/benchmark-report.md`](../../../docs/benchmark-report.md), [`SOURCES.md`](../../../SOURCES.md), [`CHANGELOG.md`](../../../CHANGELOG.md), and `## Core Principles` (`L39-45`: `357t <= 480t`, `61,318` B compiled hooks [`31,903` B `PreToolUse[0]` `zlib+b64`, `12,105` B `PreToolUse[1]`, `--profile lean` `<4 KB` option], `4` `flash` subagents, `214` unit tests across `14` modules).
- **Architecture & Vector Figures (`README.md:49-92`):** `## Architecture` (`L49-60`) Mermaid flowchart + `plugin.json` `4.0.0` overview, and `## Benchmarks` (`L64-92`) head-to-head `v1` (`ca6da4a`) vs `v4.0.0` (`HEAD`) results table (`E1`, `E3-model`, `ood_public`, `live_ablation_m9`) plus harmonized vector SVGs [`fig-suite1-3-convergence.svg`](../../../docs/assets/fig-suite1-3-convergence.svg) and [`fig-suite2-sensitivity.svg`](../../../docs/assets/fig-suite2-sensitivity.svg).
- **Quickstart, Citation & Governance (`README.md:96-197`):** `## Quickstart` (`L96-132`, install/configure/uninstall + `action.yml`), `## Verification` (`L136-148`, 7-gate CI commands), `## Citation` (`L152-170`, BibTeX `@techreport{poferraz2026maxagent}`), `## Repository Layout` (`L174-189`), and `## Contributing, Security & License` (`L193-197`: [`DESIGN.md`](../../../DESIGN.md), [`CONTRIBUTING.md`](../../../CONTRIBUTING.md), [`SECURITY.md`](../../../SECURITY.md), [`CODE_OF_CONDUCT.md`](../../../CODE_OF_CONDUCT.md), [`CHANGELOG.md`](../../../CHANGELOG.md), MIT `LICENSE`).

Citations: `README.md:1-197`, `docs/assets/hero-banner-light.svg:1-41`, `docs/assets/hero-banner-dark.svg:1-39`, `docs/assets/fig-suite1-3-convergence.svg:1-63`, `docs/assets/fig-suite2-sensitivity.svg:1-91`, `docs/CONTEXT.md:1-20`

## Connected to

- **owns:** embedded `docs/assets/{hero-banner-light,hero-banner-dark,fig-*}.svg` links, quickstart CLI blocks, repository navigation links
- **owned-by:** `docs/` publishing surface (`docs/CONTEXT.md`)
- **joins:** [Source Registry](source-registry.md), [Evidence Vault](evidence-vault.md), [Eval Loop](../engine/eval-loop.md), [Benchmark Harness](../engine/benchmark-harness.md), [Plugin Manifest](../plugin/plugin-manifest.md), [Workspace Invariants](../skill/workspace-invariants.md)
- **looks-like-but-is-not:** `docs/benchmark-report.md` (detailed 7-suite empirical report), `docs/paper/max_agent_report.tex` (PaperOrchestra publication), or `site/index.html` (interactive Three.js showcase)

## If you change this

- **Hits:** `_tools/links.py`, `evals/checks/prose_audit.py --strict`, `evals/checks/metrics_sync.py --strict`, `evals/checks/provenance_audit.py --strict-headlines`, and `evals/checks/release_hygiene.py --strict`.
- **Does not hit:** `tests/test_agy_max_audit.py`, `.agents/hooks.json`, or runtime hooks execution.

## Surfaces

| Surface | Role |
|---|---|
| GitHub repository landing page | Technical overview, reproducibility quickstart & architecture map |
| `evals/` Layer 1 checks | Verifies zero AI slop, zero stale metrics, zero banned headlines, and SemVer parity |
| `_tools/links.py` | Validates all relative links and image targets |

## See

- Source: [README.md](../../../README.md)
- Visuals: [hero-banner-light.svg](../../../docs/assets/hero-banner-light.svg)
