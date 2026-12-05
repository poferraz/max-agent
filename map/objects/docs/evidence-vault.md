---
type: object
title: Evidence Vault
description: v3 7-suite benchmark report, 199-citation HyperResearch adaptation, and improved prompt spec.
cluster: docs
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: e4cceae
entity: docs/benchmark-report.md
---

# Evidence Vault (`docs/benchmark-report.md`, `hyperresearch-antigravity-adaptation.md`, `improved-prompt.md`)

The evidence vault stores the v3 7-suite empirical benchmark & 3-round convergence report, the 199-citation HyperResearch Antigravity adaptation report, and the canonical improved prompt specification under `docs/`.

## Why this shape

Keeping heavy 49-case / 8-regime tables, 3-round convergence logs, 31 primary citations, and prompt-disambiguation history inside `docs/*.md` keeps Turn-1 `AGENTS.md` and `SKILL.md` fast and under budget while preserving auditable provenance for every rule threshold.

## Shape

- **`docs/benchmark-report.md` (`1-273`):** Full `v1` (`ca6da4a`) vs. `v3` empirical breakdown across 7 suites (`latest.json`) and 3 red-team rounds (`loop-history.json` `Round 1 4/7 -> Round 2 4/7 -> Round 3 7/7 converged=true` + Mermaid `xychart-beta` at `38-65`): Suite 1 (`49` cases, `33` rules, `P=R=F1=1.0000` at `69-136`), Suite 2 (`8` regimes / `11` rows, `8.27x` `R1`/`R6`, `R3` `-24.8%`, `R7` `xhigh` `+115.5%`, `R8` sequential `/swarm` `8.27x` at `140-185`), Suite 3 (`130/130` live payloads, `p50=49.61 ms` at `189-211`), Suite 4–5 (contracts & ICM `5,429t` cold-walk at `215-234`), Suite 6 (`32` polyglot repos `recall=1.0, fp=0` at `238-248`), and Suite 7 (`0` dogfood warns, `100` skills / `2,000` turns `1,796.4 turns/sec`, `max_rss_kb=24,504`, `shallow_clone_safe=true` at `252-273`).
- **`docs/hyperresearch-antigravity-adaptation.md` (`1-133`):** HyperResearch vault `agy-max-agent-139326` (`31` sources, `199` citations) mapping all 16 webinar chapters to `agy` (`23-43`) and resolving 5 dialectical contradiction loci (`46-90`).
- **`docs/improved-prompt.md` (`1-51`):** Disambiguates clickbait video wrapper (`youtu.be/6M8Tzag16ls`) from Lydia Hallie's Goldcast webinar (`1-9`) and documents the canonical improved prompt (`13-28`, `31-51`).
- **Metric grounding (`docs/CONTEXT.md:12`):** `docs/benchmark-report.md` numbers must match `benchmarks/results/latest.json` and `benchmarks/results/loop-history.json` verbatim.

Citations: `docs/benchmark-report.md:1-65`, `docs/benchmark-report.md:69-211`, `docs/benchmark-report.md:215-273`, `docs/hyperresearch-antigravity-adaptation.md:1-43`, `docs/hyperresearch-antigravity-adaptation.md:46-90`, `docs/improved-prompt.md:1-51`, `docs/CONTEXT.md:12`

## Connected to

- **owns:** `docs/benchmark-report.md`, `docs/hyperresearch-antigravity-adaptation.md`, `docs/improved-prompt.md`
- **owned-by:** `docs/` publishing surface (`docs/CONTEXT.md`)
- **joins:** [Benchmark Harness](../engine/benchmark-harness.md) (`latest.json`, `loop-history.json`), [Public README](public-readme.md) (Vault section links), [Skill Package](../skill/skill-package.md) (`references/*.md`)
- **looks-like-but-is-not:** `skills/max-agent/references/*.md` (runtime skill references bundled via `file_names:` rather than repo-level research reports)

## If you change this

- **Hits:** `_tools/links.py` (relative links from `docs/*.md` to `../benchmarks/results/*.json`) and [Public README](public-readme.md) Vault bullets / benchmark tables.
- **Does not hit:** `skills/max-agent/scripts/agy_max_audit.py`, `tests/test_agy_max_audit.py`, or `benchmarks/run_max_agent_benchmark.py` execution.

## Surfaces

| Surface | Role |
|---|---|
| Engineers & auditors | Reviews provenance, 49-case P/R/F1, 3-round convergence, and 5 dialectical loci |
| `README.md` Vault section | Links directly to all three `docs/*.md` files |
| `_tools/links.py` | Verifies relative links out of `docs/*.md` |

## See

- Benchmark report: [benchmark-report.md](../../../docs/benchmark-report.md)
- Adaptation report: [hyperresearch-antigravity-adaptation.md](../../../docs/hyperresearch-antigravity-adaptation.md)
- Prompt spec: [improved-prompt.md](../../../docs/improved-prompt.md)
