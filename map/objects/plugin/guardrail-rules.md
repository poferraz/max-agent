---
type: object
title: Guardrail Rules
description: Three scoped model_decision plugin rules enforcing quota routing, reversibility safety, and provenance/hygiene.
cluster: plugin
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: aa1c56b
entity: rules/quota-guardrails.md
---

# Guardrail Rules (`rules/*.md`)

`rules/quota-guardrails.md`, `rules/reversibility-guardrails.md`, and `rules/provenance-and-hygiene-guardrails.md` encode concise `trigger: model_decision` plugin rules enforcing quota routing fences, Reversibility Test boundaries, and evidence provenance/hygiene without bloating Turn-1 always-on context.

## Why this shape

Using `trigger: model_decision` keeps all three files out of the `480`-token `always_on` cold-start budget while keeping each file under `600` est. tokens, zero shouting directives, and well inside Antigravity's `24 KB` / `20,000`-token rules ceiling.

## Shape

- **`rules/quota-guardrails.md` (`1-9`):** Encodes the Two-Tier Routing Fence (`@repo-scout`/`@diff-reviewer`/`@quota-auditor`), `high` (`5x`) vs `xhigh` (`8.6x`) effort gate, `<120K`/`>150K` `Orchestrator (Neon)` lock, `/run-workflow` preference, the **15x Gate**, and `Files, not telephone` + quiet test runners.
- **`rules/reversibility-guardrails.md` (`1-8`):** Encodes the Reversibility Test and `Deny > Ask > Allow` rules, local Terminal sandbox vs Remote `Turbo` hardening, the 4-event JSON-stdout `.agents/hooks.json` contract, and PR CI + `0 / 1 / 2` risk-tiered review.
- **`rules/provenance-and-hygiene-guardrails.md` (`1-12`):** Encodes zero unverified `E0` evidence tiers (`sources/registry.json` when present), anti-slop prose restraint, local-path/UUID/secret hygiene, and pre-commit verification.
- **Audit & Suite 4 discovery (`skills/max-agent/scripts/_audit/prompt_output.py:190-262`):** When `plugin.json` exists, `run_prompt_audit` scans `rules/*.md` alongside `.agents/rules/*.md` while skipping `CONTEXT.md` and `_index.md` (`tests/test_agy_max_audit.py:1133-1172`), mirrored by `run_suite_4_contracts`.

Citations: `rules/quota-guardrails.md:1-9`, `rules/reversibility-guardrails.md:1-8`, `rules/provenance-and-hygiene-guardrails.md:1-12`, `rules/CONTEXT.md:1-20`, `skills/max-agent/scripts/_audit/prompt_output.py:190-262`, `tests/test_agy_max_audit.py:1133-1172`

## Connected to

- **owns:** `quota-guardrails.md`, `reversibility-guardrails.md`, `provenance-and-hygiene-guardrails.md`, and [rules/CONTEXT.md](../../../rules/CONTEXT.md)
- **owned-by:** [Plugin Manifest](plugin-manifest.md) (`"rules": "rules/"`)
- **joins:** [Burnrate Skill](../skill/burnrate-skill.md), [Optimizer Skill](../skill/optimizer-skill.md), [Skill Package](../skill/skill-package.md), [Hooks Contract](../engine/hooks-contract.md), [Audit CLI](../engine/audit-cli.md), [Source Registry](../docs/source-registry.md)
- **looks-like-but-is-not:** `.agents/rules/*.md` (repo-local workspace rules directory; `rules/` is the distributable plugin directory mounted by `plugin.json`)

## If you change this

- **Hits:** `agy_max_audit.py prompt-audit` (`RULE_FILE_BYTE_CAP_EXCEEDED`, `RULES_BUDGET_EXCEEDED`, or `ALWAYS_ON_FILE_BLOAT` / `ALWAYS_ON_COMBINED_BLOAT` if changed to `trigger: always_on`), [Benchmark Harness](../engine/benchmark-harness.md) Suite 4, plus `rules/CONTEXT.md` `< 600` est. token rule.
- **Does not hit:** `hooks.json` runtime execution or `tests/test_session_fence.py`.

## Surfaces

| Surface | Role |
|---|---|
| Antigravity `model_decision` loader | Loads matching rule file dynamically when task context fits `description` |
| `agy_max_audit.py prompt-audit` | Audits trigger mode, byte cap (`24 KB`), and `20,000`-token aggregate budget |
| `rules/CONTEXT.md` | Enforces `< 600` est. tokens and single-home alignment across the 3 skills |

## See

- Quota rule: [quota-guardrails.md](../../../rules/quota-guardrails.md)
- Reversibility rule: [reversibility-guardrails.md](../../../rules/reversibility-guardrails.md)
- Provenance rule: [provenance-and-hygiene-guardrails.md](../../../rules/provenance-and-hygiene-guardrails.md)
- Contract: [rules/CONTEXT.md](../../../rules/CONTEXT.md)
