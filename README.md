<div align="center">

<a href="#run-the-10-second-quota-audit"><img src="docs/assets/01-audit-cta.png" alt="MAX-AGENT — Run the 10-Second Quota Audit" width="100%" /></a>

# MAX-AGENT

**Your 5-hour Antigravity quota isn't dying from the code you ship. It's dying from `0%`-cache model swaps, silent global `GEMINI.md` duplicates, and 400-line passing test logs.**

[CI Passing](https://github.com/poferraz/max-agent/actions/workflows/ci.yml) ·
[Benchmark Proof](docs/benchmark-report.md) ·
[ICM System Map](map/AGENTS.md) ·
[Python 3.12 Stdlib](skills/max-agent/scripts/agy_max_audit.py) ·
[Native agy Skill](skills/max-agent/SKILL.md) ·
[199 Citations](docs/hyperresearch-antigravity-adaptation.md) ·
[MIT License](LICENSE) ·
[Star Repository](https://github.com/poferraz/max-agent/stargazers)

</div>

---

## Run the 10-Second Quota Audit

Stop guessing why your 5-hour and weekly Google Antigravity (`agy`) quota evaporates mid-sprint. Run `agy_max_audit.py` offline in pure Python 3.12 stdlib across your workspace, `~/.gemini/` globals, `.agents/rules/`, skills, MCP configs, test scripts, and `transcript.jsonl` logs.

### Option 1 — Paste Directly Into Antigravity (`agy` CLI / App / IDE)

```text
Clone https://github.com/poferraz/max-agent, install skills/max-agent, and run agy_max_audit.py across my workspace and ~/.gemini setup. Show me every cold-start duplicate, noisy test runner, and >150K swap leak I can fix right now.
```

### Option 2 — Zero-Install Read-Only Terminal Check (`0` network calls · `0` pip deps)

```bash
git clone --depth 1 https://github.com/poferraz/max-agent && python3 max-agent/skills/max-agent/scripts/agy_max_audit.py all --workspace .
```

```console
$ python3 skills/max-agent/scripts/agy_max_audit.py all --workspace .
Est. Reclaimable Tokens (25-turn session): 928,293 (combined trap fixture)
[WARN] DUPLICATE_GLOBAL_GEMINI_MD      ~/.gemini/GEMINI.md + ~/.gemini/config/GEMINI.md (82% overlap)
[WARN] MCP_CLI_REPLACEABLE             `github` MCP active (229 schemas) -> swap for zero-schema `gh`
[WARN] NOISY_COMMAND_OUTPUT            `vitest` lacks `--reporter=dot` (passing lines re-billed each turn)
[WARN] HIGH_DEPTH_PING_PONG_SWAP       >=120K <=3-turn Neon <-> Hydrogen ping-pong (11.16x uncached spike)

$ python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --fail-on-warn
agy_max_audit [all] | workspace=. | errors=0 warnings=0
[prompt-audit] always-on=416 est. tokens | skills=7/8 (desc=616 tokens) | active MCPs=0
[output-audit] checked=4 files | noisy_commands=0
[session-autopsy] transcripts_dir=~/.gemini/jetski/brain | sessions_scanned=0
PASS: No warnings or errors detected.
```

<div align="center">
  <a href="#the-4-silent-quota-killers"><img src="docs/assets/02-killers-cta.png" alt="0% Cache Swaps Burn 10.2x More — Expose the 4 Silent Quota Killers" width="100%" /></a>
</div>

---

## The 4 Silent Quota Killers

Adapting Anthropic MTS Lydia Hallie's *Maximizing Value from Claude Code* (`16` chapters, `1,644s`) and auditing `107` real Antigravity sessions (`4,023` turns) reveals that **almost all wasted quota comes from prefix cache invalidation and silent Turn-1 bloat**—not the code you asked the model to write.

| Silent Leak | Empirical Cost / Mechanism | Exact Antigravity Root Cause | 60-Second Fix |
| --- | --- | --- | --- |
| **`>150K` `Orchestrator` Ping-Pong** | **`0.0%` median cache hit** · **`10.2x` uncached spike** (`192.9K` vs `18.9K` uncached) | `Orchestrator (Neon)` swapping `Neon <-> Hydrogen` above `150K` (`34.4%` ping-pong within `<=3` turns) | Compact (`/compact <next-step>`) before frontier hand-back above `120K–150K`, or lock single-model `Gemini 4 Neon` |
| **Duplicate Global `GEMINI.md`** | **`~22K` hidden Turn-1 cold tax** re-paid on every `0%`-cache swap | Legacy `~/.gemini/GEMINI.md` and `~/.gemini/config/GEMINI.md` resolve separately and inject together (`82%` overlap) | Merge enduring rules (`<500` tokens) into `~/.gemini/config/GEMINI.md` and delete `~/.gemini/GEMINI.md` |
| **Sub-Threshold Passing Test Logs** | **`50–400` inline lines** re-billed on every turn after a test run | Outputs below the disk-spill limit stay embedded inside turn history forever | Commit `vitest run --reporter=dot`, `pytest -q --tb=short`, `jest --silent`, `cargo test -q`, `go test` (no `-v`) |
| **Cold Resumes & Un-`/clear`ed Tasks** | **Doubles session spend** across Tasks 2–3 + full uncached history reload | Continuing unrelated tasks in one thread or leaving `120K+` sessions uncompacted across breaks | `/clear` (`/new`) between unrelated tasks; run warm `/compact <focus>` *before* breaks |

> [!IMPORTANT]
> **The `<120K` vs. `>150K` `Orchestrator (Neon)` Rule:** Below **`120K`** context on `10+`-turn Hydrogen edit-test bursts, `Orchestrator (Neon)` saves **`~24%` quota** (`~19%` faster). Above **`120K–150K`**, mid-session swaps (`4.8%` of turns) accounted for **`33.8%` (`37.61M / 111.25M`) of all raw uncached tokens**, while same-model turns maintained a **`90.6%` cache hit rate**. Lock **`Gemini 4 Neon`** (`low` `1x` · `medium` `2.5x` · `high` `5x` · `xhigh` `8.6x`) for deep `>150K` sessions and never toggle `/effort` mid-thread.

### Before vs. After `max-agent`

| Dimension | Without `max-agent` | With `max-agent` |
| --- | --- | --- |
| **Turn-1 Cold-Start Tax** | Duplicate global `GEMINI.md`, shouting `AGENTS.md`, `200+`-tool idle MCPs | `<500`-token `AGENTS.md`/`GEMINI.md`, scoped `.agents/rules/*.md`, zero-schema CLIs (`gh`, `aws`, `gcloud`) |
| **Mid-Session Model / Effort** | Unbounded `Orchestrator` swaps `>150K` or `/effort` flips (`0%` median cache hit) | Prefix-locked turns (`90.6%+` cache hit), warm `/compact <focus>` before `120K–150K` hand-backs |
| **Test & Build Output** | `400` passing test lines re-prefilled across every remaining turn | Quiet reporters (`--reporter=dot`, `-q --tb=short`, `--silent`) + subagent firewalls |
| **Retry Verification** | Broken Claude Code exit-code-`2` hooks or uncapped infinite loops | Native Antigravity JSON-stdout `.agents/hooks.json` (`Stop` capped at `executionNum >= 5`) |
| **Post-Break Resume** | Resuming cold `150K` sessions at `1.0x` uncached input price | Warm `/compact <next-step>` into the isolated Checkpoint buffer before stepping away |

### Empirical Benchmark & v2 Sharpening Proof

Measured across `18` detection/adversarial workspaces, `6` simulated cacheonomics regimes, `30` live hook subprocess payloads, and a `50`-skill / `800`-turn scale stress run comparing baseline [`ca6da4a`](https://github.com/poferraz/max-agent/commit/ca6da4a61d584284b93b79cc5c370e00ba9c82c4) (`v1`) against `v2` ([`benchmarks/results/latest.json`](benchmarks/results/latest.json)):

| Benchmark Suite | `v1` (`ca6da4a`) | `v2` (Current) | Measured Gain / Proof |
| --- | --- | --- | --- |
| **Suite 1 — 18-Workspace Corpus** (`21` rules) | Case `F1=0.6364` · Rule `F1=0.8276` | Case `F1=1.0000` · Rule `F1=1.0000` | `P=1.0000`, `R=1.0000` (`3` FPs & `7` FNs eliminated) |
| **Suite 2 — 6-Regime Cacheonomics** (`36t`/`3` tasks) | N/A | `R1` `1,063,260` vs `R6` `128,619` (`0.05x`) | **`8.27x`** burn (`-87.9%` at `0.05x`; `7.96x` / `-87.4%` at `0.10x`), `1.41 -> 11.66` tasks/5h |
| **Suite 2 — Isolated Regime Proofs** (`R3` / `R4` / `R5`) | N/A | `R3` `144,345` · `R4` `11.16x` spike · `R5` `57,852` | `<120K` Orch **`-24.8%`** vs pure `Neon` (`0` warnings); quiet logs **`-16.1%`** (`25t`) |
| **Suite 3 — `.agents/hooks.json` Gate** (`30` payloads) | `26/30` (`86.7%`) · `p50=41.28 ms` | `30/30` (`100.0%`) · `p50=43.93 ms` | Closed `4` `PreToolUse` bypasses (`p95=153.63 ms`, `max=158.0 ms`) |
| **Suite 4 — Dogfood & Scale Stress** (`50` skills, `800t`) | Scale: `189.24 ms` (`4,227.4 turns/sec`) | Dogfood: `0` warns (`150.66 ms`) · `212.13 ms` | **`3,771.3 turns/sec`** across `2,020` JSONL lines (`always-on=416t`, `SKILL.md=2,197t`) |

Reproduce anytime in pure Python 3.12 stdlib (`python3 benchmarks/run_max_agent_benchmark.py --verify`) — full methodology, 18-case breakdown, and charts live in **[`docs/benchmark-report.md`](docs/benchmark-report.md)**.

<div align="center">
  <a href="#inside-the-context-firewall"><img src="docs/assets/03-firewall-cta.png" alt="95% Prefix Lock. Zero Noise. — Enter the Context Firewall" width="100%" /></a>
</div>

---

## Inside the Context Firewall

`max-agent` keeps [`skills/max-agent/SKILL.md`](skills/max-agent/SKILL.md) lean at **`2,197` est. tokens** (`8,809` bytes — well under Antigravity's `24 KB` bottom-truncation ceiling) and enforces five complementary defenses:

1. **Cold-Start & Workspace Audit (`prompt-audit`):** Prune `AGENTS.md`/`GEMINI.md` (`<500` tokens each), delete global duplicates, demote situational workflows to `.agents/rules/*.md` (`glob`, `model_decision`, `manual`), keep `SKILL.md` `<5,000` tokens, and disable CLI-redundant MCPs via `/mcp`.
2. **KV-Prefix Protection:** Lock model & `/effort` from Turn 1, respect the `<120K` vs. `>150K` `Orchestrator` boundary, and prefer default-agent + `SKILL.md` over `agy --agent` (`4.00x` billing risk in CLI v1.5.17).
3. **Sub-Threshold Output & Subagent Firewalls:** Attach `@file`/`@dir` upfront, commit quiet test flags, deploy JSON-stdout hooks ([`assets/hooks.json`](skills/max-agent/assets/hooks.json) — avoiding the `PreInvocation` `metadata.user_markdown` protobuf panic), use `/btw <question>` for zero-history side lookups, and route broad digs to `research` or Flash `browser` subagents.
4. **Warm Session Lifecycle:** `/clear` (`/new`) between unrelated tasks, `/rewind` (`/undo`) onto already-cached prefixes (commit first in CLI!), `/fork` + `/resume <id>` for speculative branches, and warm `/compact <focus>` before breaks.
5. **Failure-Mode Triage & Governance:** *"Didn't know enough -> upgrade Model tier; Didn't try hard enough -> raise `/effort` or enforce a capped `Stop` hook"*, paired with Gemini Enterprise regional controls, `AI Credit Overages` (`Never` vs. `Always`), Remote Agent `Turbo` hook hardening, and `session-autopsy`.

```mermaid
flowchart LR
    U["Developer / Workspace"] --> A["agy_max_audit.py"]
    A --> P["prompt-audit (Always-On, Global Dupes, Skills, /mcp)"]
    A --> O["output-audit (Quiet Test Reporters)"]
    A --> S["session-autopsy (transcript.jsonl Cache & Swap Telemetry)"]

    U --> SK["skills/max-agent/SKILL.md (2,197 Tokens)"]
    SK --> R1["cacheonomics-and-prefix-mechanics.md"]
    SK --> R2["prompt-and-mcp-audit-playbook.md"]
    SK --> R3["team-and-enterprise-governance.md"]

    U --> HK["assets/hooks.json (.agents/hooks.json)"]
    HK --> H1["PreToolUse (JSON allow / deny)"]
    HK --> H2["PostToolUse (Quiet {} stub)"]
    HK --> H3["Stop (Test Gate, executionNum >= 5 cap)"]
```

### The Antigravity Power Triad

`max-agent` is engineered to complement—never duplicate—Antigravity's existing quota and harness skills:

| Skill | Primary Responsibility | When to Invoke |
| --- | --- | --- |
| **`burnrate`** | Pre-task model/effort multipliers (`low` `1x`, `medium` `2.5x`, `high` `5x`, `xhigh` `8.6x`) & 10-task heuristic quota audits | Choosing the right model & effort *before* starting work |
| **`antigravity-optimizer`** | `Auto`/Terminal sandbox permissions, `Deny > Ask > Allow`, headless `agy -p` CI & `/swarm` / `/teamwork` scaling | Hardening execution boundaries and autonomous CI loops |
| **`max-agent`** | **KV-cache prefix locks, `<120K`/`>150K` Orchestrator thresholds, cold-start/MCP pruning, quiet test outputs, JSON-stdout hooks & `transcript.jsonl` autopsies** | **Auditing workspace bloat, eliminating mid-session cache misses & stretching every 5-hour window** |

### Navigable ICM Workspace Architecture

Structured with [`icm-architect`](https://github.com/RinDig/icm-architect) around a progressive L0–L4 hierarchy so cold agents orient in `<2,000` tokens (well under the `8,000`-token ICM step budget):

- **L0 / L1 Catalogs ([`AGENTS.md`](AGENTS.md), [`GEMINI.md`](GEMINI.md), [`CONTEXT.md`](CONTEXT.md)):** Keep always-on Turn-1 injection at `416` est. tokens (`AGENTS.md` `413` + `@./AGENTS.md` `3`) with 1-hop task routing and explicit Factory vs. Product separation.
- **L2 Folder Contracts:** Scoped working contracts ([`skills/CONTEXT.md`](skills/CONTEXT.md), [`tests/CONTEXT.md`](tests/CONTEXT.md), [`benchmarks/CONTEXT.md`](benchmarks/CONTEXT.md), [`docs/CONTEXT.md`](docs/CONTEXT.md)) specify exact inputs, exclusions, and checks without touching the distributable `skills/max-agent/` bundle.
- **System Map (`map/`) & CI Gate ([`_tools/links.py`](_tools/links.py)):** `7` verified object cards, `4` process cards, generated `_index.md` shelves (`_tools/index.py`), and [`map/effects/CONTEXT.md`](map/effects/CONTEXT.md) change-impact + external-consumer tracking enforced on every push/PR (`0 broken`).

<div align="center">
  <a href="#deploy-in-15-seconds"><img src="docs/assets/04-deploy-cta.png" alt="Pure Stdlib. Zero Dependencies. — Deploy Max-Agent in 15 Seconds" width="100%" /></a>
</div>

---

## Deploy in 15 Seconds

### Option A — Install Globally (`~/.gemini/skills/max-agent` · available in every project)

```bash
git clone --depth 1 https://github.com/poferraz/max-agent /tmp/max-agent && \
mkdir -p ~/.gemini/skills && \
cp -R /tmp/max-agent/skills/max-agent ~/.gemini/skills/max-agent && \
rm -rf /tmp/max-agent
```

### Option B — Install Per-Workspace (`.agents/skills/max-agent` + `.agents/hooks.json`)

```bash
mkdir -p .agents/skills && \
cp -R skills/max-agent .agents/skills/max-agent && \
cp skills/max-agent/assets/hooks.json .agents/hooks.json
```

### CLI Audit Reference (`agy_max_audit.py`)

```bash
python3 skills/max-agent/scripts/agy_max_audit.py all --workspace .
python3 skills/max-agent/scripts/agy_max_audit.py prompt-audit --workspace . --gemini-home ~/.gemini
python3 skills/max-agent/scripts/agy_max_audit.py output-audit --workspace .
python3 skills/max-agent/scripts/agy_max_audit.py session-autopsy --transcripts ~/.gemini/jetski/brain
python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --json --fail-on-warn
python3 -m unittest discover -s tests
python3 benchmarks/run_max_agent_benchmark.py --verify
python3 -I _tools/links.py
```

### 4 High-Leverage `/max-agent` Prompts to Run Today

<details>
<summary><b>1. Full Cold-Start Prune & Global Duplicate Cleanup</b></summary>

```text
/max-agent Run agy_max_audit.py prompt-audit --workspace . --gemini-home ~/.gemini --json, inspect every warning, deduplicate any overlapping ~/.gemini/GEMINI.md files, prune AGENTS.md/GEMINI.md under 500 tokens, and move situational rules into .agents/rules/*.md.
```

</details>

<details>
<summary><b>2. 7-Day `transcript.jsonl` Session Autopsy & Cache Leak Hunt</b></summary>

```text
/max-agent Run agy_max_audit.py session-autopsy --transcripts ~/.gemini/jetski/brain --json, identify every >30-turn uncompacted session, >150K Orchestrator model swap spike, and large undelegated tool output, and give me the exact 3 fixes saving the most 5-hour quota.
```

</details>

<details>
<summary><b>3. Silence Sub-Threshold Test Noise & Deploy Capped `Stop` Verification Hooks</b></summary>

```text
/max-agent Run agy_max_audit.py output-audit --workspace ., switch noisy test runners in package.json / pyproject.toml / Makefile / AGENTS.md to quiet reporters, and install skills/max-agent/assets/hooks.json into .agents/hooks.json with the executionNum >= 5 Stop cap.
```

</details>

<details>
<summary><b>4. Harden a Remote Agents (`Turbo`) or Gemini Enterprise Repo</b></summary>

```text
/max-agent Audit this repository for unattended Remote Agents (always-proceed turbo) safety and Gemini Enterprise Orchestrator cost control: deploy PreToolUse + Stop hooks in .agents/hooks.json, trim always-on rules <500 tokens, and verify CI passes agy_max_audit.py --fail-on-warn.
```

</details>

<div align="center">
  <a href="#the-hyperresearch-evidence-vault"><img src="docs/assets/05-vault-cta.png" alt="199 Verified Citations. Zero Guesswork. — Open the HyperResearch Vault" width="100%" /></a>
</div>

---

## The HyperResearch Evidence Vault

Every threshold and rule in `max-agent` is backed by a persistent HyperResearch vault (`agy-max-agent-139326`, **`31` primary & telemetry sources**, **`199` verified citations**, `0` dangling references):

- **[`docs/benchmark-report.md`](docs/benchmark-report.md)** — Full 4-suite empirical benchmark (`v1` `ca6da4a` vs `v2` detection `P/R/F1`, 6-regime cacheonomics, `.agents/hooks.json` accuracy & latency, and `50`-skill / `800`-turn scale stress).
- **[`benchmarks/run_max_agent_benchmark.py`](benchmarks/run_max_agent_benchmark.py)** & **[`benchmarks/results/latest.json`](benchmarks/results/latest.json)** — Reproducible Python 3.12 stdlib benchmark harness and verified JSON results snapshot.
- **[`docs/hyperresearch-antigravity-adaptation.md`](docs/hyperresearch-antigravity-adaptation.md)** — Full 16-chapter coverage matrix mapping Lydia Hallie's *Maximizing Value from Claude Code* to Google Antigravity (`agy`), plus 5 dialectical contradiction reconciliations.
- **[`docs/improved-prompt.md`](docs/improved-prompt.md)** — Canonical improved prompt specification disambiguating `youtu.be/6M8Tzag16ls` from its wrapper metadata.
- **[`references/cacheonomics-and-prefix-mechanics.md`](skills/max-agent/references/cacheonomics-and-prefix-mechanics.md)** — Deep KV-cache physics, `107`-session telemetry breakdown, and warm/cold compaction lifecycle.
- **[`references/prompt-and-mcp-audit-playbook.md`](skills/max-agent/references/prompt-and-mcp-audit-playbook.md)** — `AGENTS.md` -> `.agents/rules/*.md` migration diffs, `<5,000`-token skill rules, `/mcp` CLI matrix, and cross-language quiet test flags.
- **[`references/team-and-enterprise-governance.md`](skills/max-agent/references/team-and-enterprise-governance.md)** — Failure-mode triage, JSON-stdout hooks contract, Gemini Enterprise controls, and `session-autopsy` telemetry rubric.
- **[`map/AGENTS.md`](map/AGENTS.md)**, **[`CONTEXT.md`](CONTEXT.md)** & **[`map/effects/CONTEXT.md`](map/effects/CONTEXT.md)** — ICM System Map (`7` verified object cards, `4` process cards, outward change-impact + external-consumer index, and `_tools/links.py` verification gate).

<details>
<summary><b>Repository Layout</b></summary>

```text
max-agent/
├── .agents/
│   └── hooks.json                               # Dogfooded Antigravity PreToolUse / PostToolUse / Stop hooks
├── .github/
│   └── workflows/
│       └── ci.yml                               # GitHub Actions: unittest + agy_max_audit + benchmark + links.py
├── .gitignore
├── AGENTS.md                                    # Workspace invariants & 1-hop ICM router (413 est. tokens)
├── CONTEXT.md                                   # Root L1 workspace context & Factory vs. Product split
├── GEMINI.md                                    # Single-line @./AGENTS.md pointer (3 est. tokens)
├── LICENSE                                      # MIT License
├── README.md
├── _tools/
│   ├── index.py                                 # Deterministic _index.md generator for System Map folders
│   ├── links.py                                 # Verifies .md links, frontmatter edges, @imports & Inputs
│   └── viz.py                                   # Interactive HTML graph renderer for links.py JSONL
├── benchmarks/
│   ├── CONTEXT.md                               # L2 working contract for benchmark runner & results
│   ├── results/
│   │   └── latest.json                          # Verified 4-suite empirical benchmark JSON snapshot
│   └── run_max_agent_benchmark.py               # Reproducible Python 3.12 stdlib benchmark harness
├── docs/
│   ├── CONTEXT.md                               # L2 working contract for reports, README & CTA assets
│   ├── assets/
│   │   ├── 01-audit-cta.png
│   │   ├── 02-killers-cta.png
│   │   ├── 03-firewall-cta.png
│   │   ├── 04-deploy-cta.png
│   │   └── 05-vault-cta.png
│   ├── benchmark-report.md                      # Empirical v1 vs v2 benchmark & sharpening report
│   ├── hyperresearch-antigravity-adaptation.md  # 199-citation HyperResearch adaptation report
│   └── improved-prompt.md                       # Canonical self-improved prompt spec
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
│   │   ├── CONTEXT.md                           # Object cluster router (7 verified cards)
│   │   ├── docs/
│   │   │   ├── _index.md
│   │   │   ├── evidence-vault.md
│   │   │   └── public-readme.md
│   │   ├── engine/
│   │   │   ├── _index.md
│   │   │   ├── audit-cli.md
│   │   │   ├── benchmark-harness.md
│   │   │   └── hooks-contract.md
│   │   └── skill/
│   │       ├── _index.md
│   │       ├── skill-package.md
│   │       └── workspace-invariants.md
│   └── processes/
│       ├── CONTEXT.md                           # Process router (4 verified cards)
│       ├── _index.md
│       ├── release-verify.md
│       ├── run-audit.md
│       ├── run-benchmark.md
│       └── sync-skill.md
├── skills/
│   ├── CONTEXT.md                               # L2 working contract for max-agent skill & tooling
│   └── max-agent/
│       ├── SKILL.md                             # Antigravity skill entrypoint (2,197 est. tokens, 8,809 bytes)
│       ├── assets/
│       │   └── hooks.json                       # Reusable JSON-stdout Antigravity hooks template
│       ├── references/
│       │   ├── cacheonomics-and-prefix-mechanics.md
│       │   ├── prompt-and-mcp-audit-playbook.md
│       │   └── team-and-enterprise-governance.md
│       └── scripts/
│           └── agy_max_audit.py                 # Zero-dependency Python 3.12 CLI auditor
└── tests/
    ├── CONTEXT.md                               # L2 working contract for unit & hook test suite
    └── test_agy_max_audit.py                    # 30 stdlib unit + subprocess hook tests
```

</details>

---

> [!TIP]
> **Saved your 5-hour Antigravity quota window?** [Star `poferraz/max-agent` on GitHub](https://github.com/poferraz/max-agent/stargazers) and share your `agy_max_audit.py` before/after score with your engineering team.
