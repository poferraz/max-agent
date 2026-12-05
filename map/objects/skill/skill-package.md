---
type: object
title: Skill Package
description: Antigravity max-agent SKILL.md entrypoint, references, assets, and scripts.
cluster: skill
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: b92fee8
entity: skills/max-agent/SKILL.md
---

# Skill Package (`skills/max-agent/`)

`skills/max-agent/` is the canonical Antigravity `max-agent` skill bundle (`SKILL.md`, 3 references, `assets/hooks.json`, and `scripts/agy_max_audit.py`), synced externally to `~/.gemini/skills/max-agent/`.

## Why this shape

Antigravity injects `name` + `description` into the Turn-1 customization catalog (`<4,000`-token budget), truncates preloaded skill bodies from the bottom at `24,000` bytes (`~5,000` tokens), and exposes bundled files via `file_names:` + `get_skill_resources`; keeping `SKILL.md` at `2,197` est. tokens with core workflows in lines `19-71` ensures single-read fidelity.

## Shape

- **Entrypoint:** `skills/max-agent/SKILL.md` (`78` lines, `8,809` bytes, `2,197` est. tokens) declares `name: max-agent`, `description:`, and `file_names:` across all 5 bundled files, explicitly complementing `burnrate` and `antigravity-optimizer`.
- **Workflows (`1-5`):** Cold-start audit, KV-prefix & `<120K`/`>150K` Orchestrator lock, output bloat & JSON-stdout hooks, warm `/compact`/`/clear`/`/rewind`/`/fork`, and failure triage + Enterprise governance.
- **References (`references/*.md`):** `cacheonomics-and-prefix-mechanics.md`, `prompt-and-mcp-audit-playbook.md`, and `team-and-enterprise-governance.md`.
- **External parity:** Workspace `skills/CONTEXT.md` stays outside `skills/max-agent/`; `save_skill` writes `~/.gemini/skills/max-agent/SKILL.md` (`8,596` bytes, stripping `file_names:` frontmatter) while keeping `assets/`, `references/`, and `scripts/` byte-identical.

Citations: `skills/max-agent/SKILL.md:1-10`, `skills/max-agent/SKILL.md:19-78`, `skills/max-agent/references/cacheonomics-and-prefix-mechanics.md:1-99`, `skills/max-agent/references/prompt-and-mcp-audit-playbook.md:1-117`, `skills/max-agent/references/team-and-enterprise-governance.md:1-83`, `skills/CONTEXT.md:13-16`

## Connected to

- **owns:** [Audit CLI](../engine/audit-cli.md), [Hooks Contract](../engine/hooks-contract.md) (`assets/hooks.json`), and 3 `references/*.md` playbooks
- **owned-by:** `skills/` development contract (`skills/CONTEXT.md`)
- **joins:** [Workspace Invariants](workspace-invariants.md) (`prompt-audit` checks skill size and `file_names:`), [Sync Skill](../../processes/sync-skill.md)
- **looks-like-but-is-not:** `~/.gemini/skills/max-agent/` (external global install) or `.agents/skills/max-agent/` (optional workspace copy)

## If you change this

- **Hits:** `agy_max_audit.py prompt-audit` (`SKILL_TRUNCATION_RISK`, `SKILL_MISSING_RESOURCE`, `SKILL_DESCRIPTIONS_BUDGET_EXCEEDED`), `~/.gemini/skills/max-agent/` (drifts until re-synced), and [Benchmark Harness](../engine/benchmark-harness.md) Suite 4 dogfood metrics.
- **Does not hit:** Active conversation KV cache when editing only `SKILL.md` body lines (`name`/`description` alone sit in Turn-1 prefix), or `.agents/hooks.json` unless `assets/hooks.json` changes.

## Surfaces

| Surface | Role |
|---|---|
| Antigravity runtime (`lookup_skill`, `get_skill_resources`) | Loads `SKILL.md` and bundled resources on demand |
| `~/.gemini/skills/max-agent/` (global install) | External copy updated via `save_skill` or `cp -R` |
| `README.md` install snippets | Documents copying `skills/max-agent` globally or locally |

## See

- Source: [SKILL.md](../../../skills/max-agent/SKILL.md)
- Contract: [skills/CONTEXT.md](../../../skills/CONTEXT.md)
