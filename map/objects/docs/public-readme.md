---
type: object
title: Public README
description: Root README.md landing page with deterministic SVG benchmark charts, Mermaid diagram, and verified v3.1.0 metrics.
cluster: docs
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: 8d11339
entity: README.md
---

# Public README (`README.md` and `docs/assets/fig-*.svg`)

`README.md` presents the unified v3.1.0 plugin overview, four design principles, Mermaid architecture overview, verified convergence table, deterministic vector SVG charts (`fig-suite1-3-convergence.svg`, `fig-suite2-sensitivity.svg`), CLI quickstart, and repository layout.

## Why this shape

Replacing large decorative raster banners with deterministic Python-rendered vector SVG charts computed directly from `benchmarks/results/latest.json` eliminates stale graphic drift, preserves repository lightness, and enforces zero-slop and `SRC-007` headline exclusion checks across `evals/`.

## Shape

- **Header & Core Principles (`README.md:1-27`):** Links directly to [`docs/paper/max_agent_report.pdf`](../../../docs/paper/max_agent_report.pdf), [`docs/benchmark-report.md`](../../../docs/benchmark-report.md), [`SOURCES.md`](../../../SOURCES.md), [`sources/registry.json`](../../../sources/registry.json), [`evals/CONTEXT.md`](../../../evals/CONTEXT.md), and [`CONTEXT.md`](../../../CONTEXT.md).
- **Architecture & Vector Figures (`README.md:31-66`):** Mermaid flowchart, head-to-head `v1` (`ca6da4a`) vs `v3.1.0` (`HEAD`) results table (`E1` & `E3-model`), and embedded SVGs [`fig-suite1-3-convergence.svg`](../../../docs/assets/fig-suite1-3-convergence.svg) and [`fig-suite2-sensitivity.svg`](../../../docs/assets/fig-suite2-sensitivity.svg).
- **Quickstart & Repo Map (`README.md:70-100`):** CLI verification invocations (`hooks_sync.py`, `unittest`, `run_max_agent_benchmark.py`, `_tools/links.py`, `run_eval_loop.py`) and annotated file directory links.

Citations: `README.md:1-100`, `docs/assets/fig-suite1-3-convergence.svg:1-30`, `docs/assets/fig-suite2-sensitivity.svg:1-30`, `docs/CONTEXT.md:1-20`

## Connected to

- **owns:** embedded `docs/assets/fig-*.svg` links, quickstart CLI blocks, repository navigation links
- **owned-by:** `docs/` publishing surface (`docs/CONTEXT.md`)
- **joins:** [Source Registry](source-registry.md), [Evidence Vault](evidence-vault.md), [Eval Loop](../engine/eval-loop.md), [Benchmark Harness](../engine/benchmark-harness.md), [Plugin Manifest](../plugin/plugin-manifest.md), [Workspace Invariants](../skill/workspace-invariants.md)
- **looks-like-but-is-not:** `docs/benchmark-report.md` (detailed 7-suite empirical report) or `docs/paper/max_agent_report.tex` (PaperOrchestra publication)

## If you change this

- **Hits:** `_tools/links.py`, `evals/checks/prose_audit.py --strict`, `evals/checks/metrics_sync.py --strict`, and `evals/checks/provenance_audit.py --strict-headlines`.
- **Does not hit:** `tests/test_agy_max_audit.py`, `.agents/hooks.json`, or runtime hooks execution.

## Surfaces

| Surface | Role |
|---|---|
| GitHub repository landing page | Technical overview, reproducibility quickstart & architecture map |
| `evals/` Layer 1 checks | Verifies zero AI slop, zero stale metrics, and zero banned headlines |
| `_tools/links.py` | Validates all relative links and image targets |

## See

- Source: [README.md](../../../README.md)
- Contract: [docs/CONTEXT.md](../../../docs/CONTEXT.md)
