---
type: object
title: Burnrate Skill
description: Antigravity model, thinking effort, /run-workflow vs /swarm 15x Gate, and quota audit skill.
cluster: skill
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
entity: skills/burnrate/SKILL.md
---

# Burnrate Skill (`skills/burnrate/`)

`skills/burnrate/` is the Antigravity model, thinking-effort (`low`–`xhigh`), and execution-mode router pairing the Two-Tier App Fence with 10-task quota auditing.

## Why this shape

Separating model/effort multipliers and the `/swarm` **15x Gate** out of `max-agent` keeps `SKILL.md` at `1,977` est. tokens (`63` lines, `7,952` bytes, `76` catalog description tokens) well below `24,000`-byte bottom-truncation while preserving single-home facts with zero Node/`.mjs` assumptions.

## Shape

- **Entrypoint (`1-8`, `15-57`):** Declares `name: burnrate`, `3` `file_names:` (`references/*.md`), Quick Decision Tree (`Hydrogen`/`low` `1x`, `medium` `2.5x`, `high` `5x`, `xhigh` `8.6x`, `<120K` `Orchestrator (Neon)` `~24%` savings, `/run-workflow` `flash`/`flash_lite`, `/boost`, `/swarm`, `/teamwork`), **15x Gate** (`3–4+` independent slices, explicit call budgets), Two-Tier Fence (`session_fence.py` + `flash` subagents), and 10-task quota audit (`9` tags).
- **References (`references/*.md`):** `model-and-mode-matrix.md` (`1-83`), `cli-and-context-hygiene.md` (`1-56`), and `quota-audit-rubric.md` (`1-66`).
- **Two-Tier Fence (`39-42`, `52`):** Tier 1 delegates to `@repo-scout`, `@diff-reviewer`, and `@quota-auditor` (`flash`); Tier 2 relies on `skills/max-agent/scripts/session_fence.py` (`BURNRATE_DISABLE_HOOK=1` / `MAX_AGENT_DISABLE_HOOK=1`).

Citations: `skills/burnrate/SKILL.md:1-8`, `skills/burnrate/SKILL.md:15-63`, `skills/burnrate/references/model-and-mode-matrix.md:1-83`, `skills/burnrate/references/cli-and-context-hygiene.md:1-56`, `skills/burnrate/references/quota-audit-rubric.md:1-66`

## Connected to

- **owns:** `skills/burnrate/SKILL.md` and `3` `references/*.md` routing/rubric playbooks
- **owned-by:** `skills/` contract (`skills/CONTEXT.md`) and [Plugin Manifest](../plugin/plugin-manifest.md)
- **joins:** [Session Fence](../plugin/session-fence.md), [Flash Subagents](../plugin/flash-subagents.md), [Guardrail Rules](../plugin/guardrail-rules.md) (`quota-guardrails.md`), [Skill Package](skill-package.md), [Optimizer Skill](optimizer-skill.md), [Audit CLI](../engine/audit-cli.md) (`route-audit`)
- **looks-like-but-is-not:** `skills/max-agent/` (KV-cache prefix math, `agy_max_audit.py` CLI, and `assets/hooks.json`) or `~/.gemini/skills/burnrate/` (external global install)

## If you change this

- **Hits:** `agy_max_audit.py prompt-audit` (`SKILL_TRUNCATION_RISK`, `SKILL_MISSING_RESOURCE`, `SKILL_DESCRIPTIONS_BUDGET_EXCEEDED`), [Guardrail Rules](../plugin/guardrail-rules.md) (`quota-guardrails.md`), [Flash Subagents](../plugin/flash-subagents.md) (`quota-auditor.md`), and `~/.gemini/skills/burnrate/`.
- **Does not hit:** `.agents/hooks.json` runtime gates or `tests/test_session_fence.py` Python implementation unless fence rules diverge.

## Surfaces

| Surface | Role |
|---|---|
| Antigravity runtime (`lookup_skill`, `get_skill_resources`) | Loads `burnrate` `SKILL.md` and 3 bundled references |
| `agents/quota-auditor.md` | Loads `skills/burnrate` alongside `skills/max-agent` |
| `~/.gemini/skills/burnrate/` (global install) | External copy synced via `save_skill` or `cp -R` |

## See

- Source: [SKILL.md](../../../skills/burnrate/SKILL.md)
- Matrix: [model-and-mode-matrix.md](../../../skills/burnrate/references/model-and-mode-matrix.md)
