---
type: object
title: Flash Subagents
description: Read-only Flash agent definitions (@repo-scout, @diff-reviewer, @quota-auditor) keeping Neon context clean.
cluster: plugin
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: 9de2d34
entity: agents/repo-scout.md
---

# Flash Subagents (`agents/*.md`)

`agents/repo-scout.md`, `agents/diff-reviewer.md`, and `agents/quota-auditor.md` define Tier-1 read-only subagents pinned to `model: flash` so broad discovery, diff review, and quota audits never pollute frontier Neon context.

## Why this shape

Frontier sessions suffer Context Rot when absorbing raw search dumps and self-reviewing long threads; isolating reads onto `flash` with `inheritMcp: false` and `Files, not telephone` output contracts preserves parent KV prefixes at a fraction of frontier cost.

## Shape

- **`agents/repo-scout.md` (`1-33`):** `model: flash`, `commandExecutionPolicy: off`, tools `[view_file, grep_search, find_by_name, list_dir, send_message]`, `inheritMcp: false`; start-wide-then-narrow search capped under `40` lines (`file:line` pointers).
- **`agents/diff-reviewer.md` (`1-31`):** `model: flash`, `commandExecutionPolicy: sandbox`, read-only git inspection via `run_command` + `view_file`/`grep_search`/`find_by_name`; inspects test diffs first and outputs `Blocker`/`High`/`Medium` findings (`file:line`) or `LGTM`.
- **`agents/quota-auditor.md` (`1-30`):** `model: flash`, `commandExecutionPolicy: sandbox`, loads `skills/burnrate` and `skills/max-agent` (`18-20`), pairs the `9` burnrate tags with read-only `agy_max_audit.py` CLI subcommands.
- **Audit & Suite 4 enforcement:** `agy_max_audit.py` inspects `agents/*.md` in `prompt-audit` (`_discover_agents` in `_audit/common.py`) and flags frontier models or file-write tools (`write_file`, `edit_file`, `replace_file_content`, `multi_replace_file_content`) via `AGENT_SUBAGENT_MODEL_BLOAT` in `route-audit` (`_audit/session_route.py`), mirrored in `run_suite_4_contracts`.

Citations: `agents/repo-scout.md:1-33`, `agents/diff-reviewer.md:1-31`, `agents/quota-auditor.md:1-30`, `agents/CONTEXT.md:1-20`, `skills/max-agent/scripts/_audit/common.py:532-605`, `skills/max-agent/scripts/_audit/session_route.py:837-875`, `benchmarks/run_max_agent_benchmark.py:2776-2795`

## Connected to

- **owns:** `repo-scout`, `diff-reviewer`, `quota-auditor` definitions and [agents/CONTEXT.md](../../../agents/CONTEXT.md)
- **owned-by:** [Plugin Manifest](plugin-manifest.md) (`"agents": "agents/"`)
- **joins:** [Burnrate Skill](../skill/burnrate-skill.md) (Two-Tier Fence Tier 1), [Skill Package](../skill/skill-package.md), [Audit CLI](../engine/audit-cli.md) (`prompt-audit` + `route-audit`), [Guardrail Rules](guardrail-rules.md)
- **looks-like-but-is-not:** `.agents/agents/*.md` (optional workspace override dir, also scanned by `_discover_agents`)

## If you change this

- **Hits:** `agy_max_audit.py` (`AGENT_SUBAGENT_MODEL_BLOAT` if `model:` changes from `flash` or write tools are added; `route_audit.agents_scanned == 3` self-audit expectations in `tests/test_agy_max_audit.py:1722`), [Benchmark Harness](../engine/benchmark-harness.md) Suite 4, and `plugin.json` consumer behavior.
- **Does not hit:** `hooks.json` subprocess gates or `benchmarks/results/latest.json`.

## Surfaces

| Surface | Role |
|---|---|
| Antigravity `@repo-scout` / `@diff-reviewer` / `@quota-auditor` | Invoked by parent sessions or users for `flash` read-only offload |
| `agy_max_audit.py` (`prompt-audit`, `route-audit`) | Inspects frontmatter `model`, `tools`, and `commandExecutionPolicy` |
| `tests/test_agy_max_audit.py` | Verifies `agents_scanned == 3` clean on live repo and detects bloat traps |

## See

- Scout: [repo-scout.md](../../../agents/repo-scout.md)
- Reviewer: [diff-reviewer.md](../../../agents/diff-reviewer.md)
- Auditor: [quota-auditor.md](../../../agents/quota-auditor.md)
- Contract: [agents/CONTEXT.md](../../../agents/CONTEXT.md)
