# max-agent

**`max-agent`** is a Google Antigravity (`agy`) skill and zero-dependency Python audit toolkit adapting Anthropic MTS Lydia Hallie's webinar *"Maximizing Value from Claude Code"* (Goldcast, 16 chapters / 1,644s — disambiguated from the clickbait YouTube wrapper `youtu.be/6M8Tzag16ls`) to Google Antigravity's CLI, App, IDE, Remote Agents, and Gemini Enterprise ecosystem.

While `burnrate` focuses on pre-task effort/mode selection (`1x / 2.5x / 5x / 8.6x`) and `antigravity-optimizer` covers permissions, sandboxing, and CI, **`max-agent`** owns **KV-cache prefix mechanics, cold-start prompt/MCP auditing, sub-threshold command-output control, warm-vs-cold compaction lifecycle, failure-mode triage, and local `transcript.jsonl` session autopsies**.

---

## Architecture Overview

```mermaid
flowchart LR
    U["Developer / Workspace"] --> A["agy_max_audit.py"]
    A --> P["prompt-audit (AGENTS/GEMINI, Global Dupes, Skills, /mcp)"]
    A --> O["output-audit (Quiet Test Reporters)"]
    A --> S["session-autopsy (transcript.jsonl Cache & Swap Telemetry)"]

    U --> SK["skills/max-agent/SKILL.md (<2,200 Tokens)"]
    SK --> R1["cacheonomics-and-prefix-mechanics.md"]
    SK --> R2["prompt-and-mcp-audit-playbook.md"]
    SK --> R3["team-and-enterprise-governance.md"]

    U --> HK["assets/hooks.json (.agents/hooks.json)"]
    HK --> H1["PreToolUse (JSON deny/allow)"]
    HK --> H2["PostToolUse (Quiet {} stub)"]
    HK --> H3["Stop (Test Gate, executionNum >= 5 cap)"]
```

---

## Key Antigravity Adaptation Highlights

Grounded in our HyperResearch synthesis ([`docs/hyperresearch-antigravity-adaptation.md`](docs/hyperresearch-antigravity-adaptation.md)) and canonical prompt specification ([`docs/improved-prompt.md`](docs/improved-prompt.md)):

1. **Orchestrator (`<120K`) vs. `>150K` Swap Paradox:** `Orchestrator (Neon)` saves `~24%` quota (`~19%` faster) on `10+`-turn Hydrogen execution bursts under `120K` context, whereas empirical `107`-session logs show mid-session model/effort swaps above `150K` hit `0.0%` median cache hit (`10.2x` uncached spike). Compact (`/compact <next-step>`) before frontier hand-back above `120K–150K` or lock single-model `Gemini 4 Neon`.
2. **Cold-Start & Global Duplicate Elimination:** Keep `AGENTS.md` and `GEMINI.md` under `<500` tokens each (`<1,000` combined), eliminate duplicate `~/.gemini/GEMINI.md` + `~/.gemini/config/GEMINI.md` double injection, demote situational workflows to `.agents/rules/*.md` (`glob`, `model_decision`, `manual`), keep `SKILL.md` under `<5,000` tokens (bottom-truncates at `24 KB`), and swap CLI-replaceable MCPs (`github`, `aws`, `gcloud`, `git`, `filesystem`) for native CLIs (`gh`, `aws`, `gcloud`, `git`).
3. **Sub-Threshold Output Bloat & JSON-Stdout Hooks:** Verbose passing test logs below the spill-to-disk limit stay in every future turn's prefix. Enforce quiet reporters (`vitest run --reporter=dot`, `pytest -q --tb=short`, `jest --silent`, `cargo test -q`, `go test` without `-v`) and deploy [`skills/max-agent/assets/hooks.json`](skills/max-agent/assets/hooks.json) using Antigravity's JSON stdin/stdout contract (`Stop` capped at `executionNum >= 5`, never exit-code `2` and never `PreInvocation` `metadata.user_markdown`).
4. **Warm Lifecycle & Enterprise Telemetry:** Run `/clear` (`/new`) between unrelated tasks, `/rewind` (`/undo`) onto cached prefixes (commit before CLI `/rewind`), `/btw <question>` for zero-history side lookups, and warm `/compact <focus>` before stepping away. Audit local trajectories with `agy_max_audit.py session-autopsy` alongside Gemini Enterprise `AI developer tools` and `AI Credit Overages` (`Never` vs. `Always`).

---

## Installation

### Option A: Workspace Skill
Copy or symlink `skills/max-agent` into your project's `.agents/skills/` directory:

```bash
mkdir -p .agents/skills
cp -R skills/max-agent .agents/skills/max-agent
```

### Option B: Global Antigravity Skill (`~/.gemini/skills/max-agent`)
Install globally via Antigravity `save_skill` (targeting `./skills/max-agent`) or copy directly:

```bash
mkdir -p ~/.gemini/skills
cp -R skills/max-agent ~/.gemini/skills/max-agent
```

### Optional: Deploy Deterministic Lifecycle Hooks
Copy the Antigravity JSON-stdout hook template to your workspace root:

```bash
mkdir -p .agents
cp skills/max-agent/assets/hooks.json .agents/hooks.json
```

---

## CLI Audit Usage (`agy_max_audit.py`)

`agy_max_audit.py` uses Python 3.12 standard library only (zero external `pip` dependencies):

```bash
# Run all checks (prompt-audit + output-audit + session-autopsy)
python3 skills/max-agent/scripts/agy_max_audit.py all --workspace .

# Individual subcommands
python3 skills/max-agent/scripts/agy_max_audit.py prompt-audit --workspace . --gemini-home ~/.gemini
python3 skills/max-agent/scripts/agy_max_audit.py output-audit --workspace .
python3 skills/max-agent/scripts/agy_max_audit.py session-autopsy --transcripts ~/.gemini/jetski/brain

# CI / Automation flags (machine-readable JSON + non-zero exit on warnings/errors)
python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --json --fail-on-warn
```

---

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

---

## Repository Layout

```text
max-agent/
├── .gitignore
├── README.md
├── docs/
│   ├── improved-prompt.md
│   └── hyperresearch-antigravity-adaptation.md
├── skills/
│   └── max-agent/
│       ├── SKILL.md
│       ├── assets/
│       │   └── hooks.json
│       ├── references/
│       │   ├── cacheonomics-and-prefix-mechanics.md
│       │   ├── prompt-and-mcp-audit-playbook.md
│       │   └── team-and-enterprise-governance.md
│       └── scripts/
│           └── agy_max_audit.py
└── tests/
    └── test_agy_max_audit.py
```