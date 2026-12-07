---
type: object
title: Benchmark Harness
description: Reproducible 7-suite Python 3.12 benchmark runner, latest.json, and loop-history.json snapshots.
cluster: engine
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
entity: benchmarks/run_max_agent_benchmark.py
---

# Benchmark Harness (`run_max_agent_benchmark.py`, `latest.json`, and `loop-history.json`)

The benchmark harness executes 7 deterministic Python 3.12 stdlib suites comparing `v1` (`ca6da4a`) against `v3`, logs adversarial convergence rounds in `benchmarks/results/loop-history.json`, and stores the verified snapshot in `benchmarks/results/latest.json`.

## Why this shape

Separating `--verify` (candidate-only, shallow-clone safe for CI) from `--baseline-ref ca6da4a --round N --record-round --output-json` lets CI enforce `7/7` zero-defect accuracy without git history while full clones reproduce head-to-head `v1` vs. `v3` tables and red-team convergence history.

## Shape

- **Suite 1 (`50` workspaces, `33` rules, `273-1348`):** `37` trap + `13` clean fixtures measuring case/rule P/R/F1 (`ALL_RULE_IDS`, `60-94`, `1,650` evaluations) and `impact_estimate > 0`.
- **Suite 2 (`8` regimes / `11` rows, `1353-2098`, `E3-model`):** Loads `evals/model_constants.json` (`97-111`), fixes `R7` double-counting (`r7_output_tokens_per_turn=280`), and reports normalized `modeled_cost_units_005x/010x` and `relative_cost_vs_r6_005x/010x` without synthetic quota-window denominators.
- **Suite 3 (live hook payloads, `2103-2685`):** Subprocess-tests `SessionStart`, `PreToolUse[0]` (`.env*`/`.env?`, `find / -delete`, `git clean -fdx`, `shutil.rmtree("/")`, `git add -f`/`PLAN.md`), `PreToolUse[1]` (local `file:///home/<user>/...`, devbox `<uuid>`, `.gemini/jetski/brain/v1/<id>` leak checks), `PostToolUse`, and `Stop` (`100.0%` accuracy).
- **Suite 4–5 (Contracts & ICM Cold-Walk, `2690-2976`):** `run_suite_4_contracts` checks `plugin.json`, `>=3` skills `<2,500`t, `4` read-only `flash` agents, `3` `model_decision` rules `<600`t, 3-way `cmp -s` hooks parity, and `hooks_sync.py --verify`; `run_suite_5_icm` verifies `_tools/links.py`, `_tools/index.py` freshness, `map/` `path:line` bounds, and `<8,000`-token cold-walk routes.
- **Suite 6–7 (Polyglot Fuzz & Dogfood/Scale/Memory, `2984-3513`):** `run_suite_6_polyglot_fuzz` tests `32` seeded polyglot repos (`crashes=0`, `trap_recall=1.0`, `fp=0`); `run_suite_7` runs `5` isolated `--isolated` dogfood self-audits, `100` skills / `50` sessions x `40` turns (`2,000` turns), `max_rss_kb`, and missing-ref `shallow_clone_safe=true`.
- **Gate & snapshots (`3521-3895`):** `verify_report` checks `7/7` suites; `latest.json` (`schema_version: "max-agent-benchmark-v3"`) records `verification.passed: true`; `_update_loop_history` preserves historical rounds in `loop-history.json`.

Citations: `benchmarks/run_max_agent_benchmark.py:60-111`, `benchmarks/run_max_agent_benchmark.py:190-260`, `benchmarks/run_max_agent_benchmark.py:273-1348`, `benchmarks/run_max_agent_benchmark.py:1353-2098`, `benchmarks/run_max_agent_benchmark.py:2103-2685`, `benchmarks/run_max_agent_benchmark.py:2690-2976`, `benchmarks/run_max_agent_benchmark.py:2984-3513`, `benchmarks/run_max_agent_benchmark.py:3521-3895`, `evals/model_constants.json:1-38`, `benchmarks/results/latest.json:1-44`, `benchmarks/results/loop-history.json:1-10`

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
