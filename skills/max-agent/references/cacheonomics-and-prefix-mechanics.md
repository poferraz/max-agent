# Cacheonomics and KV-Cache Prefix Mechanics in Google Antigravity

This reference translates Lydia Hallie's token physics and prompt-caching framework (*Maximizing Value from Claude Code*) into exact Google Antigravity (`agy`) mechanisms, reconciled with `burnrate` multipliers and empirical `107`-session (`4,023`-turn) Antigravity telemetry.

---

## 1. Token Physics: Input vs. Output vs. Cached Prefix

Every Antigravity turn sends the **entire accumulated prefix** before generating a single output token:

```text
Turn N Request Prefix =
  [System Prompt & Built-In Tool Definitions]
+ [Enabled MCP Server Schemas & Skill Catalog Frontmatter]
+ [Always-On Instructions (AGENTS.md + GEMINI.md + Global GEMINI.md)]
+ [Active Scoped Rules (.agents/rules/*.md) & Loaded Skill Bodies]
+ [Turns 1..N-1 User Prompts, Model Responses, & Inline Tool Outputs]
+ [Turn N User Prompt]
```

Three physical laws govern cost and quota burn:

1. **Output tokens are autoregressive; prefill is batch-parallel—unless uncached.** Each generated token passes sequentially through the full KV state, making verbose model prose and retry loops disproportionately expensive.
2. **Cached input reads earn ~90–95% discounts** (`0.05x` read rate on Gemini 4 Neon per `burnrate`) *only* when the request shares a byte-exact prefix hash starting from token `0` with a warm KV-cache entry.
3. **Any mutation in the prefix invalidates everything downstream (`0%` cache hit from the change onward).** Switching models, changing `/effort`, editing `GEMINI.md` mid-thread, or toggling MCP servers forces an uncached re-prefill of the entire conversation history.

---

## 2. Claude Code to Google Antigravity (`agy`) Translation Map

| Claude Code Concept (Webinar) | Google Antigravity (`agy`) Equivalent | Critical Antigravity Difference |
| --- | --- | --- |
| `CLAUDE.md` / `~/.claude/CLAUDE.md` | `AGENTS.md`, `GEMINI.md`, `~/.gemini/GEMINI.md` | Dual always-on files; watch for duplicate `~/.gemini/GEMINI.md` + `~/.gemini/config/GEMINI.md` double injection. |
| `.claude/rules/*.md` (`paths:`) | `.agents/rules/*.md` (`always_on`, `glob`, `model_decision`, `manual`) | `24 KB` (`24,000`-byte) per-file cap and `20,000`-token aggregate rules budget; inspect via `/agy-customizations`. |
| Skills (`SKILL.md` + resources) | `SKILL.md` (`file_names:`) + `scripts/`, `assets/`, `references/` | Preloaded skill bodies truncate from bottom at `24 KB`; `<5,000` tokens (`<2,500` target); editing `SKILL.md` body keeps prefix hot. |
| `/context` & `/cost` | `/context` (`◉`, `⛁`, `□`, `⊠` grid) & `/usage` (alias `/quota`) | Quota runs on 5-hour & weekly pools (`Pro`/`Ultra`), or `$10`/`$15` pooled credits (`Enterprise`). |
| `/compact [focus]` | `/compact [next-step]` | Isolates summary in a separate **Checkpoint buffer (`⊠`)** outside the `/context` usage percentage grid. |
| `/btw <question>` | `/btw <question>` (`App v2.32+`, `CLI v1.5+`) | Zero-history side fork; **does not reuse parent KV cache** (`#209312`) and unavailable in `-p` or `--remote-agent`. |
| `/rewind` | `/rewind` (alias `/undo`) | **CLI `/rewind` unconditionally reverts workspace files** edited after the target turn (commit first!). |
| `/clear` | `/clear` (alias `/new`) & `agy conversations clean\|compact` | Mandatory reset between unrelated tasks to stop re-billing stale prefixes. |
| `/fork` + `/resume` | `/fork` (`/branch`) + `/resume <id>` | Forks exploratory branches cleanly; pair with Git branches for risky experiments. |
| Subagents (`Explore` / `Plan`) | `research` (read-only), `browser` (Gemini Flash), `self`, `Orchestrator`, `/swarm` | `/swarm` workers sleep at `0` tokens, but waking stale `>=150K` workers triggers cold prefill + board catch-up. |
| Custom `--agent` | `agy --agent <name>` / `.agents/agents/*` | v1.5.17 incident billed `--agent` at `4.00x` quota (reverted Nov 30, 2026); default agent + `SKILL.md` (`1x`) is safer. |
| Hooks (exit code `2`) | `.agents/hooks.json` (JSON stdin/stdout) | Exit code `2` is ignored; `PostToolUse` outputs `{}`; retries require `Stop` `{"decision": "continue"}` capped at `executionNum >= 5`. |
| `managed_settings` + OTel | Gemini Enterprise Admin + `AI Credit Overages` + `transcript.jsonl` | Local `agy_max_audit.py session-autopsy` + `ccusage` replace OTel telemetry loops. |

---

## 3. Effort Multipliers (`burnrate` Parity)

Measured relative to `low` = `1x` on Gemini 4 Neon:

| Effort Setting | Relative Cost | Best Fit | Quota Trap to Avoid |
| --- | --- | --- | --- |
| `low` (`--effort low`) | **1x** | Small single-file edits, syntax checks, one-shot `agy -p` queries | Multi-file architecture or subtle concurrency bugs |
| `medium` (`/effort medium`) | **2.5x** | Interactive back-and-forth edits with human in the loop | Unsupervised multi-step debugging |
| `high` (`/effort high`, default) | **5x** | Daily driver for coding, multi-file debugging, reviews | Repetitive edit-test loops suited for `<120K` `Orchestrator (Neon)` |
| `xhigh` (`/effort xhigh`) | **8.6x** (+72% vs `high`) | Hard architecture, deep science/evals (`+4.3` Terminal-Bench Science) | Standard coding (`+1.1` FrontierCode 2.0, `-5.4` `GDP.pdf` regression) |

---

## 4. The Lock-Model Prefix Law vs. `Orchestrator (Neon)` >150K Swap Paradox

### Empirical Reality (`107` Sessions, `4,023` Turns)
- **Same-model turns (`3,721`):** **`90.6%` cache hit rate** (`18.9K` average uncached input).
- **Mid-session model/effort swap turns (`195`, just `4.8%` of turns):** **`0.0%` median cache hit rate** (`30.4%` mean, `192.9K` average uncached input — a **`10.2x` uncached spike**) consuming **`33.8%`** (`37.61M / 111.25M`) of all raw uncached tokens.
- **Why `Orchestrator (Neon)` flips from saver to burner above `150K`:**
  - Below **`120K`**, `Orchestrator (Neon)` pairs Neon (read-only planner/recovery) with `Gemini 4 Hydrogen` (`$1.50/$7.50` per 1M, `$1.87`/task vs. `$3.74` Neon and `$4.90` Carbon), delivering **`~24%` quota savings and `~19%` faster completion** (Google Nov 2026 benchmark) when Hydrogen runs **`10+`-turn uninterrupted edit-test stretches**.
  - Above **`150K`**, `78.5%` of observed swaps occurred at deep context and **`34.4%` ping-ponged back within `<=3` turns**, with frontier-return swaps (`hydrogen -> neon`, `flash-worker -> orch-neon`) driving `~66.8%` of weighted swap impact. Even same-family thinking shifts (`neon-medium -> neon-high`) incur a `10x` uncached penalty.
  - Note: `Orchestrator (Neon)` locks reasoning budget and **ignores** `/effort` and `--effort`. (On Gemini Enterprise, `gemini-pro-orchestrator` locks strictly to `Carbon High + Hydrogen High`.)

### Actionable Routing Rules & v3 `session-autopsy` Discrimination
1. **Use `Orchestrator (Neon)` `<120K`** for multi-file feature bursts and edit-test loops with `10+`-turn execution stretches (`healthy_orchestrator_bursts`). When `effort` is not manually toggled and all swaps occur `<120K` into `>=10`-turn stretches with zero ping-ponging, `agy_max_audit.py session-autopsy` treats those bursts as healthy rather than flagging `MID_SESSION_MODEL_OR_EFFORT_SWAP`.
2. **Compact before frontier hand-back above `120K–150K`:** Run `/compact <current-milestone-and-next-step>` *before* switching back to a frontier planner or escalating out of an error loop. Model swaps at `>=120K` context with `<=3` turns between swaps trigger `HIGH_DEPTH_PING_PONG_SWAP` alongside `uncached_spike_ratio` telemetry.
3. **Lock a single model (`Gemini 4 Neon` `high` or `medium`)** for deep architecture or debugging sessions expected to stay above `150K` (`Neon` is already `32%` cheaper per task than `Carbon`).
4. **Avoid `agy --agent` custom-agent wrappers:** Prefer the default agent + `SKILL.md` (`1x` billing) over `agy --agent` (subject to the Nov 2026 `4.00x` quota incident and extra prompt/routing overhead).
5. **Quantify session savings (`impact_estimate`):** `agy_max_audit.py` computes `est_reclaimable_tokens_per_25_turn_session` across cold-start excess, noisy runners (`18,000` tokens/runner), `autopsy_excess_uncached_tokens`, and `route_reclaimable_tokens` (`0` on clean workspaces).

---

## 5. Sub-Threshold Output Bloat, Config Edits & Subagent Firewalls

- **Sub-threshold command outputs:** Massive outputs spill to disk, **but** outputs of `~50–400` passing test lines sit **below** the spill threshold, stay inline inside turn history, and get re-prefilled on every subsequent turn. Always target `@file`/`@dir` and commit quiet test flags (`vitest run --reporter=dot`, `pytest -q --tb=short`, `cargo test -q`, `jest --silent`, `go test` without `-v`, `npx playwright test --reporter=dot`, `mvn test -q`, `./gradlew test -q`).
- **`GEMINI.md` / `AGENTS.md` vs. `SKILL.md` mid-session edits:** Editing `AGENTS.md` or `GEMINI.md` mid-session (after Turn 1) stays cached for the rest of that turn, then causes a **`100%` cache wipe on the next user turn** (`192,117` fresh tokens; flagged as `MID_SESSION_ALWAYS_ON_EDIT` when subsequent model turns follow without a `CHECKPOINT`/`COMPACT`/`CLEAR` reset). Editing a `SKILL.md` body causes **zero** prefix invalidation because only `name`/`description` live in the Turn-1 prefix. Warm-`/compact` before editing `AGENTS.md` or `GEMINI.md`.
- **Subagent firewalls:** Route noisy codebase exploration or UI checks to isolated subagents (`research` read-only, `browser` on Gemini Flash, `self`) so raw reads/DOM logs die inside the subagent and only a concise summary enters the parent prefix.

---

## 6. Warm vs. Cold Compaction & Session Controls

KV caches expire **cold** after inactivity. Resuming an uncompacted `120K+`-token conversation after stepping away triggers a **`0%`-cache full-history re-prefill** on Turn `N+1`.

| Command | Cache & Buffer Behavior | Best Operational Use | Watch-Out / Gotcha |
| --- | --- | --- | --- |
| **`/compact [focus]`** | Compresses history into the **Checkpoint buffer (`⊠`)** outside `/context` grid | Run **warm** before stepping away, after exploration, or at `120K–150K` before model swap | Never let an active thread sit uncompacted across breaks |
| **`/btw <question>`** | Side read-only fork; **0 bytes** added to main history | Quick clarifications mid-task without dirtying the main trajectory | Does **not** reuse parent KV cache (`#209312`); unavailable in `-p` or `--remote-agent` |
| **`/rewind` (`/undo`)** | Rolls conversation back onto an **already-cached prefix** | Undo broken agent tangents immediately instead of patching over 5 more turns | **CLI `/rewind` unconditionally reverts workspace files** edited after target turn |
| **`/fork` + `/resume <id>`** | Branches cleanly off current checkpoint/state | Speculative refactors or A/B debugging (pair with Git branches) | Run `/clear` after merging the winning path |
| **`/clear` (`/new`)** | Drops trajectory completely; fresh Turn-1 prefix | **Mandatory** between unrelated tasks (`agy conversations clean\|compact` offline) | Skipping `/clear` doubles spend across Tasks 2–3 |
