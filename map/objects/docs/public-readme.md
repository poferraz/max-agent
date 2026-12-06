---
type: object
title: Public README
description: Root README.md landing page with adaptive light/dark SVG hero banners, shields.io badges, deterministic SVG benchmark charts, Mermaid diagram, BibTeX citation, and verified v3.3.0 metrics.
cluster: docs
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: ba97618
entity: README.md
---

# Public README (`README.md` and `docs/assets/`)

`README.md` presents the unified v3.3.0 plugin overview with a `<picture>` light/dark Monolithic Instrument Workbench hero banner switcher (`hero-banner-light.svg` / `hero-banner-dark.svg`), shields.io release/CI/Pages/zero-`E0` badges, five core principles, Mermaid architecture flowchart, verified convergence table, deterministic vector SVG charts (`fig-suite1-3-convergence.svg`, `fig-suite2-sensitivity.svg`), CLI quickstart and verification gates, collapsible BibTeX citation, repository layout, and community/governance links.

## Why this shape

Pairing deterministic Python-rendered vector SVG charts (`benchmarks/results/latest.json`) with theme-aware vector hero banners, synced social cards (`docs/assets/social-preview.png` / `site/og-card.png`), and strict CI enforcement (`release_hygiene.py`, `prose_audit.py`, `metrics_sync.py`, `provenance_audit.py`) eliminates stale graphic or version drift across GitHub, Pages, and LaTeX outputs.

## Shape

- **Header, Badges & Core Principles (`README.md:1-46`):** Adaptive `<picture>` hero banner switcher, shields.io telemetry strip, quick-nav links to [`site/index.html`](../../../site/index.html), [`docs/paper/max_agent_report.pdf`](../../../docs/paper/max_agent_report.pdf), [`docs/benchmark-report.md`](../../../docs/benchmark-report.md), [`SOURCES.md`](../../../SOURCES.md), [`CHANGELOG.md`](../../../CHANGELOG.md), and Core Principles.
- **Architecture & Vector Figures (`README.md:50-95`):** Mermaid flowchart, head-to-head `v1` (`ca6da4a`) vs `v3.3.0` (`HEAD`) results table (`E1` & `E3-model`), and harmonized vector SVGs [`fig-suite1-3-convergence.svg`](../../../docs/assets/fig-suite1-3-convergence.svg) and [`fig-suite2-sensitivity.svg`](../../../docs/assets/fig-suite2-sensitivity.svg).
- **Quickstart, Citation & Governance (`README.md:97-195`):** CLI quickstart, install/uninstall flows, and full 7-gate CI commands, collapsible BibTeX `@techreport{poferraz2026maxagent}`, repository layout table (`site/CONTEXT.md` included), and links to [`DESIGN.md`](../../../DESIGN.md), [`CONTRIBUTING.md`](../../../CONTRIBUTING.md), [`SECURITY.md`](../../../SECURITY.md), [`CODE_OF_CONDUCT.md`](../../../CODE_OF_CONDUCT.md), and [`CHANGELOG.md`](../../../CHANGELOG.md).

Citations: `README.md:1-195`, `docs/assets/hero-banner-light.svg:1-30`, `docs/assets/fig-suite1-3-convergence.svg:1-30`, `docs/CONTEXT.md:1-23`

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
- Contract: [docs/CONTEXT.md](../../../docs/CONTEXT.md)
