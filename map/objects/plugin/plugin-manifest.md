---
type: object
title: Plugin Manifest
description: Root v3.2.0 Antigravity plugin.json binding skills, Flash agents, rules, and hooks.
cluster: plugin
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: 3a865e8
entity: plugin.json
---

# Plugin Manifest (`plugin.json`)

`plugin.json` is the root Antigravity v3.2.0 plugin manifest registering `skills/`, `agents/`, `rules/`, and `hooks.json` across the unified `max-agent`, `burnrate`, and `antigravity-optimizer` pillars.

## Why this shape

Publishing one canonical manifest eliminates installing three separate repos or duplicating hooks, while enabling `agy_max_audit.py` to discover plugin `rules/*.md` and validate manifest paths deterministically without external schema loaders.

## Shape

- **Identity & metadata (`1-6`, `17-37`):** Declares `"$schema": "https://antigravity.google/schemas/v1/plugin.json"`, `"name": "max-agent"`, `"displayName": "Max-Agent"`, `"version": "3.2.0"`, zero-emoji unified description, `"author"` `poferraz`, `"license": "MIT"`, `5` `suggestedPrompts`, and `10` `keywords`.
- **Mounted bundles (`7-10`):** Points `"skills": "skills/"`, `"agents": "agents/"`, `"rules": "rules/"`, and `"hooks": "hooks.json"`.
- **Audit hooks (`prompt-audit`, `safety-audit`, Suite 4):** Presence of `plugin.json` activates `rules/*.md` and manifest `agents` discovery (`_audit/common.py`, `_audit/prompt_output.py`) and triggers `PLUGIN_SCHEMA_INVALID` validation (`name`, `version`, `description`, existing relative paths with exact dir/file/md type enforcement in `_audit/safety_impact.py`, mirrored in `run_suite_4_contracts`).

Citations: `plugin.json:1-37`, `skills/max-agent/scripts/_audit/common.py:532-605`, `skills/max-agent/scripts/_audit/prompt_output.py:190-262`, `skills/max-agent/scripts/_audit/safety_impact.py:530-615`, `benchmarks/run_max_agent_benchmark.py:2687-2722`

## Connected to

- **owns:** root `"skills"` / `"agents"` / `"rules"` / `"hooks"` mount table (`plugin.json:7-10`)
- **owned-by:** repository root (`poferraz/max-agent`)
- **joins:** [Hooks Contract](../engine/hooks-contract.md), [Flash Subagents](flash-subagents.md), [Guardrail Rules](guardrail-rules.md), [Skill Package](../skill/skill-package.md), [Burnrate Skill](../skill/burnrate-skill.md), [Optimizer Skill](../skill/optimizer-skill.md), [Audit CLI](../engine/audit-cli.md)
- **looks-like-but-is-not:** `.agents/settings.json` (workspace settings/MCP config rather than distributable plugin manifest)

## If you change this

- **Hits:** `agy_max_audit.py safety-audit` (`PLUGIN_SCHEMA_INVALID` if required keys or path types break), `agy_max_audit.py prompt-audit` (`rules/*.md` & `agents/*.md` discovery), [Benchmark Harness](../engine/benchmark-harness.md) Suite 4, [Flash Subagents](flash-subagents.md), [Guardrail Rules](guardrail-rules.md), and Antigravity plugin installers.
- **Does not hit:** `tests/test_session_fence.py` unit logic or `benchmarks/results/latest.json`.

## Surfaces

| Surface | Role |
|---|---|
| Antigravity plugin loader | Mounts `skills/`, `agents/`, `rules/`, and `hooks.json` |
| `agy_max_audit.py` (`prompt-audit`, `safety-audit`) | Validates required fields/paths and enables plugin `rules/*.md` discovery |
| `agents/CONTEXT.md` & `rules/CONTEXT.md` | Reference `plugin.json` as L2 source of truth |

## See

- Source: [plugin.json](../../../plugin.json)
- Contracts: [agents/CONTEXT.md](../../../agents/CONTEXT.md), [rules/CONTEXT.md](../../../rules/CONTEXT.md)
