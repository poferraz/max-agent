---
type: object
title: Evidence Vault
description: Benchmark report, HyperResearch adaptation report, and PaperOrchestra publication under docs/.
cluster: docs
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
entity: docs/benchmark-report.md
---

# Evidence Vault (`docs/benchmark-report.md`, `hyperresearch-antigravity-adaptation.md`, `docs/paper/`)

The evidence vault stores the v4.0.0 empirical benchmark & `E3-model` sensitivity report, M2–M9 live trajectory ablation findings (`live_ablation_m9.json`), the reconciled HyperResearch adaptation notes, and the PaperOrchestra technical paper (`docs/paper/max_agent_report.{tex,pdf}`).

## Why this shape

Isolating heavy tabular evaluations, LaTeX manuscripts, and bibliographic proof artifacts inside `docs/` keeps Turn-1 `AGENTS.md` (`<= 480`t combined) and `SKILL.md` (`< 2,500`t) compact while giving auditors deterministic verification across `latest.json`, `live_ablation_m9.json`, and `sources/registry.json`.

## Shape

- **`docs/benchmark-report.md` (`1-102`):** Verbatim `ca6da4a` (`v1`) vs `v4.0.0` (`HEAD`) breakdown across `E1` Suites 1 & 3–7 (`1.0000` P/R/F1, `157/157` hooks [`86.53`/`130.13`/`76.81` ms, `Stop` `61.34` ms p50], `61,318` B compressed hooks plus `--profile lean` `<4 KB`, `4` `flash` agents, `3` rules, `32r` fuzz `1.00` recall/`0` FP, `176.98` ms / `11,300.7` t/s / `41,184` KB / `239.48` ms dogfood, `214` tests across `14` modules, `ood_public` `1.0000` F1), `108`-trial M9 live ablation (`Hydrogen` vs `Neon` DiD), and `E3-model` Suite 2 (`relative_cost_vs_r6_*` across `11` rows).
- **`docs/hyperresearch-antigravity-adaptation.md` (`1-107`):** Adaptation report mapping all `16` webinar chapters to `agy`, reconciling 5 dialectical contradiction loci with [`sources/registry.json`](../../../sources/registry.json) (`49` verified sources `SRC-001`–`SRC-049`, zero unregistered `[N]` or `E0` claims).
- **`docs/paper/max_agent_report.tex` (`1-359`) & `docs/paper/max_agent_report.pdf`:** Structured v4.0.0 technical report (`max_agent_report.pdf` synced at `288,539` B to `site/assets/max_agent_report.pdf`) authored via PaperOrchestra, with embedded TikZ plots (`docs/paper/figures/`), formalized `shell_lex`/`pre_tool_cmd`/`post_tool_edit`/`stop_hook` (dirty-tree gate) + `--profile lean` architecture, `108`-trial live `agy -p` ablation (`Table~\ref{tab:m9-live}`), **Threats to Validity and Limitations**, **Conclusion**, **Appendix A**, and `\bibliography{references}`.

Citations: `docs/benchmark-report.md:1-102`, `docs/hyperresearch-antigravity-adaptation.md:1-107`, `docs/paper/max_agent_report.tex:1-359`, `docs/CONTEXT.md:1-20`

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
