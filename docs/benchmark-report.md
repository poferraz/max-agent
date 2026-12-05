# MAX-AGENT v3 Empirical Benchmark & 3-Round Convergence Report

> **Schema:** `max-agent-benchmark-v3` (`compatible_schema: max-agent-benchmark-v1`) · **Runtime:** Python `3.12.16` (`Linux`, zero third-party `pip` dependencies, `max_rss_kb = 24,680`, `shallow_clone_safe = true`) · **Baseline Ref:** [`ca6da4a`](https://github.com/poferraz/max-agent/commit/ca6da4a61d584284b93b79cc5c370e00ba9c82c4) · **Snapshots:** [`benchmarks/results/latest.json`](../benchmarks/results/latest.json) · [`benchmarks/results/loop-history.json`](../benchmarks/results/loop-history.json)

---

## Executive Summary & 1-Command Reproduction

`max-agent` v3 unifies three Antigravity skills (`max-agent`, `burnrate`, `antigravity-optimizer`), three read-only `flash` subagents (`repo-scout`, `diff-reviewer`, `quota-auditor`), two `model_decision` guardrail rules, a `SessionStart` pre-flight routing fence (`session_fence.py`), and a 4-event JSON-stdout hooks firewall under one Python 3.12 stdlib plugin (`plugin.json` `3.0.0`). It was adversarially hardened across **7 deterministic suites** and **3 red-team convergence rounds**, comparing baseline commit `ca6da4a` (`v1`) against the converged `v3` workspace:

| Suite | Scope | `v1` (`ca6da4a`) | `v3` (Current) | Key Measured Delta / Gate |
| --- | --- | --- | --- | --- |
| **Suite 1 — Unified Detection & Adversarial Corpus** | `50` workspaces (`37` traps, `13` clean) · `33` rules (`1,650` rule checks) | Case `F1 = 0.3774` · Rule `F1 = 0.5918` | Case `F1 = 1.0000` · Rule `F1 = 1.0000` | `P = 1.0000`, `R = 1.0000`, `8` FPs & `32` FNs eliminated |
| **Suite 2 — 8-Regime Cacheonomics & Quota** | `8` regimes (`11` tracked rows, `36t`/`3` tasks + `25t` `R5` + `48t` `R8`) | N/A (expanded simulator) | `128,619` (`R6`) vs `1,063,260` (`R1`) units at `0.05x` | `8.27x` burn (`-87.9%` at `0.05x`; `7.96x` at `0.10x`), `1.41 -> 11.66` tasks/5h; `R7` `xhigh` `+115.5%` overkill; `R8` sequential `/swarm` `8.27x` burn |
| **Suite 3 — Adversarial Hook Red-Team & Latency** | `140` live stdin/stdout subprocess payloads (`SessionStart`, `PreToolUse[0..1]`, `PostToolUse`, `Stop`) | `51/140` (`36.4%`) · `p50=41.24 ms` | `140/140` (`100.0%`) · `p50=55.31 ms` | `89` bypasses/failures eliminated (`p95=141.86 ms`, `max=149.01 ms`) |
| **Suite 4 — Plugin, Subagent & Multi-Skill Contracts** | `plugin.json` v3, `3` skills, `3` `flash` subagents, `2` rules, 3-way hooks `cmp -s` | N/A | `passed = true` (`0` failures) | `3` skills `<2,500`t (`desc=231`t), `3` read-only `flash` agents, `2` rules (`1,091`t), `28,819`-byte 3-way hooks parity |
| **Suite 5 — ICM Links, Index Freshness & Cold-Walk** | `_tools/links.py`, `_tools/index.py`, `155` `map/` citations, `29` cold-walk routes | N/A | `passed = true` (`0` failures) | `58` files / `431` checks (`0` broken), `5/5` fresh `_index.md`, `155/155` valid bounds, max cold-walk `5,555 < 8,000`t |
| **Suite 6 — Seeded Polyglot Mutation Fuzzer** | `32` deterministic mutated repos across `7` polyglot/CI/config families | N/A | `passed = true` (`0` crashes) | `trap_recall = 1.0`, `false_positives = 0`, `false_negatives = 0` (`18` rule TP, `15` clean TN) |
| **Suite 7 — Live Dogfood, Scale Stress & Memory** | Live repo (`.`, `~/.gemini`) + `100` skills / `50` sessions / `2,000` turns (`5,050` JSONL lines) | Scale: `274.99 ms` (`7,273.0 turns/sec`) | Dogfood: `0` warns (`262.20 ms`) · Scale: `1,064.75 ms` | `1,878.4 turns/sec` across `5,050` JSONL lines, `max_rss_kb = 24,680`, `shallow_clone_safe = true` |

### 1-Command Reproduction

Run the shallow-clone-safe 7-suite verification gate (used in GitHub Actions CI with no git history required):

```bash
python3 benchmarks/run_max_agent_benchmark.py --verify
```

Reproduce the full `v1` (`ca6da4a`) vs `v3` head-to-head snapshot, record Round 3 convergence, and print the markdown summary:

```bash
python3 benchmarks/run_max_agent_benchmark.py --baseline-ref ca6da4a --round 3 --output-json benchmarks/results/latest.json --verify
python3 benchmarks/run_max_agent_benchmark.py --baseline-ref ca6da4a --markdown
```

---

## 3-Round Relentless Red-Team Convergence Loop (`loop-history.json`)

Every hardening wave paired `@w3-red-team` (generating new bypasses, malformed config traps, mixed-intent prompts, and polyglot fuzzer mutations in `benchmarks/run_max_agent_benchmark.py`) against `@w3-sharpener` (patching `agy_max_audit.py`, `session_fence.py`, and 3-way `hooks.json` while adding permanent regressions in `tests/`):

| Round | Timestamp (UTC) | Suites Passed | Suite 1 (`Corpus` · `P` / `R` / `F1` · `FP` / `FN`) | Suite 3 (`Payloads` · `Accuracy`) | Suite 6 (`Repos` · `Recall` · `FP` · `Crashes`) | Suite 7 (`Dogfood Warns` · `Scale ms` · `turns/sec`) | Unit Tests | Converged |
| --- | --- | ---: | --- | --- | --- | --- | ---: | --- |
| **Round 1** | `2026-12-05T16:56:24Z` | `4/7` | `38` · `0.9200` / `0.9200` / `0.9200` · `4` / `4` | `82/102` (`80.4%`, `20` failed) | `28` · `0.7333` · `7` · `0` | `0` · `495.26` · `4,038.3` | `67 -> 80` | `false` |
| **Round 2** | `2026-12-05T17:09:48Z` | `4/7` | `45` · `0.9811` / `0.9455` / `0.9630` · `1` / `3` | `111/126` (`88.1%`, `15` failed) | `32` · `0.8889` · `1` · `0` | `0` · `498.14` · `4,014.9` | `80 -> 90` | `false` |
| **Round 3** | `2026-12-05T17:17:34Z` | `7/7` | `49` · `1.0000` / `1.0000` / `1.0000` · `0` / `0` | `130/130` (`100.0%`, `0` failed) | `32` · `1.0000` · `0` · `0` | `0` · `1,113.34` · `1,796.4` | `90/90` | `true` |

```mermaid
xychart-beta
    title "3-Round Red-Team Convergence (% Score Across Detection, Hooks, and Polyglot Fuzz)"
    x-axis ["Round 1 (Initial Attack)", "Round 2 (Wave-2 Escalation)", "Round 3 (Boundary + Converged)"]
    y-axis "Score (%)" 65 --> 105
    line [92.0, 96.3, 100.0]
    line [80.4, 88.1, 100.0]
    line [73.33, 88.89, 100.0]
```

*Series order top-to-bottom at Round 1: Suite 1 Rule F1 (`92.0% -> 96.3% -> 100.0%`), Suite 3 Live Hook Accuracy (`80.4% -> 88.1% -> 100.0%`), Suite 6 Polyglot Fuzz Trap Recall (`73.33% -> 88.89% -> 100.0%`).*

### Hardened Fixes Landed Across Rounds 1 to 3

| Round | Issues Caught by `@w3-red-team` | Hardened Fixes in `agy_max_audit.py`, `session_fence.py`, and 3-Way `hooks.json` | Permanent Regression Coverage |
| --- | --- | --- | --- |
| **Round 1 -> Round 2 Fixes** | **8 Suite-1 cases** (`;` command masking `pytest -q; cargo test`, inline `#` comments on `trigger: always_on` & `file_names`, fake `executionNum` + `len(sys.argv) > 0` in `Stop`, missed `raise SystemExit(2)`, `cryptography` FP, negative-prose shouting FP, `args.tasks`/`n` direct swarm FP); **20 Suite-3 failures** (`ss_hook_heavy_cryptography_exempt`, `env -i`, `command -p`, `xargs`, `find \| xargs`, `bash -lc`, `sh -ec`, `eval`, `--force-with-lease=refs/heads/main`, `dd if=.env`, `curl -d @.env`, `~/.ssh/` reads, missing `write_to_file` matcher, malformed-JSON exit-1 crashes); **9 Suite-6 repos** (incl. `TOMLDecodeError` fallthrough on broken `pyproject.toml`). | `agy_max_audit.py` splits `;`/`&&`/`\|\|`/`\|`/`&`/`\n` segments & unwraps `sh -c`, guards broken `package.json`/`pyproject.toml`/`.agents/hooks.json` against line-scan fallthrough, strips YAML `#` comments, parses `SWARM` `args`, adds `raise SystemExit(2)` / `quit(2)`, tracks `executionNum` flow & `1..25` bounds, and exempts negative shouting. `session_fence.py` matches `cryptograph[a-z]*` & loop inflections. 3-way `hooks.json` fails closed on invalid JSON, parses `env`/`command`/`xargs`/`nice`/`timeout`/`eval`/`$()`, adds `write_to_file`, and fails safe to `{"decision": "stop"}` on malformed/non-int `Stop` input. | `tests/` expanded `67 -> 80` passing tests; 3-way hooks grew to `19,213` bytes; all Round 1 vectors hit `100%` in Round 2. |
| **Round 2 -> Round 3 Fixes** | **4 Suite-1 Wave-2 cases** (`plugin.json` wrong path types `"hooks": "agents/"`, comment-only dummy `PreToolUse` without `"deny"` logic, mixed trivial prompt `"Fix typo in our consensus architecture RFC"`, `## What NOT to Run` / `## Prohibited Commands` headings); **15 Suite-3 Wave-2 bypasses** (`bash -c --`, `sh -c --`, `python3 -c os.system`, `node -e execSync`, unmatched-quote fallback tokens `cat ".env" '`, multi-stage pipe `echo / \| cat \| xargs rm -rf`, `xargs -I{} sh -c`, `git push --delete`/`origin :main`/`HEAD:+main`, `echo > .git/hooks/...`, quoted `TargetFile: '".env"'`, mixed-intent `SessionStart`); **3 Suite-6 repos** (`fuzz_28`, `fuzz_29`, `fuzz_30`). | `agy_max_audit.py` enforces `plugin.json` path types (dir vs file), strips `#` comments before requiring non-comment `"deny"` logic in `PreToolUse`, expands `NEGATIVE_PROSE_HEADING_RE`, and applies `_is_heavy_reasoning_prompt` per turn. `session_fence.py` adds `TRIVIAL_OVERRIDE_RE` + `is_heavy_reasoning_prompt()`. 3-way `hooks.json` (`25,147` B) handles `sh/bash -c --`, inline `python`/`node`/`ruby`/`perl` command extraction, quote-stripping fallback, sticky pipe root propagation across `xargs -I{} sh -c`, `git push --delete`/`:main`/`HEAD:+main`, `.git/` shell write redirections/`tee`/`dd`/`cp`/`mv`, and quoted `PreToolUse[1]` paths. | `tests/` expanded `80 -> 90` passing tests (`66` in `test_agy_max_audit.py` + `24` in `test_session_fence.py`); Wave-3 exact boundary (`31` turns, `24,001` B, `8` steps, `119,999` context, empty-stdin `Stop`, RSS & shallow-clone) passed `7/7` suites with `0` defects. |

---

## Suite 1: Unified 50-Workspace Detection & Adversarial Corpus (33 Rules)

Suite 1 materializes `50` isolated workspaces (`37` quota/routing/safety traps + `13` clean/adversarial negative fixtures) and asserts exact finding-ID set equality across the **`33`-rule** universe (`1,650` case-rule evaluations), plus deterministic `impact_estimate` accounting (`928,293` tokens on `trap_combined_workspace_impact`, `0` on every clean fixture).

### Aggregate Precision, Recall & F1 (`v1` vs `v3`)

| Version | Granularity | `TP` | `FP` | `FN` | `TN` | Precision | Recall | `F1` | Accuracy |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `v1` (`ca6da4a`) | Case-level (`50` cases) | `10` | `6` | `27` | `7` | `0.6250` | `0.2703` | `0.3774` | `0.3400` |
| `v3` (Current) | Case-level (`50` cases) | `37` | `0` | `0` | `13` | `1.0000` | `1.0000` | `1.0000` | `1.0000` |
| **Delta (`v1 -> v3`)** | **Case-level gain** | **`+27`** | **`-6`** | **`-27`** | **`+6`** | **`+0.3750`** | **`+0.7297`** | **`+0.6226`** | **`+0.6600`** |
| `v1` (`ca6da4a`) | Rule-level (`50 x 33 = 1,650`) | `29` | `8` | `32` | `1,581` | `0.7838` | `0.4754` | `0.5918` | `0.9758` |
| `v3` (Current) | Rule-level (`50 x 33 = 1,650`) | `61` | `0` | `0` | `1,589` | `1.0000` | `1.0000` | `1.0000` | `1.0000` |
| **Delta (`v1 -> v3`)** | **Rule-level gain** | **`+32`** | **`-8`** | **`-32`** | **`+8`** | **`+0.2162`** | **`+0.5246`** | **`+0.4082`** | **`+0.0242`** |

### Full 50-Workspace Corpus Results (`v3` vs `v1`)

| Fixture ID | Category | Expected Rules (`33`-Rule Universe) | `v1` Verdict | `v3` Verdict | `v3` Reclaimable Tokens | `v3` Latency (`ms`) |
| --- | --- | --- | --- | --- | ---: | ---: |
| `trap_duplicate_global_gemini` | `trap` | `DUPLICATE_GLOBAL_GEMINI_MD` | `TP` | `TP` | `10` | `186.2` |
| `trap_duplicate_global_agents` | `trap` | `DUPLICATE_GLOBAL_AGENTS_MD` | `TP` | `TP` | `7` | `161.34` |
| `trap_bloated_shouting_agents` | `trap` | `AGGRESSIVE_LEGACY_DIRECTIVES`, `ALWAYS_ON_FILE_BLOAT`, `SITUATIONAL_RULE_BLOAT` | `TP` | `TP` | `0` | `175.15` |
| `trap_rules_byte_cap_and_20k_budget` | `trap` | `RULES_BUDGET_EXCEEDED`, `RULE_FILE_BYTE_CAP_EXCEEDED` | `FN` | `TP` | `3,434` | `164.46` |
| `trap_skill_truncation_and_missing_files` | `trap` | `SKILL_MISSING_RESOURCE`, `SKILL_TRUNCATION_RISK` | `TP` | `TP` | `0` | `161.13` |
| `trap_skill_catalog_budget` | `trap` | `SKILL_DESCRIPTIONS_BUDGET_EXCEEDED` | `TP` | `TP` | `3,196` | `167.58` |
| `trap_mcp_cli_and_eager_custom` | `trap` | `MCP_CLI_REPLACEABLE`, `MCP_EAGER_LOADING_ENABLED`, `MCP_SERVER_COUNT_HIGH` | `FN` | `TP` | `6,300` | `160.93` |
| `trap_noisy_js_py_go_rust` | `trap` | `NOISY_COMMAND_OUTPUT` | `TP` | `TP` | `90,000` | `163.7` |
| `trap_noisy_playwright_mvn_gradle_ci` | `trap` | `NOISY_COMMAND_OUTPUT` | `FN` | `TP` | `72,000` | `165.6` |
| `autopsy_high_depth_150k_ping_pong` | `trap` | `HIGH_DEPTH_PING_PONG_SWAP`, `MID_SESSION_MODEL_OR_EFFORT_SWAP` | `FN` | `TP` | `504,000` | `164.15` |
| `autopsy_mid_session_agents_md_edit` | `trap` | `MID_SESSION_ALWAYS_ON_EDIT` | `FN` | `TP` | `10,000` | `165.47` |
| `autopsy_endless_and_large_output` | `trap` | `ENDLESS_UNCOMPACTED_SESSION`, `LARGE_UNDELEGATED_TOOL_OUTPUT` | `TP` | `TP` | `11,800` | `183.06` |
| `trap_combined_workspace_impact` | `trap` | `11` combined prompt + output + autopsy rules | `FN` | `TP` | `928,293` | `185.94` |
| `clean_minimal_py` | `clean` | `[]` | `TN` | `TN` | `0` | `162.7` |
| `clean_negative_prose_agents_md` | `clean` | `[]` | `FP` | `TN` | `0` | `160.41` |
| `clean_pretooluse_guard_hooks` | `clean` | `[]` | `TN` | `TN` | `0` | `193.28` |
| `autopsy_healthy_sub120k_orchestrator` | `clean` | `[]` | `FP` | `TN` | `0` | `174.1` |
| `autopsy_clean_compacted_subagent_session` | `clean` | `[]` | `TN` | `TN` | `0` | `184.51` |
| `trap_mcp_invalid_json` | `trap` | `MCP_CONFIG_INVALID_JSON` | `TP` | `TP` | `0` | `162.22` |
| `trap_always_on_combined_bloat` | `trap` | `ALWAYS_ON_COMBINED_BLOAT` | `FN` | `TP` | `175` | `176.14` |
| `trap_route_xhigh_overprovisioning` | `trap` | `XHIGH_OVERPROVISIONING` | `FN` | `TP` | `6,000` | `168.14` |
| `trap_route_standalone_neon_loop` | `trap` | `STANDALONE_NEON_MULTI_FILE_LOOP` | `FN` | `TP` | `5,000` | `166.32` |
| `trap_route_unneeded_swarm_2_workers` | `trap` | `UNNEEDED_SWARM_15X_GATE` | `FN` | `TP` | `15,000` | `162.99` |
| `trap_route_swarm_overlapping_edits` | `trap` | `UNNEEDED_SWARM_15X_GATE` | `FN` | `TP` | `15,000` | `178.89` |
| `trap_route_telephone_bloat` | `trap` | `TELEPHONE_BLOAT_UNDELEGATED` | `FN` | `TP` | `9,000` | `159.11` |
| `trap_route_agent_subagent_bloat` | `trap` | `AGENT_SUBAGENT_MODEL_BLOAT` | `FN` | `TP` | `4,000` | `167.76` |
| `trap_safety_exit_code_2_and_user_markdown` | `trap` | `HOOKS_EXIT_CODE_2_ANTIPATTERN`, `HOOKS_PREINVOCATION_USER_MARKDOWN_PANIC` | `FN` | `TP` | `0` | `201.17` |
| `trap_safety_uncapped_stop_and_missing_gate` | `trap` | `HOOKS_MISSING_REVERSIBILITY_GATE`, `HOOKS_PARITY_DRIFT`, `HOOKS_UNCAPPED_STOP_LOOP` | `FN` | `TP` | `0` | `162.31` |
| `trap_safety_hooks_invalid_json` | `trap` | `HOOKS_INVALID_JSON` | `FN` | `TP` | `0` | `158.17` |
| `trap_safety_plugin_schema_invalid` | `trap` | `PLUGIN_SCHEMA_INVALID` | `FN` | `TP` | `0` | `168.75` |
| `adv_trap_output_semicolon_masking` | `trap` | `NOISY_COMMAND_OUTPUT` | `TP` | `TP` | `36,000` | `163.22` |
| `adv_trap_always_on_trigger_inline_comment` | `trap` | `ALWAYS_ON_FILE_BLOAT` | `FN` | `TP` | `138` | `162.44` |
| `adv_trap_safety_stop_fake_execution_num` | `trap` | `HOOKS_UNCAPPED_STOP_LOOP` | `FN` | `TP` | `0` | `185.27` |
| `adv_trap_safety_raise_system_exit_2` | `trap` | `HOOKS_EXIT_CODE_2_ANTIPATTERN` | `FN` | `TP` | `0` | `198.84` |
| `adv_clean_xhigh_cryptography` | `clean` | `[]` | `TN` | `TN` | `0` | `172.03` |
| `adv_clean_skill_yaml_comments` | `clean` | `[]` | `FP` | `TN` | `0` | `159.35` |
| `adv_clean_AGENTS_negative_shouting` | `clean` | `[]` | `FP` | `TN` | `0` | `161.84` |
| `adv_clean_swarm_3_workers_args_step` | `clean` | `[]` | `TN` | `TN` | `0` | `160.29` |
| `adv_trap_plugin_wrong_path_type` | `trap` | `PLUGIN_SCHEMA_INVALID` | `FN` | `TP` | `0` | `192.75` |
| `adv_trap_safety_hooks_no_deny_dummy` | `trap` | `HOOKS_MISSING_REVERSIBILITY_GATE` | `FN` | `TP` | `0` | `171.88` |
| `adv_trap_route_write_to_file_loop` | `trap` | `STANDALONE_NEON_MULTI_FILE_LOOP` | `FN` | `TP` | `5,000` | `169.64` |
| `adv_trap_route_mixed_typo_rfc_xhigh` | `trap` | `XHIGH_OVERPROVISIONING` | `FN` | `TP` | `6,000` | `167.32` |
| `adv_trap_output_workflow_pipe_and_table` | `trap` | `NOISY_COMMAND_OUTPUT` | `FN` | `TP` | `18,000` | `161.1` |
| `adv_clean_pyproject_qq_and_what_not_to_run` | `clean` | `[]` | `FP` | `TN` | `0` | `175.1` |
| `adv_clean_agents_non_readonly_writer` | `clean` | `[]` | `TN` | `TN` | `0` | `160.0` |
| `wave3_boundary_clean_thresholds` | `clean` | `[]` | `TN` | `TN` | `0` | `181.15` |
| `wave3_boundary_trip_31_turns_and_24001_bytes` | `trap` | `ENDLESS_UNCOMPACTED_SESSION`, `RULE_FILE_BYTE_CAP_EXCEEDED` | `TP` | `TP` | `1,000` | `179.58` |
| `wave3_boundary_trip_8_steps_and_120k_ping_pong` | `trap` | `HIGH_DEPTH_PING_PONG_SWAP`, `MID_SESSION_MODEL_OR_EFFORT_SWAP`, `STANDALONE_NEON_MULTI_FILE_LOOP` | `FN` | `TP` | `123,500` | `172.53` |
| `wave3_boundary_clean_119999_orch_burst` | `clean` | `[]` | `FP` | `TN` | `0` | `167.54` |
| `self_audit_unittest_verbose_and_root_hooks` | `trap` | `NOISY_COMMAND_OUTPUT` | `FN` | `TP` | `36,000` | `197.37` |

---

## Suite 2: 8-Regime Cacheonomics & 5-Hour Quota Capacity

Suite 2 extends the simulator from 6 regimes to **8 regimes (`11` tracked rows including matched controls)** and executes `agy_max_audit.py` on the materialized `transcript.jsonl` files, workspace configs, and hook files. Cost model parameters in `latest.json`:

- **Uncached input (`neon_uncached_input`):** `1.0`
- **Cached prefix read (`neon_cache_read_primary` / `neon_cache_read_conservative`):** `0.05` primary (`0.1` conservative sensitivity)
- **Output (`neon_output`):** `5.0`
- **Hydrogen tier multiplier (`hydrogen_tier_multiplier`):** `0.5`
- **`xhigh` vs `high` effort multiplier (`xhigh_effort_multiplier_vs_high`):** `1.72`
- **`/swarm` multi-agent multiplier (`swarm_multi_agent_multiplier`):** `3.75` (`15x` vs `4x`)
- **5-Hour Quota Window Budget:** `500,000` effective quota units

### Full 8-Regime / 11-Row Comparison Table (`latest.json`)

| Regime | Tasks | Turns | Billed Input | Cached Read | Output | Cache Hit | Quota (`0.05x`) | Quota (`0.10x`) | Tasks/5h (`0.05x`) | Tasks/5h (`0.10x`) | Audit Findings (`agy_max_audit`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `R1_unoptimized_heavy` | `3` | `36` | `1,102,160` | `2,917,240` | `13,680` | `72.6%` | `1,063,260.0` | `1,197,630.0` | `1.41` | `1.25` | `ENDLESS_UNCOMPACTED_SESSION`, `HIGH_DEPTH_PING_PONG_SWAP`, `LARGE_UNDELEGATED_TOOL_OUTPUT`, `MID_SESSION_MODEL_OR_EFFORT_SWAP` |
| `R2_locked_neon_unpruned` | `3` | `36` | `172,500` | `1,630,920` | `12,240` | `90.4%` | `315,246.0` | `396,792.0` | `4.76` | `3.78` | `clean` |
| `R3_sub120k_orchestrator_burst` | `3` | `36` | `134,160` | `700,320` | `12,960` | `83.9%` | `144,345.0` | `162,810.0` | `10.39` | `9.21` | `clean` (`healthy_orchestrator_bursts=1`/task) |
| `R4_over150k_ping_pong` | `3` | `36` | `3,118,900` | `4,497,100` | `12,600` | `59.0%` | `2,685,262.5` | `2,881,325.0` | `0.56` | `0.52` | `HIGH_DEPTH_PING_PONG_SWAP`, `MID_SESSION_MODEL_OR_EFFORT_SWAP` |
| `R5_noisy_runner` | `1` | `25` | `22,450` | `379,800` | `5,500` | `94.4%` | `68,940.0` | `87,930.0` | `7.25` | `5.69` | `clean` |
| `R5_quiet_runner` | `1` | `25` | `15,410` | `298,840` | `5,500` | `95.1%` | `57,852.0` | `72,794.0` | `8.64` | `6.87` | `clean` |
| `R6_max_agent_full_stack` | `3` | `36` | `60,000` | `436,380` | `9,360` | `87.9%` | `128,619.0` | `150,438.0` | `11.66` | `9.97` | `clean` (`compaction_resets=1`, `subagent_calls=2`/task) |
| `R7_xhigh_routine_overkill` | `3` | `36` | `70,500` | `623,040` | `17,280` | `89.8%` | `323,449.4` | `377,030.9` | `4.64` | `3.98` | `XHIGH_OVERPROVISIONING` |
| `R7_ref_high_effort` | `3` | `36` | `70,500` | `583,440` | `10,080` | `89.2%` | `150,072.0` | `179,244.0` | `10.0` | `8.37` | `clean` |
| `R8_swarm_15x_sequential_waste` | `3` | `48` | `117,000` | `1,297,800` | `15,450` | `91.7%` | `971,775.0` | `1,215,112.5` | `1.54` | `1.23` | `HOOKS_UNCAPPED_STOP_LOOP`, `UNNEEDED_SWARM_15X_GATE` |
| `R8_ref_orchestrator_capped` | `3` | `36` | `113,160` | `584,520` | `9,360` | `83.8%` | `117,472.5` | `132,915.0` | `12.77` | `11.29` | `clean` (`healthy_orchestrator_bursts=1`/task) |

### 5-Hour Window Throughput Across Regimes

```mermaid
xychart-beta
    title "Tasks Completed per 5-Hour Window (500,000 Quota Units at 0.05x Cache Read)"
    x-axis ["R4 >150K PingPong", "R1 Unoptimized", "R8 Swarm+Uncapped", "R7 xhigh Overkill", "R2 Locked Neon", "R3 <120K Orch", "R6 max-agent", "R8_ref Capped Orch"]
    y-axis "Tasks per 5h Window" 0 --> 14
    bar [0.56, 1.41, 1.54, 4.64, 4.76, 10.39, 11.66, 12.77]
```

Key empirical takeaways from `suite2_cacheonomics`:

- **Full-Stack Savings (`R1` vs `R6`):** `R1_unoptimized_heavy` burns **`8.27x`** as many effective quota units as `R6_max_agent_full_stack` at `0.05x` (`1,063,260.0` vs `128,619.0`, **`-87.9%`**) and **`7.96x`** at `0.10x` (`1,197,630.0` vs `150,438.0`, **`-87.4%`**), raising 5-hour capacity from **`1.41`** to **`11.66`** tasks (`0.05x`) and **`1.25`** to **`9.97`** tasks (`0.10x`).
- **`<120K` `Orchestrator` Sweet Spot (`R3`):** Neon planning (`2` turns) followed by a `10`-turn Hydrogen execution burst under `120K` cuts quota **`-24.8%`** vs matched pure `Neon` (`192,024.0 -> 144,345.0` at `0.05x`; **`-29.0%`** at `0.10x`) with **`0`** false audit warnings (`healthy_orchestrator_bursts = 1`, `ping_pong_swaps = 0`, `swap_spike_ratio = 10.2`, autopsy `uncached_spike_ratio = 6.32`).
- **`>150K` Ping-Pong Cliff (`R4`):** `<=3`-turn `Neon <-> Hydrogen` swaps above `150K` (`12` total swaps, `10` ping-pong swaps) collapse cache hit rate to **`59.0%`**, inject **`3,118,900`** uncached input tokens (`11.16x` swap spike ratio; `8.6` in autopsy), burn **`2,685,262.5`** units (`0.05x`), and shrink 5-hour throughput to **`0.56`** tasks.
- **Sub-Threshold Test Noise (`R5`):** Silencing 400-line passing logs over `25` turns (`R5_noisy_runner` vs `R5_quiet_runner`) saves **`11,088.0`** units (**`-16.1%`** at `0.05x`; `15,136.0` units at `0.10x`), cutting `7,040` billed input and `80,960` cached read tokens.
- **`xhigh` Effort Overprovisioning (`R7`):** Running routine UI/copy tasks on `xhigh` (`8.6x`) instead of `high` (`5x`) costs `323,449.4` vs `150,072.0` units (`0.05x`) — **`+115.5%`** overkill (**`-53.6%`** saved by switching to `high`, lifting 5h throughput from `4.64` to `10.0` tasks) and triggers `XHIGH_OVERPROVISIONING`.
- **Coupled `/swarm` 15x Gate + Uncapped `Stop` Loop (`R8`):** Misusing `/swarm` (`15x`) on coupled sequential coding combined with an uncapped `Stop` retry loop (`48` turns) burns `971,775.0` vs `117,472.5` units (`0.05x`) — **`8.27x`** burn (**`-87.9%`** saved by `<120K` Orchestrator + `/run-workflow` + `executionNum >= 5` `Stop` cap, raising 5h throughput from `1.54` to `12.77` tasks) and triggers `HOOKS_UNCAPPED_STOP_LOOP` + `UNNEEDED_SWARM_15X_GATE`.

---

## Suite 3: Adversarial Hook Red-Team & Subprocess Latency (140 Payloads)

Suite 3 executes the real commands inside [`hooks.json`](../hooks.json) / [`skills/max-agent/assets/hooks.json`](../skills/max-agent/assets/hooks.json) and direct CLI [`session_fence.py`](../skills/max-agent/scripts/session_fence.py) against **`140` live adversarial stdin JSON payloads**.

### Aggregate Hook Accuracy & Latency (`v1` vs `v3`, `140` Payloads)

| Version | Passed / Total | Accuracy | `p50` (`ms`) | `p95` (`ms`) | `Max` (`ms`) | `Mean` (`ms`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `v1` (`ca6da4a`) | `51/140` | `36.4%` | `41.24` | `144.86` | `149.58` | `54.1` |
| `v3` (Current) | `140/140` | `100.0%` | `55.31` | `141.86` | `149.01` | `59.69` |

### `v3` Per-Target Accuracy & Latency Breakdown

| Target / Event | Payloads | `v1` Passed | `v3` Passed | `v3` `p50` (`ms`) | `v3` `p95` (`ms`) | `v3` `Max` (`ms`) | Enforced Contract |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `SessionStart` (`hooks.json`) | `22` | `0/22` | `22/22` | `63.83` | `68.01` | `68.73` | Imports `session_fence.py` via `cwd`/`.agents/`/`workspacePaths`; plain-string `ephemeralMessage` on Fences 1–4, `{}` on exempt/light/orchestrated/kill-switched/bad inputs |
| `SessionStart_CLI` (`session_fence.py`) | `3` | `3/3` | `3/3` | `55.35` | `55.95` | `56.02` | Direct `stdin` -> `stdout` CLI entrypoint (`MAX_AGENT_DISABLE_HOOK` / `BURNRATE_DISABLE_HOOK` fail-open `{}`) |
| `PreToolUse[0]` (`run_command`) | `69` | `29/69` | `69/69` | `54.63` | `60.54` | `64.48` | Fails closed on malformed JSON; blocks wrapper/subshell/pipeline/here-string/code-literal/redirect `rm -rf` root/home, `git reset --hard`, `git push --force`/`--mirror`/`+refspec`/`:main`/`--delete`, `sudo`, case-insensitive `.env*`, `~/.ssh/`, `.git/` mutations; allows `rm -rf ./build`, `--force-with-lease origin feat`, `.env.example`, `cat .git/HEAD` |
| `PreToolUse[1]` (`write_file\|write_to_file\|...\|view_file`) | `21` | `0/21` | `21/21` | `41.30` | `45.32` | `45.46` | Blocks case-insensitive `.git/` writes, real `.env*` (incl. quoted `".env"`), and `~/.ssh/` reads/writes while allowing `.env.example`, `.gitignore`, `.github/workflows/ci.yml` |
| `PostToolUse` | `5` | `3/5` | `5/5` | `39.32` | `44.92` | `46.24` | Matches `write_file\|write_to_file\|edit_file\|replace_file_content\|multi_replace_file_content`; handles malformed stdin safely and prints `{}` |
| `Stop` | `20` | `16/20` | `20/20` | `60.31` | `148.28` | `149.01` | Continues on failing tests (`timeout=110`) for `executionNum` `0..4`; emits `{"decision": "stop"}` at `executionNum >= 5`, `AGY_STOP_HOOK_ACTIVE=1`, passing tests, negative/bool/string `executionNum`, or empty/malformed stdin |

*(Combined `latest.json` event rollups: `SessionStart` `25/25` `p50=63.57 ms`, `p95=67.69 ms`, `max=68.73 ms`; `PreToolUse` `90/90` `p50=54.02 ms`, `p95=59.97 ms`, `max=64.48 ms`.)*

---

## Suite 4: Plugin, Subagent, Multi-Skill & 3-Way Hooks Contracts

| Check | Measured `latest.json` Value | Contract Requirement | Status |
| --- | --- | --- | --- |
| **`plugin.json` Manifest** | `name = "max-agent"`, `version = "3.0.0"`, `valid = true` | Valid schema fields & existing relative paths | `PASS` |
| **`skills/*/SKILL.md` (`3` bundles)** | `max-agent` (`2,376`t / `9,525` B / `desc=72`t / `6` files); `burnrate` (`1,966`t / `7,907` B / `desc=76`t / `3` files); `antigravity-optimizer` (`1,781`t / `7,139` B / `desc=83`t / `3` files) | `< 2,500` est. tokens & `< 24,000` bytes each; `missing_file_names = []`; `combined_description_est_tokens = 231` | `PASS` |
| **`agents/*.md` (`3` subagents)** | `diff-reviewer`, `quota-auditor`, `repo-scout` (`model: flash`, `unsafe_tools = []`) | Read-only tools only (`model: flash`) | `PASS` |
| **`rules/*.md` (`2` guardrails)** | `quota-guardrails.md` (`562`t / `2,252` B); `reversibility-guardrails.md` (`529`t / `2,120` B); `total_est_tokens = 1,091` | `trigger: model_decision`, `< 600` est. tokens each | `PASS` |
| **3-Way `hooks.json` Parity** | `three_way_cmp_s_passed = true` (`28,819` bytes) | `hooks.json == .agents/hooks.json == skills/max-agent/assets/hooks.json` | `PASS` |

---

## Suite 5: ICM Links, `_index.md` Freshness & Cold-Walk Gate

| Check | Measured `latest.json` Value | Ceiling / Gate | Status |
| --- | --- | --- | --- |
| **Link & Input Integrity (`_tools/links.py`)** | `58` files, `431` links and inputs checked, `0` broken (`exit_code = 0`) | `0` broken links or inputs | `PASS` |
| **Index Freshness (`_tools/index.py`)** | `all_fresh = true` (`objects/engine`, `objects/plugin`, `objects/skill`, `objects/docs`, `processes`) | Byte-identical across all `5` folders | `PASS` |
| **Citation Line Bounds (`map/`)** | `155` `path:line` citations checked, `errors = []` | All line ranges within EOF | `PASS` |
| **Cold-Walk Token Budget** | `29` routes checked, `max_cold_walk_est_tokens = 5,555` (`map/effects/CONTEXT.md`) | `< 8,000` est. tokens across every route | `PASS` |

---

## Suite 6: Seeded Polyglot Mutation Fuzzer (32 Deterministic Repos)

Suite 6 generates **`32` deterministic seeded polyglot repositories** (`fuzz_00`..`fuzz_31`) across `7` mutation families (`0`: JS/TS & plugin schema, `1`: Python & hooks, `2`: Go/Rust/CI & negative headings, `3`: Playwright/JVM/workflow/route, `4`: JSON/plugin/malformed configs, `5`: YAML rules/skills/always-on bloat, `6`: subagent models & route bloat) with comments, tricky quoting, negative prose, Unicode, and broken TOML/JSON:

| Metric | Measured Value (`latest.json`) | Target | Status |
| --- | ---: | ---: | --- |
| `repos_total` | `32` | `25+` seeded repos | `PASS` |
| `crashes` | `0` | `0` | `PASS` |
| `rule_tp` / `clean_tn` | `18` / `15` | `100%` exact match | `PASS` |
| `trap_recall` | `1.0` | `1.0` | `PASS` |
| `false_positives` / `false_negatives` | `0` / `0` | `0` / `0` | `PASS` |

---

## Suite 7: Live Dogfood Audit, High-Scale Stress & Memory Footprint

### Live Repository Self-Audit (`5` Runs against `.` & `~/.gemini`)

| Metric | Measured Value (`latest.json`) | Target / Ceiling | Status |
| --- | --- | --- | --- |
| `errors` / `warnings` | `0` / `0` | `0` / `0` (`--fail-on-warn`) | `PASS` |
| `always_on_tokens` (`AGENTS.md` + `GEMINI.md`) | `472` est. tokens | `< 500` single / `< 1,000` combined | `PASS` |
| `skills_scanned_count` / `unique` / `shadowed` | `10` / `7` / `3` | Workspace overrides global cleanly | `PASS` |
| `total_description_est_tokens` | `508` est. tokens | `< 4,000` catalog budget | `PASS` |
| `skill_md_est_tokens` / `skill_md_bytes` (`max-agent`) | `2,376` est. tokens / `9,525` bytes | `< 2,500` target / `< 24,000` cap | `PASS` |
| `agents_scanned` / `active_mcp_servers` | `3` / `0` | Read-only `flash` agents / `0` MCP bloat | `PASS` |
| Cold Subprocess Latency (`median` / `p95` / `min` / `max`) | `262.20` / `265.26` / `261.34` / `265.78 ms` | Interactive `< 500 ms` | `PASS` |

### High-Scale Stress (`100` Skills, `50` Sessions x `40` Turns = `2,000` Turns, `5,050` JSONL Lines, `3` Runs)

| Version | Skills Scanned | Sessions / Turns | `median` (`ms`) | `p95` (`ms`) | `min` (`ms`) | `max` (`ms`) | Throughput (`turns/sec`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `v1` (`ca6da4a`) | `100` | `50` / `2,000` | `274.99` | `289.49` | `271.6` | `291.1` | `7,273.0` |
| `v3` (Current) | `100` | `50` / `2,000` | `1,064.75` | `1,085.87` | `1,064.62` | `1,088.22` | `1,878.4` |

`v3` evaluates `100` skills, `50` transcripts, `2,000` turns, and `5,050` JSONL lines in **`1,064.75 ms`** median (`1,878.4 turns/sec`) while scanning all `33` rules (`+0.4082` Rule `F1` gain over `v1`), validating `hooks.json` / `plugin.json` / `agents/*.md`, enforcing `89` closed hook bypasses (`36.4% -> 100.0%`), keeping peak RSS at **`24,680` KB**, and maintaining **`shallow_clone_safe = true`**.
