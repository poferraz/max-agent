---
type: process
title: Run Audit
description: Audit cold-start bloat, noisy runners, transcripts, routing leaks, and hooks/plugin safety.
status: verified
verified_date: 2026-12-05
verified_commit: 9de2d34
consumes: [../objects/engine/audit-cli.md, ../objects/skill/workspace-invariants.md, ../objects/engine/hooks-contract.md, ../objects/skill/skill-package.md, ../objects/plugin/plugin-manifest.md, ../objects/plugin/session-fence.md, ../objects/plugin/flash-subagents.md, ../objects/plugin/guardrail-rules.md]
produces: []
---

# run-audit

Audits a workspace, plugin manifest/rules/agents, global `~/.gemini` setup, and session `transcript.jsonl` logs for cold-start bloat, noisy commands, KV-cache leaks, Burnrate routing waste, and hooks/plugin safety gaps.

## Input → Movement → Output

Inputs are `--workspace` files (`AGENTS.md`, `GEMINI.md`, `plugin.json`, `hooks.json`, `agents/*.md`, `rules/*.md`, `.agents/`, manifests, workflows), `--gemini-home` globals, `--transcripts` JSONL logs, and optional pre-flight `--prompt` / `--model` flags. `agy_max_audit.py` runs `prompt-audit`, `output-audit`, `session-autopsy`, `route-audit`, and `safety-audit` deterministically in Python 3.12 stdlib, aggregating `impact_estimate` (`cold_start`, `noisy_runner`, `autopsy`, `route_reclaimable_tokens`). Output is a human summary or `--json` payload, returning exit code `1` under `--fail-on-warn` whenever findings exist.

## Why this shape

Separating read-only v3 diagnosis from automatic file mutation prevents mid-session `AGENTS.md`/`GEMINI.md` edits that wipe Turn `N+1` KV caches and lets CI, `@quota-auditor`, and interactive agents share identical rule semantics.

## Steps

1. Parse subcommand (`all` default, `prompt-audit`, `output-audit`, `session-autopsy`, `route-audit`, `safety-audit`) plus `--workspace`, `--gemini-home`, `--transcripts`, `--prompt`, and `--model` (`skills/max-agent/scripts/agy_max_audit.py:4082-4144`, `skills/max-agent/scripts/agy_max_audit.py:4223-4269`).
2. Execute `run_prompt_audit` across always-on files (deduplicating symlinked targets), duplicate global `GEMINI.md`/`AGENTS.md`, `.agents/rules/*.md` and plugin `rules/*.md` (when `plugin.json` exists, skipping `CONTEXT.md`/`_index.md`), `agents/*.md` frontmatter (`_discover_agents`), deduplicated `SKILL.md` catalogs + `file_names`, and MCP configs (`skills/max-agent/scripts/agy_max_audit.py:544-1352`).
3. Execute `run_output_audit` across manifests (with `TOMLDecodeError`/`JSONDecodeError` early guards), `Makefile` line continuations, negative-prose-filtered `AGENTS.md`/`GEMINI.md` (`NEGATIVE_PROSE_HEADING_RE`), `.agents/hooks.json` / root `hooks.json`, and `.github/workflows/*.yml|*.yaml` with shell `;`/`sh -c` segmentation (`skills/max-agent/scripts/agy_max_audit.py:1355-2136`).
4. Execute `run_session_autopsy` across `transcript.jsonl` + `transcript_full.jsonl` (`skills/max-agent/scripts/agy_max_audit.py:2348-2847`), `run_route_audit` across `--prompt`/`--model` pre-flight (`session_fence.py`), `agents/*.md`, and transcripts (`skills/max-agent/scripts/agy_max_audit.py:2914-3407`), and `run_safety_audit` across 3-way `hooks.json`, `plugin.json` (path-type checks), `.agents/settings.json`, and workflows (`skills/max-agent/scripts/agy_max_audit.py:3410-3946`).
5. Compute `compute_impact_estimate`, print `--json` or `format_human_report`, and return `1` if `--fail-on-warn` finds errors or warnings (`skills/max-agent/scripts/agy_max_audit.py:3949-4079`, `skills/max-agent/scripts/agy_max_audit.py:4147-4220`, `skills/max-agent/scripts/agy_max_audit.py:4270-4307`).

## If you change this

- **Hits:** [Audit CLI](../objects/engine/audit-cli.md), `tests/test_agy_max_audit.py` assertions (`69` tests), [Run Benchmark](run-benchmark.md) Suites 1, 2, 6 & 7, and `.github/workflows/ci.yml` self-audit step.
- **Does not hit:** Runtime `.agents/hooks.json` interception or `README.md` Alien Noir banners.

## Surfaces

| Surface | Role |
|---|---|
| Developer / Antigravity CLI / `@quota-auditor` | Runs diagnostics against local repos and `~/.gemini` |
| `.github/workflows/ci.yml` | Gates commits via `--fail-on-warn` |

## See

- Objects: [Audit CLI](../objects/engine/audit-cli.md), [Workspace Invariants](../objects/skill/workspace-invariants.md), [Hooks Contract](../objects/engine/hooks-contract.md), [Skill Package](../objects/skill/skill-package.md), [Plugin Manifest](../objects/plugin/plugin-manifest.md), [Session Fence](../objects/plugin/session-fence.md), [Flash Subagents](../objects/plugin/flash-subagents.md), [Guardrail Rules](../objects/plugin/guardrail-rules.md)
- Source: [agy_max_audit.py](../../skills/max-agent/scripts/agy_max_audit.py)
