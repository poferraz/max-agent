---
type: object
title: Audit CLI
description: Zero-dependency Python 3.12 v3 CLI auditing prompts, outputs, transcripts, routing, and safety across 33 rules.
cluster: engine
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
entity: skills/max-agent/scripts/agy_max_audit.py
---

# Audit CLI (`agy_max_audit.py`)

`agy_max_audit.py` is the zero-dependency Python 3.12 v3 CLI auditing cold-start bloat, noisy test commands, `transcript.jsonl` cache leaks, Burnrate routing leaks, and Reversibility/hooks safety contracts across `33` rules.

## Why this shape

Pure Python 3.12 stdlib execution lets developers, CI, and Remote Agents run deterministic audits with zero `pip` or Node installs, while read-only inspection avoids mid-session `AGENTS.md`/`GEMINI.md` edits that invalidate KV caches.

## Shape

- **Thresholds & shared core (`skills/max-agent/scripts/_audit/common.py`):** Shared constants (`ALWAYS_ON_SINGLE_LIMIT=500`, `ALWAYS_ON_COMBINED_LIMIT=1000`, `24 KB` / `20,000`-token rules budget, `5,000` skill body / `4,000` deduped descriptions, `>5` MCPs, `>30` turns, `>4,000`-char outputs), `__slots__`-backed `Finding` + `.to_dict()` (no `dataclasses.asdict` overhead), YAML frontmatter parser (`parse_frontmatter`), cached `session_fence` loader (`_load_session_fence_module`), agent discovery (`_discover_agents`), `.agyauditignore` suppression filtering, and shared `load_transcripts_once`.
- **`prompt-audit`, `output-audit` & shared lexer (`skills/max-agent/scripts/_audit/prompt_output.py`, `skills/max-agent/scripts/_audit/shell_lex.py`):** Decomposes `run_prompt_audit` into 5 helpers (`_audit_always_on_files`, `_audit_rules_dirs`, `_audit_always_on_content`, `_audit_skills_catalog`, `_audit_mcp_configs`); lazy-imports `_audit.shell_lex` and skips dot-dirs in `_discover_subpackage_manifests`; delegates `_split_shell_segments` to zero-single-quote `shell_lex.py` (`ctx_stack`, `in_arith` `$((...))`, `<<=`/FD heredocs, `{` / named `coproc` / `f()` `cp_mode` `case ;&`, `_strip_unquoted_redirs_str`, ANSI-C `\x00`, `strace` flags, AST-identical to `pre_tool_cmd.py`); audits `rules/*.md`, subpackages, quote-aware multiline INI `addopts`, YAML `run: >` paragraphs, `-v+`/`--verbose`, root `hooks.json`, and broken TOML/JSON.
- **`session-autopsy`, `cost-trend` & `route-audit` (`skills/max-agent/scripts/_audit/session_route.py`):** Single-pass `run_session_autopsy_and_route` caching for `all` runs (`5,233.7` t/s on `2,000` turns), `_analyze_single_transcript`, `_emit_session_autopsy_findings`, `compute_cost_trend`, and `format_cost_trend_report` (UTC-date cache-hit %, ping-pong swap rate, `E3-model` `SRC-038` proxy units); `_norm_edit_target` `cwd` prefix stripping; pre-flight `--prompt`/`--model` diagnosis (`_evaluate_preflight_route`); scans transcripts (`--transcript`, `--since`, `--session`, `--limit`, `--trend`) + `agents/*.md` for routing/bloat rules.
- **`safety-audit`, safe autofixer & impact (`skills/max-agent/scripts/_audit/safety_impact.py`, `skills/max-agent/scripts/_audit/autofix.py`):** Decomposes `run_safety_audit` into `_audit_hooks_files`, `_audit_plugin_manifest`, and `_audit_settings_and_workflows`; `_strip_hook_comments` bounds `zlib+base64` decompression at `<= 2,000,000` B; runs optional 4-event argv-safe (`sys.executable`, direct `-c` `< 32,767` B) probes (`verify_hooks_behavior`); computes `E3-model` `compute_impact_estimate`; previews (`--dry-run` default) or applies (`--apply`) diffs for `quiet-runners` (Makefile `;`/`@$(PYTHON)`, YAML `>` paragraph splitting, quote-aware `pytest.ini` `#`/`;` hoisting, `_find_toml_pytest_addopts_span` multiline `pyproject.toml`, `-v+` replacement), `rules-trigger`, and `hooks-parity` without touching `AGENTS.md`/`GEMINI.md`.
- **Thin CLI entrypoint & standalone distribution (`skills/max-agent/scripts/agy_max_audit.py`, `pyproject.toml`, `_tools/build_zipapp.py`):** Lazy-imports `tempfile` under `--isolated`; formats Windows UNC SARIF URIs (`file://server/share/path`); supports `init`, `fix [--dry-run] [--apply] [--only]` (`--fix`), `cost-trend` / `--trend`, `--workspace`, `--gemini-home`, `--isolated`, `--transcript(s)`, `--since`, `--session`, `--limit`, `--prompt`, `--model`, `--verify-hooks-behavior`, `--no-ignore`, `--json`, `--sarif`, and `--fail-on-warn`, exposed as `agy-max-audit` via `pyproject.toml` and `dist/agy-max-audit.pyz`.

Citations: `skills/max-agent/scripts/agy_max_audit.py:1-673`, `skills/max-agent/scripts/_audit/common.py:1-867`, `skills/max-agent/scripts/_audit/shell_lex.py:1-2021`, `skills/max-agent/scripts/_audit/autofix.py:1-1165`, `skills/max-agent/scripts/_audit/prompt_output.py:35-2488`, `skills/max-agent/scripts/_audit/session_route.py:241-1634`, `skills/max-agent/scripts/_audit/safety_impact.py:159-1017`, `pyproject.toml:1-24`, `_tools/build_zipapp.py:1-77`

## Connected to

- **owns:** `run_prompt_audit`, `run_output_audit`, `run_session_autopsy`, `run_route_audit`, `run_safety_audit`, `compute_impact_estimate`
- **owned-by:** [Skill Package](../skill/skill-package.md) (`skills/max-agent/scripts/`)
- **joins:** [Session Fence](../plugin/session-fence.md) (`route-audit` pre-flight), [Hooks Contract](hooks-contract.md) (`safety-audit` + `output-audit`), [Plugin Manifest](../plugin/plugin-manifest.md), [Flash Subagents](../plugin/flash-subagents.md), [Guardrail Rules](../plugin/guardrail-rules.md), [Benchmark Harness](benchmark-harness.md)
- **looks-like-but-is-not:** `benchmarks/run_max_agent_benchmark.py` (harness invoking this CLI rather than implementing detection rules)

## If you change this

- **Hits:** `tests/test_agy_max_audit.py` (`83`), `tests/test_r2_remediation.py` (`12`), `tests/test_r4_remediation.py` (`12`), `tests/test_r1_remediation.py` (`11`), `tests/test_r3_remediation.py` (`11`), `tests/test_autofix.py` (`6`), `tests/test_shell_lex_parity.py` (`6`), `tests/test_wave2d_trend_packaging.py` (`4`), `tests/test_session_fence.py` (`27`), [Benchmark Harness](benchmark-harness.md) Suites 1, 2, 6 & 7, `~/.gemini/skills/max-agent/scripts/agy_max_audit.py`, and [Evidence Vault](../docs/evidence-vault.md).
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
