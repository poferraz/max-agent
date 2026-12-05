---
type: object
title: Audit CLI
description: Zero-dependency Python 3.12 v3 CLI auditing prompts, outputs, transcripts, routing, and safety across 33 rules.
cluster: engine
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: 9de2d34
entity: skills/max-agent/scripts/agy_max_audit.py
---

# Audit CLI (`agy_max_audit.py`)

`agy_max_audit.py` is the zero-dependency Python 3.12 v3 CLI auditing cold-start bloat, noisy test commands, `transcript.jsonl` cache leaks, Burnrate routing leaks, and Reversibility/hooks safety contracts across `33` rules.

## Why this shape

Pure Python 3.12 stdlib execution lets developers, CI, and Remote Agents run deterministic audits with zero `pip` or Node installs, while read-only inspection avoids mid-session `AGENTS.md`/`GEMINI.md` edits that invalidate KV caches.

## Shape

- **Thresholds & frontmatter (`25-153`, `285-422`):** `500`/`1,000` always-on tokens (combined bloat gated on `>=2` sources); `24 KB` / `20,000`-token rules budget (scanning `rules/*.md` when `plugin.json` exists, skipping `CONTEXT.md`/`_index.md`, plus `agents/*.md`); `5,000` skill body / `4,000` deduped descriptions; `>5` MCPs; `>30` turns; `>4,000`-char outputs; `>=120K`/`<=3`-turn swaps vs `<120K` `10+`-turn Orchestrator bursts; inline YAML `#` stripping and `NEGATIVE_PROSE_HEADING_RE` (`What NOT to Run`, `Prohibited`, `Forbidden`, `Disallowed`, `Banned`).
- **`prompt-audit` & `output-audit` (`618-1352`, `1355-2136`):** Deduplicates symlinked global `GEMINI.md`/`AGENTS.md` via `always_on_sources`, exempts negative-framed/backticked shouting references, detects `unittest -v`/`--verbose`, splits shell segments across `;`/`&&`/`||`/`|`/`&`/`\n` + unwraps `sh -c` (`_split_shell_segments`), audits root `hooks.json` when `.agents/hooks.json` is absent or differs, and guards broken `package.json`/`pyproject.toml`/hooks against raw fallthrough.
- **`route-audit` (`2914-3407`):** Pre-flight `--prompt`/`--model` diagnosis via `_is_heavy_reasoning_prompt` (`520-531`) + `session_fence.py` (`488-517`) so mixed trivial prompts trigger `XHIGH_OVERPROVISIONING`; scans `transcript.jsonl` (incl. `SWARM` `args`/`tasks`/`n`) + `agents/*.md` for `STANDALONE_NEON_MULTI_FILE_LOOP` (`>=8` steps `<120K`), `UNNEEDED_SWARM_15X_GATE`, `TELEPHONE_BLOAT_UNDELEGATED`, and `AGENT_SUBAGENT_MODEL_BLOAT`.
- **`safety-audit` (`3410-3946`):** Audits 3-way `hooks.json`, `plugin.json` (path-type checks at `3777-3874`), `.agents/settings.json`, and `.github/workflows/*.yml|*.yaml` for `HOOKS_EXIT_CODE_2_ANTIPATTERN` (incl. `raise SystemExit(2)` / `quit(2)`), `HOOKS_PREINVOCATION_USER_MARKDOWN_PANIC`, `PLUGIN_SCHEMA_INVALID`, `HOOKS_INVALID_JSON`, `HOOKS_UNCAPPED_STOP_LOOP` (`1..25` bounds), `HOOKS_MISSING_REVERSIBILITY_GATE` (comment-stripped `"deny"` check), and `HOOKS_PARITY_DRIFT`.
- **CLI & impact (`3949-4310`):** `prompt-audit`, `output-audit`, `session-autopsy` (`2348-2847`), `route-audit`, `safety-audit`, and `all` (default) emit `--json` / human summary (`est_reclaimable_tokens_per_25_turn_session`, `0` clean) and exit `1` under `--fail-on-warn`.

Citations: `skills/max-agent/scripts/agy_max_audit.py:25-153`, `skills/max-agent/scripts/agy_max_audit.py:285-422`, `skills/max-agent/scripts/agy_max_audit.py:488-615`, `skills/max-agent/scripts/agy_max_audit.py:618-1352`, `skills/max-agent/scripts/agy_max_audit.py:1355-2136`, `skills/max-agent/scripts/agy_max_audit.py:2348-2847`, `skills/max-agent/scripts/agy_max_audit.py:2914-3407`, `skills/max-agent/scripts/agy_max_audit.py:3410-3946`, `skills/max-agent/scripts/agy_max_audit.py:3949-4310`

## Connected to

- **owns:** `run_prompt_audit`, `run_output_audit`, `run_session_autopsy`, `run_route_audit`, `run_safety_audit`, `compute_impact_estimate`
- **owned-by:** [Skill Package](../skill/skill-package.md) (`skills/max-agent/scripts/`)
- **joins:** [Session Fence](../plugin/session-fence.md) (`route-audit` pre-flight), [Hooks Contract](hooks-contract.md) (`safety-audit` + `output-audit`), [Plugin Manifest](../plugin/plugin-manifest.md), [Flash Subagents](../plugin/flash-subagents.md), [Guardrail Rules](../plugin/guardrail-rules.md), [Benchmark Harness](benchmark-harness.md)
- **looks-like-but-is-not:** `benchmarks/run_max_agent_benchmark.py` (harness invoking this CLI rather than implementing detection rules)

## If you change this

- **Hits:** `tests/test_agy_max_audit.py` (`69` tests) & `tests/test_session_fence.py` (`25` tests), [Benchmark Harness](benchmark-harness.md) Suites 1, 2, 6 & 7, `~/.gemini/skills/max-agent/scripts/agy_max_audit.py`, and [Evidence Vault](../docs/evidence-vault.md).
- **Does not hit:** Runtime [Hooks Contract](hooks-contract.md) execution or [Public README](../docs/public-readme.md) CTA PNG banners.

## Surfaces

| Surface | Role |
|---|---|
| Developer / Antigravity CLI & `@quota-auditor` | Runs `all`, `prompt-audit`, `output-audit`, `session-autopsy`, `route-audit`, `safety-audit` |
| GitHub Actions (`.github/workflows/ci.yml`) | Runs `--fail-on-warn` self-audit gate |
| `benchmarks/run_max_agent_benchmark.py` | Invokes `--json` subprocesses in Suites 1, 2, 6 & 7 |

## See

- Source: [agy_max_audit.py](../../../skills/max-agent/scripts/agy_max_audit.py)
- Tests: [test_agy_max_audit.py](../../../tests/test_agy_max_audit.py)
