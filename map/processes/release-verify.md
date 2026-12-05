---
type: process
title: Release Verify
description: Run full pre-commit and CI verification gates across tests, audit, benchmark, and links.
status: verified
verified_date: 2026-12-05
verified_commit: b92fee8
consumes: [../objects/skill/workspace-invariants.md, ../objects/engine/audit-cli.md, ../objects/engine/hooks-contract.md, ../objects/engine/benchmark-harness.md, ../objects/docs/public-readme.md]
produces: []
---

# release-verify

Executes the full deterministic pre-commit and CI verification gate across unit tests, self-audit, 4-suite benchmark invariants, hooks byte parity, and ICM link resolution.

## Input → Movement → Output

Inputs are the working repository tree, generated `map/**/_index.md` files, and optionally `~/.gemini` for local dogfood verification. Five stdlib-only checks validate behavior, token ceilings, hook byte parity, benchmark accuracy, and markdown/frontmatter graph edges. Output is exit code `0` across every gate and a clean git status free of `__pycache__` artifacts.

## Why this shape

Combining fast unit tests, live `agy_max_audit.py` self-auditing, empirical `--verify` invariants, and `_tools/links.py` edge verification catches drift between `AGENTS.md`, `.agents/hooks.json`, `SKILL.md`, `README.md`, and `map/` before commits land.

## Steps

1. Confirm `cmp -s skills/max-agent/assets/hooks.json .agents/hooks.json` exits `0` (`AGENTS.md:32`, `skills/CONTEXT.md:22`).
2. Run `python3 -m unittest discover -s tests` (`30/30` passing, `AGENTS.md:33`, `.github/workflows/ci.yml:16-17`).
3. Run `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --fail-on-warn` (add `--gemini-home ~/.gemini` locally; `AGENTS.md:33`, `.github/workflows/ci.yml:18-19`).
4. Run `python3 benchmarks/run_max_agent_benchmark.py --verify` (`AGENTS.md:33`, `.github/workflows/ci.yml:20-21`).
5. Run `python3 -I _tools/links.py` to confirm `0 broken` links/inputs, and remove `__pycache__` directories before committing (`AGENTS.md:33`, `.github/workflows/ci.yml:22-23`, `tests/CONTEXT.md:15`, `map/CONTEXT.md:17`).

## If you change this

- **Hits:** `AGENTS.md:31-33` invariants, `.github/workflows/ci.yml`, and the `## Check` blocks in `skills/`, `tests/`, `benchmarks/`, and `docs/CONTEXT.md`.
- **Does not hit:** Historical `benchmarks/results/latest.json` numbers or `docs/improved-prompt.md`.

## Surfaces

| Surface | Role |
|---|---|
| Developer / swarm verifier | Runs all 5 checks before committing |
| `.github/workflows/ci.yml` | Runs CI checks on push to `main` and pull requests |

## See

- Objects: [Workspace Invariants](../objects/skill/workspace-invariants.md), [Audit CLI](../objects/engine/audit-cli.md), [Hooks Contract](../objects/engine/hooks-contract.md), [Benchmark Harness](../objects/engine/benchmark-harness.md), [Public README](../objects/docs/public-readme.md)
- Source: [AGENTS.md](../../AGENTS.md), [ci.yml](../../.github/workflows/ci.yml)
