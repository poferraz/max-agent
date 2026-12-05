# Improved Prompt Specification (`max-agent`)

## 1. User's Original Raw Prompt & Disambiguation Context

- **Shared Video URL:** `https://youtu.be/6M8Tzag16ls?si=MJ1ojL3adfYHsd1L`
- **YouTube Clickbait Wrapper Title / Channel:** `"Claude Code Agent Swarms: Run 50+ AI Agents in One Loop (Full Tutorial)"` by `@engineersofassam`, whose description claimed a `Claude Opus 5.5 -> Chief Agent -> PM Agents -> 50+ Worker Agents` setup.
- **Original Raw Prompt:**
  > "Build a skill from this video. But we must adapt to Antigravity and agy setup. Do a /hyperresearch on how to that adaptation would work the best and improve this prompt for yourself before starting the task using /swarm To execute this task"
- **Verbatim Transcript Reality Check:** The full verbatim transcript pasted by the user is **not** a 50-agent swarm tutorial — it matches Anthropic MTS **Lydia Hallie's** Goldcast webinar *"Maximizing Value from Claude Code"* ([Goldcast On-Demand](https://anthropic.ondemand.goldcast.io/on-demand/5ca27c0b-2eab-45d5-bded-b18e6a2f0d7c), 16 chapters, 27m24s / 1,644s) word-for-word, from `"Hey. I'm Lydia. I'm on the Claude Code team here at Anthropic..."` through `"Prices and features will keep changing, but, hopefully, that part won't."`

---

## 2. Canonical Improved Self-Prompt (from Execution Plan)

> **Improved Prompt (`max-agent` — Antigravity Edition of Lydia Hallie's *Maximizing Value from Claude Code*):**
> Build, verify, and install an Antigravity-native skill named **`max-agent`** in `/home/antigravity/poferraz/max-agent` (and active in `~/.gemini/skills/max-agent` via `save_skill`) by adapting Anthropic MTS Lydia Hallie's webinar *"Maximizing Value from Claude Code"* (whose full verbatim transcript was provided by the user for `https://youtu.be/6M8Tzag16ls`) to Google Antigravity (`agy` CLI, App, IDE, Remote Agents, and Gemini Enterprise).
>
> **Phase A — `/hyperresearch` Dialectical Adaptation Study:**
> Install and run `hyperresearch` (`v0.13.3`) inside `/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/b6cf3b13-9f11-44a1-b257-c3f55efa9309/scratch/hyperresearch/` to build a persistent SQLite + Markdown source vault containing the verbatim webinar transcript alongside primary Google Antigravity (`antigravity.google/docs/*`) and Claude Code documentation plus empirical Antigravity session telemetry studies. Reconcile five core adaptation loci:
> 1. **The Orchestrator Cache Paradox:** Reconciling Lydia Hallie's *"pick model & effort at Turn 1 and never switch mid-session"* law (and Dec 2026 empirical Antigravity data showing mid-session swaps hit `0%` median cache hit / `10.2x` uncached spikes above `150K` context when `Orchestrator (Neon)` ping-pongs `Neon <-> Hydrogen`) against Google's Nov 2026 benchmark (`~24%` quota savings on multi-step edit-test loops). Establish context-depth thresholds (`<120K` multi-step execution bursts -> `Orchestrator (Neon)`; `>120K-150K` -> `/compact <checkpoint>` before frontier return, or lock standalone `Gemini 4 Neon` `high`/`medium`).
> 2. **Antigravity Cold-Start Tax & 4-Tier Context Hierarchy:** Adapting `CLAUDE.md` pruning and `claude-api-prompt-audit` to Antigravity's dual always-on files (`AGENTS.md` + `GEMINI.md`, `<500` tokens target), the hidden duplicate global injection trap (`~/.gemini/GEMINI.md` + `~/.gemini/config/GEMINI.md` both loading at Turn 1 and every `0%`-cache swap), situational `.agents/rules/*.md` (`glob`, `model_decision`, `manual`), on-demand Skills (`<5,000` tokens, critical rules front-loaded to survive bottom-truncation), `/mcp` toggling vs. zero-schema CLIs (`gh`, `gcloud`, `gdrive`), and avoiding the `agy --agent` custom-agent `4x` quota overhead.
> 3. **Sub-Threshold Command Output & Context Firewalls:** Translating the *"400 passing tests under the spill-to-disk threshold"* trap into committed quiet-reporter commands (`vitest --reporter=dot`, `pytest -q --tb=short`, `cargo test -q`, `jest --silent`), `.agents/hooks.json` JSON-stdout guards, `/btw` zero-history side forks (unique to Antigravity!), and isolated subagent firewalls (`research` read-only, `browser` pinned to `Gemini Flash`, `self`).
> 4. **Prefix Integrity & Warm-vs-Cold Session Lifecycle:** Mapping Claude Code's 1h/5m prompt cache TTL and warm compaction rules onto Antigravity's single-turn `/compact <focus>` (with separate *Checkpoint buffer* outside the active `/context` grid), `/clear` (alias `/new`), `/rewind` (alias `/undo`), and `/fork` + `/resume <id>`.
> 5. **Failure-Mode Diagnosis & Team/Enterprise Governance:** Adapting *"Didn't know enough (Model) vs. Didn't try hard enough (Effort)"* and `managed_settings` + OpenTelemetry (`cache_read` ratio, sawtooth vs. monotonic input curve, `auto_continue_at_usage_limit`) to Gemini 4 (`Hydrogen` / `Neon` `low|medium|high|xhigh`), `Stop` hooks (`{"decision": "continue"}` with `executionNum` cap), **Gemini Enterprise Standard/Plus** (`Google Cloud Console > Gemini Enterprise > Settings > AI developer tools`), `Settings > Models > AI Credit Overages` (`Never` vs. `Always`), and local Antigravity `transcript.jsonl` session autopsies.
>
> **Phase B — `/swarm` Execution & Deliverables:**
> Coordinate 4 non-overlapping `/swarm` workers (`researcher`, `tooling-author`, `skill-author`, `verifier`) to deliver `docs/improved-prompt.md`, `docs/hyperresearch-antigravity-adaptation.md`, `skills/max-agent/` (`SKILL.md`, 3 `references/*.md`, `scripts/agy_max_audit.py`, `assets/hooks.json`), `tests/test_agy_max_audit.py`, `README.md`, live `save_skill` install, passing QA checks, and a clean local commit on `main`.

---

## 3. Why the Raw Prompt Needed Upgrading

1. **Disambiguating the YouTube Clickbait Wrapper from the True Source Material:**
   The YouTube upload (`https://youtu.be/6M8Tzag16ls`) wrapped Lydia Hallie's 27-minute Anthropic webinar *"Maximizing Value from Claude Code"* inside a sensationalist `"50+ AI Agents in One Loop"` title and description. Relying on the video title or URL metadata alone would have produced an irrelevant multi-agent swarm wrapper instead of faithfully encoding Hallie's token-physics, KV-cache, effort-triage, cold-start pruning, subagent-firewall, and team-telemetry framework.

2. **Preventing Naive 1:1 Claude Code Porting Errors Across Five Antigravity Dialectical Tensions:**
   A literal find-and-replace (`CLAUDE.md -> GEMINI.md`) breaks in Google Antigravity (`agy`) because the platforms diverge mechanically at five critical loci:
   - **Prefix Locking vs. `Orchestrator` Mid-Thread Routing:** Hallie forbids mid-session model swaps; Antigravity's default `Orchestrator (Neon)` automatically switches `Neon <-> Hydrogen` inside one thread, delivering `~24%` savings at low depth (`<120K`) but causing `0%` median cache hits (`10.2x` uncached token spikes) when ping-ponging above `150K` context.
   - **Single `CLAUDE.md` vs. Antigravity's 4-Tier Hierarchy & Global Duplicate Trap:** Antigravity reads both `AGENTS.md` and `GEMINI.md`, suffers from a legacy vs. migrated global double-injection bug (`~/.gemini/GEMINI.md` + `~/.gemini/config/GEMINI.md`), enforces a `24 KB` (`~5,000`-token) per-file rule/preloaded-skill ceiling with bottom truncation alongside a shared `20,000`-token customization budget, and recently exhibited a documented `4x` quota spike on `agy --agent` custom agents (v1.5.17, Nov 26–30, 2026).
   - **Claude Code Exit-Code-2 Hooks vs. Antigravity JSON Stdin/Stdout Hooks:** Antigravity hooks do **not** loop via exit code `2` and `PostToolUse` always outputs `{}`. Retries require `Stop` outputting `{"decision": "continue", "reason": "..."}` gated by `executionNum >= 5`, and `PreInvocation` `metadata.user_markdown` triggers a Go protobuf reflection panic in v1.4.12–v1.5.24 / v2.35.2–v2.38.0 (`ScrubInternalFields`).
   - **Explicit `cache_control` TTLs vs. Implicit Caching, Checkpoint Buffers & `/btw`:** Antigravity exposes no user-tunable `5m`/`1h` TTL toggle (`PROMPT_CACHE_TTL`), tracks compacted checkpoints outside the active `/context` grid in a separate *Checkpoint buffer*, provides `/btw` for zero-history (though non-cache-reusing) read-only side forks, and binds `/rewind` to workspace file reversion in the CLI.
   - **Anthropic `managed_settings` + OTel vs. Gemini Enterprise & Local `transcript.jsonl`:** Antigravity enterprise teams govern models/billing via Google Cloud IAM, `Gemini Enterprise > Settings > AI developer tools`, `AI Credit Overages` (`Never`/`Always`), and Remote Agents `Turbo` safeguards, while developers rely on local `transcript.jsonl` parsers (`agy_max_audit.py`, `ccusage`, `agy-guard`) rather than Anthropic OTel dashboards.

3. **Harmonizing with Installed Antigravity Ecosystem Skills:**
   Both `burnrate` (model/effort multipliers `1x/2.5x/5x/8.6x` and pre-task routing) and `antigravity-optimizer` (permissions, sandbox, CI, hooks) already exist in `~/.gemini/skills/`. The improved prompt explicitly scopes `max-agent` to complement rather than contradict or duplicate them.

4. **Enforcing Non-Overlapping `/swarm` File Slices & Clean Workspace Isolation:**
   Assigning exclusive owned paths to `researcher`, `tooling-author`, `skill-author`, and `verifier` prevents parallel edit conflicts, while keeping the HyperResearch SQLite vault inside the conversation scratch directory keeps `.hyperresearch/` and `.codex/` artifacts out of the deliverable Git repository.

5. **Specifying Deterministic Verification & Ship Criteria:**
   Rather than subjective "looks good" completion, the upgraded prompt mandates 12+ stdlib-only `unittest` tests (including subprocess execution of `assets/hooks.json` against synthetic stdin), a zero-warning self-audit of `max-agent` via `agy_max_audit.py all --json`, live Antigravity `lookup_skill` + `get_skill_resources` checks across all 5 bundled resources, and HyperResearch provenance verification (`lint`, `citecheck`, `run finish`).
