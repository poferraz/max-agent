---
type: object
title: Audit CLI
description: Zero-dependency Python 3.12 CLI auditing prompts, noisy runners, and transcripts.
cluster: engine
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: b92fee8
entity: skills/max-agent/scripts/agy_max_audit.py
---

# Audit CLI (`agy_max_audit.py`)

`agy_max_audit.py` is the zero-dependency Python 3.12 CLI auditing workspace cold-start bloat, sub-threshold noisy test commands, and `transcript.jsonl` cache leaks across 21 deterministic rules.

## Why this shape

Pure Python 3.12 stdlib execution lets developers, CI, and Remote Agents run deterministic audits with zero `pip` installs or network calls, while read-only inspection avoids mid-session edits to `AGENTS.md`/`GEMINI.md` that invalidate KV caches.

## Shape

- **Thresholds:** `500` single / `1,000` combined always-on tokens; `24,000` byte cap & `20,000` aggregate rules budget; `5,000` skill body / `4,000` deduplicated skill-description tokens; `>5` active MCPs; `>30`-turn monotonic sessions; `>4,000`-char / `>1,000`-token outputs; `>=120K` / `<=3`-turn ping-pong swaps vs. `<120K` `10+`-turn Orchestrator bursts.
- **Token formula:** `estimate_tokens` uses `max(len(text) // 4, int(words * 1.3))`.
- **Subcommands:** `prompt-audit`, `output-audit`, `session-autopsy`, and `all` (default) with `--workspace`, `--gemini-home`, `--transcripts`, `--json`, and `--fail-on-warn` (exit `1` on warnings/errors).
- **Impact estimator:** `compute_impact_estimate` emits `est_reclaimable_tokens_per_25_turn_session` (`0` on clean setups).

Citations: `skills/max-agent/scripts/agy_max_audit.py:9-33`, `skills/max-agent/scripts/agy_max_audit.py:163-168`, `skills/max-agent/scripts/agy_max_audit.py:351-1003`, `skills/max-agent/scripts/agy_max_audit.py:1423-1668`, `skills/max-agent/scripts/agy_max_audit.py:1880-2483`, `skills/max-agent/scripts/agy_max_audit.py:2519-2663`

## Connected to

- **owns:** `run_prompt_audit`, `run_output_audit`, `run_session_autopsy`, `compute_impact_estimate`
- **owned-by:** [Skill Package](../skill/skill-package.md) (`skills/max-agent/scripts/`)
- **joins:** [Benchmark Harness](benchmark-harness.md) (Suite 1 & 4 target), [Hooks Contract](hooks-contract.md) (`output-audit` inspects `Stop`/`PostToolUse`, skips `PreToolUse` regexes)
- **looks-like-but-is-not:** `benchmarks/run_max_agent_benchmark.py` (harness invoking this CLI rather than implementing detection rules)

## If you change this

- **Hits:** `tests/test_agy_max_audit.py` (30 tests), [Benchmark Harness](benchmark-harness.md) (`ALL_RULE_IDS` 21-rule corpus), `~/.gemini/skills/max-agent/scripts/agy_max_audit.py`, and [Evidence Vault](../docs/evidence-vault.md).
- **Does not hit:** Runtime [Hooks Contract](hooks-contract.md) execution or [Public README](../docs/public-readme.md) CTA PNG banners.

## Surfaces

| Surface | Role |
|---|---|
| Developer / Antigravity CLI | Runs `all`, `prompt-audit`, `output-audit`, `session-autopsy` |
| GitHub Actions (`.github/workflows/ci.yml`) | Runs `--fail-on-warn` self-audit gate |
| `benchmarks/run_max_agent_benchmark.py` | Invokes `--json` subprocesses in Suites 1, 2, 4 |

## See

- Source: [agy_max_audit.py](../../../skills/max-agent/scripts/agy_max_audit.py)
- Tests: [test_agy_max_audit.py](../../../tests/test_agy_max_audit.py)
