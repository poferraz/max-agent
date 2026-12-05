---
type: object
title: Evidence Vault
description: Benchmark report, 199-citation HyperResearch adaptation, and improved prompt spec.
cluster: docs
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: b92fee8
entity: docs/benchmark-report.md
---

# Evidence Vault (`docs/benchmark-report.md`, `hyperresearch-antigravity-adaptation.md`, `improved-prompt.md`)

The evidence vault stores the empirical benchmark analysis, the 199-citation HyperResearch Antigravity adaptation report, and the canonical improved prompt specification under `docs/`.

## Why this shape

Keeping heavy 18-case benchmark tables, 30 primary citations, and prompt-disambiguation history inside `docs/*.md` keeps Turn-1 `AGENTS.md` and `SKILL.md` fast and under budget while preserving auditable provenance for every rule threshold.

## Shape

- **`docs/benchmark-report.md` (`1-201`):** Full `v1` (`ca6da4a`) vs. `v2` empirical breakdown (Suite 1 `0.6364 -> 1.0000` case F1 / `0.8276 -> 1.0000` rule F1, Suite 2 `8.27x` `R1`/`R6` burn & `-24.8%` `<120K` Orchestrator savings, Suite 3 `30/30` hook gate accuracy, Suite 4 `3,771.3 turns/sec`, and v2 sharpening changelog).
- **`docs/hyperresearch-antigravity-adaptation.md` (`1-133`):** HyperResearch vault `agy-max-agent-139326` (`31` sources, `199` citations) mapping all 16 webinar chapters to `agy` (`23-43`) and resolving 5 dialectical contradiction loci (`46-90`).
- **`docs/improved-prompt.md` (`1-51`):** Disambiguates clickbait video wrapper (`youtu.be/6M8Tzag16ls`) from Lydia Hallie's Goldcast webinar (`1-9`) and documents the canonical improved prompt (`13-28`, `31-51`).
- **Metric grounding (`docs/CONTEXT.md:12`):** `docs/benchmark-report.md` numbers must match `benchmarks/results/latest.json` verbatim.

Citations: `docs/benchmark-report.md:1-31`, `docs/benchmark-report.md:184-201`, `docs/hyperresearch-antigravity-adaptation.md:1-43`, `docs/hyperresearch-antigravity-adaptation.md:46-90`, `docs/improved-prompt.md:1-51`, `docs/CONTEXT.md:12`

## Connected to

- **owns:** `docs/benchmark-report.md`, `docs/hyperresearch-antigravity-adaptation.md`, `docs/improved-prompt.md`
- **owned-by:** `docs/` publishing surface (`docs/CONTEXT.md`)
- **joins:** [Benchmark Harness](../engine/benchmark-harness.md) (`latest.json`), [Public README](public-readme.md) (Vault section links), [Skill Package](../skill/skill-package.md) (`references/*.md`)
- **looks-like-but-is-not:** `skills/max-agent/references/*.md` (runtime skill references bundled via `file_names:` rather than repo-level research reports)

## If you change this

- **Hits:** `_tools/links.py` (relative links from `docs/*.md` to `../benchmarks/results/latest.json`) and [Public README](public-readme.md) Vault bullets / benchmark tables.
- **Does not hit:** `skills/max-agent/scripts/agy_max_audit.py`, `tests/test_agy_max_audit.py`, or `benchmarks/run_max_agent_benchmark.py` execution.

## Surfaces

| Surface | Role |
|---|---|
| Engineers & auditors | Reviews provenance, 18-case P/R/F1, and 5 dialectical loci |
| `README.md` Vault section | Links directly to all three `docs/*.md` files |
| `_tools/links.py` | Verifies relative links out of `docs/*.md` |

## See

- Benchmark report: [benchmark-report.md](../../../docs/benchmark-report.md)
- Adaptation report: [hyperresearch-antigravity-adaptation.md](../../../docs/hyperresearch-antigravity-adaptation.md)
- Prompt spec: [improved-prompt.md](../../../docs/improved-prompt.md)
