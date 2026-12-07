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

The evidence vault stores the v3.3.0 empirical benchmark & `E3-model` sensitivity report, the reconciled HyperResearch adaptation notes, and the PaperOrchestra technical paper (`docs/paper/max_agent_report.{tex,pdf}`).

## Why this shape

Isolating heavy tabular evaluations, LaTeX manuscripts, and bibliographic proof artifacts inside `docs/` keeps Turn-1 `AGENTS.md` (`<= 480`t combined) and `SKILL.md` (`< 2,500`t) compact while giving auditors deterministic verification across `latest.json` and `sources/registry.json`.

## Shape

- **`docs/benchmark-report.md` (`1-96`):** Verbatim `ca6da4a` (`v1`) vs `v3.3.0` (`HEAD`) breakdown across `E1` Suites 1 & 3–7 (`1.0000` P/R/F1, `157/157` hooks [`129.96`/`166.24`/`109.82` ms, `Stop` `80.73` ms p50], `60,947` B compressed hooks [`31,903` B `PreToolUse[0]` `zlib+b64`, `12,105` B `PreToolUse[1]`], `4` `flash` agents, `3` rules, `32r` fuzz `1.00` recall/`0` FP, `382.14` ms / `5,233.7` t/s / `25,224` KB / `475.24` ms dogfood, `198` tests across `11` modules incl. `tests/test_r4_remediation.py`, `EV-021`, `ood_public` `1.0000` F1) and `E3-model` Suite 2 (`relative_cost_vs_r6_*` across `11` rows, uniform `280` out-tokens in `R7`, `+72.0%` routine `xhigh` overkill).
- **`docs/hyperresearch-antigravity-adaptation.md` (`1-107`):** Adaptation report mapping all `16` webinar chapters to `agy`, reconciling 5 dialectical contradiction loci with [`sources/registry.json`](../../../sources/registry.json) (`47` verified sources `SRC-001`–`SRC-047`, zero unregistered `[N]` or `E0` claims, `423`t always-on, `60,947` B hooks [`PreToolUse[0]` `138,260 -> 31,903` B `zlib+b64`]), and isolating `SRC-007` strictly inside explicit unreproduced limitations context.
- **`docs/paper/max_agent_report.tex` (`1-279`) & `docs/paper/max_agent_report.pdf`:** Structured 15-page v3.3.0 technical report (`279,320` B, byte-identical to `site/assets/max_agent_report.pdf`) authored via the PaperOrchestra 6-stage workflow & 4-autorater gate, with embedded TikZ plots (`docs/paper/figures/`), Smoosh/ShellCheck positioning (`EV-011`), formalized `shell_lex`/`pre_tool_cmd`/`post_tool_edit` architecture, `zlib+base64` compression (`unit_tests_min >= 198`), `ood_public` validation, mandatory **Threats to Validity and Limitations** (`L257-268`), **Conclusion** (`L270-272`), and `\bibliography{references}` (`L275-278`).

Citations: `docs/benchmark-report.md:1-96`, `docs/hyperresearch-antigravity-adaptation.md:1-107`, `docs/paper/max_agent_report.tex:1-279`, `docs/CONTEXT.md:1-20`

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
