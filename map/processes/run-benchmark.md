---
type: process
title: Run Benchmark
description: Execute 4-suite empirical verification and optionally regenerate latest.json.
status: verified
verified_date: 2026-12-05
verified_commit: b92fee8
consumes: [../objects/engine/benchmark-harness.md, ../objects/engine/audit-cli.md, ../objects/engine/hooks-contract.md]
produces: [../objects/engine/benchmark-harness.md, ../objects/docs/evidence-vault.md]
---

# run-benchmark

Runs the 4-suite Python 3.12 benchmark harness against `agy_max_audit.py` and `assets/hooks.json`, verifying detection P/R/F1, cacheonomics, hook accuracy, and dogfood health.

## Input → Movement → Output

Inputs are `skills/max-agent/scripts/agy_max_audit.py`, `skills/max-agent/assets/hooks.json`, and an optional `--baseline-ref` commit (e.g., `ca6da4a`). `run_max_agent_benchmark.py` runs 18 detection workspaces, 6 cacheonomics regimes, 30 live hook subprocess payloads, and a 50-skill/800-turn scale run. Output is a console/Markdown report or updated `benchmarks/results/latest.json`, exiting `1` if `--verify` fails.

## Why this shape

Decoupling `--verify` (candidate-only, shallow-clone safe) from `--baseline-ref ca6da4a --output-json` lets GitHub Actions and fresh shallow clones run every verification invariant without requiring git history while full clones reproduce `v1` vs. `v2` tables.

## Steps

1. Resolve `v2` CLI/hooks paths and optionally extract `v1` baseline artifacts via `git show` (`benchmarks/run_max_agent_benchmark.py:123-199`, `benchmarks/run_max_agent_benchmark.py:1890-1905`).
2. Run Suite 1 (`run_suite_1`) over 18 temporary workspaces across `ALL_RULE_IDS` (`benchmarks/run_max_agent_benchmark.py:212-819`).
3. Run Suite 2 (`run_suite_2`) to simulate 6 regimes and invoke `session-autopsy --json` on materialized transcripts (`benchmarks/run_max_agent_benchmark.py:827-1333`).
4. Run Suite 3 (`run_suite_3`) across 30 live hook stdin payloads and Suite 4 (`run_suite_4`) for live dogfood plus 50-skill/800-turn throughput (`benchmarks/run_max_agent_benchmark.py:1341-1709`).
5. Run `verify_report`, optionally write `--output-json benchmarks/results/latest.json`, and sync changed metrics into `docs/benchmark-report.md` and `README.md` (`benchmarks/run_max_agent_benchmark.py:1717-1765`, `benchmarks/run_max_agent_benchmark.py:1926-1955`, `benchmarks/CONTEXT.md:13-14`).

## If you change this

- **Hits:** `benchmarks/results/latest.json`, [Benchmark Harness](../objects/engine/benchmark-harness.md), [Evidence Vault](../objects/docs/evidence-vault.md) (`docs/benchmark-report.md`), and [Public README](../objects/docs/public-readme.md) benchmark tables.
- **Does not hit:** Runtime `.agents/hooks.json` behavior or `skills/max-agent/SKILL.md` body.

## Surfaces

| Surface | Role |
|---|---|
| `.github/workflows/ci.yml` | Runs `--verify` on push and PR |
| Maintainer full clone | Runs `--baseline-ref ca6da4a --output-json benchmarks/results/latest.json --verify` |

## See

- Objects: [Benchmark Harness](../objects/engine/benchmark-harness.md), [Audit CLI](../objects/engine/audit-cli.md), [Hooks Contract](../objects/engine/hooks-contract.md), [Evidence Vault](../objects/docs/evidence-vault.md)
- Source: [run_max_agent_benchmark.py](../../benchmarks/run_max_agent_benchmark.py), [benchmarks/CONTEXT.md](../../benchmarks/CONTEXT.md)
