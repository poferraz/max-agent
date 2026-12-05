---
type: process
title: Run Benchmark
description: Execute 7-suite empirical verification and maintain latest.json and loop-history.json.
status: verified
verified_date: 2026-12-05
verified_commit: 9de2d34
consumes: [../objects/engine/benchmark-harness.md, ../objects/engine/audit-cli.md, ../objects/engine/hooks-contract.md, ../objects/plugin/session-fence.md, ../objects/plugin/plugin-manifest.md]
produces: [../objects/engine/benchmark-harness.md, ../objects/docs/evidence-vault.md]
---

# run-benchmark

Runs the 7-suite Python 3.12 benchmark harness against `agy_max_audit.py`, `session_fence.py`, `plugin.json`, `agents/`, `rules/`, `skills/`, `map/`, and `assets/hooks.json`, verifying detection P/R/F1, cacheonomics, hook accuracy, ICM cold-walk, polyglot fuzzing, and dogfood/scale health.

## Input → Movement → Output

Inputs are `skills/max-agent/scripts/{agy_max_audit.py,session_fence.py}`, `skills/max-agent/assets/hooks.json`, workspace plugin/ICM files, and an optional `--baseline-ref` commit (e.g., `ca6da4a`). `run_max_agent_benchmark.py` executes 50 detection workspaces (`33` rules), 8 cacheonomics regimes (`11` rows), 140 live hook subprocess payloads, Suite 4 plugin/agent/skill/rule/3-way-hooks contracts, Suite 5 ICM links/index/cold-walk gates, Suite 6 `32`-repo polyglot mutation fuzzing, and Suite 7 live dogfood + `100`-skill/`2,000`-turn scale stress. Output is a console/Markdown report, updated `benchmarks/results/latest.json`, or round entry in `benchmarks/results/loop-history.json`, exiting `1` if `--verify` fails.

## Why this shape

Decoupling `--verify` (candidate-only, shallow-clone safe) from `--baseline-ref ca6da4a --round N --record-round --output-json` lets GitHub Actions and fresh shallow clones run every verification invariant without git history while full clones reproduce `v1` vs. `v3` tables and 3-round convergence logs.

## Steps

1. Resolve `v3` CLI/fence/hooks paths (`benchmarks/run_max_agent_benchmark.py:3788-3795`) and optionally extract `v1` baseline artifacts via `git show` (`benchmarks/run_max_agent_benchmark.py:307-377`).
2. Run Suite 1 (`run_suite_1`) over 50 temporary workspaces across `ALL_RULE_IDS` (`benchmarks/run_max_agent_benchmark.py:42-76`, `390-1455`) and Suite 2 (`run_suite_2`) across 8 regimes / 11 rows invoking `agy_max_audit.py` (`benchmarks/run_max_agent_benchmark.py:1471-2174`).
3. Run Suite 3 (`run_suite_3`) over 140 live hook stdin payloads (`hooks.json` + `session_fence.py`, `benchmarks/run_max_agent_benchmark.py:2182-2730`), Suite 4 (`run_suite_4_contracts`, `benchmarks/run_max_agent_benchmark.py:2738-2905`), and Suite 5 (`run_suite_5_icm`, `benchmarks/run_max_agent_benchmark.py:2906-3009`).
4. Run Suite 6 (`run_suite_6_polyglot_fuzz`, `32` seeded repos, `benchmarks/run_max_agent_benchmark.py:3017-3323`) and Suite 7 (`run_suite_7`, dogfood + `100`-skill/`2,000`-turn scale + RSS + missing-ref probe, `benchmarks/run_max_agent_benchmark.py:3331-3514`).
5. Run `verify_report` (`benchmarks/run_max_agent_benchmark.py:3522-3597`), optionally record `--round N --record-round` into `loop-history.json` (`benchmarks/run_max_agent_benchmark.py:3600-3683`, `3850-3861`) or write `latest.json` (`benchmarks/run_max_agent_benchmark.py:3857-3860`), and sync metrics into `docs/benchmark-report.md` and `README.md` (`benchmarks/CONTEXT.md:12-14`).

## If you change this

- **Hits:** `benchmarks/results/latest.json`, `benchmarks/results/loop-history.json`, [Benchmark Harness](../objects/engine/benchmark-harness.md), [Evidence Vault](../objects/docs/evidence-vault.md) (`docs/benchmark-report.md`), and [Public README](../objects/docs/public-readme.md) benchmark tables.
- **Does not hit:** Runtime `.agents/hooks.json` behavior or `skills/max-agent/SKILL.md` body.

## Surfaces

| Surface | Role |
|---|---|
| `.github/workflows/ci.yml` | Runs `--verify` on push and PR |
| Maintainer full clone | Runs `--baseline-ref ca6da4a --round 3 --record-round --output-json benchmarks/results/latest.json --verify` |

## See

- Objects: [Benchmark Harness](../objects/engine/benchmark-harness.md), [Audit CLI](../objects/engine/audit-cli.md), [Hooks Contract](../objects/engine/hooks-contract.md), [Session Fence](../objects/plugin/session-fence.md), [Plugin Manifest](../objects/plugin/plugin-manifest.md), [Evidence Vault](../objects/docs/evidence-vault.md)
- Source: [run_max_agent_benchmark.py](../../benchmarks/run_max_agent_benchmark.py), [benchmarks/CONTEXT.md](../../benchmarks/CONTEXT.md)
