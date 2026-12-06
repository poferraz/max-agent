---
type: object
title: Audit CLI
description: Zero-dependency Python 3.12 v3 CLI auditing prompts, outputs, transcripts, routing, and safety across 33 rules.
cluster: engine
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: d001591
entity: skills/max-agent/scripts/agy_max_audit.py
---

# Audit CLI (`agy_max_audit.py`)

`agy_max_audit.py` is the zero-dependency Python 3.12 v3 CLI auditing cold-start bloat, noisy test commands, `transcript.jsonl` cache leaks, Burnrate routing leaks, and Reversibility/hooks safety contracts across `33` rules.

## Why this shape

Pure Python 3.12 stdlib execution lets developers, CI, and Remote Agents run deterministic audits with zero `pip` or Node installs, while read-only inspection avoids mid-session `AGENTS.md`/`GEMINI.md` edits that invalidate KV caches.

## Shape

- **Thresholds & shared core (`skills/max-agent/scripts/_audit/common.py`):** Shared constants (`ALWAYS_ON_SINGLE_LIMIT=500`, `ALWAYS_ON_COMBINED_LIMIT=1000`, `24 KB` / `20,000`-token rules budget, `5,000` skill body / `4,000` deduped descriptions, `>5` MCPs, `>30` turns, `>4,000`-char outputs), YAML frontmatter parser (`parse_frontmatter`), cached `session_fence` loader (`_load_session_fence_module`), agent discovery (`_discover_agents`), `.agyauditignore` suppression filtering, and shared `load_transcripts_once`.
- **`prompt-audit`, `output-audit` & shared lexer (`skills/max-agent/scripts/_audit/prompt_output.py`, `skills/max-agent/scripts/_audit/shell_lex.py`):** Decomposes `run_prompt_audit` into 5 focused helpers (`_audit_always_on_files`, `_audit_rules_dirs`, `_audit_always_on_content`, `_audit_skills_catalog`, `_audit_mcp_configs`); delegates `_split_shell_segments` to zero-single-quote `shell_lex.py` (parity-tested against `evals/hooks_src/pre_tool_cmd.py`); audits `rules/*.md`, `unittest -v`/`--verbose`, root `hooks.json`, and guards broken TOML/JSON manifests.
- **`session-autopsy`, `cost-trend` & `route-audit` (`skills/max-agent/scripts/_audit/session_route.py`):** Decomposes `run_session_autopsy` into `_analyze_single_transcript`, `_emit_session_autopsy_findings`, `compute_cost_trend`, and `format_cost_trend_report` (chronological UTC-date cache-hit %, ping-pong swap rate, and `E3-model` `SRC-038` proxy units with non-billing disclaimer); pre-flight `--prompt`/`--model` diagnosis (`_evaluate_preflight_route`); scans transcripts (`--transcript`, `--since`, `--session`, `--limit`, `--trend`) + `agents/*.md` for `HIGH_DEPTH_PING_PONG_SWAP`, `STANDALONE_NEON_MULTI_FILE_LOOP` (`>=8` steps `<120K`), `UNNEEDED_SWARM_15X_GATE`, `TELEPHONE_BLOAT_UNDELEGATED`, and `AGENT_SUBAGENT_MODEL_BLOAT`.
- **`safety-audit`, safe autofixer & impact (`skills/max-agent/scripts/_audit/safety_impact.py`, `skills/max-agent/scripts/_audit/autofix.py`):** Decomposes `run_safety_audit` into `_audit_hooks_files`, `_audit_plugin_manifest`, and `_audit_settings_and_workflows`; runs optional 4-event cross-platform argv-safe (`sys.executable`) subprocess probes (`verify_hooks_behavior`); computes `E3-model` `compute_impact_estimate`; previews (`--dry-run` default) or applies (`--apply`) unified diffs for `quiet-runners`, `rules-trigger`, and `hooks-parity` without touching `AGENTS.md`/`GEMINI.md`.
- **Thin CLI entrypoint & standalone distribution (`skills/max-agent/scripts/agy_max_audit.py`, `pyproject.toml`, `_tools/build_zipapp.py`):** Supports `init [--dry-run] [--force]` (with zipapp `assets/hooks.json` fallback), `fix [--dry-run] [--apply] [--only]` (plus root `--fix` alias), `cost-trend` / `--trend`, `--workspace`, `--gemini-home`, `--isolated`, `--transcript`, `--transcripts`, `--since`, `--session`, `--limit`, `--prompt`, `--model`, `--verify-hooks-behavior`, `--no-ignore`, `--json`, `--sarif`, and `--fail-on-warn`, exposed as `agy-max-audit` via zero-dep PEP 621 `pyproject.toml` and buildable as `dist/agy-max-audit.pyz`.

Citations: `skills/max-agent/scripts/agy_max_audit.py:1-642`, `skills/max-agent/scripts/_audit/common.py:1-816`, `skills/max-agent/scripts/_audit/shell_lex.py:1-377`, `skills/max-agent/scripts/_audit/autofix.py:1-565`, `skills/max-agent/scripts/_audit/prompt_output.py:37-1494`, `skills/max-agent/scripts/_audit/session_route.py:214-1438`, `skills/max-agent/scripts/_audit/safety_impact.py:221-978`, `pyproject.toml:1-24`, `_tools/build_zipapp.py:1-77`

## Connected to

- **owns:** `run_prompt_audit`, `run_output_audit`, `run_session_autopsy`, `run_route_audit`, `run_safety_audit`, `compute_impact_estimate`
- **owned-by:** [Skill Package](../skill/skill-package.md) (`skills/max-agent/scripts/`)
- **joins:** [Session Fence](../plugin/session-fence.md) (`route-audit` pre-flight), [Hooks Contract](hooks-contract.md) (`safety-audit` + `output-audit`), [Plugin Manifest](../plugin/plugin-manifest.md), [Flash Subagents](../plugin/flash-subagents.md), [Guardrail Rules](../plugin/guardrail-rules.md), [Benchmark Harness](benchmark-harness.md)
- **looks-like-but-is-not:** `benchmarks/run_max_agent_benchmark.py` (harness invoking this CLI rather than implementing detection rules)

## If you change this

- **Hits:** `tests/test_agy_max_audit.py` (`85` tests) & `tests/test_session_fence.py` (`27` tests), [Benchmark Harness](benchmark-harness.md) Suites 1, 2, 6 & 7, `~/.gemini/skills/max-agent/scripts/agy_max_audit.py`, and [Evidence Vault](../docs/evidence-vault.md).
- **Does not hit:** Runtime [Hooks Contract](hooks-contract.md) execution or [Public README](../docs/public-readme.md) SVG figures.

## Surfaces

| Surface | Role |
|---|---|
| Developer / Antigravity CLI & `@quota-auditor` | Runs `all`, `prompt-audit`, `output-audit`, `session-autopsy`, `route-audit`, `safety-audit` |
| GitHub Actions (`.github/workflows/ci.yml`) | Runs `--fail-on-warn` self-audit gate |
| `benchmarks/run_max_agent_benchmark.py` | Invokes `--json` subprocesses in Suites 1, 2, 6 & 7 |

## See

- Source: [agy_max_audit.py](../../../skills/max-agent/scripts/agy_max_audit.py)
- Tests: [test_agy_max_audit.py](../../../tests/test_agy_max_audit.py)
