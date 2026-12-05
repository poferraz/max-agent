---
type: process
title: Release Verify
description: Run full pre-commit and CI verification gates across parity, tests, audit, benchmark, and links.
status: verified
verified_date: 2026-12-05
verified_commit: 9de2d34
consumes: [../objects/skill/workspace-invariants.md, ../objects/engine/audit-cli.md, ../objects/engine/hooks-contract.md, ../objects/engine/benchmark-harness.md, ../objects/plugin/plugin-manifest.md, ../objects/plugin/session-fence.md, ../objects/docs/public-readme.md]
produces: []
---

# release-verify

Executes the deterministic pre-commit and CI verification gates across 3-way hooks parity (`28,819` B), `94` unit/hook tests, v3 self-audit (`0` warnings), `7`-suite benchmark invariants, and ICM link resolution.

## Input → Movement → Output

Inputs are the working repository tree, regenerated `map/**/_index.md` files, and optionally `~/.gemini` for local dogfood verification. Five stdlib-only checks validate behavior, token ceilings, 3-way hook byte parity, 7-suite benchmark accuracy, and markdown/frontmatter graph edges. Output is exit code `0` across every gate and a clean working tree free of `__pycache__` artifacts.

## Why this shape

Combining 3-way parity checks, fast unit/subprocess tests (`94` cases across `test_agy_max_audit.py` and `test_session_fence.py`), live `agy_max_audit.py` v3 self-auditing, empirical `--verify` invariants, and `_tools/links.py` graph verification catches drift between `AGENTS.md`, `plugin.json`, `hooks.json`, `agents/`, `rules/`, `skills/`, `README.md`, and `map/` before commits land.

## Steps

1. Confirm 3-way byte parity `cmp -s hooks.json .agents/hooks.json && cmp -s hooks.json skills/max-agent/assets/hooks.json` (`28,819` bytes) exits `0` (`AGENTS.md:31`, `skills/CONTEXT.md:22`, `tests/test_agy_max_audit.py:1079-1093`, `.github/workflows/ci.yml:15-16`).
2. Run `python3 -m unittest discover -s tests` (`94/94` passing: `69` in `test_agy_max_audit.py` + `25` in `test_session_fence.py`, `AGENTS.md:32`, `.github/workflows/ci.yml:17-18`).
3. Run `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --fail-on-warn` (add `--gemini-home ~/.gemini` locally; `AGENTS.md:32`, `.github/workflows/ci.yml:19-20`).
4. Run `python3 benchmarks/run_max_agent_benchmark.py --verify` (`7/7` suites, `AGENTS.md:32`, `.github/workflows/ci.yml:21-22`).
5. Rebuild `_index.md` via `_tools/index.py` if map cards changed, run `python3 -I _tools/links.py` (`0 broken`), and remove `__pycache__` directories before committing (`AGENTS.md:32`, `.github/workflows/ci.yml:23-24`, `tests/CONTEXT.md:15`, `map/CONTEXT.md:14-17`).

## If you change this

- **Hits:** `AGENTS.md:30-32` invariants, `.github/workflows/ci.yml`, and the `## Check` blocks in `skills/`, `agents/`, `rules/`, `tests/`, `benchmarks/`, and `docs/CONTEXT.md`.
- **Does not hit:** Historical `benchmarks/results/latest.json` numbers or `docs/improved-prompt.md`.

## Surfaces

| Surface | Role |
|---|---|
| Developer / swarm verifier | Runs all parity, test, audit, benchmark, and link checks before committing |
| `.github/workflows/ci.yml` | Runs CI checks on push to `main` and pull requests |

## See

- Objects: [Workspace Invariants](../objects/skill/workspace-invariants.md), [Audit CLI](../objects/engine/audit-cli.md), [Hooks Contract](../objects/engine/hooks-contract.md), [Benchmark Harness](../objects/engine/benchmark-harness.md), [Plugin Manifest](../objects/plugin/plugin-manifest.md), [Session Fence](../objects/plugin/session-fence.md), [Public README](../objects/docs/public-readme.md)
- Source: [AGENTS.md](../../AGENTS.md), [ci.yml](../../.github/workflows/ci.yml)
