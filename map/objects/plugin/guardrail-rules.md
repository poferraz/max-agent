---
type: object
title: Guardrail Rules
description: Scoped model_decision plugin rules enforcing quota routing and reversibility safety.
cluster: plugin
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: 9de2d34
entity: rules/quota-guardrails.md
---

# Guardrail Rules (`rules/*.md`)

`rules/quota-guardrails.md` and `rules/reversibility-guardrails.md` encode concise `trigger: model_decision` plugin rules enforcing quota routing fences and Reversibility Test boundaries without bloating Turn-1 always-on context.

## Why this shape

Using `trigger: model_decision` keeps both files out of the `1,000`-token `always_on` cold-start budget while keeping each file well under `600` est. tokens (`562` and `529`), zero shouting directives, and well inside Antigravity's `24 KB` / `20,000`-token rules ceiling.

## Shape

- **`rules/quota-guardrails.md` (`1-9`, `562` est. tokens):** Encodes the Two-Tier Routing Fence (`@repo-scout`/`@diff-reviewer`/`@quota-auditor`), `high` (`5x`) vs `xhigh` (`8.6x`) effort gate, `<120K`/`>150K` `Orchestrator (Neon)` lock, `/run-workflow` preference, the **15x Gate**, and `Files, not telephone` + quiet test runners.
- **`rules/reversibility-guardrails.md` (`1-8`, `529` est. tokens):** Encodes the Reversibility Test and `Deny > Ask > Allow` rules, local Terminal sandbox vs Remote `Turbo` hardening, the 4-event JSON-stdout `.agents/hooks.json` contract, and PR CI + `0 / 1 / 2` risk-tiered review.
- **Audit & Suite 4 discovery (`skills/max-agent/scripts/_audit/prompt_output.py:190-262`):** When `plugin.json` exists, `run_prompt_audit` scans `rules/*.md` alongside `.agents/rules/*.md` while skipping `CONTEXT.md` and `_index.md` (`tests/test_agy_max_audit.py:1133-1172`), mirrored by `run_suite_4_contracts` (`benchmarks/run_max_agent_benchmark.py:2796-2820`).

Citations: `rules/quota-guardrails.md:1-9`, `rules/reversibility-guardrails.md:1-8`, `rules/CONTEXT.md:1-20`, `skills/max-agent/scripts/_audit/prompt_output.py:190-262`, `tests/test_agy_max_audit.py:1133-1172`, `benchmarks/run_max_agent_benchmark.py:2796-2820`

## Connected to

- **owns:** `quota-guardrails.md`, `reversibility-guardrails.md`, and [rules/CONTEXT.md](../../../rules/CONTEXT.md)
- **owned-by:** [Plugin Manifest](plugin-manifest.md) (`"rules": "rules/"`)
- **joins:** [Burnrate Skill](../skill/burnrate-skill.md), [Optimizer Skill](../skill/optimizer-skill.md), [Skill Package](../skill/skill-package.md), [Hooks Contract](../engine/hooks-contract.md), [Audit CLI](../engine/audit-cli.md)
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
- Contract: [rules/CONTEXT.md](../../../rules/CONTEXT.md)
