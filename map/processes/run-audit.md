---
type: process
title: Run Audit
description: Audit cold-start bloat, noisy runners, transcripts, routing leaks, and hooks/plugin safety.
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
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

1. Parse subcommand (`all` default, `prompt-audit`, `output-audit`, `session-autopsy`, `cost-trend`, `route-audit`, `safety-audit`, `init`, `fix`) plus `--workspace`, `--gemini-home`, `--isolated`, `--transcripts`, `--prompt`, `--model`, `--verify-hooks-behavior`, `--json`, `--sarif`, `--fix`, `--dry-run`, `--apply`, and `--fail-on-warn` (`skills/max-agent/scripts/agy_max_audit.py:82-236`, `skills/max-agent/scripts/_audit/autofix.py:1-1165`).
2. Execute `run_prompt_audit` across always-on files (deduplicating symlinked targets), duplicate global `GEMINI.md`/`AGENTS.md`, `.agents/rules/*.md` and plugin `rules/*.md` (when `plugin.json` exists, skipping `CONTEXT.md`/`_index.md`), `agents/*.md` frontmatter (`_discover_agents`), deduplicated `SKILL.md` catalogs + `file_names`, and MCP configs (`skills/max-agent/scripts/_audit/prompt_output.py:35-813`, `skills/max-agent/scripts/_audit/common.py:573-644`).
3. Execute `run_output_audit` across manifests + monorepo subpackages (with `TOMLDecodeError`/`JSONDecodeError` guards and dot-dir pruning), `Makefile` line continuations, negative-prose-filtered `AGENTS.md`/`GEMINI.md` (`NEGATIVE_PROSE_HEADING_RE`), `.agents/hooks.json` / root `hooks.json`, and `.github/workflows/*.yml|*.yaml` with shared `shell_lex.py` segmentation (`skills/max-agent/scripts/_audit/shell_lex.py:1-2021`, `skills/max-agent/scripts/_audit/prompt_output.py:1027-2488`).
4. Execute `run_session_autopsy` and `run_route_audit` (unified in single-pass `run_session_autopsy_and_route` for `all` runs) across cached `transcript.jsonl` + `transcript_full.jsonl` (`skills/max-agent/scripts/_audit/common.py:683-800`, `skills/max-agent/scripts/_audit/session_route.py:241-1185`), `--prompt`/`--model` pre-flight (`session_fence.py`), `agents/*.md`, and transcripts (`skills/max-agent/scripts/_audit/session_route.py:1375-1634`), plus `run_safety_audit` across 3-way `hooks.json` (with bounded `zlib+base64` decompression `<= 2,000,000` B), live hook probes (`< 32,767` B direct `execve`), `plugin.json`, `.agents/settings.json`, and workflows (`skills/max-agent/scripts/_audit/safety_impact.py:164-843`).
5. Compute `E3-model` heuristic `compute_impact_estimate` (`skills/max-agent/scripts/_audit/safety_impact.py:844-1017`), print `--json`, `--sarif`, or `format_human_report` (`skills/max-agent/scripts/agy_max_audit.py:239-408`), and return `2` on nonexistent `--workspace` or `1` when `errors > 0` or `--fail-on-warn` finds warnings (`skills/max-agent/scripts/agy_max_audit.py:589-669`).

## If you change this

- **Hits:** [Audit CLI](../objects/engine/audit-cli.md), `tests/test_agy_max_audit.py` (`83` tests) + `tests/test_r2_remediation.py` (`12` tests) + `tests/test_r4_remediation.py` (`12` tests) + `tests/test_r1_remediation.py` (`11` tests) + `tests/test_r3_remediation.py` (`11` tests) + `tests/test_autofix.py` (`6` tests) + `tests/test_shell_lex_parity.py` (`6` tests), [Run Benchmark](run-benchmark.md) Suites 1, 2, 6 & 7, and `.github/workflows/ci.yml` self-audit step.
- **Does not hit:** Runtime `.agents/hooks.json` interception or `README.md` SVG figures.

## Surfaces

| Surface | Role |
|---|---|
| Developer / Antigravity CLI / `@quota-auditor` | Runs diagnostics against local repos and `~/.gemini` |
| `.github/workflows/ci.yml` | Gates commits via `--fail-on-warn` |

## See

- Objects: [Audit CLI](../objects/engine/audit-cli.md), [Workspace Invariants](../objects/skill/workspace-invariants.md), [Hooks Contract](../objects/engine/hooks-contract.md), [Skill Package](../objects/skill/skill-package.md), [Plugin Manifest](../objects/plugin/plugin-manifest.md), [Session Fence](../objects/plugin/session-fence.md), [Flash Subagents](../objects/plugin/flash-subagents.md), [Guardrail Rules](../objects/plugin/guardrail-rules.md)
- Source: [agy_max_audit.py](../../skills/max-agent/scripts/agy_max_audit.py)
