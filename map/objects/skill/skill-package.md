---
type: object
title: Skill Package
description: Antigravity max-agent SKILL.md entrypoint, references, hooks asset, and Python CLI scripts.
cluster: skill
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
entity: skills/max-agent/SKILL.md
---

# Skill Package (`skills/max-agent/`)

`skills/max-agent/` is the canonical Antigravity `max-agent` skill bundle (`SKILL.md`, 3 references, `assets/hooks.json`, `scripts/agy_max_audit.py`, and `scripts/session_fence.py`), synced externally to `~/.gemini/skills/max-agent/`.

## Why this shape

Antigravity injects `name` + `description` into the Turn-1 customization catalog (`<4,000`-token budget across all unique skills), truncates preloaded skill bodies from the bottom at `24,000` bytes (`~5,000` tokens), and exposes bundled files via `file_names:` + `get_skill_resources`; keeping `SKILL.md` well under `2,500` est. tokens with core workflows in lines `27-78` ensures single-read fidelity.

## Shape

- **Entrypoint (`1-18`, `19`):** `skills/max-agent/SKILL.md` (`86` lines) declares `name: max-agent`, `description:`, and `13` `file_names:` (`scripts/agy_max_audit.py`, `scripts/session_fence.py`, `scripts/_audit/*.py`, `assets/hooks.json`, and 3 `references/*.md`), linking companions `burnrate` and `antigravity-optimizer`.
- **Workflows (`27-78`):** Deterministic v3 cold-start/route/safety audits (`all`, `prompt-audit`, `output-audit`, `route-audit`, `safety-audit`, `cost-trend`, `fix`), KV-prefix & `<120K`/`>150K` Orchestrator lock, output bloat & 4-event JSON hooks (`SessionStart` + `PreToolUse[0..1]` + `PostToolUse` prefix-wipe guard + `Stop`), warm `/compact`/`/clear`/`/rewind`/`/fork`, and failure triage + Enterprise governance.
- **References (`references/*.md`):** `cacheonomics-and-prefix-mechanics.md` (`1-96`), `prompt-and-mcp-audit-playbook.md` (`1-118`), and `team-and-enterprise-governance.md` (`1-84`).
- **External parity:** Workspace `skills/CONTEXT.md` stays strictly outside all 3 skill subdirs; `save_skill` writes `~/.gemini/skills/max-agent/SKILL.md` (stripping `file_names:` frontmatter) while keeping `assets/`, `references/`, and `scripts/` byte-identical.

Citations: `skills/max-agent/SKILL.md:1-18`, `skills/max-agent/SKILL.md:19-86`, `skills/max-agent/references/cacheonomics-and-prefix-mechanics.md:1-96`, `skills/max-agent/references/prompt-and-mcp-audit-playbook.md:1-118`, `skills/max-agent/references/team-and-enterprise-governance.md:1-84`, `skills/CONTEXT.md:11-15`

## Connected to

- **owns:** [Audit CLI](../engine/audit-cli.md), [Session Fence](../plugin/session-fence.md), [Hooks Contract](../engine/hooks-contract.md) (`assets/hooks.json`), and `3` `references/*.md` playbooks
- **owned-by:** `skills/` development contract (`skills/CONTEXT.md`) and [Plugin Manifest](../plugin/plugin-manifest.md)
- **joins:** [Burnrate Skill](burnrate-skill.md), [Optimizer Skill](optimizer-skill.md), [Workspace Invariants](workspace-invariants.md), [Sync Skill](../../processes/sync-skill.md)
- **looks-like-but-is-not:** `~/.gemini/skills/max-agent/` (external global install) or `.agents/skills/max-agent/` (optional workspace copy)

## If you change this

- **Hits:** `agy_max_audit.py prompt-audit` (`SKILL_TRUNCATION_RISK`, `SKILL_MISSING_RESOURCE`, `SKILL_DESCRIPTIONS_BUDGET_EXCEEDED`), `~/.gemini/skills/max-agent/` (drifts until re-synced), and [Benchmark Harness](../engine/benchmark-harness.md) Suite 4 skill contracts & Suite 7 dogfood metrics.
- **Does not hit:** Active conversation KV cache when editing only `SKILL.md` body lines (`name`/`description` alone sit in Turn-1 prefix), or `.agents/hooks.json` / `hooks.json` unless `assets/hooks.json` changes.

## Surfaces

| Surface | Role |
|---|---|
| Antigravity runtime (`lookup_skill`, `get_skill_resources`) | Loads `SKILL.md` and 13 bundled resources on demand |
| `~/.gemini/skills/max-agent/` (global install) | External copy updated via `save_skill` or `cp -R` |
| `agents/quota-auditor.md` & `README.md` | References `skills/max-agent` scripts and install paths |

## See

- Source: [SKILL.md](../../../skills/max-agent/SKILL.md)
- CLI: [agy_max_audit.py](../../../skills/max-agent/scripts/agy_max_audit.py)
