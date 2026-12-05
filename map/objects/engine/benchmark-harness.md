---
type: object
title: Benchmark Harness
description: Reproducible 4-suite Python 3.12 benchmark runner and latest.json snapshot.
cluster: engine
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: b92fee8
entity: benchmarks/run_max_agent_benchmark.py
---

# Benchmark Harness (`run_max_agent_benchmark.py` and `latest.json`)

The benchmark harness executes 4 deterministic Python 3.12 stdlib suites comparing `v1` (`ca6da4a`) against `v2` and stores the verified snapshot in `benchmarks/results/latest.json`.

## Why this shape

Separating `--verify` (candidate-only, shallow-clone safe for CI) from `--baseline-ref ca6da4a --output-json` lets CI enforce `1.0` detection/hook accuracy without git history while full clones reproduce head-to-head `v1` vs. `v2` tables.

## Shape

- **Suite 1 (18 workspaces, 21 rules):** 13 trap + 5 clean fixtures measuring case/rule P/R/F1 (`ALL_RULE_IDS`) and `impact_estimate > 0` on `trap_combined_workspace_impact`.
- **Suite 2 (6 regimes, 36 turns / 3 tasks + 25t `R5`):** Simulates `500,000`-unit 5h quota windows (`0.05x`/`0.10x` cache reads) and runs `session-autopsy --json` on materialized `transcript.jsonl` files.
- **Suite 3 (30 hook payloads):** Subprocess-tests `18` `PreToolUse`, `3` `PostToolUse`, and `9` `Stop` payloads (`p50`/`p95`/`max` latency + accuracy).
- **Suite 4 (Dogfood + Scale):** Runs `5` live self-audits (`.` + `~/.gemini`) and `50` skills / `20` sessions x `40` turns (`800` turns, `2,020` JSONL lines).
- **Snapshot & gate:** `verify_report` checks `1.0` precision/recall/accuracy and `0` dogfood warnings; `benchmarks/results/latest.json` records `schema_version: "max-agent-benchmark-v1"` and `verification.passed: true`.

Citations: `benchmarks/run_max_agent_benchmark.py:27-52`, `benchmarks/run_max_agent_benchmark.py:123-199`, `benchmarks/run_max_agent_benchmark.py:781-819`, `benchmarks/run_max_agent_benchmark.py:1185-1333`, `benchmarks/run_max_agent_benchmark.py:1512-1765`, `benchmarks/results/latest.json:1-42`, `benchmarks/results/latest.json:2066-2070`

## Connected to

- **owns:** `benchmarks/results/latest.json` (verified output), 4 suite fixture generators
- **owned-by:** repository `benchmarks/` package (`benchmarks/CONTEXT.md`)
- **joins:** [Audit CLI](audit-cli.md) (`v2_script`), [Hooks Contract](hooks-contract.md) (`v2_hooks`), [Evidence Vault](../docs/evidence-vault.md) (`docs/benchmark-report.md`)
- **looks-like-but-is-not:** `tests/test_agy_max_audit.py` (fast unit regression suite rather than P/R/F1, quota, latency, and scale benchmarking)

## If you change this

- **Hits:** `benchmarks/results/latest.json` (on `--output-json`), [Evidence Vault](../docs/evidence-vault.md) (`docs/benchmark-report.md`), [Public README](../docs/public-readme.md) benchmark tables, and `.github/workflows/ci.yml` (`--verify`).
- **Does not hit:** Runtime `.agents/hooks.json` interception or `~/.gemini/skills/max-agent`.

## Surfaces

| Surface | Role |
|---|---|
| GitHub Actions (`.github/workflows/ci.yml`) | Runs `--verify` candidate gate (shallow-clone safe) |
| Maintainer full clone | Regenerates `latest.json` via `--baseline-ref ca6da4a` |

## See

- Harness: [run_max_agent_benchmark.py](../../../benchmarks/run_max_agent_benchmark.py)
- Snapshot: [latest.json](../../../benchmarks/results/latest.json)
