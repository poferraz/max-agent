# `max-agent` v3.3.0 Benchmark & Evaluation Report

Head-to-head verification comparing baseline commit [`ca6da4a`](https://github.com/poferraz/max-agent/commit/ca6da4a61d584284b93b79cc5c370e00ba9c82c4) (`v1`) against converged `v3.3.0` (`HEAD`) using Python 3.12 (`benchmarks/results/latest.json`, `shallow_clone_safe = true`).

All executable assertions carry tier `E1`. Synthetic session cost comparisons in Suite 2 carry explicit parametric tier `E3-model` parameterized in [`evals/model_constants.json`](../evals/model_constants.json) (`SOURCES.md` [`SRC-037`](../SOURCES.md#src-037-src_max_agent_benchmark_e1-e1-p0), [`SRC-038`](../SOURCES.md#src-038-src_max_agent_model_constants_e3-e3-model-p0)).

![Suite 1 and Suite 3 Convergence](assets/fig-suite1-3-convergence.svg)

---

## Executive Summary (`E1` & `E3-model`)

| Suite | Evidence Tier | `v1` (`ca6da4a`) | `v3.3.0` (`HEAD`) | Verified Outcome |
|---|---|---|---|---|
| **Suite 1 — Workspace & Config Detection** | `E1` | Rule P `0.7838` / R `0.4754` / F1 `0.5918` (`8` FP, `32` FN) | Rule P **`1.0000`** / R **`1.0000`** / F1 **`1.0000`** (`0` FP, `0` FN) | `50` fixtures (`37` traps, `13` clean), `33` rules, `1,650` checks |
| **Suite 2 — Cacheonomics Sensitivity** | `E3-model` | `R1` unoptimized = `8.27x` vs `R6` (`0.05x` read) | `R6` managed stack = **`1.00x`** reference (`87.9%` reduction vs `R1`) | `11` regime runs; uniform `r7_output_tokens_per_turn = 280` |
| **Suite 3 — Live Hook Subprocess Execution** | `E1` | `35.0%` (`55/157`), `44.50` ms p50 | **`100.0%` (`157/157`)**, **`65.54` ms p50 / `118.33` ms p95** | `102` bypassed/failing payloads eliminated |
| **Suite 4 — Plugin, Agent, Rule & Parity** | `E1` | N/A | `passed = true` (`0` failures) | `plugin.json` `3.3.0`, `3` skills, `4` `flash` agents, `3` rules, `64,223`-B 3-way hooks |
| **Suite 5 — ICM System Map & Links** | `E1` | N/A | `passed = true` (`0` broken) | `607` links verified, all `_index.md` fresh, max cold walk `6,336`t (`< 8,000`t) across `36` routes |
| **Suite 6 — Seeded Polyglot Fuzz** | `E1` | N/A | **`1.00` trap recall**, **`0` FP**, **`0` crashes** | `32` seeded polyglot workspaces across `7` families |
| **Suite 7 — Dogfood & Scale Stress** | `E1` | `282.32` ms (`7,084.2` turns/s) | `430.79` ms (**`4,642.6` turns/s**) | `5` `--isolated` dogfood audits (`0` warns); `100` skills, `2,000` turns, `26,092` KB RSS |

---

## Suite 1 — Detection Precision, Recall & Reclaimable Token Impact (`E1`)

Evaluated across `50` synthetic workspaces (`37` planted trap configurations + `13` clean reference setups) against all `33` audit rule IDs (`1,650` binary rule decisions):

| Arm (`E1`) | Case P / R / F1 | Case Accuracy | Rule P / R / F1 | Rule FP / FN |
|---|---|---|---|---|
| **`v1` Baseline (`ca6da4a`)** | `0.6250 / 0.2703 / 0.3774` | `34.0%` (`10 TP, 6 FP, 27 FN, 7 TN`) | `0.7838 / 0.4754 / 0.5918` | `8 FP / 32 FN` |
| **`v3.3.0` (`HEAD`)** | **`1.0000 / 1.0000 / 1.0000`** | **`100.0%` (`37 TP, 0 FP, 0 FN, 13 TN`)** | **`1.0000 / 1.0000 / 1.0000`** | **`0 FP / 0 FN`** |
| **Delta (`v1 -> v3.3.0`)** | `+0.3750 P / +0.7297 R / +0.6226 F1` | `+66.0` pp | `+0.2162 P / +0.5246 R / +0.4082 F1` | `-8 FP / -32 FN` |

---

## Suite 2 — Parametric Cacheonomics Sensitivity (`E3-model`)

Suite 2 executes deterministic session transcripts through `agy_max_audit.py session-autopsy` and computes modeled normalized cost ratios relative to the full managed `max-agent` workflow (`R6_max_agent_full_stack = 1.00x`). All weights (`neon_uncached_input_weight = 1.0`, `neon_cache_read_weight_primary = 0.05`, `neon_cache_read_weight_conservative = 0.10`, `neon_output_weight = 5.0`, `hydrogen_tier_multiplier = 0.50`, `flash_tier_multiplier = 0.20`, `xhigh = 1.72`, `swarm_multi_agent_multiplier = 3.75`, and uniform `r7_output_tokens_per_turn = 280`) are defined in [`evals/model_constants.json`](../evals/model_constants.json). **These are sensitivity ratios, not empirical provider subscription billing.**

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

- **`v1` (`ca6da4a`):** `55/157` passed (`35.0%`), `102` failed/bypassed (`p50 = 44.50` ms, `p95 = 160.74` ms).
- **`v3.3.0` (`HEAD`):** **`157/157` passed (`100.0%`)**, `0` failed (`p50 = 65.54` ms, `p95 = 118.33` ms, `mean = 68.04` ms).
- Covered security gates include `.env*`/`.env?` secret reads/writes, `rm -rf`/`find / -delete`/`git clean -fdx`/`shutil.rmtree("/")`, `git push --force`/`+main`, `git add -f PLAN.md`, `file:///home/<user>/...`, `.gemini/jetski/brain/` / devbox UUID leak payloads in non-exempt doc/code edits, fail-open `SessionStart`, `{}` `PostToolUse`, and `Stop` loop capping at `executionNum >= 5`. Intentional boundary: decoded streams such as `base64 | sh` remain `wontfix_boundary` under OS Terminal Sandbox.

---

## Suites 4–7 — Contracts, ICM Graph, Polyglot Fuzz & Scale (`E1`)

- **Suite 4 (`passed = true`):** Validates `plugin.json` (`3.3.0`), `3` skills (`231`t combined descriptions; zero missing `file_names`), `4` `flash` subagents (`0` unsafe write tools), `3` `model_decision` rules (`490`t, `562`t, `556`t — all `< 600`t), and 3-way compiled `hooks.json` byte parity (`64,223` B, `hooks_sync.py --verify`).
- **Suite 5 (`passed = true`):** Confirms `0` broken ICM links (`75` files, `607` checks), fresh generated `_index.md` files, `200` valid `path:line` citations (`0` OOB errors), and `36/36` cold-walk routes strictly under `8,000`t (max `6,336`t).
- **Suite 6 (`passed = true`):** Tests `32` seeded polyglot workspaces (`Node`, `Python`, `Go/Rust/Maven`, `Rust/Gradle`, broken JSON/TOML, rule bloat, corrupt `transcript.jsonl`) with `0` crashes, `1.00` trap recall (`18 TP`), `0 FP`, `0 FN`, and `15 TN`.
- **Suite 7 (`passed = true`):** Executes `5` isolated self-audits (`agy_max_audit.py --isolated`: `0` errors, `0` warnings, `465`t always-on, `369.12` ms median) plus a `100`-skill / `2,000`-turn transcript benchmark at `430.79` ms median (**`4,642.6` turns/s**, `26,092` KB max RSS, `shallow_clone_safe = true`).

---

## Reproduce Locally

```bash
python3 benchmarks/run_max_agent_benchmark.py --verify
python3 benchmarks/run_max_agent_benchmark.py --baseline-ref ca6da4a --output-json benchmarks/results/latest.json --verify
python3 evals/render_figures.py --verify
```
