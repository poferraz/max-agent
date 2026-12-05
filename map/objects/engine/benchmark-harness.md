---
type: object
title: Benchmark Harness
description: Reproducible 7-suite Python 3.12 benchmark runner, latest.json, and loop-history.json snapshots.
cluster: engine
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: e4cceae
entity: benchmarks/run_max_agent_benchmark.py
---

# Benchmark Harness (`run_max_agent_benchmark.py`, `latest.json`, and `loop-history.json`)

The benchmark harness executes 7 deterministic Python 3.12 stdlib suites comparing `v1` (`ca6da4a`) against `v3`, logs adversarial convergence rounds in `benchmarks/results/loop-history.json`, and stores the verified snapshot in `benchmarks/results/latest.json`.

## Why this shape

Separating `--verify` (candidate-only, shallow-clone safe for CI) from `--baseline-ref ca6da4a --round N --record-round --output-json` lets CI enforce `7/7` zero-defect accuracy without git history while full clones reproduce head-to-head `v1` vs. `v3` tables and red-team convergence history.

## Shape

- **Suite 1 (`49` workspaces, `33` rules, `390-1451`):** `36` trap + `13` clean fixtures measuring case/rule P/R/F1 (`ALL_RULE_IDS`, `42-76`, `1,617` evaluations) and `impact_estimate > 0` (`928,293` on `trap_combined_workspace_impact`).
- **Suite 2 (`8` regimes / `11` rows, `1459-2162`):** Simulates `500,000`-unit 5h windows (`0.05x`/`0.10x` cache reads) incl. `R7_xhigh_routine_overkill` (`+115.5%`) and `R8_swarm_15x_sequential_waste` (`8.27x`), running `agy_max_audit.py` on materialized transcripts and configs.
- **Suite 3 (`130` live hook payloads, `2170-2688`):** Subprocess-tests `SessionStart` (`21`), `SessionStart_CLI` (`3`), `PreToolUse[0]` (`61`), `PreToolUse[1]` (`20`), `PostToolUse` (`5`), and `Stop` (`20`) (`130/130 = 100.0%`, `p50=49.61 ms`, `p95=142.01 ms`).
- **Suite 4–5 (Contracts & ICM Cold-Walk, `2696-2967`):** `run_suite_4_contracts` checks `plugin.json` `3.0.0`, `3` skills `<2,500`t, `3` read-only `flash` agents, `2` `model_decision` rules `<600`t, and `25,147`-B 3-way `cmp -s` hooks parity; `run_suite_5_icm` verifies `_tools/links.py` (`0` broken), `_tools/index.py` freshness (`5/5`), `map/` `path:line` bounds, and `<8,000`-token cold-walk routes.
- **Suite 6–7 (Polyglot Fuzz & Dogfood/Scale/Memory, `2975-3472`):** `run_suite_6_polyglot_fuzz` tests `32` seeded polyglot repos (`crashes=0`, `trap_recall=1.0`, `fp=0`); `run_suite_7` runs `5` live dogfood self-audits (`0` warns), `100` skills / `50` sessions x `40` turns (`2,000` turns, `5,050` JSONL lines, `1,113.34 ms`, `1,796.4 turns/sec`), `max_rss_kb=24,504`, and missing-ref `shallow_clone_safe=true`.
- **Gate & snapshots (`3480-3842`):** `verify_report` checks `7/7` suites; `latest.json` (`schema_version: "max-agent-benchmark-v3"`, `compatible_schema: "max-agent-benchmark-v1"`) records `verification.passed: true`; `loop-history.json` records `Round 1 (4/7) -> Round 2 (4/7) -> Round 3 (7/7, converged=true)`.

Citations: `benchmarks/run_max_agent_benchmark.py:33-76`, `benchmarks/run_max_agent_benchmark.py:307-377`, `benchmarks/run_max_agent_benchmark.py:1420-1451`, `benchmarks/run_max_agent_benchmark.py:1939-2162`, `benchmarks/run_max_agent_benchmark.py:2665-2967`, `benchmarks/run_max_agent_benchmark.py:3223-3555`, `benchmarks/run_max_agent_benchmark.py:3558-3842`, `benchmarks/results/latest.json:1-44`, `benchmarks/results/latest.json:9934-9948`, `benchmarks/results/loop-history.json:1-10`, `benchmarks/results/loop-history.json:731-778`

## Connected to

- **owns:** `benchmarks/results/latest.json`, `benchmarks/results/loop-history.json`, 7 suite fixture generators
- **owned-by:** repository `benchmarks/` package (`benchmarks/CONTEXT.md`)
- **joins:** [Audit CLI](audit-cli.md), [Hooks Contract](hooks-contract.md), [Session Fence](../plugin/session-fence.md), [Plugin Manifest](../plugin/plugin-manifest.md), [Evidence Vault](../docs/evidence-vault.md) (`docs/benchmark-report.md`)
- **looks-like-but-is-not:** `tests/test_agy_max_audit.py` (fast unit regression suite rather than P/R/F1, quota, latency, and scale benchmarking)

## If you change this

- **Hits:** `benchmarks/results/latest.json` (on `--output-json`), `benchmarks/results/loop-history.json` (on `--record-round`), [Evidence Vault](../docs/evidence-vault.md) (`docs/benchmark-report.md`), [Public README](../docs/public-readme.md) benchmark tables, and `.github/workflows/ci.yml` (`--verify`).
- **Does not hit:** Runtime `.agents/hooks.json` interception or `~/.gemini/skills/max-agent`.

## Surfaces

| Surface | Role |
|---|---|
| GitHub Actions (`.github/workflows/ci.yml`) | Runs `--verify` candidate gate (shallow-clone safe) |
| Maintainer full clone | Regenerates `latest.json` & `loop-history.json` via `--baseline-ref ca6da4a` |

## See

- Harness: [run_max_agent_benchmark.py](../../../benchmarks/run_max_agent_benchmark.py)
- Snapshot: [latest.json](../../../benchmarks/results/latest.json)
- Loop History: [loop-history.json](../../../benchmarks/results/loop-history.json)
