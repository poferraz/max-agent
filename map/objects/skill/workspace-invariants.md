---
type: object
title: Workspace Invariants
description: Always-on AGENTS.md/GEMINI.md pointer, root CONTEXT.md, and L2 folder contracts.
cluster: skill
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: b92fee8
entity: AGENTS.md
---

# Workspace Invariants (`AGENTS.md`, `GEMINI.md`, `CONTEXT.md`, and L2 Contracts)

Root `AGENTS.md`, `GEMINI.md`, `CONTEXT.md`, and the four L2 `CONTEXT.md` files establish the always-on invariants and 1-hop ICM routing for `poferraz/max-agent`.

## Why this shape

Antigravity auto-injects root `AGENTS.md` and `GEMINI.md` into Turn 1 and every uncached turn; keeping `AGENTS.md` at `33` lines (`<450` est. tokens) and `GEMINI.md` as `@./AGENTS.md` keeps combined always-on overhead below `500` tokens while pushing task workflows into on-demand L1/L2 contracts.

## Shape

- **`AGENTS.md` (`1-33`):** One-line identity, `Where things live` (`5-15`), `Route by task` (`17-27`), and `Workspace Invariants` (`29-33`: Python 3.12 stdlib-only, hooks byte parity & JSON contract, 4 verification checks) with zero shouting directives.
- **`GEMINI.md` (`1`):** Single-line `@./AGENTS.md` pointer preventing duplicate always-on bloat.
- **`CONTEXT.md` (`1-22`):** Declares ICM form (`System Map + L2 Working Contracts`), Factory vs. Product split (`5-8`), Status on Disk (`10-14`), and links to `map/AGENTS.md` plus L2 contracts (`16-22`).
- **L2 Contracts:** `skills/CONTEXT.md`, `tests/CONTEXT.md`, `benchmarks/CONTEXT.md`, and `docs/CONTEXT.md` each define `## Inputs` (`Working` / `Reference`), `Do NOT load:`, `## Process`, `## Outputs`, and `## Check`.

Citations: `AGENTS.md:1-33`, `GEMINI.md:1`, `CONTEXT.md:1-22`, `skills/CONTEXT.md:1-22`, `tests/CONTEXT.md:1-21`, `benchmarks/CONTEXT.md:1-20`, `docs/CONTEXT.md:1-20`

## Connected to

- **owns:** root routing table (`AGENTS.md:17-27`) and 4 L2 `CONTEXT.md` contracts
- **owned-by:** repository root
- **joins:** [Audit CLI](../engine/audit-cli.md) (`prompt-audit` & `output-audit`), [Skill Package](skill-package.md), [Hooks Contract](../engine/hooks-contract.md), [Benchmark Harness](../engine/benchmark-harness.md), [Public README](../docs/public-readme.md)
- **looks-like-but-is-not:** `map/AGENTS.md` (System Map L0 catalog inside `map/`, not auto-loaded on Turn 1) or `~/.gemini/config/GEMINI.md` (global user prefs)

## If you change this

- **Hits:** `agy_max_audit.py prompt-audit` (`ALWAYS_ON_FILE_BLOAT`, `SITUATIONAL_RULE_BLOAT`, `AGGRESSIVE_LEGACY_DIRECTIVES`), `_tools/links.py` (`@./AGENTS.md`, route links, `## Inputs`), active session KV cache (`MID_SESSION_ALWAYS_ON_EDIT`), and `README.md` reported `AGENTS.md` tokens.
- **Does not hit:** `skills/max-agent/SKILL.md` or historical `benchmarks/results/latest.json` numbers until Suite 4 re-runs.

## Surfaces

| Surface | Role |
|---|---|
| Antigravity Turn-1 loader (`<user_rules>`) | Auto-injects root `AGENTS.md` and `GEMINI.md` |
| `_tools/links.py` | Verifies `@./AGENTS.md`, route links, and L2 `## Inputs` |
| `agy_max_audit.py` | Audits always-on token weight, shouting, and quiet commands |

## See

- Root L0: [AGENTS.md](../../../AGENTS.md)
- Root L1: [CONTEXT.md](../../../CONTEXT.md)
- Pointer: [GEMINI.md](../../../GEMINI.md)
