---
type: object
title: Optimizer Skill
description: Antigravity Auto/Sandbox permissions, Reversibility Deny rules, 4-event hooks, and CI scaling skill.
cluster: skill
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
entity: skills/antigravity-optimizer/SKILL.md
---

# Optimizer Skill (`skills/antigravity-optimizer/`)

`skills/antigravity-optimizer/` is the Antigravity workflow-modernization skill covering `Auto`/Terminal sandbox permissions, the Reversibility Test, 4-event JSON-stdout `.agents/hooks.json` loops, and risk-tiered `agy -p` CI review.

## Why this shape

Grouping permissions, sandbox isolation, and `0 / 1 / 2` PR review into a dedicated `1,781`-est.-token (`70` lines, `7,139` bytes, `83` description tokens) bundle keeps security/CI guidance single-home without bloating `AGENTS.md` or exceeding `SKILL.md` truncation thresholds.

## Shape

- **Entrypoint (`1-8`, `15-70`):** Declares `name: antigravity-optimizer`, `3` `file_names:` (`references/*.md`), Friction Triage (`15-21`), `Auto` permissions & rule demotion (`23-28`), Reversibility Test & `Deny > Ask > Allow` + Terminal sandbox vs Remote `Turbo` (`30-43`), 4-event JSON-stdout hooks (`45-54`), headless `agy -p` CI & `0 / 1 / 2` review (`56-62`), and Gotchas (`64-70`: zero exit-code `2`, zero `PreInvocation` `metadata.user_markdown`).
- **References (`references/*.md`):** `permissions-and-reversibility.md` (`1-70`), `hooks-and-verification-loops.md` (`1-49`), and `ci-and-multi-agent-scaling.md` (`1-49`).
- **Canonical hook handoff (`54`):** Directs deployment of `skills/max-agent/assets/hooks.json` to `.agents/hooks.json` without duplicating JSON hook templates inside `skills/antigravity-optimizer/`.

Citations: `skills/antigravity-optimizer/SKILL.md:1-8`, `skills/antigravity-optimizer/SKILL.md:15-70`, `skills/antigravity-optimizer/references/permissions-and-reversibility.md:1-70`, `skills/antigravity-optimizer/references/hooks-and-verification-loops.md:1-49`, `skills/antigravity-optimizer/references/ci-and-multi-agent-scaling.md:1-49`

## Connected to

- **owns:** `skills/antigravity-optimizer/SKILL.md` and `3` `references/*.md` playbooks
- **owned-by:** `skills/` contract (`skills/CONTEXT.md`) and [Plugin Manifest](../plugin/plugin-manifest.md)
- **joins:** [Hooks Contract](../engine/hooks-contract.md), [Guardrail Rules](../plugin/guardrail-rules.md) (`reversibility-guardrails.md`), [Audit CLI](../engine/audit-cli.md) (`safety-audit`), [Skill Package](skill-package.md), [Burnrate Skill](burnrate-skill.md)
- **looks-like-but-is-not:** `skills/max-agent/assets/hooks.json` (canonical executable hooks JSON) or `~/.gemini/skills/antigravity-optimizer/` (external global install)

## If you change this

- **Hits:** `agy_max_audit.py prompt-audit` (`SKILL_TRUNCATION_RISK`, `SKILL_MISSING_RESOURCE`, `SKILL_DESCRIPTIONS_BUDGET_EXCEEDED`), [Guardrail Rules](../plugin/guardrail-rules.md) (`reversibility-guardrails.md`), [Hooks Contract](../engine/hooks-contract.md) guidance alignment, and `~/.gemini/skills/antigravity-optimizer/`.
- **Does not hit:** `tests/test_agy_max_audit.py` subprocess behavior or `benchmarks/results/latest.json`.

## Surfaces

| Surface | Role |
|---|---|
| Antigravity runtime (`lookup_skill`, `get_skill_resources`) | Loads `antigravity-optimizer` `SKILL.md` and 3 references |
| `~/.gemini/skills/antigravity-optimizer/` (global install) | External copy synced via `save_skill` or `cp -R` |
| Workspace maintainers | Configures `Auto`, `Deny` rules, Remote `Turbo`, and `.agents/hooks.json` |

## See

- Source: [SKILL.md](../../../skills/antigravity-optimizer/SKILL.md)
- Reversibility guide: [permissions-and-reversibility.md](../../../skills/antigravity-optimizer/references/permissions-and-reversibility.md)
