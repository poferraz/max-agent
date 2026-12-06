---
type: object
title: Workspace Invariants
description: Always-on AGENTS.md/GEMINI.md pointer, root CONTEXT.md, and eight L2 folder contracts.
cluster: skill
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: 9de2d34
entity: AGENTS.md
---

# Workspace Invariants (`AGENTS.md`, `GEMINI.md`, `CONTEXT.md`, and L2 Contracts)

Root `AGENTS.md`, `GEMINI.md`, `CONTEXT.md`, and the eight L2 `CONTEXT.md` files establish the always-on invariants and 1-hop ICM routing for `poferraz/max-agent`.

## Why this shape

Antigravity auto-injects root `AGENTS.md` and `GEMINI.md` into Turn 1 and every uncached turn; keeping `AGENTS.md` at `30` lines and `GEMINI.md` as `@./AGENTS.md` holds combined always-on overhead under `480` tokens (`<= 480`t) while pushing folder workflows into on-demand L1/L2 contracts.

## Shape

- **`AGENTS.md` (`1-30`):** Unified v3.1 identity (`1-3`), `Where things live` (`5-13`: `plugin.json`, `hooks.json`, `skills/`, `agents/`, `rules/`, `map/`, `sources/`, `evals/`, `tests/`, `benchmarks/`, `docs/`, `.agents/`, `_tools/`), `Route by task` (`15-23`), and `Workspace Invariants` (`25-30`: stdlib-only Python 3.12, 3-way hooks parity & 4-event JSON stdout, `sources/registry.json` provenance & gitignored personal/plan paths, 5 verification checks) with zero shouting/situational bloat.
- **`GEMINI.md` (`1`):** Single-line `@./AGENTS.md` pointer preventing duplicate always-on bloat.
- **`CONTEXT.md` (`1-26`):** Declares ICM form (`System Map + L2 Working Contracts`), Factory vs. Product split (`5-8`), Status on Disk (`10-14`), and links to `map/AGENTS.md` plus all 8 L2 contracts (`16-25`).
- **L2 Contracts (`8`):** `skills/CONTEXT.md` (`1-22`, strictly outside all 3 skill subdirs), `agents/CONTEXT.md` (`1-20`), `rules/CONTEXT.md` (`1-20`), `sources/CONTEXT.md` (`1-20`), `evals/CONTEXT.md` (`1-22`), `tests/CONTEXT.md` (`1-21`), `benchmarks/CONTEXT.md` (`1-20`), and `docs/CONTEXT.md` (`1-23`), each defining `## Inputs`, `Do NOT load:`, `## Process`, `## Outputs`, and `## Check`.

Citations: `AGENTS.md:1-30`, `GEMINI.md:1`, `CONTEXT.md:1-26`, `skills/CONTEXT.md:1-22`, `agents/CONTEXT.md:1-20`, `rules/CONTEXT.md:1-20`, `sources/CONTEXT.md:1-20`, `evals/CONTEXT.md:1-22`, `tests/CONTEXT.md:1-21`, `benchmarks/CONTEXT.md:1-20`, `docs/CONTEXT.md:1-23`

## Connected to

- **owns:** root routing table (`AGENTS.md:15-23`) and all 8 L2 `CONTEXT.md` contracts
- **owned-by:** repository root (`poferraz/max-agent`)
- **joins:** [Audit CLI](../engine/audit-cli.md), [Hooks Contract](../engine/hooks-contract.md), [Eval Loop](../engine/eval-loop.md), [Source Registry](../docs/source-registry.md), [Plugin Manifest](../plugin/plugin-manifest.md), [Skill Package](skill-package.md), [Burnrate Skill](burnrate-skill.md), [Optimizer Skill](optimizer-skill.md), [Benchmark Harness](../engine/benchmark-harness.md), [Public README](../docs/public-readme.md)
- **looks-like-but-is-not:** `map/AGENTS.md` (System Map L0 catalog inside `map/`, not auto-loaded on Turn 1) or `~/.gemini/config/GEMINI.md` (global user prefs)

## If you change this

- **Hits:** `agy_max_audit.py prompt-audit` (`ALWAYS_ON_FILE_BLOAT`, `SITUATIONAL_RULE_BLOAT`, `AGGRESSIVE_LEGACY_DIRECTIVES`), `_tools/links.py` (`@./AGENTS.md`, route links, all 8 L2 `## Inputs`), active session KV cache (`MID_SESSION_ALWAYS_ON_EDIT`), and `README.md` reported `AGENTS.md` tokens.
- **Does not hit:** `skills/*/SKILL.md` or historical `benchmarks/results/latest.json` numbers until Suite 5 & Suite 7 re-run.

## Surfaces

| Surface | Role |
|---|---|
| Antigravity Turn-1 loader (`<user_rules>`) | Auto-injects root `AGENTS.md` and `GEMINI.md` |
| `_tools/links.py` | Verifies `@./AGENTS.md`, route links, and all 8 L2 `## Inputs` |
| `agy_max_audit.py` | Audits always-on token weight, shouting, and quiet commands |

## See

- Root L0: [AGENTS.md](../../../AGENTS.md)
- Root L1: [CONTEXT.md](../../../CONTEXT.md)
- Pointer: [GEMINI.md](../../../GEMINI.md)
