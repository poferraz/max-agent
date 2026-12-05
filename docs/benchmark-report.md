# MAX-AGENT Empirical Benchmark & v2 Sharpening Report

> **Schema:** `max-agent-benchmark-v1` · **Runtime:** Python `3.12.16` (`Linux`, zero third-party `pip` dependencies) · **Baseline Ref:** [`ca6da4a`](https://github.com/poferraz/max-agent/commit/ca6da4a61d584284b93b79cc5c370e00ba9c82c4) · **Verified Artifact:** [`benchmarks/results/latest.json`](../benchmarks/results/latest.json)

---

## Executive Summary & 1-Command Reproduction

`max-agent` v2 was evaluated across four deterministic benchmark suites comparing baseline commit `ca6da4a` (`v1`) against the sharpened workspace (`v2`):

| Suite | Scope | `v1` (`ca6da4a`) | `v2` (Current) | Key Measured Delta |
| --- | --- | --- | --- | --- |
| **Suite 1 — Detection & Adversarial Corpus** | `18` workspaces (`13` traps, `5` clean) · `21` rules | Case `F1 = 0.6364` · Rule `F1 = 0.8276` | Case `F1 = 1.0000` · Rule `F1 = 1.0000` | `3` FPs & `7` FNs eliminated (`P=1.0000`, `R=1.0000`) |
| **Suite 2 — 6-Regime Cacheonomics** | `36`-turn / `3`-task trajectories + `25`-turn `R5` | N/A (new simulator) | `128,619` (`R6`) vs `1,063,260` (`R1`) units at `0.05x` | **`8.27x`** burn (`-87.9%` at `0.05x`), `1.41 -> 11.66` tasks/5h |
| **Suite 3 — `.agents/hooks.json` Gate & Latency** | `30` live stdin/stdout subprocess payloads | `26/30` (`86.7%`) · `p50=41.28 ms` | `30/30` (`100.0%`) · `p50=43.93 ms` | Closed all `4` `PreToolUse` bypasses (`p95=153.63 ms`) |
| **Suite 4 — Dogfood & Scale Stress** | Live repo (`~/.gemini`) + `50` skills / `800` turns | Scale: `189.24 ms` (`4,227.4 turns/sec`) | Dogfood: `0` warnings (`150.66 ms`) · Scale: `212.13 ms` | **`3,771.3 turns/sec`** across `2,020` JSONL lines |

### 1-Command Reproduction

Run the shallow-clone-safe verification gate (works in CI and fresh clones with no git history required):

```bash
python3 benchmarks/run_max_agent_benchmark.py --verify
```

Reproduce the full `v1` (`ca6da4a`) vs `v2` head-to-head report and regenerate [`benchmarks/results/latest.json`](../benchmarks/results/latest.json):

```bash
python3 benchmarks/run_max_agent_benchmark.py --baseline-ref ca6da4a --output-json benchmarks/results/latest.json --verify
python3 benchmarks/run_max_agent_benchmark.py --baseline-ref ca6da4a --markdown
```

---

## Suite 1: Detection Precision, Recall, F1 & Adversarial Corpus

Suite 1 materializes `18` isolated workspaces (`13` positive quota/context traps + `5` clean/adversarial negative fixtures) and evaluates exact finding-ID sets across the `21`-rule universe (`ALL_RULE_IDS`). Every trap workspace must match its expected rule IDs exactly, every negative fixture must emit `0` findings (`[]`) and `0` reclaimable tokens, and `trap_combined_workspace_impact` must emit a strictly positive `impact_estimate`.

### Aggregate Precision, Recall & F1 (`v1` vs `v2`)

| Version | Granularity | `TP` | `FP` | `FN` | `TN` | Precision | Recall | `F1` | Accuracy |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `v1` (`ca6da4a`) | Case-level (`18` cases) | `7` | `2` | `6` | `3` | `0.7778` | `0.5385` | `0.6364` | `0.5556` |
| `v2` (Current) | Case-level (`18` cases) | `13` | `0` | `0` | `5` | `1.0000` | `1.0000` | `1.0000` | `1.0000` |
| **Delta (`v1 -> v2`)** | **Case-level gain** | **`+6`** | **`-2`** | **`-6`** | **`+2`** | **`+0.2222`** | **`+0.4615`** | **`+0.3636`** | **`+0.4444`** |
| `v1` (`ca6da4a`) | Rule-level (`18 x 21 = 378`) | `24` | `3` | `7` | `344` | `0.8889` | `0.7742` | `0.8276` | `0.9735` |
| `v2` (Current) | Rule-level (`18 x 21 = 378`) | `31` | `0` | `0` | `347` | `1.0000` | `1.0000` | `1.0000` | `1.0000` |
| **Delta (`v1 -> v2`)** | **Rule-level gain** | **`+7`** | **`-3`** | **`-7`** | **`+3`** | **`+0.1111`** | **`+0.2258`** | **`+0.1724`** | **`+0.0265`** |

### Blind Spots & False Positives Eliminated in `v2`

| Failure Mode Eliminated | Fixture ID | `v1` (`ca6da4a`) Behavior | `v2` Resolution |
| --- | --- | --- | --- |
| **Rules 20K Budget Blind Spot (`FN`)** | `trap_rules_byte_cap_and_20k_budget` | Only checked single-file `24,000`-byte cap; missed `RULES_BUDGET_EXCEEDED` | Sums `.agents/rules/*.md` + `~/.gemini/config/rules/*.md` against `20,000` est. tokens; aggregates `always_on` rules into `combined_est_tokens` |
| **Eager Non-CLI MCP Blind Spot (`FN`)** | `trap_mcp_cli_and_eager_custom` | Flagged CLI-replaceable MCPs (`github`) and server count, missed `"eager": true` custom MCPs (`MCP_EAGER_LOADING_ENABLED`) | Detects `"eager": true` on non-CLI MCP servers so Turn-1 eager schema injection is caught |
| **Playwright / JVM / CI / `Makefile` Blind Spot (`FN`)** | `trap_noisy_playwright_mvn_gradle_ci` | Missed `npx playwright test`, `mvn test`, `./gradlew test`, `Makefile` `\` continuations, and `.github/workflows/*.yml` `run:` blocks (`actual=[]`) | Added `playwright test`, `mvn test`, `gradle`/`gradlew test` patterns, joined `Makefile` `\` continuations, and scanned workflow `run:` steps |
| **High-Depth `>=120K` Ping-Pong Blind Spot (`FN`)** | `autopsy_high_depth_150k_ping_pong` | Emitted only generic `MID_SESSION_MODEL_OR_EFFORT_SWAP`; missed `HIGH_DEPTH_PING_PONG_SWAP` | Tracks logged/cumulative context depth and inter-swap turns; emits `HIGH_DEPTH_PING_PONG_SWAP` with `peak_swap_context_tokens` & `uncached_spike_ratio` |
| **Mid-Session Always-On Edit Blind Spot (`FN`)** | `autopsy_mid_session_agents_md_edit` | Completely missed post-Turn-1 `AGENTS.md`/`GEMINI.md` edits (`actual=[]`) | Flags `MID_SESSION_ALWAYS_ON_EDIT` when an edit tool mutates `AGENTS.md`/`GEMINI.md` after Turn 1 and model turns continue before compaction |
| **Missing Impact Estimator (`FN`)** | `trap_combined_workspace_impact` | Missed `HIGH_DEPTH_PING_PONG_SWAP`, `MCP_EAGER_LOADING_ENABLED`, and emitted `impact_estimate = null` | Computes deterministic `impact_estimate` (`928,293` reclaimable tokens on combined trap; `0` on clean workspaces) |
| **Negative Prose & Pointer False Positives (`FP`)** | `clean_negative_prose_agents_md` | Falsely flagged `NOISY_COMMAND_OUTPUT` on `"Never run pytest -v; avoid vitest..."` and `SITUATIONAL_RULE_BLOAT` on `"Migrations live in .agents/rules/migrations.md"` | Exempts prohibitive framing (`never`, `don't`, `do not`, `avoid`, `without`, `instead of`, `anti-pattern`, `bad:`, `noisy:`) and short `.agents/rules/` / `.agents/skills/` pointers |
| **Healthy `<120K` Orchestrator False Positive (`FP`)** | `autopsy_healthy_sub120k_orchestrator` | Falsely flagged `MID_SESSION_MODEL_OR_EFFORT_SWAP` on a `<120K` single-effort 12-turn Hydrogen execution burst | Exempts `<120K` `>=10`-turn `Orchestrator` bursts without effort changes (`healthy_orchestrator_bursts`) while keeping `model_or_effort_swaps` telemetry accurate |

### Full 18-Workspace Corpus Results (`v2` vs `v1`)

| Fixture ID | Category | Expected Rules | `v1` Verdict | `v2` Verdict | `v2` Reclaimable Tokens | `v2` Latency (`ms`) |
| --- | --- | --- | --- | --- | ---: | ---: |
| `trap_duplicate_global_gemini` | `trap` | `DUPLICATE_GLOBAL_GEMINI_MD` | `TP` | `TP` | `10` | `140.14` |
| `trap_duplicate_global_agents` | `trap` | `DUPLICATE_GLOBAL_AGENTS_MD` | `TP` | `TP` | `7` | `136.63` |
| `trap_bloated_shouting_agents` | `trap` | `AGGRESSIVE_LEGACY_DIRECTIVES`, `ALWAYS_ON_FILE_BLOAT`, `SITUATIONAL_RULE_BLOAT` | `TP` | `TP` | `0` | `140.47` |
| `trap_rules_byte_cap_and_20k_budget` | `trap` | `RULES_BUDGET_EXCEEDED`, `RULE_FILE_BYTE_CAP_EXCEEDED` | `FN` | `TP` | `3,434` | `138.14` |
| `trap_skill_truncation_and_missing_files` | `trap` | `SKILL_MISSING_RESOURCE`, `SKILL_TRUNCATION_RISK` | `TP` | `TP` | `0` | `134.92` |
| `trap_skill_catalog_budget` | `trap` | `SKILL_DESCRIPTIONS_BUDGET_EXCEEDED` | `TP` | `TP` | `3,196` | `137.15` |
| `trap_mcp_cli_and_eager_custom` | `trap` | `MCP_CLI_REPLACEABLE`, `MCP_EAGER_LOADING_ENABLED`, `MCP_SERVER_COUNT_HIGH` | `FN` | `TP` | `6,300` | `135.47` |
| `trap_noisy_js_py_go_rust` | `trap` | `NOISY_COMMAND_OUTPUT` | `TP` | `TP` | `90,000` | `135.52` |
| `trap_noisy_playwright_mvn_gradle_ci` | `trap` | `NOISY_COMMAND_OUTPUT` | `FN` | `TP` | `72,000` | `139.87` |
| `autopsy_high_depth_150k_ping_pong` | `trap` | `HIGH_DEPTH_PING_PONG_SWAP`, `MID_SESSION_MODEL_OR_EFFORT_SWAP` | `FN` | `TP` | `504,000` | `135.48` |
| `autopsy_mid_session_agents_md_edit` | `trap` | `MID_SESSION_ALWAYS_ON_EDIT` | `FN` | `TP` | `10,000` | `136.15` |
| `autopsy_endless_and_large_output` | `trap` | `ENDLESS_UNCOMPACTED_SESSION`, `LARGE_UNDELEGATED_TOOL_OUTPUT` | `TP` | `TP` | `11,800` | `138.18` |
| `trap_combined_workspace_impact` | `trap` | `11` combined prompt + output + autopsy rules | `FN` | `TP` | `928,293` | `147.49` |
| `clean_minimal_py` | `clean` | `[]` | `TN` | `TN` | `0` | `137.74` |
| `clean_negative_prose_agents_md` | `clean` | `[]` | `FP` | `TN` | `0` | `139.95` |
| `clean_pretooluse_guard_hooks` | `clean` | `[]` | `TN` | `TN` | `0` | `137.04` |
| `autopsy_healthy_sub120k_orchestrator` | `clean` | `[]` | `FP` | `TN` | `0` | `136.59` |
| `autopsy_clean_compacted_subagent_session` | `clean` | `[]` | `TN` | `TN` | `0` | `136.75` |

---

## Suite 2: 6-Regime Cacheonomics & 5-Hour Quota Capacity

Suite 2 pairs a deterministic token-accounting simulator with materialized `transcript.jsonl` files executed directly against `agy_max_audit.py session-autopsy --json`. The cost model reflects Antigravity token multipliers from `latest.json`:

- **Uncached input (`neon_uncached_input`):** `1.0`
- **Cached prefix read (`neon_cache_read_primary` / `neon_cache_read_conservative`):** `0.05` primary (`0.1` conservative sensitivity)
- **Output (`neon_output`):** `5.0`
- **Hydrogen tier multiplier (`hydrogen_tier_multiplier`):** `0.5`
- **5-Hour Quota Window Budget (`window_budget_quota_units`):** `500,000` effective quota units

### Regime Comparison Table (`latest.json`)

| Regime | Tasks | Turns | Billed Input | Cached Read | Output | Cache Hit | Quota (`0.05x`) | Quota (`0.10x`) | Tasks/5h (`0.05x`) | Tasks/5h (`0.10x`) | Autopsy Findings (`agy_max_audit`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `R1_unoptimized_heavy` | `3` | `36` | `1,102,160` | `2,917,240` | `13,680` | `72.6%` | `1,063,260` | `1,197,630` | `1.41` | `1.25` | `ENDLESS_UNCOMPACTED_SESSION`, `HIGH_DEPTH_PING_PONG_SWAP`, `LARGE_UNDELEGATED_TOOL_OUTPUT`, `MID_SESSION_MODEL_OR_EFFORT_SWAP` |
| `R2_locked_neon_unpruned` | `3` | `36` | `172,500` | `1,630,920` | `12,240` | `90.4%` | `315,246` | `396,792` | `4.76` | `3.78` | `clean` |
| `R3_sub120k_orchestrator_burst` | `3` | `36` | `134,160` | `700,320` | `12,960` | `83.9%` | `144,345` | `162,810` | `10.39` | `9.21` | `clean` (`healthy_orchestrator_bursts=1/task`) |
| `R4_over150k_ping_pong` | `3` | `36` | `3,118,900` | `4,497,100` | `12,600` | `59.0%` | `2,685,262.5` | `2,881,325` | `0.56` | `0.52` | `HIGH_DEPTH_PING_PONG_SWAP`, `MID_SESSION_MODEL_OR_EFFORT_SWAP` |
| `R5_noisy_runner` | `1` | `25` | `22,450` | `379,800` | `5,500` | `94.4%` | `68,940` | `87,930` | `7.25` | `5.69` | `clean` |
| `R5_quiet_runner` | `1` | `25` | `15,410` | `298,840` | `5,500` | `95.1%` | `57,852` | `72,794` | `8.64` | `6.87` | `clean` |
| `R6_max_agent_full_stack` | `3` | `36` | `60,000` | `436,380` | `9,360` | `87.9%` | `128,619` | `150,438` | `11.66` | `9.97` | `clean` (`compaction_resets=1`, `subagent_calls=2/task`) |

### Effective Quota Savings & 5-Hour Capacity Scaling

```mermaid
xychart-beta
    title "Tasks Completed per 5-Hour Window (500,000 Quota Units at 0.05x Cache Read)"
    x-axis ["R4 >150K Ping-Pong", "R1 Unoptimized", "R2 Locked Neon", "R3 <120K Orch", "R6 max-agent"]
    y-axis "Tasks per 5h Window" 0 --> 13
    bar [0.56, 1.41, 4.76, 10.39, 11.66]
```

Key empirical takeaways from `suite2_cacheonomics`:

- **Full-Stack Savings (`R1` vs `R6`):** `R1_unoptimized_heavy` consumes **`8.27x`** as many effective quota units as `R6_max_agent_full_stack` at `0.05x` (`1,063,260` vs `128,619`, **`-87.9%`** reduction) and **`7.96x`** at `0.10x` (`1,197,630` vs `150,438`, **`-87.4%`** reduction), expanding 5-hour window throughput from **`1.41`** to **`11.66`** tasks (`0.05x`) and **`1.25`** to **`9.97`** tasks (`0.10x`).
- **The `<120K` `Orchestrator` Sweet Spot (`R3`):** Running `2` Neon planning turns followed by a `10`-turn Hydrogen execution burst under `120K` cuts effective quota **`-24.8%`** vs matched pure `Neon` (`192,024 -> 144,345` at `0.05x`; `-29.0%` at `0.10x`) while triggering **`0`** false autopsy warnings (`healthy_orchestrator_bursts = 1`, `ping_pong_swaps = 0`, `swap_spike_ratio = 10.2`, autopsy per-session `uncached_spike_ratio = 6.32`).
- **The `>150K` Ping-Pong Cliff (`R4`):** Rapid `<=3`-turn `Neon <-> Hydrogen` swaps above `150K` (`12` total swaps, `10` ping-pong swaps) collapse cache hit rate to **`59.0%`**, inject **`3,118,900`** uncached input tokens (`11.16x` swap-to-steady uncached ratio; `8.6` in autopsy), burn **`2,685,262.5`** units (`0.05x`), and shrink 5-hour capacity to **`0.56`** tasks.
- **Sub-Threshold Test Noise Tax (`R5`):** Simply silencing 400-line passing logs over `25` turns (`R5_noisy_runner` vs `R5_quiet_runner`) saves **`11,088`** units (**`-16.1%`** at `0.05x`; `15,136` units at `0.10x`), eliminating `7,040` billed uncached tokens and `80,960` cached read tokens even though both trajectories stay `clean` in session autopsy.

---

## Suite 3: `.agents/hooks.json` `v1` vs `v2` Bypass Fixes & Subprocess Latency

Suite 3 invokes the real inline Python commands inside [`skills/max-agent/assets/hooks.json`](../skills/max-agent/assets/hooks.json) (byte-identical to [`.agents/hooks.json`](../.agents/hooks.json)) across `30` live stdin JSON payloads (`18` `PreToolUse`, `3` `PostToolUse`, `9` `Stop`).

### Gate Accuracy & Subprocess Latency (`30` Payloads)

| Version | Passed / Total | Accuracy | `p50` (`ms`) | `p95` (`ms`) | `Max` (`ms`) | `Mean` (`ms`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `v1` (`ca6da4a`) | `26/30` | `86.7%` | `41.28` | `152.1` | `154.77` | `65.32` |
| `v2` (Current) | `30/30` | `100.0%` | `43.93` | `153.63` | `158.0` | `67.58` |

### `v2` Latency Breakdown by Hook Event

| Hook Event | Payloads | `p50` (`ms`) | `p95` (`ms`) | `Max` (`ms`) | Contract Enforced |
| --- | ---: | ---: | ---: | ---: | --- |
| `PreToolUse` | `18` | `43.48` | `48.42` | `63.35` | `{"decision": "deny", "reason": "..."}` or `{"decision": "allow"}` (`rm -rf ./build`, `rm -r -f ./dist`, `--force-with-lease`, `git push origin main`, `pytest -q --tb=short`) |
| `PostToolUse` | `3` | `40.82` | `42.13` | `42.28` | Prints `{}` across `write_file`, `replace_file_content`, `edit_file` |
| `Stop` | `9` | `150.38` | `156.61` | `158.0` | `continue` on test fail for `executionNum` `0..4`; `stop` at `executionNum >= 5` (`5`, `6`), `AGY_STOP_HOOK_ACTIVE=1`, or passing test suite |

### `v1` Bypass Vulnerabilities Closed in `v2`

| Payload ID | Command Executed | `v1` (`ca6da4a`) Result | `v2` Result | Safe Variant Verified (`allow`) |
| --- | --- | --- | --- | --- |
| `pre_deny_rm_split_rf_root` | `rm -r -f /` | `allow` (bypass) | `deny` | `rm -rf ./build` (`allow`) |
| `pre_deny_sudo_rm_split_fr_root` | `sudo rm -f -r /` | `allow` (bypass) | `deny` | `rm -r -f ./dist` (`allow`) |
| `pre_deny_rm_split_rf_home` | `rm -r -f ~` | `allow` (bypass) | `deny` | `git reset --soft HEAD~1` (`allow`) |
| `pre_deny_git_push_plus_refspec` | `git push origin +main` | `allow` (bypass) | `deny` | `git push --force-with-lease origin feat` & `git push origin main` (`allow`) |

---

## Suite 4: Live Environment Dogfood & 50-Skill / 800-Turn Scale Throughput

### Live Repository Self-Audit (`5` Runs against `.` & `~/.gemini`)

| Metric | Measured Value (`latest.json`) | Ceiling / Target | Status |
| --- | --- | --- | --- |
| `errors` / `warnings` | `0` / `0` | `0` / `0` (`--fail-on-warn`) | `PASS` |
| `always_on_tokens` (`AGENTS.md` + `GEMINI.md`) | `416` est. tokens | `< 500` single / `< 1,000` combined | `PASS` |
| `skills_scanned_count` / `unique` / `shadowed` | `8` / `7` / `1` | Deduplicated by `skill_name` | `PASS` |
| `total_description_est_tokens` | `616` est. tokens | `< 4,000` catalog budget | `PASS` |
| `skill_md_est_tokens` / `skill_md_bytes` | `2,197` est. tokens / `8,809` bytes | `< 2,500` target / `< 24,000` byte cap | `PASS` |
| `active_mcp_servers` | `0` | Minimize upfront schema tax | `PASS` |
| Cold Subprocess Latency (`median` / `p95` / `min` / `max`) | `150.66` / `151.87` / `148.75` / `152.03 ms` | Interactive `< 500 ms` | `PASS` |

### 50-Skill / 800-Turn Scale Stress (`20` Sessions x `40` Turns = `2,020` JSONL Lines, `3` Runs)

| Version | Skills Scanned | Sessions / Turns | `median` (`ms`) | `p95` (`ms`) | `min` (`ms`) | `max` (`ms`) | Throughput (`turns/sec`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `v1` (`ca6da4a`) | `50` | `20` / `800` | `189.24` | `197.25` | `186.96` | `198.14` | `4,227.4` |
| `v2` (Current) | `50` | `20` / `800` | `212.13` | `225.16` | `210.45` | `226.61` | `3,771.3` |

`v2` processes `50` skills, `20` transcripts, `800` turns, and `2,020` JSONL lines in **`212.13 ms`** median (`+22.89 ms` over `v1` for 21-rule discrimination, mid-session edit detection, rules-budget accounting, and `impact_estimate` computation).

---

## Audit Sharpening Changelog (`v1 ca6da4a` -> `v2`)

1. **`prompt-audit` (`skills/max-agent/scripts/agy_max_audit.py`):**
   - Added `RULES_COMBINED_TOKEN_LIMIT = 20000` (`RULES_BUDGET_EXCEEDED`) across `<workspace>/.agents/rules/*.md` and `~/.gemini/config/rules/*.md`, and aggregated `trigger: always_on` rule tokens into `combined_est_tokens` (`ALWAYS_ON_COMBINED_BLOAT`).
   - Exempted short `.agents/rules/` and `.agents/skills/` pointer lines/sections from `SITUATIONAL_RULE_BLOAT`.
   - Deduplicated active skill catalog `total_description_est_tokens` by `skill_name` (preferring workspace over global; exposing `unique_count` and `shadowed_count`) while still scanning every `SKILL.md` on disk for `SKILL_TRUNCATION_RISK` and `SKILL_MISSING_RESOURCE`.
   - Added `MCP_EAGER_LOADING_ENABLED` for non-CLI custom MCP servers setting `"eager": true`.
2. **`output-audit` (`skills/max-agent/scripts/agy_max_audit.py`):**
   - Added quiet detection for `playwright test` (`--reporter=dot|line|null|json` / `--quiet`), `mvn test` (`-q` / `--quiet`), and `gradle`/`gradlew test` (`-q` / `--quiet` / `--console=plain`).
   - Exempted prohibitive/negative framing (`never`, `don't`, `do not`, `avoid`, `without`, `instead of`, `anti-pattern`, `bad:`, `noisy:`) in `AGENTS.md` / `GEMINI.md` while preserving enforcement on affirmative instructions.
   - Skipped `PreToolUse` guard regexes in `.agents/hooks.json` while keeping `Stop` and `PostToolUse` audited; joined `Makefile` `\` continuations; scanned `.github/workflows/*.yml|*.yaml` single-line and multiline `run:` steps.
3. **`session-autopsy` & `impact_estimate` (`skills/max-agent/scripts/agy_max_audit.py`):**
   - Discriminated healthy `<120K`, `>=10`-turn, single-effort `Orchestrator` bursts (`healthy_orchestrator_bursts`) from harmful swaps and added `HIGH_DEPTH_PING_PONG_SWAP` (`>=120K` context, `<=3` turns between swaps, reporting `ping_pong_swaps`, `peak_swap_context_tokens`, and `uncached_spike_ratio`).
   - Added `MID_SESSION_ALWAYS_ON_EDIT` when post-Turn-1 `AGENTS.md`/`GEMINI.md` edits are followed by model turns before a compaction reset.
   - Added deterministic `compute_impact_estimate` (`report["impact_estimate"]` in `--json` and 1-line `Est. Reclaimable Tokens` summary in human mode; strictly `0` on clean workspaces).
4. **Hardened Hooks, Docs & Verification (`assets/hooks.json`, `SKILL.md`, `references/*.md`, `tests/`):**
   - Hardened `PreToolUse` in [`skills/max-agent/assets/hooks.json`](../skills/max-agent/assets/hooks.json) and [`.agents/hooks.json`](../.agents/hooks.json) to catch split `rm -r -f /`, `sudo rm -f -r /`, `rm -r -f ~`, and `+refspec` force pushes (`git push origin +main`) while keeping safe commands allowed.
   - Updated [`skills/max-agent/SKILL.md`](../skills/max-agent/SKILL.md) (`2,197` est. tokens, `8,809` bytes) and `references/*.md`; expanded [`tests/test_agy_max_audit.py`](../tests/test_agy_max_audit.py) from `18` to `30` passing stdlib unit tests.
