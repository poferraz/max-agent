# Headless CI, Visual Verification, and Multi-Agent Scaling

Move from interactive steering to automated verification, headless CI autofix, layered review, and right-sized orchestration modes.

---

## 1. Milestone Prompting & `/browser` Visual Checks

- **Define verifiable milestones upfront:** Anchor prompts in real repository manifests (`package.json`, `pyproject.toml`, `Cargo.toml`), split large work into independently testable tasks, specify exact pass/fail criteria, and require real command output before claiming completion.
- **Verify UI changes visually with `/browser`:** Include `/browser` (or Browser use) screenshot, layout, and console-error checks as explicit acceptance criteria for frontend/UI tasks. Browser subagents default to **Gemini Flash** to preserve higher-tier quota—keep the Flash default unless complex visual reasoning strictly requires Neon (see `burnrate`).

---

## 2. Headless CI Autofix (`agy -p`) & PR Gatekeeping

Treat **GitHub PR + CI** as the universal quality gate so every autonomous run—local, Remote Agent, or CI-triggered—passes identical checks before merging:

- **Run headless Antigravity in CI (`agy -p`):** Invoke non-interactive single-shot diagnosis or autofix passes in workflows using `agy -p "..."` (or streaming JSON `--output-format stream-json` for structured CI logs), paired with `--effort low` on simple lint/format fixes to minimize quota burn.
- **Gate auto-merge strictly by risk:** Enable GitHub auto-merge **only** for low-risk mechanical PRs (docs, copy, isolated lockfile/dependency bumps with passing CI). Require human sign-off for product logic and high-risk paths.

---

## 3. `@verifier` & Risk-Tiered Human Review (`0 / 1 / 2`)

Layer independent AI verification ahead of human review, then allocate reviewer bandwidth by blast radius:

1. **Fresh-context `@verifier` pass:** In `/swarm` (or a dedicated review subagent), run an isolated `@verifier` that did not write the code—optionally pinned to a different model—to inspect test assertions for weakened/deleted checks, uncovered edge cases, and requirement gaps.
2. **Inspect test diffs first:** Open the Antigravity Review pane or run `/diff` and audit test changes before reading implementation code so regressions are not masked by altered assertions.
3. **Match human reviewers to risk tier:**

| Risk Tier | Example Changes | Required Human Reviewers | Automated Gate |
| --- | --- | --- | --- |
| **Low risk (`0`)** | Docs, comments, non-functional copy, trivial formatting | **`0`** | CI + `agy_max_audit.py` + `_tools/links.py` / unit tests |
| **Standard (`1`)** | Feature work, bug fixes, scoped refactors, non-critical configs | **`1`** | CI + `@verifier` + Review pane / `/diff` |
| **High risk (`2`)** | Auth, permissions, billing, migrations, security hooks, core infra | **`2`** | CI + multi-model `@verifier` + explicit rollback check |

---

## 4. Scaling Across Orchestration Modes

Match the Antigravity execution mode to task coupling, horizon, and context depth:

| Mode | Best Fit | Boundaries & Cross-Skill Rules |
| --- | --- | --- |
| **`Orchestrator (Neon)`** | Default for multi-file feature implementation and edit-test-build loops | Neon plans read-only and recovers errors; Hydrogen executes edits/tests. **Keep `<120K` context**—above `120K–150K`, warm-`/compact` before frontier return or switch to standalone `Gemini 4 Neon` (see `max-agent` `references/cacheonomics-and-prefix-mechanics.md`). Ignores `/effort`. |
| **Standalone `Gemini 4 Neon`** | Deep architecture, subtle race/concurrency bugs, complex reviews, `>150K` threads | Pair with `burnrate` effort multipliers (`low 1x`, `medium 2.5x`, `high 5x`, `xhigh 8.6x`); escalate to `/boost` only for one tightly coupled hard bug. |
| **`/goal`** | Long-running single-agent execution that iterates until acceptance criteria pass | Requires deterministic tests or `.agents/hooks.json` `Stop` gate (`executionNum >= 5`) plus `AI Credit Overages = Never` unless spillover is intended. |
| **`/swarm`** | `3+` genuinely independent slices with clear pass/fail checks + fresh `@verifier` | Check **`burnrate` 15x Gate** first (`+80.8–90.2%` on parallel reads vs `-39% to -70%` loss on sequential code); enforce exclusive file ownership and `Files, not telephone` outputs. |
| **`/teamwork`** | Multi-hour or multi-day initiatives needing scoping interviews and milestone gates | Use upfront scoping to split milestones into bounded PRs and compact checkpoints cleanly. |
