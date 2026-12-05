---
type: process
title: Run Audit
description: Audit workspace always-on bloat, noisy runners, and transcripts.
status: verified
verified_date: 2026-12-05
verified_commit: b92fee8
consumes: [../objects/engine/audit-cli.md, ../objects/skill/workspace-invariants.md, ../objects/engine/hooks-contract.md, ../objects/skill/skill-package.md]
produces: []
---

# run-audit

Audits a workspace, global `~/.gemini` setup, and session `transcript.jsonl` logs for cold-start bloat, sub-threshold noisy commands, and prefix-cache invalidation.

## Input → Movement → Output

Inputs are the target `--workspace` files (`AGENTS.md`, `GEMINI.md`, `.agents/`, manifests, workflows), `--gemini-home` globals, and `--transcripts` JSONL logs. `agy_max_audit.py` runs `prompt-audit`, `output-audit`, and `session-autopsy` deterministically in Python 3.12 stdlib, deduplicating active skills and aggregating `impact_estimate`. Output is a human report or `--json` payload, returning exit code `1` under `--fail-on-warn` whenever findings exist.

## Why this shape

Separating read-only diagnosis from automatic file mutation prevents mid-session `AGENTS.md`/`GEMINI.md` edits that wipe Turn `N+1` KV caches and lets CI and interactive agents share identical 21-rule semantics.

## Steps

1. Parse subcommand (`all` default, `prompt-audit`, `output-audit`, `session-autopsy`) and resolve `--workspace`, `--gemini-home`, and `--transcripts` (`skills/max-agent/scripts/agy_max_audit.py:2596-2613`).
2. Execute `run_prompt_audit` across always-on files, duplicate global `GEMINI.md`/`AGENTS.md`, `.agents/rules/*.md` budgets, deduplicated `SKILL.md` catalogs + `file_names`, and MCP configs (`skills/max-agent/scripts/agy_max_audit.py:351-1003`).
3. Execute `run_output_audit` across package manifests, `Makefile` line continuations, negative-prose-filtered `AGENTS.md`/`GEMINI.md`, `.agents/hooks.json` (`Stop`/`PostToolUse`), and `.github/workflows/*.yml` (`skills/max-agent/scripts/agy_max_audit.py:1423-1668`).
4. Execute `run_session_autopsy` across `transcript.jsonl` + sibling `transcript_full.jsonl` files for monotonic sessions, large outputs, high-depth ping-pong swaps, and mid-session always-on edits (`skills/max-agent/scripts/agy_max_audit.py:1880-2379`).
5. Compute `compute_impact_estimate`, print `--json` or human summary, and return `1` if `--fail-on-warn` finds errors or warnings (`skills/max-agent/scripts/agy_max_audit.py:2382-2483`, `skills/max-agent/scripts/agy_max_audit.py:2645-2662`).

## If you change this

- **Hits:** [Audit CLI](../objects/engine/audit-cli.md), `tests/test_agy_max_audit.py` assertions, [Run Benchmark](run-benchmark.md) Suites 1 & 4, and `.github/workflows/ci.yml` self-audit step.
- **Does not hit:** Runtime `.agents/hooks.json` interception or `README.md` Alien Noir banners.

## Surfaces

| Surface | Role |
|---|---|
| Developer / Antigravity CLI | Runs diagnostics against local repos and `~/.gemini` |
| `.github/workflows/ci.yml` | Gates commits via `--fail-on-warn` |

## See

- Objects: [Audit CLI](../objects/engine/audit-cli.md), [Workspace Invariants](../objects/skill/workspace-invariants.md), [Hooks Contract](../objects/engine/hooks-contract.md), [Skill Package](../objects/skill/skill-package.md)
- Source: [agy_max_audit.py](../../skills/max-agent/scripts/agy_max_audit.py)
