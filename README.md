<div align="center">

<a href="#run-the-10-second-full-stack-audit"><img src="docs/assets/01-audit-cta.png" alt="MAX-AGENT — Three Pillars. One Zero-Dep Engine. Run the 10-Second Full-Stack Audit" width="100%" /></a>

# MAX-AGENT

**One zero-dependency Google Antigravity plugin (`v3.0.0`) uniting KV-cache prefix engineering, Burnrate model/effort routing, Flash subagents, Reversibility Deny guardrails, and 4-event JSON-stdout hooks.**

[CI Passing](https://github.com/poferraz/max-agent/actions/workflows/ci.yml) ·
[Plugin Manifest](plugin.json) ·
[7-Suite Convergence Proof](docs/benchmark-report.md) ·
[ICM System Map](map/AGENTS.md) ·
[Python 3.12 Audit CLI](skills/max-agent/scripts/agy_max_audit.py) ·
[199 Citations](docs/hyperresearch-antigravity-adaptation.md) ·
[MIT License](LICENSE) ·
[Star Repository](https://github.com/poferraz/max-agent/stargazers)

</div>

---

## Run the 10-Second Full-Stack Audit

Stop burning 5-hour and weekly Google Antigravity (`agy`) quota on `0%`-cache model swaps, `xhigh` routine overkill, `15x` coupled `/swarm` loops, silent global `GEMINI.md` duplicates, and uncapped verification retries. Run `agy_max_audit.py` offline in pure Python 3.12 stdlib across all five diagnostic layers (`prompt-audit`, `output-audit`, `session-autopsy`, `route-audit`, and `safety-audit`).

### Option 1 — Paste Directly Into Antigravity (`agy` CLI / App / IDE)

```text
Clone https://github.com/poferraz/max-agent, install the v3.0.0 plugin (max-agent, burnrate, antigravity-optimizer, Flash subagents, rules, and 4-event hooks.json), and run agy_max_audit.py all --workspace . --gemini-home ~/.gemini --json. Fix my cold-start bloat, noisy test reporters, xhigh/swarm leaks, >150K swaps, and missing reversibility gates.
```

### Option 2 — Zero-Install Terminal Audit (`0` network calls · `0` pip deps · `0` Node deps)

```bash
git clone --depth 1 https://github.com/poferraz/max-agent && python3 max-agent/skills/max-agent/scripts/agy_max_audit.py all --workspace . --gemini-home ~/.gemini
```

```console
$ python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --gemini-home ~/.gemini
Est. Reclaimable Tokens (25-turn session): 928,293 (combined trap fixture)
[WARN] DUPLICATE_GLOBAL_GEMINI_MD       ~/.gemini/GEMINI.md + ~/.gemini/config/GEMINI.md (82% overlap)
[WARN] XHIGH_OVERPROVISIONING           `xhigh` (8.6x) on routine edit -> switch to `high` (-42% quota)
[WARN] UNNEEDED_SWARM_15X_GATE          Coupled 2-slice `/swarm` (15x burn) -> use `<120K` Orchestrator
[WARN] NOISY_COMMAND_OUTPUT             `vitest` lacks `--reporter=dot` (passing lines re-billed each turn)
[WARN] HIGH_DEPTH_PING_PONG_SWAP        >=120K <=3-turn Neon <-> Hydrogen ping-pong (11.16x uncached spike)
[ERR]  HOOKS_EXIT_CODE_2_ANTIPATTERN    Stop hook uses exit code 2 (ignored by agy) -> JSON stdout

$ python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --gemini-home ~/.gemini --fail-on-warn
agy_max_audit [all] | workspace=. | errors=0 warnings=0
------------------------------------------------------------------------
[prompt-audit] always-on=472 est. tokens | skills=7/10 (desc=508 tokens) | active MCPs=0
[output-audit] checked=4 files | noisy_commands=0
[session-autopsy] transcripts_dir=~/.gemini/jetski/brain | sessions_scanned=0
[route-audit] agents=3 | sessions=0 | findings=0
[safety-audit] checked=5 files | findings=0
PASS: No warnings or errors detected.
```

<div align="center">
  <a href="#the-three-pillars-of-quota-and-autonomy"><img src="docs/assets/02-triad-cta.png" alt="Route. Cache. Sandbox. — Meet the Three Pillars of Antigravity Autonomy" width="100%" /></a>
</div>

---

## The Three Pillars of Quota and Autonomy

`max-agent` `v3.0.0` merges three complementary skills, three read-only `flash` subagents, two scoped `model_decision` rules, and a 4-event Python hooks engine into a single coherent plugin (`plugin.json`):

| Pillar | Component & Budget | Core Mechanism & Quota / Safety Role | Entry Point |
| --- | --- | --- | --- |
| **Pillar 1 — Cache & Context Economics** | `max-agent` (`2,376` est. tokens, `9,525` B, `6` bundled files) | KV-cache prefix locking, `<120K` vs `>150K` `Orchestrator` threshold, `<500`t `AGENTS.md`/`GEMINI.md` pruning, global `GEMINI.md` dedup, `/mcp` CLI swaps, quiet test reporters, warm `/compact <focus>`, and `agy_max_audit.py` (`33` rules) | [`skills/max-agent/SKILL.md`](skills/max-agent/SKILL.md) |
| **Pillar 2 — Model, Effort & Mode Routing** | `burnrate` (`1,966` est. tokens, `7,907` B, `3` references) | Effort multipliers (`low` `1x`, `medium` `2.5x`, `high` `5x`, `xhigh` `8.6x`), `Orchestrator (<120K)`, `/run-workflow` (`flash`/`flash_lite`, `~70–85%` cheaper), the `/swarm` **15x Gate**, `Files, not telephone`, `session_fence.py`, and 10-task quota audits | [`skills/burnrate/SKILL.md`](skills/burnrate/SKILL.md) |
| **Pillar 3 — Reversibility, Sandbox & CI** | `antigravity-optimizer` (`1,781` est. tokens, `7,139` B, `3` references) | `Auto` permissions, `Deny > Ask > Allow`, Reversibility Test (`rm -rf`, `--force` / `+refspec`, `reset --hard`, `sudo`, `.git/`, `.env*`, `~/.ssh/`), Terminal sandbox vs Remote Agents `Turbo`, 4-event `.agents/hooks.json` loops, `agy -p` CI, and `0 / 1 / 2` review | [`skills/antigravity-optimizer/SKILL.md`](skills/antigravity-optimizer/SKILL.md) |
| **Read-Only Flash Subagents** | `3` bundled `flash` agents (`445`–`537`t each) | `@repo-scout` (wide-then-narrow file mapping, `commandExecutionPolicy: off`), `@diff-reviewer` (clean-context diff inspection), `@quota-auditor` (read-only `burnrate` + `agy_max_audit.py` audit) | [`agents/CONTEXT.md`](agents/CONTEXT.md) |
| **Scoped Guardrail Rules & 4-Event Hooks** | `2` `model_decision` rules (`1,091`t) + `25,147`-byte `hooks.json` | `quota-guardrails.md` (`562`t) & `reversibility-guardrails.md` (`529`t); 3-way identical `SessionStart` (`session_fence.py`), `PreToolUse[0..1]`, `PostToolUse` (`{}`), and `Stop` (`executionNum >= 5`) | [`hooks.json`](hooks.json) |

### The Six Silent Quota and Autonomy Leaks

Adapting Anthropic MTS Lydia Hallie's *Maximizing Value from Claude Code* (`16` chapters, `1,644s`) and auditing `107` real Antigravity sessions (`4,023` turns) plus `8` simulated Suite-2 regimes proves that wasted 5-hour quota and runaway agent loops trace to six concrete mechanics:

| Silent Leak | Empirical Cost / Mechanism | Exact Antigravity Root Cause | 60-Second Fix |
| --- | --- | --- | --- |
| **`>150K` `Orchestrator` Ping-Pong** | **`0.0%` median cache hit** · **`11.16x`** swap uncached spike (`10.2x` in `107` real logs; `59.0%` hit in `R4`) | `Orchestrator (Neon)` swapping `Neon <-> Hydrogen` above `150K` (`34.4%` ping-pong within `<=3` turns) | Run warm `/compact <next-step>` *before* frontier hand-back above `120K–150K`, or lock single-model `Gemini 4 Neon` |
| **Routine `xhigh` Overprovisioning (`R7`)** | **`+115.5%`** extra quota (`323,449.4` vs `150,072.0` units at `0.05x`; `4.64` vs `10.0` tasks/5h) | Running routine UI/copy or trivial tasks on `xhigh` (`8.6x`) instead of `high` (`5x`, `+72%` step cost) | Switch to `high` (`-53.6%` quota in `R7`; `~42%` per turn), `medium` (`2.5x`), or `Hydrogen` via `SessionStart` `session_fence.py` |
| **Coupled `/swarm` 15x + Uncapped `Stop` (`R8`)** | **`8.27x`** burn (`971,775.0` vs `117,472.5` units at `0.05x`; `1.54` vs `12.77` tasks/5h) | Using `/swarm` (`15x`) on `<3` slices or coupled edits (`-39%` to `-70%` degradation) + uncapped `Stop` retry loops (`48` turns) | Route coupled work to `<120K` `Orchestrator`, parallel reads to `/run-workflow` (`flash`), and cap `Stop` at `executionNum >= 5` |
| **Duplicate Global `GEMINI.md` & Idle MCPs** | **`~22K` hidden Turn-1 tax** re-paid on every `0%`-cache swap | Legacy `~/.gemini/GEMINI.md` and `~/.gemini/config/GEMINI.md` inject together (`82%` overlap) alongside `200+`-tool MCPs | Keep `<500`t root `AGENTS.md` (`469`t) + `@./AGENTS.md` (`3`t), delete `~/.gemini/GEMINI.md`, swap `github` MCP for `gh` CLI |
| **Sub-Threshold Passing Test Logs (`R5`)** | **`+16.1%`** quota waste (`68,940.0` vs `57,852.0` units over `25` turns) | Outputs below the disk-spill limit stay embedded inside conversation history and re-prefill every turn | Commit `vitest run --reporter=dot`, `pytest -q --tb=short`, `jest --silent`, `cargo test -q`, `go test ./...` (no `-v`), `playwright --reporter=dot` |
| **Broken Exit-Code-2 & Unchecked `Turbo` Hooks** | Silent infinite stops, Go protobuf panics, or unguarded destructive shell calls | Legacy exit code `2` (ignored by `agy`), `PreInvocation` `metadata.user_markdown` panic, or `{}` `PreToolUse` denies | Deploy 3-way JSON-stdout `hooks.json` (`SessionStart` + `PreToolUse[0..1]` + `PostToolUse` + capped `Stop`) |

> [!IMPORTANT]
> **The `<120K` vs. `>150K` `Orchestrator (Neon)` Rule:** Below **`120K`** context on `10+`-turn Hydrogen edit-test bursts (`R3`), `Orchestrator (Neon)` cuts quota **`-24.8%`** (`144,345.0` vs `192,024.0` at `0.05x`; `-29.0%` at `0.10x`) with **`0`** false audit warnings. Above **`120K–150K`**, mid-session swaps (`4.8%` of turns in real logs) burned **`33.8%` (`37.61M / 111.25M`) of all raw uncached tokens**, while same-model turns maintained a **`90.6%` cache hit rate**. Warm-`/compact <focus>` before frontier hand-backs or lock **`Gemini 4 Neon`**.

### Before vs. After `max-agent` `v3.0.0`

| Dimension | Unoptimized Setup (`R1` / `R7` / `R8`) | With `max-agent` `v3.0.0` (`R6` / `R8_ref`) |
| --- | --- | --- |
| **Turn-1 Cold-Start Tax** | Duplicate global `GEMINI.md`, shouting `AGENTS.md`, `200+`-tool idle MCPs | `472` combined always-on tokens (`AGENTS.md` `469`t + `GEMINI.md` `3`t), `0` active MCPs, `2` `model_decision` rules (`1,091`t) |
| **Model, Effort & Mode Routing** | Standalone `xhigh` on routine work (`+115.5%`), coupled `/swarm` (`15x`), or `>150K` ping-pong (`59.0%` cache hit) | `SessionStart` pre-flight fence (`session_fence.py`), `<120K` `Orchestrator`, `/run-workflow` reads, and `3` `flash` read-only subagents |
| **Test & Build Output** | `400` passing test lines re-prefilled across every remaining turn (`R5` `+16.1%` burn) | Quiet reporters (`--reporter=dot`, `-q --tb=short`, `--silent`) + `Files, not telephone` subagent outputs |
| **Safety & Retry Verification** | Exit-code-`2` scripts, uncapped `Stop` retries (`48` turns), or bypassable naive regexes | `25,147`-byte 3-way `hooks.json` (`130/130` live payload accuracy, `0` bypasses, `Stop` capped at `executionNum >= 5`) |
| **5-Hour Window Capacity** | `1.41` tasks/5h (`R1`), `0.56` tasks/5h (`R4` `>150K` swap), `1.54` tasks/5h (`R8`) | **`11.66` tasks/5h (`R6`, `8.27x` / `-87.9%`)** and **`12.77` tasks/5h (`R8_ref`)** |

<div align="center">
  <a href="#empirical-loop-benchmark-and-proof"><img src="docs/assets/03-proof-cta.png" alt="7 Suites. 3 Red-Team Rounds. Zero Bypasses. — Inspect the Convergence Benchmark" width="100%" /></a>
</div>

---

## Empirical Loop Benchmark and Proof

`max-agent` `v3.0.0` is verified across **7 Python 3.12 stdlib benchmark suites** comparing baseline commit [`ca6da4a`](https://github.com/poferraz/max-agent/commit/ca6da4a61d584284b93b79cc5c370e00ba9c82c4) (`v1`) against converged `v3` ([`benchmarks/results/latest.json`](benchmarks/results/latest.json)) after **3 relentless adversarial red-team rounds** ([`benchmarks/results/loop-history.json`](benchmarks/results/loop-history.json)):

| Benchmark Suite | `v1` (`ca6da4a`) | `v3` (Round 3 Converged) | Measured Proof / Delta |
| --- | --- | --- | --- |
| **Suite 1 — Unified Detection Corpus** (`49` workspaces, `33` rules) | Case `F1 = 0.3846` · Rule `F1 = 0.5979` | Case `F1 = 1.0000` · Rule `F1 = 1.0000` | `P = 1.0000`, `R = 1.0000` (`60` rule TP, `0` FP, `0` FN; `8` FPs & `31` FNs eliminated) |
| **Suite 2 — 8-Regime Cacheonomics** (`11` tracked rows) | N/A | `R1` `1,063,260.0` vs `R6` `128,619.0` (`0.05x`) | `8.27x` burn (`-87.9%` at `0.05x`; `7.96x` / `-87.4%` at `0.10x`), `1.41 -> 11.66` tasks/5h |
| **Suite 2 — `R3` / `R5` / `R7` / `R8` Proofs** | N/A | `R3` `-24.8%` · `R5` `-16.1%` · `R7` `+115.5%` · `R8` `8.27x` | `xhigh` routine overkill `+115.5%` vs `high`; sequential `/swarm` + uncapped `Stop` `971,775.0` vs `117,472.5` (`1.54 -> 12.77` tasks/5h) |
| **Suite 3 — Live Hook Red-Team** (`130` payloads) | `51/130` (`39.2%`) · `p50=41.53 ms` | `130/130` (`100.0%`) · `p50=49.61 ms` | Closed all `79` bypasses/failures across `SessionStart` (`24`), `PreToolUse` (`81`), `PostToolUse` (`5`), `Stop` (`20`); `p95=142.01 ms` |
| **Suite 4 — Plugin, Agent & 3-Way Parity** | N/A | `passed = true` (`0` failures) | `plugin.json` `3.0.0`, `3` skills `<2,500`t (`desc=231`t), `3` `flash` agents, `2` rules (`1,091`t), `25,147`-B 3-way `hooks.json` |
| **Suite 5 — ICM Links, Index & Cold-Walk** | N/A | `passed = true` (`0` failures) | `_tools/links.py` `58` files / `409` checks (`0` broken), `5/5` fresh `_index.md`, `134` bounds OK, max walk `5,429 < 8,000`t |
| **Suite 6 — Polyglot Mutation Fuzzer** (`32` repos) | N/A | `passed = true` (`0` crashes) | `trap_recall = 1.0`, `false_positives = 0`, `false_negatives = 0` (`18` rule TP, `15` clean TN across `7` families) |
| **Suite 7 — Dogfood & Scale Stress** (`100` skills, `2,000` turns) | Scale: `280.14 ms` (`7,139.3 turns/sec`) | Dogfood: `0` warns (`263.51 ms`) · Scale: `1,113.34 ms` | `1,796.4 turns/sec` across `5,050` JSONL lines, `max_rss_kb = 24,504`, `shallow_clone_safe = true` |

### 3-Round Red-Team Convergence Trajectory (`loop-history.json`)

| Round | Suites Passed | Suite 1 (`Corpus` · `Rule P/R/F1`) | Suite 3 (`Live Hook Accuracy`) | Suite 6 (`Polyglot Fuzz`) | Unit Tests (`unittest`) | Key Hardening Milestone |
| --- | ---: | --- | --- | --- | ---: | --- |
| **Round 1** (`16:56:24Z`) | `4/7` | `38` cases · `0.9200 / 0.9200 / 0.9200` (`4` FP, `4` FN) | `82/102` (`80.4%`, `20` fails) | `28` repos · `0.7333` recall (`7` FP) | `67 -> 80` | Closed `;` masking, `env`/`command`/`xargs`/`bash -lc`/`eval` bypasses, `write_to_file` matcher, malformed-JSON crashes, `TOMLDecodeError` fallthrough |
| **Round 2** (`17:09:48Z`) | `4/7` | `45` cases · `0.9811 / 0.9455 / 0.9630` (`1` FP, `3` FN) | `111/126` (`88.1%`, `15` fails) | `32` repos · `0.8889` recall (`1` FP) | `80 -> 90` | Closed `bash -c --`, `python -c` / `node -e` code literals, sticky pipe `xargs`, `git push --delete`/`:main`, `.git/` redirects, quoted `".env"`, `plugin.json` path types, mixed-intent `SessionStart` |
| **Round 3** (`17:17:34Z`) | **`7/7`** | **`49` cases · `1.0000 / 1.0000 / 1.0000` (`0` FP, `0` FN)** | **`130/130` (`100.0%`, `0` fails)** | **`32` repos · `1.0000` recall (`0` FP)** | **`90/90` OK** | **Converged (`converged = true`)** with Wave-3 exact thresholds, `max_rss_kb = 24,504`, and `shallow_clone_safe = true` |

Reproduce anytime in pure Python 3.12 stdlib (`python3 benchmarks/run_max_agent_benchmark.py --verify`) — full 49-case tables, 8-regime metrics, convergence logs, and Mermaid `xychart-beta` plots live in **[`docs/benchmark-report.md`](docs/benchmark-report.md)**.

<div align="center">
  <a href="#inside-the-context-routing-and-safety-firewall"><img src="docs/assets/04-firewall-cta.png" alt="4-Event Hooks. 15x Gate. ICM Map. — Enter the Context and Safety Firewall" width="100%" /></a>
</div>

---

## Inside the Context, Routing and Safety Firewall

All three skills stay well beneath Antigravity's `24 KB` bottom-truncation cap (`max-agent` `2,376`t / `9,525` B, `burnrate` `1,966`t / `7,907` B, `antigravity-optimizer` `1,781`t / `7,139` B; combined description tokens `231`t) and enforce five coordinated defense layers:

1. **Cold-Start & Workspace Audit (`prompt-audit`):** Prune `AGENTS.md`/`GEMINI.md` (`469`t + `3`t = `472`t combined), delete duplicate `~/.gemini/GEMINI.md`, demote situational workflows to scoped `rules/*.md` (`1,091`t across `quota-guardrails.md` & `reversibility-guardrails.md`), and swap CLI-redundant MCPs (`github`, `aws`, `gcloud`) for `gh`/`aws`/`gcloud`.
2. **Pre-Flight Routing Fence & `15x` Gate (`session_fence.py` + `route-audit`):** `SessionStart` inspects `modelName` and `lastUserInput` once at startup (preserving KV prefix) to warn on `xhigh` routine overkill (`+72%`), standalone frontier sweeps (`/run-workflow` `flash`), trivial prompts, and multi-file `<120K` loops (`Orchestrator (Neon)` `-24.8%`), while `route-audit` detects `XHIGH_OVERPROVISIONING`, `STANDALONE_NEON_MULTI_FILE_LOOP`, `UNNEEDED_SWARM_15X_GATE`, `TELEPHONE_BLOAT_UNDELEGATED`, and `AGENT_SUBAGENT_MODEL_BLOAT`.
3. **4-Event JSON-Stdout Reversibility Firewall (`hooks.json` + `safety-audit`):** Byte-identical across `hooks.json`, `.agents/hooks.json`, and `skills/max-agent/assets/hooks.json` (`25,147` B; zero exit-code-`2`, zero `PreInvocation` `metadata.user_markdown` panics). `PreToolUse[0]` blocks wrapped/piped/quoted/code-literal `rm -rf`, `git push --force`/`+refspec`/`:main`/`--delete`, `git reset --hard`, `sudo`, `.git/` redirects, `.env*`, and `~/.ssh/`; `PreToolUse[1]` guards file tools; `PostToolUse` emits `{}`; `Stop` gates retries at `executionNum >= 5`.
4. **Flash Subagent Firewalls & Quiet Reporters (`output-audit`):** Keep broad file discovery (`@repo-scout`), clean diff inspection (`@diff-reviewer`), and quota checks (`@quota-auditor`) on `flash` returning `Files, not telephone` summaries, commit quiet test runners across manifests/`Makefile`/`.github/workflows/*.yml`, and use `/btw <question>` for zero-history side lookups.
5. **Warm Lifecycle & Telemetry (`session-autopsy` + Enterprise Governance):** `/clear` (`/new`) between unrelated tasks, `/rewind` (`/undo`) onto cached prefixes (commit first in CLI), `/fork` + `/resume <id>`, warm `/compact <focus>` before breaks or `120K–150K` hand-backs, plus Gemini Enterprise controls and `AI Credit Overages = Never`.

```mermaid
flowchart LR
    U["Developer / Antigravity Session"] --> HK["4-Event hooks.json (25,147 B, 3-Way Parity)"]
    HK --> H0["SessionStart: session_fence.py (Fences 1 to 4)"]
    HK --> H1["PreToolUse[0..1]: Reversibility Deny / Allow"]
    HK --> H2["PostToolUse: Quiet {} Stub"]
    HK --> H3["Stop: Quiet Test Gate (executionNum >= 5 Cap)"]

    U --> PL["plugin.json v3.0.0"]
    PL --> SK1["max-agent (2,376t)"]
    PL --> SK2["burnrate (1,966t)"]
    PL --> SK3["antigravity-optimizer (1,781t)"]
    PL --> AG["Flash Subagents: @repo-scout, @diff-reviewer, @quota-auditor"]
    PL --> RL["model_decision Rules: quota + reversibility (1,091t)"]

    U --> CLI["agy_max_audit.py (33 Rules, Python 3.12 Stdlib)"]
    CLI --> PA["prompt-audit"]
    CLI --> OA["output-audit"]
    CLI --> SA["session-autopsy"]
    CLI --> RA["route-audit"]
    CLI --> SF["safety-audit"]
```

### Navigable ICM Workspace Architecture

Structured with [`icm-architect`](https://github.com/RinDig/icm-architect) around a progressive L0–L4 hierarchy so cold agents orient well under the `8,000`-token ICM step budget (max cold-walk across all `29` routes = **`5,429` est. tokens**):

- **L0 / L1 Catalogs ([`AGENTS.md`](AGENTS.md), [`GEMINI.md`](GEMINI.md), [`CONTEXT.md`](CONTEXT.md)):** Keep always-on Turn-1 injection at `472` est. tokens (`AGENTS.md` `32` lines / `469`t + `@./AGENTS.md` `3`t) with 1-hop task routing and explicit Factory vs. Product separation.
- **L2 Folder Contracts:** Scoped working contracts ([`skills/CONTEXT.md`](skills/CONTEXT.md), [`agents/CONTEXT.md`](agents/CONTEXT.md), [`rules/CONTEXT.md`](rules/CONTEXT.md), [`tests/CONTEXT.md`](tests/CONTEXT.md), [`benchmarks/CONTEXT.md`](benchmarks/CONTEXT.md), [`docs/CONTEXT.md`](docs/CONTEXT.md)) specify exact inputs, exclusions, and checks while keeping `skills/*/` bundles free of extra `CONTEXT.md` files.
- **System Map (`map/`) & CI Gate ([`_tools/links.py`](_tools/links.py)):** `13` verified object cards (`engine`, `plugin`, `skill`, `docs`), `4` process cards, generated `_index.md` shelves (`_tools/index.py`), and [`map/effects/CONTEXT.md`](map/effects/CONTEXT.md) change-impact tracking enforced in CI (`58` files, `409` checks, `0` broken).

<div align="center">
  <a href="#deploy-plugin-skills-and-ci-in-15-seconds"><img src="docs/assets/05-deploy-cta.png" alt="Pure Python Stdlib. One Plugin. — Deploy Skills, Agents and CI in 15 Seconds" width="100%" /></a>
</div>

---

## Deploy Plugin, Skills and CI in 15 Seconds

### Option A — Install All 3 Skills Globally (`~/.gemini/skills/`)

```bash
git clone --depth 1 https://github.com/poferraz/max-agent /tmp/max-agent && \
mkdir -p ~/.gemini/skills && \
cp -R /tmp/max-agent/skills/max-agent ~/.gemini/skills/max-agent && \
cp -R /tmp/max-agent/skills/burnrate ~/.gemini/skills/burnrate && \
cp -R /tmp/max-agent/skills/antigravity-optimizer ~/.gemini/skills/antigravity-optimizer && \
rm -rf /tmp/max-agent
```

### Option B — Install Full Workspace Guardrails (`.agents/{skills,agents,rules,hooks.json}`)

```bash
mkdir -p .agents/skills .agents/agents .agents/rules && \
cp -R skills/max-agent skills/burnrate skills/antigravity-optimizer .agents/skills/ && \
cp agents/*.md .agents/agents/ && \
cp rules/*.md .agents/rules/ && \
cp hooks.json .agents/hooks.json
```

*(Install directly as an Antigravity plugin from [`plugin.json`](plugin.json) when loading the full bundle via Antigravity Customizations.)*

### CLI Audit, Hook, Unit Test & Benchmark Reference

```bash
python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --gemini-home ~/.gemini --fail-on-warn
python3 skills/max-agent/scripts/agy_max_audit.py prompt-audit --workspace . --gemini-home ~/.gemini --json
python3 skills/max-agent/scripts/agy_max_audit.py output-audit --workspace . --fail-on-warn
python3 skills/max-agent/scripts/agy_max_audit.py session-autopsy --transcripts ~/.gemini/jetski/brain
python3 skills/max-agent/scripts/agy_max_audit.py route-audit --workspace . --model "gemini-4-neon-xhigh" --prompt "Rename foo"
python3 skills/max-agent/scripts/agy_max_audit.py safety-audit --workspace . --fail-on-warn
python3 -m unittest discover -s tests
python3 benchmarks/run_max_agent_benchmark.py --verify
python3 -I _tools/links.py
cmp -s hooks.json .agents/hooks.json && cmp -s hooks.json skills/max-agent/assets/hooks.json
```

### 4 High-Leverage Prompts to Run Today

<details>
<summary><b>1. Full-Stack Context, Route & Safety Self-Audit (`agy_max_audit.py all`)</b></summary>

```text
/max-agent Run python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --gemini-home ~/.gemini --json, inspect every prompt, output, route, safety, and transcript finding, deduplicate ~/.gemini/GEMINI.md if present, and prune AGENTS.md/GEMINI.md under 500 tokens.
```

</details>

<details>
<summary><b>2. Clean-Context Discovery & Diff Review on Flash (`@repo-scout` + `@diff-reviewer`)</b></summary>

```text
/burnrate Use @repo-scout (flash) to map target files and line ranges first, implement the fix in <120K Orchestrator (Neon), and run @diff-reviewer (flash) on the staged git diff before escalating to Neon or /boost.
```

</details>

<details>
<summary><b>3. Silence Sub-Threshold Test Noise & Deploy Capped 4-Event `hooks.json`</b></summary>

```text
/antigravity-optimizer Run output-audit and safety-audit, switch noisy test commands in package.json / pyproject.toml / Makefile / .github/workflows/*.yml to quiet reporters, and install hooks.json into .agents/hooks.json with PreToolUse reversibility guards and the executionNum >= 5 Stop cap.
```

</details>

<details>
<summary><b>4. 7-Day `transcript.jsonl` Session Autopsy & Quota Audit (`@quota-auditor`)</b></summary>

```text
/burnrate Ask @quota-auditor (flash) to run agy_max_audit.py session-autopsy and route-audit across ~/.gemini/jetski/brain, tag xhigh overkill, unneeded /swarm 15x runs, >150K swaps, and >30-turn uncompacted sessions, and return the top 3 quota-saving changes.
```

</details>

<div align="center">
  <a href="#evidence-vault-and-icm-system-map"><img src="docs/assets/06-vault-cta.png" alt="199 Citations. Verified System Map. — Open the Evidence Vault" width="100%" /></a>
</div>

---

## Evidence Vault and ICM System Map

Every threshold, rule, and hook contract in `max-agent` `v3.0.0` is grounded in a persistent HyperResearch vault (`agy-max-agent-139326`, **`31` primary & telemetry sources**, **`199` verified citations**, `0` dangling references), the 7-suite empirical benchmark, and the verified ICM System Map:

- **[`docs/benchmark-report.md`](docs/benchmark-report.md)** — Full 7-suite empirical benchmark (`v1` `ca6da4a` vs `v3`), 3-round red-team convergence table & Mermaid `xychart-beta` (`Round 1 -> Round 2 -> Round 3`), 49-case detection table, 8-regime cacheonomics, 130-payload hook timing, 32-repo polyglot fuzzer, and 100-skill / 2,000-turn scale stress.
- **[`benchmarks/run_max_agent_benchmark.py`](benchmarks/run_max_agent_benchmark.py)**, **[`benchmarks/results/latest.json`](benchmarks/results/latest.json)** & **[`benchmarks/results/loop-history.json`](benchmarks/results/loop-history.json)** — Reproducible Python 3.12 stdlib benchmark harness and verified JSON snapshots.
- **[`docs/hyperresearch-antigravity-adaptation.md`](docs/hyperresearch-antigravity-adaptation.md)** — Full 16-chapter coverage matrix mapping Lydia Hallie's *Maximizing Value from Claude Code* to Google Antigravity (`agy`), plus 5 dialectical contradiction reconciliations.
- **[`docs/improved-prompt.md`](docs/improved-prompt.md)** — Canonical improved prompt specification disambiguating `youtu.be/6M8Tzag16ls` from its wrapper metadata.
- **[`plugin.json`](plugin.json)** & **[`hooks.json`](hooks.json)** — Unified `v3.0.0` Antigravity plugin manifest and 3-way byte-identical 4-event JSON-stdout hooks (`25,147` bytes).
- **[`skills/max-agent/references/`](skills/max-agent/references/cacheonomics-and-prefix-mechanics.md)**, **[`skills/burnrate/references/`](skills/burnrate/references/model-and-mode-matrix.md)** & **[`skills/antigravity-optimizer/references/`](skills/antigravity-optimizer/references/permissions-and-reversibility.md)** — Deep references for KV-cache mechanics, cold-start/MCP audits, Gemini Enterprise controls, effort/mode routing, Reversibility `Deny` rules, and headless `agy -p` CI.
- **[`map/AGENTS.md`](map/AGENTS.md)**, **[`CONTEXT.md`](CONTEXT.md)** & **[`map/effects/CONTEXT.md`](map/effects/CONTEXT.md)** — ICM System Map (`13` verified object cards, `4` process cards, outward change-impact index, and `_tools/links.py` CI gate).

<details>
<summary><b>Repository Layout</b></summary>

```text
max-agent/
├── .agents/
│   └── hooks.json                               # Live Antigravity 4-event hooks (25,147 B, 3-way identical)
├── .github/
│   └── workflows/
│       └── ci.yml                               # GitHub Actions: unittest + agy_max_audit + benchmark + links.py
├── .gitignore
├── AGENTS.md                                    # Workspace invariants & 1-hop ICM router (32 lines, 469 est. tokens)
├── CONTEXT.md                                   # Root L1 workspace context & Factory vs. Product split
├── GEMINI.md                                    # Single-line @./AGENTS.md pointer (3 est. tokens)
├── LICENSE                                      # MIT License
├── README.md
├── _tools/
│   ├── index.py                                 # Deterministic _index.md generator for System Map folders
│   ├── links.py                                 # Verifies .md links, frontmatter edges, @imports & Inputs
│   └── viz.py                                   # Interactive HTML graph renderer for links.py JSONL
├── agents/
│   ├── CONTEXT.md                               # L2 working contract for read-only Flash subagents
│   ├── diff-reviewer.md                         # Clean-context Flash git diff reviewer (452 est. tokens)
│   ├── quota-auditor.md                         # Read-only Flash Burnrate + agy_max_audit auditor (537 est. tokens)
│   └── repo-scout.md                            # Read-only Flash codebase mapper (445 est. tokens)
├── benchmarks/
│   ├── CONTEXT.md                               # L2 working contract for benchmark runner & JSON snapshots
│   ├── results/
│   │   ├── latest.json                          # Verified 7-suite v3 empirical benchmark JSON snapshot
│   │   └── loop-history.json                    # 3-round red-team convergence log (Round 1 -> Round 2 -> Round 3)
│   └── run_max_agent_benchmark.py               # Reproducible 7-suite Python 3.12 stdlib benchmark harness
├── docs/
│   ├── CONTEXT.md                               # L2 working contract for reports, README & 6 Alien Noir CTAs
│   ├── assets/
│   │   ├── 01-audit-cta.png
│   │   ├── 02-triad-cta.png
│   │   ├── 03-proof-cta.png
│   │   ├── 04-firewall-cta.png
│   │   ├── 05-deploy-cta.png
│   │   └── 06-vault-cta.png
│   ├── benchmark-report.md                      # Empirical v1 vs v3 7-suite benchmark & 3-round convergence report
│   ├── hyperresearch-antigravity-adaptation.md  # 199-citation HyperResearch adaptation report
│   └── improved-prompt.md                       # Canonical self-improved prompt spec
├── hooks.json                                   # Canonical root 4-event plugin hooks (25,147 B)
├── map/
│   ├── AGENTS.md                                # System Map L0 catalog, universes & name collisions
│   ├── CONTEXT.md                               # System Map walking rules, citations & _tools/ usage
│   ├── _meta/
│   │   └── schema.md                            # Closed node schema (object | process) & required sections
│   ├── _templates/
│   │   ├── object.md
│   │   └── process.md
│   ├── effects/
│   │   └── CONTEXT.md                           # Outward change-impact routing & external consumers
│   ├── objects/
│   │   ├── CONTEXT.md                           # Object cluster router (13 verified cards)
│   │   ├── docs/
│   │   │   ├── _index.md
│   │   │   ├── evidence-vault.md
│   │   │   └── public-readme.md
│   │   ├── engine/
│   │   │   ├── _index.md
│   │   │   ├── audit-cli.md
│   │   │   ├── benchmark-harness.md
│   │   │   └── hooks-contract.md
│   │   ├── plugin/
│   │   │   ├── _index.md
│   │   │   ├── flash-subagents.md
│   │   │   ├── guardrail-rules.md
│   │   │   ├── plugin-manifest.md
│   │   │   └── session-fence.md
│   │   └── skill/
│   │       ├── _index.md
│   │       ├── burnrate-skill.md
│   │       ├── optimizer-skill.md
│   │       ├── skill-package.md
│   │       └── workspace-invariants.md
│   └── processes/
│       ├── CONTEXT.md                           # Process router (4 verified cards)
│       ├── _index.md
│       ├── release-verify.md
│       ├── run-audit.md
│       ├── run-benchmark.md
│       └── sync-skill.md
├── plugin.json                                  # Unified Antigravity v3.0.0 plugin manifest
├── rules/
│   ├── CONTEXT.md                               # L2 working contract for model_decision guardrail rules
│   ├── quota-guardrails.md                      # Routing fence, <120K/>150K Orchestrator & 15x gate (562 est. tokens)
│   └── reversibility-guardrails.md              # Reversibility Deny rules, sandbox, Turbo & 4-event hooks (529 est. tokens)
├── skills/
│   ├── CONTEXT.md                               # L2 working contract for the 3 skill bundles & scripts
│   ├── antigravity-optimizer/
│   │   ├── SKILL.md                             # Safety, sandbox, hooks & CI pillar (1,781 est. tokens, 7,139 B)
│   │   └── references/
│   │       ├── ci-and-multi-agent-scaling.md
│   │       ├── hooks-and-verification-loops.md
│   │       └── permissions-and-reversibility.md
│   ├── burnrate/
│   │   ├── SKILL.md                             # Model, effort, Flash subagents & /swarm pillar (1,966 est. tokens, 7,907 B)
│   │   └── references/
│   │       ├── cli-and-context-hygiene.md
│   │       ├── model-and-mode-matrix.md
│   │       └── quota-audit-rubric.md
│   └── max-agent/
│       ├── SKILL.md                             # KV-cache, cold-start & telemetry pillar (2,376 est. tokens, 9,525 B)
│       ├── assets/
│       │   └── hooks.json                       # Distributable 4-event JSON-stdout hooks template (25,147 B)
│       ├── references/
│       │   ├── cacheonomics-and-prefix-mechanics.md
│       │   ├── prompt-and-mcp-audit-playbook.md
│       │   └── team-and-enterprise-governance.md
│       └── scripts/
│           ├── agy_max_audit.py                 # Zero-dependency Python 3.12 5-subcommand, 33-rule CLI auditor
│           └── session_fence.py                 # Zero-dependency Python 3.12 SessionStart pre-flight fence
└── tests/
    ├── CONTEXT.md                               # L2 working contract for unit, fence & hook subprocess tests
    ├── test_agy_max_audit.py                    # 66 stdlib unit + 4-event hook subprocess tests
    └── test_session_fence.py                    # 24 stdlib unit + SessionStart fence tests (90 total OK)
```

</details>

---

> [!TIP]
> **Saved your 5-hour Antigravity quota window?** [Star `poferraz/max-agent` on GitHub](https://github.com/poferraz/max-agent/stargazers) and share your `agy_max_audit.py` before/after score with your engineering team.
