---
type: process
title: Release Verify
description: Run full pre-commit and CI verification gates across parity, tests, audit, benchmark, and links.
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
consumes: [../objects/skill/workspace-invariants.md, ../objects/engine/audit-cli.md, ../objects/engine/hooks-contract.md, ../objects/engine/benchmark-harness.md, ../objects/engine/eval-loop.md, ../objects/docs/source-registry.md, ../objects/plugin/plugin-manifest.md, ../objects/plugin/session-fence.md, ../objects/docs/public-readme.md]
produces: []
---

# release-verify

Executes the deterministic pre-commit and CI verification gates across 3-way compiled hooks parity (`hooks_sync.py --verify`, `61,318` B `zlib+base64` plus `--profile lean`), `214` unit/hook/ICM/eval/release tests across `14` modules, v4 self-audit (`0` warnings), `7`-suite benchmark invariants, ICM link/schema resolution, release/SemVer/SEO parity (`release_hygiene.py --strict`), 5-layer strict eval loop + ratchet, and `.gitignore` tracking cleanliness.

## Input → Movement → Output

Inputs are the working repository tree, regenerated `map/**/_index.md` files, `sources/registry.json`, `CHANGELOG.md`, `site/`, `evals/`, and optionally `~/.gemini` for local dogfood verification. Stdlib-only checks validate behavior, token ceilings, 3-way hook byte parity, 7-suite benchmark accuracy, provenance/prose/sync/release-hygiene strict gates, SHA-256 dev/holdout corpus, monotonic floors, and markdown/frontmatter graph edges. Output is exit code `0` across every verification gate (plus exit `1` from `git check-ignore`) and a clean working tree free of `__pycache__` artifacts.

## Why this shape

Combining 3-way parity checks (`hooks_sync.py --verify`), fast unit/subprocess tests (`test_agy_max_audit.py`, `test_session_fence.py`, `test_icm_tools.py`, `test_eval_loop.py`, `test_autofix.py`, `test_shell_lex_parity.py`, `test_wave2d_trend_packaging.py`, `test_r1..r4_remediation.py`, `test_m6_regressions.py`, `test_live_ablation.py`, `test_m9_v4_pruning.py`), live `agy_max_audit.py` self-auditing, empirical `--verify` invariants, `_tools/links.py`, `release_hygiene.py --strict`, strict `evals/run_eval_loop.py` checks, and `git check-ignore` guards prevents drift or leaks across code, provenance, paper, `site/`, `CHANGELOG.md`, and `map/` before commits land.

## Steps

1. Confirm 3-way compiled hooks parity `python3 evals/checks/hooks_sync.py --verify && cmp -s hooks.json .agents/hooks.json && cmp -s hooks.json skills/max-agent/assets/hooks.json` exits `0` (`AGENTS.md:28`, `skills/CONTEXT.md:15`, `tests/test_agy_max_audit.py:1104-1118`, `.github/workflows/ci.yml:28-32`).
2. Run `python3 -m unittest discover -s tests` (`AGENTS.md:29`, `tests/CONTEXT.md:21`, `.github/workflows/ci.yml:68-71`).
3. Run `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn` (plus `--gemini-home ~/.gemini` locally; `AGENTS.md:29`, `.github/workflows/ci.yml:71`).
4. Run `python3 benchmarks/run_max_agent_benchmark.py --verify` (`7/7` suites, `AGENTS.md:29`, `benchmarks/CONTEXT.md:20`).
5. Rebuild `_index.md` via `_tools/index.py` if map cards changed, run `python3 -I _tools/links.py` (`0 broken`), run `python3 evals/checks/release_hygiene.py --strict`, and run `python3 evals/run_eval_loop.py run --mode ci --verify` (`AGENTS.md:29`, `.github/workflows/ci.yml:34-43`, `map/CONTEXT.md:14-17`).
6. Remove `__pycache__` directories and confirm `git ls-files | git check-ignore --stdin` exits `1` (zero tracked ignored files; `AGENTS.md:29`, `tests/CONTEXT.md:15`).

## If you change this

- **Hits:** `AGENTS.md:26-29` invariants, `.github/workflows/ci.yml`, `.github/workflows/release.yml`, `evals/baseline_floors.json`, and the `## Check` blocks in `skills/`, `agents/`, `rules/`, `sources/`, `evals/`, `tests/`, `benchmarks/`, `docs/`, and `site/CONTEXT.md`.
- **Does not hit:** Historical `benchmarks/results/latest.json` snapshots until regenerated.

## Surfaces

| Surface | Role |
|---|---|
| Maintainer pre-commit / release workflow | Runs all parity, test, audit, benchmark, links, eval loop, and gitignore gates before committing |
| `.github/workflows/ci.yml` | Runs offline verification gates on push to `main` and pull requests |

## See

- Objects: [Workspace Invariants](../objects/skill/workspace-invariants.md), [Audit CLI](../objects/engine/audit-cli.md), [Hooks Contract](../objects/engine/hooks-contract.md), [Benchmark Harness](../objects/engine/benchmark-harness.md), [Eval Loop](../objects/engine/eval-loop.md), [Source Registry](../objects/docs/source-registry.md), [Plugin Manifest](../objects/plugin/plugin-manifest.md), [Session Fence](../objects/plugin/session-fence.md), [Public README](../objects/docs/public-readme.md)
- Source: [AGENTS.md](../../AGENTS.md), [ci.yml](../../.github/workflows/ci.yml), [run_eval_loop.py](../../evals/run_eval_loop.py)
