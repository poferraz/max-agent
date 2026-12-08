# `max-agent` v4.0.0 Benchmark & Evaluation Report

Head-to-head verification comparing baseline commit [`ca6da4a`](https://github.com/poferraz/max-agent/commit/ca6da4a61d584284b93b79cc5c370e00ba9c82c4) (`v1`) against `v4.0.0` (`HEAD`) using Python 3.12 (`benchmarks/results/latest.json` and `benchmarks/results/live_ablation_m9.json`, `shallow_clone_safe = true`).

All executable assertions carry tier `E1`. Synthetic session cost comparisons in Suite 2 carry explicit parametric tier `E3-model` parameterized in [`evals/model_constants.json`](../evals/model_constants.json) (`SOURCES.md` [`SRC-037`](../SOURCES.md#src-037-src_max_agent_benchmark_e1-e1-p0), [`SRC-038`](../SOURCES.md#src-038-src_max_agent_model_constants_e3-e3-model-p0)).

![Suite 1 and Suite 3 Convergence](assets/fig-suite1-3-convergence.svg)

---

## Executive Summary (`E1` & `E3-model`)

| Suite | Evidence Tier | `v1` (`ca6da4a`) | `v4.0.0` (`HEAD`) | Verified Outcome |
|---|---|---|---|---|
| **Suite 1 — Workspace & Config Detection** | `E1` | Rule P `0.7838` / R `0.4754` / F1 `0.5918` (`8` FP, `32` FN) | Rule P **`1.0000`** / R **`1.0000`** / F1 **`1.0000`** (`0` FP, `0` FN) | `50` fixtures (`37` traps, `13` clean), `33` rules, `1,650` checks |
| **Suite 2 — Cacheonomics Sensitivity** | `E3-model` | `R1` unoptimized = `8.27x` vs `R6` (`0.05x` read) | `R6` managed stack = **`1.00x`** reference (`87.9%` reduction vs `R1`) | `11` regime runs; uniform `r7_output_tokens_per_turn = 280` |
| **Suite 3 — Live Hook Subprocess Execution** | `E1` | `35.0%` (`55/157`), `43.73` ms p50 / `124.30` ms p95 | **`100.0%` (`157/157`)**, **`86.53` ms p50 / `130.13` ms p95** | `102` bypassed/failing payloads eliminated (`76.81` ms mean, `Stop` p50 `61.34` ms) |
| **Suite 4 — Plugin, Agent, Rule & Parity** | `E1` | N/A | `passed = true` (`0` failures) | `plugin.json` `4.0.0`, `3` skills, `4` `flash` agents, `3` rules, `61,318`-B 3-way compressed hooks |
| **Suite 5 — ICM System Map & Links** | `E1` | N/A | `passed = true` (`0` broken) | `75` files, `602` link/input checks, `228` bounds, max cold walk `4,710`t (`< 8,000`t) across `36` routes |
| **Suite 6 — Seeded Polyglot Fuzz** | `E1` | N/A | **`1.00` trap recall**, **`0` FP**, **`0` crashes** | `32` seeded workspaces (`18` rule-level TPs across `17` traps + `15` clean TNs) across `7` families |
| **Suite 7 — Dogfood & Scale Stress** | `E1` | `148.97` ms (`13,425.5` turns/s) | `176.98` ms (**`11,300.7` turns/s**) | `5` `--isolated` dogfood audits (`357`t always-on, `0` warns, `239.48` ms med.); `100` skills, `2,000` turns, `41,184` KB RSS |
| **External OOD (`ood_public`, Round 1)** | `E1` | `P=0.7797 / R=0.7419 / F1=0.7603` (`10` corruptions) | **`P=1.0000 / R=1.0000 / F1=1.0000`** (`0` corruptions) | `5` unseen polyglot repos (`29`), `autofix` (`9`), `30` live hook probes, `6` transcripts (`9`), `214` unit tests (`14` modules) |
| **Live Trajectory Study (`live_ablation_m9`)** | `E1` | `79,626.1` billed (`vanilla` Neon) | **`58,339.5` billed** (`lean` Neon, **`-26.7%`**, `p=0.0078`) | `108` paired `agy -p` trials across Hydrogen & Neon; DiD `lean` vs `vanilla` `-16,333.5`t (`p=0.03125`); `v4` Track 2 `Stop` fix `-25.0%` |

---

## Suite 1 — Detection Precision, Recall & Reclaimable Token Impact (`E1`)

Evaluated across `50` synthetic workspaces (`37` planted trap configurations + `13` clean reference setups) against all `33` audit rule IDs (`1,650` binary rule decisions):

| Arm (`E1`) | Case P / R / F1 | Case Accuracy | Rule P / R / F1 | Rule FP / FN |
|---|---|---|---|---|
| **`v1` Baseline (`ca6da4a`)** | `0.6250 / 0.2703 / 0.3774` | `34.0%` (`10 TP, 6 FP, 27 FN, 7 TN`) | `0.7838 / 0.4754 / 0.5918` | `8 FP / 32 FN` |
| **`v4.0.0` (`HEAD`)** | **`1.0000 / 1.0000 / 1.0000`** | **`100.0%` (`37 TP, 0 FP, 0 FN, 13 TN`)** | **`1.0000 / 1.0000 / 1.0000`** | **`0 FP / 0 FN`** |
| **Delta (`v1 -> v4.0.0`)** | `+0.3750 P / +0.7297 R / +0.6226 F1` | `+66.0` pp | `+0.2162 P / +0.5246 R / +0.4082 F1` | `-8 FP / -32 FN` |

---

## Suite 2 — Parametric Cacheonomics Sensitivity (`E3-model`)

Suite 2 executes deterministic session transcripts through `agy_max_audit.py session-autopsy` and computes modeled normalized cost ratios relative to the full managed `max-agent` workflow (`R6_max_agent_full_stack = 1.00x`). All weights (`neon_uncached_input_weight = 1.0`, `neon_cache_read_weight_primary = 0.05`, `neon_cache_read_weight_conservative = 0.10`, `neon_output_weight = 5.0`, `hydrogen_tier_multiplier = 0.50`, `flash_tier_multiplier = 0.20`, `xhigh = 1.72`, `swarm_multi_agent_multiplier = 3.75`, and uniform `r7_output_tokens_per_turn = 280`) are defined in [`evals/model_constants.json`](../evals/model_constants.json). **These are sensitivity ratios, not empirical provider subscription billing.** In code, `session_route.py` enforces `HIGH_DEPTH_SWAP_CONTEXT_LIMIT = 120,000` (`HIGH_DEPTH_PING_PONG_SWAP` conservative early-warning trigger for `<= 3`-turn swaps), whereas Suite 2 stresses uncompacted `R4_over150k_ping_pong` swaps beyond the `120K–150K` warm-compaction band.

![Suite 2 E3-model Parametric Sensitivity](assets/fig-suite2-sensitivity.svg)

| Regime (`E3-model`) | Turns | Cache Hit | Modeled Units (`0.05x`) | Modeled Units (`0.10x`) | Rel. vs `R6` (`0.05x`) | Rel. vs `R6` (`0.10x`) |
|---|---:|---:|---:|---:|---:|---:|
| `R1_unoptimized_heavy` | `36` | `72.6%` | `1,063,260.0` | `1,197,630.0` | `8.27x` | `7.96x` |
| `R2_locked_neon_unpruned` | `36` | `90.4%` | `315,246.0` | `396,792.0` | `2.45x` | `2.64x` |
| `R3_sub120k_orchestrator_burst` | `36` | `83.9%` | `144,345.0` | `162,810.0` | `1.12x` | `1.08x` |
| `R4_over150k_ping_pong` | `36` | `59.0%` | `2,685,262.5` | `2,881,325.0` | **`20.88x`** | **`19.15x`** |
| `R5_noisy_runner` | `25` | `94.4%` | `68,940.0` | `87,930.0` | `0.54x` | `0.58x` |
| `R5_quiet_runner` | `25` | `95.1%` | `57,852.0` | `72,794.0` | `0.45x` | `0.48x` |
| `R6_max_agent_full_stack` (Ref) | `36` | `87.9%` | `128,619.0` | `150,438.0` | **`1.00x`** | **`1.00x`** |
| `R7_xhigh_routine_overkill` | `36` | `89.2%` | `258,123.8` | `308,299.7` | `2.01x` | `2.05x` |
| `R7_ref_high_effort` | `36` | `89.2%` | `150,072.0` | `179,244.0` | `1.17x` | `1.19x` |
| `R8_swarm_15x_sequential_waste` | `48` | `91.7%` | `971,775.0` | `1,215,112.5` | `7.56x` | `8.08x` |
| `R8_ref_orchestrator_capped` | `36` | `83.8%` | `117,472.5` | `132,915.0` | `0.91x` | `0.88x` |

Key pairwise contrasts (`E3-model`, primary `0.05x` read assumption):
- **`R1` vs `R6`:** Managed hygiene yields `8.27x` lower modeled cost (`87.9%` reduction; `7.96x` / `87.4%` at `0.10x`).
- **`R3` vs Pure Neon (`< 120K`):** Sub-`120K` Orchestrator Hydrogen bursts model `0.752x` cost vs locked Neon (`24.8%` reduction at `0.05x`; `29.0%` at `0.10x`).
- **`R4` Ping-Pong Above `150K`:** Alternating `Neon <-> Hydrogen` drops cache hit to `59.0%` with an `11.16x` uncached swap spike, multiplying total modeled cost to `20.88x` relative to `R6`.
- **`R5` Quiet vs Noisy Test Runner (`25` Turns):** Suppressing passing 400-line test logs reduces modeled cost by `16.1%` (`1.19x` noisy/quiet ratio).
- **`R7` Routine `xhigh` vs `high` Effort (Uniform `280` Out-Tok):** Isolating `xhigh = 1.72x` without output double-counting yields exact `+72.0%` routine overkill (`41.9%` saved by down-scoping to `high`).
- **`R8` Uncapped Sequential `/swarm` vs Capped Orchestrator:** Replacing `3.75x` fan-out plus `48`-turn uncapped `Stop` retries with `executionNum >= 5` capped Orchestrator execution avoids an `8.27x` (`87.9%`) modeled spike.

---

## Suite 3 — Live Hook Subprocess Verification (`E1`)

All `157` payloads execute directly against compiled `hooks.json` handlers via isolated `subprocess` pipes (`SessionStart` `25`, `PreToolUse` `107`, `PostToolUse` `5`, `Stop` `20`):

- **`v1` (`ca6da4a`):** `55/157` passed (`35.0%`), `102` failed/bypassed (`p50 = 43.73` ms, `p95 = 124.30` ms, `max = 132.88` ms, `mean = 53.25` ms; `SessionStart` p50 `48.34` ms, `PreToolUse` p50 `43.33` ms, `PostToolUse` p50 `43.05` ms, `Stop` p50 `98.83` ms).
- **`v4.0.0` (`HEAD`):** **`157/157` passed (`100.0%`)**, `0` failed (`p50 = 86.53` ms, `p95 = 130.13` ms, `max = 142.51` ms, `mean = 76.81` ms; `SessionStart` p50 `55.56` ms / p95 `56.94` ms, `PreToolUse` p50 `87.58` ms / p95 `95.98` ms, `PostToolUse` p50 `43.78` ms / p95 `45.06` ms, `Stop` p50 `61.34` ms / p95 `132.33` ms).
- Covered security gates include leading unquoted redirections (`2>/dev/null rm -rf /`, `bash -- <<EOF`), `.env*`/`.env?`/`*.env*`/`*[.]env*` secret reads/writes/globs, Git `<rev>:<path>` and `:(magic)`/`:/` pathspec secrets (`git show HEAD:.env`, `:0:.env`), `rm -rf`/`find / -delete`/`git clean -fdx`/`shutil.rmtree("/")`, `git push --force`/`+main`/`--force -- main`, `git add -f PLAN.md`, nested `$(...)` quote contexts, arithmetic `$((...))` (`{ (( 1 << 2 )); }`) vs. `=`/FD-prefixed heredocs (`<<=EOF`, `0<<EOF`, `0<<<`), `time`/`coproc`/`function` `case` fallthroughs, ANSI-C NUL-byte concatenation, combined/`--` wrapper flags (`exec -ca`, `env -iu`, `xargs -0n` and `-a .env`/`--arg-file`, `nohup`/`builtin`/`time`/`command`, `strace -U`/long value flags), deep and 3-part stepped brace expansion (`{start..end..step}`, depth cap `24` + prefix-DP witnesses), `awk`/`gawk`/`mawk`/`nawk`/`ruby` (`mode: "w"`)/`perl` (pipe `open`, indirect `system`) prefixed/triple-quoted literal & paren-less inline payloads, `grep`/`rg` `--include`/`--exclude-from`/`-g`/`--ignore-file*`/`--type-add` flags (without blocking benign `git grep`/`git log -S` literals), `file:///home/<user>/...`, `.gemini/jetski/brain/` / devbox UUID leak payloads in non-exempt doc/code edits, fail-open `SessionStart`, `{}` `PostToolUse`, and `Stop` loop capping at `executionNum >= 5`. Deterministic `zlib+base64` compression in `hooks_sync.py` (`> 24,000` B raw threshold) shrinks `PreToolUse[0]` from `138,260` B raw stripped source to **`31,903` B** (`argv[2]` `31,890` B, `864` B below the `32,767`-char `CreateProcessW` limit and well below Linux `MAX_ARG_STRLEN`) for direct `python3 -c` `execve` without temp-file fallback, while `PreToolUse[1]` (`12,105` B / `12,092` B raw) stays uncompressed and `safety_impact.py` runs bounded static decompression (`<= 2,000,000` B cap). Intentional boundary: decoded streams such as `base64 | sh` remain `wontfix_boundary` under OS Terminal Sandbox.

---

## Suites 4–7 & Round-1 External OOD Battery (`E1`)

- **Suite 4 (`passed = true`):** Validates `plugin.json` (`4.0.0`), `3` skills (`231`t combined descriptions; `SKILL.md` = `2,423`t / `9,710` B; zero missing `file_names`), `4` `flash` subagents (`0` unsafe write tools; `repo-scout` and `provenance-reviewer` omit `run_command`, while `diff-reviewer` and `quota-auditor` retain sandboxed `run_command` strictly for read-only inspection), `3` `model_decision` rules (`498`t, `588`t, `556`t = `1,642`t combined — all `< 600`t), and 3-way compiled `hooks.json` byte parity (**`61,318` B**, `hooks_sync.py --verify`; `--profile lean` `<4 KB` option also available).
- **Suite 5 (`passed = true`):** Confirms `0` broken ICM links (`75` files, `602` link/input checks), fresh generated `_index.md` files, `228` valid `path:line` citations (`0` OOB errors), and `36/36` cold-walk routes strictly under `8,000`t (max `4,710`t).
- **Suite 6 (`passed = true`):** Tests `32` seeded polyglot workspaces (`Node`, `Python`, `Go/Rust/Maven`, `Rust/Gradle`, broken JSON/TOML, rule bloat, corrupt `transcript.jsonl`) with `0` crashes, `1.00` trap recall (**`18` rule-level TPs across `17` mutated trap workspaces**, where `fuzz_04` triggers both `HOOKS_INVALID_JSON` and `MCP_CONFIG_INVALID_JSON`), `0 FP`, `0 FN`, and **`15` clean TN workspaces**.
- **Suite 7 (`passed = true`):** Executes `5` isolated self-audits (`agy_max_audit.py --isolated`: `0` errors, `0` warnings, `357`t always-on [`354+3`], **`239.48` ms median**, `243.22` ms p95) plus a `100`-skill / `2,000`-turn transcript benchmark (`v1` `148.97` ms / `13,425.5` turns/s vs `HEAD` **`176.98` ms** / `179.25` ms p95 / **`11,300.7` turns/s**, **`41,184` KB** max RSS, `shallow_clone_safe = true`), paired with **`214` stdlib `unittest` checks** across `14` modules (including `test_r1..r4_remediation.py`, `test_m6_regressions.py`, `test_live_ablation.py`, and `test_m9_v4_pruning.py`).
- **External OOD Battery (`ood_public`, `E1`, `score_public.py`):** Evaluates `5` unseen polyglot repos (`29` audit targets), safe `autofix` (`9` targets + JSON/TOML/INI syntax checks), `30` live `PreToolUse[0..1]` hook probes (`15` deny, `15` allow), and `6` multi-swap/multi-day transcripts (`9` targets). Pre-remediation (`7186e6c`): `P=0.7797, R=0.7419, F1=0.7603` (`TP=46, FP=13, FN=16, TN=13`, `10` autofix syntax corruptions, `0` crashes). Post-remediation (`HEAD`): **`P=1.0000, R=1.0000, F1=1.0000` (`TP=62, FP=0, FN=0, TN=15`, `0` autofix syntax corruptions, `0` dry-run mutations, `0` crashes)**.
- **M9 Headless Live Ablation (`benchmarks/results/live_ablation_m9.json`, `E1`):** `108` paired `agy -p --sandbox` trials (`9` tasks × `2` rounds × `3` arms across `gemini-4-hydrogen-low` and `gemini-4-neon-high`, `100%` pass rate across all arms):
  - **`gemini-4-hydrogen-low` (`54` trials):** `vanilla` `64,271.7` billed (`25.88` s), `lean` `59,318.6` (`-4,953.1`t, `24.31` s, perm `p=0.0039`), `full` `v3.3.0` `72,234.8` (`+12,916.2`t vs `lean`, `p=0.0039`).
  - **`gemini-4-neon-high` (`54` trials):** `vanilla` `79,626.1` billed (`107.80` s), `lean` `58,339.5` (`-21,286.6`t / `-26.7%` vs `vanilla`, perm `p=0.0078`), `full` `v3.3.0` `118,085.3` (`+59,745.8`t vs `lean`, perm `p=0.0195`).
  - **Capability × Harness DiD (`Neon - Hydrogen`):** `lean_vs_vanilla` `-16,333.5` tokens (`95% CI [-28,842.5, -1,451.7]`, `p=0.03125`); `full_vs_lean` `+46,829.6` tokens (`95% CI [5,632.0, 105,127.8]`, `p=0.03125`).
  - **`v4.0.0` Clean-Worktree `Stop` Verification (`6` Neon Track 2 trials):** Mean billed tokens drop `-25.0%` (`251,668.5 -> 188,677.5`), while `--profile lean` (`88,367.8` Track 2 Neon mean) avoids the residual `+100,309.7` full-plugin context overhead when OS sandboxing is active.

---

## Reproduce Locally

```bash
python3 -m unittest discover -s tests
python3 benchmarks/run_max_agent_benchmark.py --verify
python3 benchmarks/run_max_agent_benchmark.py --baseline-ref ca6da4a --output-json benchmarks/results/latest.json --verify
python3 evals/render_figures.py --verify
```

