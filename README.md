<div align="center">

<img src="docs/assets/hero-banner.png" alt="max-agent — Antigravity Cache & Context Engine" width="100%" />

# max-agent

**Your 5-hour Antigravity quota isn't dying from the code you ship. It's dying from `0%`-cache model swaps, silent global `GEMINI.md` duplicates, and 400-line passing test logs.**

[![CI](https://github.com/poferraz/max-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/poferraz/max-agent/actions/workflows/ci.yml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B%20%7C%20Zero%20Deps-3776AB?style=flat-square&logo=python&logoColor=white)](skills/max-agent/scripts/agy_max_audit.py)
[![Antigravity Skill](https://img.shields.io/badge/Antigravity%20(agy)-Native%20Skill-22D3EE?style=flat-square)](skills/max-agent/SKILL.md)
[![HyperResearch Verified](https://img.shields.io/badge/HyperResearch-199%20Verified%20Citations-A855F7?style=flat-square)](docs/hyperresearch-antigravity-adaptation.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-10B981?style=flat-square)](LICENSE)
[![Star Repo](https://img.shields.io/github/stars/poferraz/max-agent?style=social)](https://github.com/poferraz/max-agent/stargazers)

**[30-Second Audit](#-run-the-10-second-quota-leak-check-right-now)** ·
**[The 10.2x Swap Paradox](#-where-your-antigravity-tokens-actually-go)** ·
**[Live Terminal Demo](#-watch-agy_max_auditpy-catch-every-leak-in-40ms)** ·
**[5 Cacheonomics Laws](#-the-5-layer-context-firewall--antigravity-power-triad)** ·
**[Install in 15s](#-15-second-installation--copy-paste-prompts)** ·
**[HyperResearch Report](docs/hyperresearch-antigravity-adaptation.md)**

</div>

---

## ⚡ Run the 10-Second Quota Leak Check Right Now

Stop guessing why your 5-hour and weekly Google Antigravity (`agy`) quota evaporates mid-sprint. Run a **read-only, zero-dependency** diagnostic across your workspace, `~/.gemini/` globals, MCP configs, test scripts, and `transcript.jsonl` logs in seconds.

### Option 1 — Paste Directly Into Antigravity (`agy` CLI / App / IDE)

```text
Clone https://github.com/poferraz/max-agent, install skills/max-agent, and run agy_max_audit.py across my workspace and ~/.gemini setup. Show me every cold-start duplicate, noisy test runner, and >150K swap leak I can fix right now.
```

### Option 2 — Zero-Install Read-Only Terminal Check (Python 3.12 stdlib · 0 network calls)

```bash
git clone --depth 1 https://github.com/poferraz/max-agent && python3 max-agent/skills/max-agent/scripts/agy_max_audit.py all --workspace .
```

---

## 🔥 Where Your Antigravity Tokens Actually Go

Adapting Anthropic MTS Lydia Hallie's *Maximizing Value from Claude Code* (`16` chapters, `1,644s`) and cross-checking `107` real Antigravity sessions (`4,023` turns) reveals that **nearly all avoidable burn comes from prefix cache invalidation and silent Turn-1 bloat**—not the code you actually asked the model to write.

<div align="center">
  <img src="docs/assets/telemetry-benchmark.svg" alt="Antigravity Cacheonomics 107 Sessions Telemetry Benchmark" width="100%" />
</div>

<br />

<div align="center">
  <img src="docs/assets/cache-paradox.png" alt="0% Cache Swap Vortex vs 95% Prefix Hit Stream" width="100%" />
</div>

### The 4 Silent Quota Killers

| Silent Leak | Empirical Cost / Mechanism | Exact Antigravity Root Cause | 60-Second Fix |
| --- | --- | --- | --- |
| **`>150K` `Orchestrator` Ping-Pong** | **`0.0%` median cache hit** · **`10.2x` uncached spike** (`192.9K` vs `18.9K` uncached) | `Orchestrator (Neon)` swapping `Neon <-> Hydrogen` above `150K` (`34.4%` ping-pong within `<=3` turns) | Compact (`/compact <next-step>`) before frontier hand-back above `120K–150K`, or lock single-model `Gemini 4 Neon` |
| **Duplicate Global `GEMINI.md`** | **`~22K` hidden Turn-1 cold tax** re-paid on every `0%`-cache swap | Both `~/.gemini/GEMINI.md` and `~/.gemini/config/GEMINI.md` resolve separately and inject together (`82%` overlap) | Merge enduring rules (`<500` tokens) into `~/.gemini/config/GEMINI.md` and delete `~/.gemini/GEMINI.md` |
| **Sub-Threshold Passing Test Logs** | **`50–400` inline lines** re-billed on every turn after test run | Outputs below the disk-spill threshold stay embedded inside turn history forever | Commit `vitest run --reporter=dot`, `pytest -q --tb=short`, `jest --silent`, `cargo test -q`, `go test` (no `-v`) |
| **Cold Resumes & Un-`/clear`ed Tasks** | **Doubles session spend** across Tasks 2–3 + full uncached history reload | Continuing unrelated tasks in one thread or leaving `120K+` sessions uncompacted across breaks | `/clear` (`/new`) between unrelated tasks; run warm `/compact <focus>` *before* breaks |

> [!IMPORTANT]
> **The `<120K` vs. `>150K` `Orchestrator (Neon)` Rule:** Below **`120K`** context on `10+`-turn Hydrogen edit-test bursts, `Orchestrator (Neon)` saves **`~24%` quota** and runs **`~19%` faster**. Above **`120K–150K`**, mid-session swaps (`4.8%` of turns) accounted for **`33.8%` (`37.61M / 111.25M`) of all raw uncached tokens**. Run `/compact <checkpoint>` before frontier return—or lock standalone **`Gemini 4 Neon`** (`high` `5x` / `medium` `2.5x`, already `32%` cheaper per task than Carbon).

---

## 🖥️ Watch `agy_max_audit.py` Catch Every Leak in 40ms

`agy_max_audit.py` inspects `AGENTS.md`, `GEMINI.md`, global `~/.gemini/` duplicates, `.agents/rules/*.md` `24 KB` caps, `SKILL.md` bottom-truncation risks, active `/mcp` tool bloat, test scripts, and `transcript.jsonl` cache trajectories—offline in Python 3.12 stdlib.

<div align="center">
  <img src="docs/assets/terminal-demo.svg" alt="agy_max_audit.py Before and After Terminal Demo" width="100%" />
</div>

### Before vs. After `max-agent`

| Dimension | ❌ Without `max-agent` | ✅ With `max-agent` |
| --- | --- | --- |
| **Turn-1 Cold-Start Tax** | Duplicate global `GEMINI.md`, shouting `AGENTS.md`, `200+`-tool idle MCPs (`~22K+` wasted tokens) | `<500`-token `AGENTS.md`/`GEMINI.md`, scoped `.agents/rules/*.md`, zero-schema CLIs (`gh`, `aws`, `gcloud`) |
| **Mid-Session Model / Effort** | Unbounded `Orchestrator` swaps `>150K` or ad-hoc `/effort` flips (`0%` median cache hit) | Prefix-locked turns (`90.6%+` cache hit), warm `/compact <focus>` before `120K–150K` hand-backs |
| **Test & Build Output** | `400` passing test lines re-prefilled across every remaining turn | Quiet reporters (`--reporter=dot`, `-q --tb=short`, `--silent`) + subagent firewalls |
| **Retry Verification** | Broken Claude Code exit-code-`2` hooks or uncapped infinite loops | Native Antigravity JSON-stdout `.agents/hooks.json` (`Stop` capped at `executionNum >= 5`) |
| **Post-Break Resume** | Resuming cold `150K` sessions at `1.0x` uncached input price | Warm `/compact <next-step>` into the isolated Checkpoint buffer (`⊠`) before stepping away |
| **Observability** | Guessing why weekly quota vanished | Deterministic `prompt-audit`, `output-audit`, and `session-autopsy` on `transcript.jsonl` |

---

## 🛡️ The 5-Layer Context Firewall & Antigravity Power Triad

<div align="center">
  <img src="docs/assets/context-firewall.png" alt="5-Layer Antigravity Context Firewall" width="100%" />
</div>

`max-agent` enforces five complementary disciplines inside Antigravity (`skills/max-agent/SKILL.md` stays lean at **`~1,905` est. tokens**—well clear of Antigravity's `24 KB` bottom-truncation limit):

1. **Cold-Start & Workspace Audit (`prompt-audit`):** Prune `AGENTS.md`/`GEMINI.md` (`<500` tokens each), eliminate global duplicates, demote situational workflows to `.agents/rules/*.md` (`glob`, `model_decision`, `manual`), cap `SKILL.md` under `<5,000` tokens, and disable CLI-redundant MCPs via `/mcp`.
2. **KV-Prefix Protection:** Lock model & `/effort` from Turn 1, respect the `<120K` vs. `>150K` `Orchestrator` boundary, and avoid `agy --agent` custom-agent profiles (`4.00x` billing risk in CLI v1.5.17).
3. **Sub-Threshold Output & Subagent Firewalls:** Attach `@file`/`@dir` upfront, enforce quiet test flags, deploy JSON-stdout hooks ([`assets/hooks.json`](skills/max-agent/assets/hooks.json) — avoiding the `PreInvocation` `metadata.user_markdown` protobuf panic), use `/btw <question>` for zero-history side lookups, and route broad digs to `research` or Flash `browser` subagents.
4. **Warm Session Lifecycle:** `/clear` (`/new`) between unrelated tasks, `/rewind` (`/undo`) onto already-cached prefixes (commit first in CLI!), `/fork` + `/resume <id>` for speculative branches, and warm `/compact <focus>` before breaks.
5. **Failure-Mode Triage & Governance:** *"Didn't know enough → upgrade Model tier; Didn't try hard enough → raise `/effort` or enforce a capped `Stop` hook"*, paired with Gemini Enterprise regional controls, `AI Credit Overages` (`Never` vs. `Always`), Remote Agent `Turbo` hook hardening, and `session-autopsy`.

```mermaid
flowchart LR
    U["Developer / Workspace"] --> A["agy_max_audit.py"]
    A --> P["prompt-audit (Always-On, Global Dupes, Skills, /mcp)"]
    A --> O["output-audit (Quiet Test Reporters)"]
    A --> S["session-autopsy (transcript.jsonl Cache & Swap Telemetry)"]

    U --> SK["skills/max-agent/SKILL.md (~1,905 Tokens)"]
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

---

## 🚀 15-Second Installation & Copy-Paste Prompts

### Option A: Install Globally (`~/.gemini/skills/max-agent` — available in every project)

```bash
git clone --depth 1 https://github.com/poferraz/max-agent /tmp/max-agent && \
mkdir -p ~/.gemini/skills && \
cp -R /tmp/max-agent/skills/max-agent ~/.gemini/skills/max-agent && \
rm -rf /tmp/max-agent
```

*(In Antigravity App/CLI, you can also run `save_skill` pointing at `./skills/max-agent`.)*

### Option B: Install Per-Workspace (`.agents/skills/max-agent` + `.agents/hooks.json`)

```bash
mkdir -p .agents/skills && \
cp -R skills/max-agent .agents/skills/max-agent && \
cp skills/max-agent/assets/hooks.json .agents/hooks.json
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

---

## 🛠️ CLI Audit Reference (`agy_max_audit.py`)

Zero external dependencies — runs on stock Python 3.12+.

```bash
# Run all checks (prompt-audit + output-audit + session-autopsy)
python3 skills/max-agent/scripts/agy_max_audit.py all --workspace .

# Individual subcommands
python3 skills/max-agent/scripts/agy_max_audit.py prompt-audit --workspace . --gemini-home ~/.gemini
python3 skills/max-agent/scripts/agy_max_audit.py output-audit --workspace .
python3 skills/max-agent/scripts/agy_max_audit.py session-autopsy --transcripts ~/.gemini/jetski/brain

# CI / Automation flags (machine-readable JSON + non-zero exit code on warnings or errors)
python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --json --fail-on-warn

# Run the 18-test stdlib verification suite
python3 -m unittest discover -s tests
```

---

## 📚 Research Provenance & Deep Dives

Every threshold and rule in `max-agent` is backed by a persistent HyperResearch vault (`agy-max-agent-139326`, **`31` primary & telemetry sources**, **`199` verified citations**, `0` dangling references):

- **[`docs/hyperresearch-antigravity-adaptation.md`](docs/hyperresearch-antigravity-adaptation.md)** — Full 16-chapter coverage matrix mapping Lydia Hallie's *Maximizing Value from Claude Code* to Google Antigravity (`agy`), plus 5 dialectical contradiction reconciliations.
- **[`docs/improved-prompt.md`](docs/improved-prompt.md)** — Canonical improved prompt specification disambiguating `youtu.be/6M8Tzag16ls` from its wrapper metadata.
- **[`references/cacheonomics-and-prefix-mechanics.md`](skills/max-agent/references/cacheonomics-and-prefix-mechanics.md)** — Deep KV-cache physics, `107`-session telemetry breakdown, and warm/cold compaction lifecycle.
- **[`references/prompt-and-mcp-audit-playbook.md`](skills/max-agent/references/prompt-and-mcp-audit-playbook.md)** — `AGENTS.md` → `.agents/rules/*.md` migration diffs, `<5,000`-token skill rules, `/mcp` CLI matrix, and cross-language quiet test flags.
- **[`references/team-and-enterprise-governance.md`](skills/max-agent/references/team-and-enterprise-governance.md)** — Failure-mode triage, JSON-stdout hooks contract, Gemini Enterprise controls, and `session-autopsy` telemetry rubric.

---

<details>
<summary><b>Repository Layout</b></summary>

```text
max-agent/
├── .agents/
│   └── hooks.json                               # Dogfooded Antigravity PreToolUse / PostToolUse / Stop hooks
├── .github/
│   └── workflows/
│       └── ci.yml                               # GitHub Actions: unittest + agy_max_audit.py --fail-on-warn
├── .gitignore
├── AGENTS.md                                    # Ultra-lean workspace invariants (<150 tokens)
├── LICENSE                                      # MIT License
├── README.md
├── docs/
│   ├── assets/
│   │   ├── cache-paradox.png
│   │   ├── context-firewall.png
│   │   ├── hero-banner.png
│   │   ├── telemetry-benchmark.svg
│   │   └── terminal-demo.svg
│   ├── hyperresearch-antigravity-adaptation.md  # 199-citation HyperResearch adaptation report
│   └── improved-prompt.md                       # Canonical self-improved prompt spec
├── skills/
│   └── max-agent/
│       ├── SKILL.md                             # Antigravity skill entrypoint (~1,905 est. tokens)
│       ├── assets/
│       │   └── hooks.json                       # Reusable JSON-stdout Antigravity hooks template
│       ├── references/
│       │   ├── cacheonomics-and-prefix-mechanics.md
│       │   ├── prompt-and-mcp-audit-playbook.md
│       │   └── team-and-enterprise-governance.md
│       └── scripts/
│           └── agy_max_audit.py                 # Zero-dependency Python 3.12 CLI auditor
└── tests/
    └── test_agy_max_audit.py                    # 18 stdlib unit + subprocess hook tests
```

</details>

---

> [!TIP]
> **⭐ Saved your 5-hour Antigravity quota window?** [Star `poferraz/max-agent` on GitHub](https://github.com/poferraz/max-agent/stargazers) and share your `agy_max_audit.py` before/after score with your engineering team!