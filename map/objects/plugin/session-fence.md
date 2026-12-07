---
type: object
title: Session Fence
description: Python 3.12 stdlib SessionStart hook flagging pre-flight model/effort quota leaks.
cluster: plugin
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
entity: skills/max-agent/scripts/session_fence.py
---

# Session Fence (`session_fence.py`)

`session_fence.py` is the executable (`chmod +x`) Python 3.12 stdlib `SessionStart` pre-flight routing hook ported from Burnrate's legacy Node `session-fence.mjs`.

## Why this shape

Plugins cannot programmatically flip Antigravity's Model picker or `/effort`; inspecting `modelName` and `lastUserInput` once at `SessionStart` emits zero tokens (`{}`) on right-sized sessions and a plain-string `ephemeralMessage` on leaks without Node runtime deps or KV-cache prefix churn.

## Shape

- **Kill switches & fail-open (`93-128`, `182-191`):** Silences (`{}`) when `MAX_AGENT_DISABLE_HOOK` or `BURNRATE_DISABLE_HOOK` is `"1"`/`"true"`, when `modelName` is missing or light/orchestrated (`orchestrator`, `hydrogen`, `flash`, `lite`, `haiku`, `mini`, `nano`, `low`, `medium`), or on invalid/non-dict JSON stdin.
- **Heavy-reasoning & inflections (`21-85`):** Matches `cryptograph[a-z]*` (`24`) and loop inflections (`36-41`), while `is_heavy_reasoning_prompt()` (`79-85`) applies `TRIVIAL_OVERRIDE_RE` (`49-58`) so mixed trivial/question prompts (`"Fix typo in our consensus architecture RFC"`) trigger Fence 1 (`+72%`) rather than false-exempting.
- **4 plain-string `ephemeralMessage` fences (`140-178`):** Never emits `metadata.user_markdown`:
  1. `xhigh` / `extra-high` / `max` (including `Claude Opus 5.5 (Max)` and `gemini-4-pro-max`, while excluding `qwen-2.5-max`) on non-heavy-reasoning tasks -> `/effort high`, `@repo-scout`, `@diff-reviewer`.
  2. Standalone frontier (`neon`, `carbon`, `argon`, `opus`, `fable`, `mythos`, `pro`, `gpt-5`, `gpt-6`) on parallel sweeps -> `/run-workflow` (`flash`/`flash_lite`) + `Files, not telephone`.
  3. Standalone frontier on trivial/short (`<=90` chars) prompts -> one-pass direct reply without subagents, noting `Hydrogen` / `--effort low`.
  4. Standalone frontier on multi-file edit-test loops -> `@repo-scout`, `@diff-reviewer`, `Orchestrator (Neon)` (`<120K` `~24%` savings, warm `/compact` before `>120K-150K`).
- **Shared heuristics (`_audit/common.py`, `_audit/session_route.py`):** `agy_max_audit.py` loads `session_fence.py` once via `@functools.lru_cache(maxsize=1)` and reuses patterns and `evaluate_session` for `route-audit` pre-flight checks.

Citations: `skills/max-agent/scripts/session_fence.py:1-10`, `skills/max-agent/scripts/session_fence.py:21-85`, `skills/max-agent/scripts/session_fence.py:88-195`, `hooks.json:2-10`, `skills/max-agent/scripts/_audit/common.py:517-546`, `skills/max-agent/scripts/_audit/session_route.py:1375-1500`

## Connected to

- **owns:** `evaluate_session`, `is_heavy_reasoning_prompt`, `HEAVY_REASONING_RE`, `TRIVIAL_OVERRIDE_RE`, `PARALLEL_SWEEP_RE`, `MULTI_FILE_LOOP_RE`, `TRIVIAL_TASK_RE`, `LIGHT_OR_ORCHESTRATED_MODEL_RE`, `XHIGH_OR_MAX_RE`, `HEAVY_STANDALONE_RE`
- **owned-by:** [Skill Package](../skill/skill-package.md) (`skills/max-agent/scripts/`) and [Plugin Manifest](plugin-manifest.md)
- **joins:** [Hooks Contract](../engine/hooks-contract.md) (`SessionStart` invocation), [Audit CLI](../engine/audit-cli.md) (`route-audit` pre-flight), [Burnrate Skill](../skill/burnrate-skill.md) (Two-Tier Fence)
- **looks-like-but-is-not:** legacy `session-fence.mjs` in Burnrate v1.1 (Node-only precursor replaced by Python 3.12 stdlib)

## If you change this

- **Hits:** `tests/test_session_fence.py` (`27` tests including `SessionStart` hook integration), `agy_max_audit.py` (`route-audit` regex alignment and pre-flight `--prompt`/`--model` test assertions), [Benchmark Harness](../engine/benchmark-harness.md) Suite 3 (`25` `SessionStart` payloads), and `SessionStart` across all 3 `hooks.json` copies if signature changes.
- **Does not hit:** `PreToolUse` / `PostToolUse` / `Stop` hook logic or `benchmarks/results/latest.json`.

## Surfaces

| Surface | Role |
|---|---|
| `SessionStart` (`hooks.json:2-10`) | Imports `session_fence.py` (`./skills/max-agent/...` or `~/.gemini/...`) and prints JSON stdout |
| `agy_max_audit.py` (`route-audit`) | Calls `evaluate_session` and reuses compiled model/prompt regexes |
| `tests/test_session_fence.py` | Verifies stdlib-only AST, `chmod +x`, kill switches, all 4 fences, and fail-open CLI |

## See

- Source: [session_fence.py](../../../skills/max-agent/scripts/session_fence.py)
- Tests: [test_session_fence.py](../../../tests/test_session_fence.py)
