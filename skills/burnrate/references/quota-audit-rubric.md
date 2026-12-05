# Antigravity Quota Audit Rubric

Use this rubric when auditing recent Antigravity sessions (default window: last 10 tasks) via `@quota-auditor` (`flash`) or an interactive session.

*(Tip: When local transcripts exist under `~/.gemini/jetski/brain`, pair this rubric with `max-agent`'s `python3 skills/max-agent/scripts/agy_max_audit.py session-autopsy` to measure empirical `cache_hit_pct`, `HIGH_DEPTH_PING_PONG_SWAP`, `LARGE_UNDELEGATED_TOOL_OUTPUT`, and `est_reclaimable_tokens_per_25_turn_session`.)*

---

## 1. Data to Collect Per Task

For each task in the audit window, capture:

1. **Task summary** (1 short phrase)
2. **Model / Mode / Effort used** (e.g., `Neon xhigh`, `Neon high`, `Orchestrator (Neon)`, `Hydrogen`, `/run-workflow`, `/boost`, `/swarm`)
3. **Scope shape** (trivial 1-step edit, coupled `2–3` files, `<120K` multi-file edit-test loop, `>120K–150K` deep thread, parallel read-only sweep, or `3–4+` independent slices)
4. **Hygiene state** (whether `/compact`, `/btw`, `@file`, and **Files, not telephone** were used vs. long uncompacted dumps)

---

## 2. Classification Tags

Assign **one primary tag** to each task:

- **`OK`:** Model, thinking effort, and execution mode matched task difficulty and scope shape.
- **`DOWNGRADE_EFFORT`:** Used `xhigh` (`8.6x`) where `high` (`5x`), `medium` (`2.5x`), or `low` (`1x`) delivers equivalent quality at `42–88%` lower cost.
- **`MOVE_TO_ORCHESTRATOR`:** Used standalone Neon end-to-end on `<120K` multi-file feature implementation, boilerplate, or repetitive edit-test loops suited for `Orchestrator (Neon)`.
- **`MOVE_TO_HYDROGEN`:** Routine edit, formatting, or simple lookup that needed only standalone `Gemini 4 Hydrogen` (or `Neon --effort low`).
- **`DROP_SWARM`:** Invoked `/swarm` (`~15x` token burn) on `<3` slices, sequential/coupled edits (`-39%` to `-70%` penalty), or parallel read-only sweeps where `/run-workflow` (`flash`/`flash_lite`) or single `Orchestrator` suffices.
- **`DROP_RUN_WORKFLOW`:** Wrapped a trivial 1-step edit or coupled sequential reasoning/debugging task in `/run-workflow` instead of answering directly, running `Orchestrator`/`Neon`, or using `/swarm` when live peer coordination was required.
- **`OFFLOAD_TO_FLASH_SUBAGENT`:** Absorbed broad codebase mapping, pre-commit diff review, or quota audits directly inside a Neon thread instead of delegating to `@repo-scout`, `@diff-reviewer`, or `@quota-auditor` (`flash`).
- **`TELEPHONE_BLOAT`:** Copied large raw subagent/search dumps through the lead thread or launched unbudgeted subagents instead of **Files, not telephone** (write to disk, return file path + 3–5 line summary).
- **`COMPACT_CONTEXT`:** Ran long multi-milestone threads without `/compact` / `/btw` / `/clear`, or crossed `120K–150K` in `Orchestrator` without compacting before frontier return.

---

## 3. Audit Report Template & Multipliers

Present audit results in this compact table:

| # | Task | Used | Recommended | Tag | Est. Quota Saved |
| --- | --- | --- | --- | --- | --- |
| 1 | Routine endpoint bugfix | Neon `xhigh` | Neon `high` | `DOWNGRADE_EFFORT` | `~42%` |
| 2 | Multi-file refactor (`<120K`) | Neon `high` | `Orchestrator (Neon)` | `MOVE_TO_ORCHESTRATOR` | `~24%` |
| 3 | Per-file audit across 20 files | `/swarm` | `/run-workflow` (`flash`) | `DROP_SWARM` | `~70–85%` |
| 4 | Single trivial typo fix | `/run-workflow` | Direct `Hydrogen` reply | `DROP_RUN_WORKFLOW` | Eliminates workflow tax |
| 5 | 25-file symbol trace in Neon | Standalone Neon | `@repo-scout` (`flash`) + Neon | `OFFLOAD_TO_FLASH_SUBAGENT` | `~60–80%` discovery |

### Grounded Heuristic Savings Multipliers

Label these clearly as estimates (Antigravity does not publish exact per-task quota counts):

- **`xhigh` -> `high`:** `~42%` quota reduction (`8.6x` down to `5x` relative cost)
- **`high` -> `medium`:** `~50%` quota reduction (`5x` down to `2.5x`)
- **`high` -> `low`:** `~80%` quota reduction (`5x` down to `1x`)
- **Standalone heavy model -> `Orchestrator (Neon)` (`<120K`):** `~24%` quota reduction (`~19%` faster, Google Nov 2026 benchmark)
- **Unneeded `/swarm` (3–4 workers) -> Single `Orchestrator`:** `~65–75%` quota reduction
- **`/swarm` on parallel read-only audit -> `/run-workflow` (`flash`/`flash_lite`):** `~70–85%` quota reduction
- **Broad Neon discovery or self-review -> `@repo-scout` / `@diff-reviewer` (`flash`):** `~60–80%` discovery/review token reduction + prevents Context Rot in parent thread

### Required Action Checklist

End every audit with the user's top 3 exact next actions:

1. **Model picker / `/effort` fix:** Exact switch for the active default (e.g., `/effort high` or `Orchestrator (Neon)` `<120K`).
2. **Recurring job switches:** Exact job types moving to `Orchestrator (Neon)`, `/run-workflow` (`flash`/`flash_lite`), `@repo-scout`/`@diff-reviewer`/`@quota-auditor`, or standalone `Hydrogen`.
3. **Gate & hygiene rule + capacity gain:** Enforce the **15x Gate** for `/swarm`, **Files, not telephone**, and warm `/compact` before `120K–150K` (cross-check workspace/transcripts with `max-agent`), plus estimated extra tasks per 5-hour and weekly window.
