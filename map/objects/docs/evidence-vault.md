---
type: object
title: Evidence Vault
description: Benchmark report, HyperResearch adaptation report, and PaperOrchestra publication under docs/.
cluster: docs
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: d001591
entity: docs/benchmark-report.md
---

# Evidence Vault (`docs/benchmark-report.md`, `hyperresearch-antigravity-adaptation.md`, `docs/paper/`)

The evidence vault stores the v3.3.0 empirical benchmark & `E3-model` sensitivity report, the reconciled HyperResearch adaptation notes, and the PaperOrchestra technical paper (`docs/paper/max_agent_report.{tex,pdf}`).

## Why this shape

Isolating heavy tabular evaluations, LaTeX manuscripts, and bibliographic proof artifacts inside `docs/` keeps Turn-1 `AGENTS.md` (`465`t combined) and `SKILL.md` (`< 2,500`t) compact while giving auditors deterministic verification across `latest.json` and `sources/registry.json`.

## Shape

- **`docs/benchmark-report.md` (`1-92`):** Verbatim `ca6da4a` (`v1`) vs `v3.3.0` (`HEAD`) breakdown across `E1` Suites 1 & 3–7 (`1.0000` P/R/F1, `157/157` hooks, `4` `flash` agents, `3` rules, `32r` fuzz `1.00` recall/`0` FP) and `E3-model` Suite 2 (`relative_cost_vs_r6_*` across `11` rows, uniform `280` out-tokens in `R7`, `+72.0%` routine `xhigh` overkill).
- **`docs/hyperresearch-antigravity-adaptation.md` (`1-105`):** Adaptation report mapping all `16` webinar chapters to `agy`, reconciling 5 dialectical contradiction loci with [`sources/registry.json`](../../../sources/registry.json) (`SRC-*`), and isolating `SRC-007` strictly inside explicit unreproduced limitations context.
- **`docs/paper/max_agent_report.tex` & `docs/paper/max_agent_report.pdf`:** Structured 13-page v3.3.0 technical report authored via the PaperOrchestra 6-stage workflow & 4-autorater gate (byte-identical to `site/assets/max_agent_report.pdf`), with embedded TikZ plots (`docs/paper/figures/`), clean `\bibliography{references}` (`docs/references.bib`), Smoosh/ShellCheck positioning (`EV-011`), formalized `shell_lex`/`pre_tool_cmd`/`post_tool_edit` architecture, `fix`/`cost-trend`/Windows CI/packaging, and mandatory **Threats to Validity and Limitations**.

Citations: `docs/benchmark-report.md:1-92`, `docs/hyperresearch-antigravity-adaptation.md:1-105`, `docs/paper/max_agent_report.tex:1-253`, `docs/CONTEXT.md:1-23`

## Connected to

- **owns:** `docs/benchmark-report.md`, `docs/hyperresearch-antigravity-adaptation.md`, `docs/paper/max_agent_report.{tex,pdf}`
- **owned-by:** `docs/` publishing surface (`docs/CONTEXT.md`)
- **joins:** [Source Registry](source-registry.md), [Benchmark Harness](../engine/benchmark-harness.md), [Eval Loop](../engine/eval-loop.md), [Public README](public-readme.md)
- **looks-like-but-is-not:** `skills/max-agent/references/*.md` (compact runtime skill references rather than published vault reports)

## If you change this

- **Hits:** `_tools/links.py`, `evals/checks/metrics_sync.py --strict`, `evals/checks/provenance_audit.py --strict-headlines`, `evals/checks/prose_audit.py --strict`, and [Public README](public-readme.md).
- **Does not hit:** `skills/max-agent/scripts/agy_max_audit.py` execution or `tests/test_agy_max_audit.py`.

## Surfaces

| Surface | Role |
|---|---|
| Engineers & peer reviewers | Inspects `E1` empirical tables, `E3-model` sensitivity equations, and Limitations |
| PaperOrchestra autoraters | Evaluates PDF manuscript via `AgentReview`, `LitReviewQuality`, `Citation F1`, and `SxS` |
| `evals/` CI gates | Enforces parity against `benchmarks/results/latest.json` and `sources/registry.json` |

## See

- Benchmark report: [benchmark-report.md](../../../docs/benchmark-report.md)
- Adaptation report: [hyperresearch-antigravity-adaptation.md](../../../docs/hyperresearch-antigravity-adaptation.md)
- Technical report PDF: [max_agent_report.pdf](../../../docs/paper/max_agent_report.pdf)
