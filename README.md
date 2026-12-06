# `poferraz/max-agent` (`v3.1.0`)

**Context budget control, bounded execution guardrails, verified provenance, and continuous evaluation for Google Antigravity (`agy`).**

`max-agent` unifies `max-agent` (prompt-cache discipline and static/session auditing), `burnrate` (model tier and effort routing), and `antigravity-optimizer` (permissions, reversibility hooks, and remote sandboxing) into a single Python 3.12 stdlib-only Antigravity plugin with zero external runtime dependencies.

- [Technical Report (`docs/paper/max_agent_report.pdf`)](docs/paper/max_agent_report.pdf)
- [Benchmark Report (`docs/benchmark-report.md`)](docs/benchmark-report.md)
- [Source & Evidence Registry (`SOURCES.md`)](SOURCES.md) · [`sources/registry.json`](sources/registry.json)
- [5-Layer Evaluation Loop (`evals/CONTEXT.md`)](evals/CONTEXT.md)
- [Repository Context Map (`CONTEXT.md`)](CONTEXT.md)

---

## Core Design Principles

1. **Minimize Always-On Context Bloat (`E1`):** Keep combined [`AGENTS.md`](AGENTS.md) + [`GEMINI.md`](GEMINI.md) at **`465` estimated tokens** (`30` + `1` lines; ceiling `480`t). Move task guidance into `3` on-demand `model_decision` rules (`1,608`t total, `< 600`t each) and `3` progressively disclosed skills (`231`t total metadata description).
2. **Isolate Exploration with Read-Only Flash Subagents (`E1`, `E2-primary`):** Route bounded search, diff auditing, quota review, and provenance checking to `4` read-only `flash` subagents (`repo-scout`, `diff-reviewer`, `quota-auditor`, `provenance-reviewer`) containing zero write/edit tools (`commandExecutionPolicy: off` on exploration/provenance reviewers).
3. **Compile Deterministic 4-Event Hooks (`E1`):** Maintain hook logic in readable Python (`evals/hooks_src/`) compiled by [`evals/checks/hooks_sync.py`](evals/checks/hooks_sync.py) into byte-identical [`hooks.json`](hooks.json), [`.agents/hooks.json`](.agents/hooks.json), and [`skills/max-agent/assets/hooks.json`](skills/max-agent/assets/hooks.json) (`33,149` bytes):
   - `SessionStart`: advisory routing fences for `xhigh` overkill, short subagent prompts, and unorchestrated multi-file loops (never blocks, fails open `{}`).
   - `PreToolUse`: fails closed on malformed JSON; blocks quoted/subshell destructive commands, `.env*` (exempting `.env.example`/`.sample`/`.template`), `~/.ssh/`, `.git/` mutations, `git add -f` on plan/personal files, and local `/home/` / `.gemini/jetski/brain/` path leaks in file edits. Allows `git commit --no-verify`.
   - `PostToolUse`: emits minimal `{}` (avoiding documented `user_markdown` serialization panics).
   - `Stop`: caps automated verification retries at `executionNum >= 5`, chaining `unittest`, `_tools/links.py`, and sub-400 ms `evals/checks/hygiene_audit.py --quick`.
4. **Separate Evidence Tiers (`Zero E0`):** Every quantitative figure links cleanly to [`sources/registry.json`](sources/registry.json) (`45` entries) as executable repository measurements (`E1`), primary/secondary documentation and benchmarks (`E2-primary` / `E2-secondary`), or explicitly parameterized analytical sensitivity models (`E3-model`). Unreproduced community reports (`SRC-007`) are banned from product headlines and restricted to methodology Limitations.

---

## Architecture Overview

```mermaid
flowchart LR
    T["Always-On Prefix (465t: AGENTS.md + GEMINI.md)"] --> SK["3 Skills (231t meta) & 3 model_decision Rules"]
    SK --> AG["4 Read-Only Flash Subagents"]
    SK --> AU["agy_max_audit.py (_audit/* stdlib CLI)"]
    T --> HK["Compiled 3-Way 4-Event hooks.json (33,149 B)"]
    HK --> EV["5-Layer Eval Loop & Ratchet (evals/)"]
    AU --> EV
    EV --> PO["PaperOrchestra Technical Report & Autoraters"]
```

---

## Verified Benchmark & Evaluation Summary (`v3.1.0`)

Head-to-head comparison against baseline commit [`ca6da4a`](https://github.com/poferraz/max-agent/commit/ca6da4a61d584284b93b79cc5c370e00ba9c82c4) (`v1`) captured in [`benchmarks/results/latest.json`](benchmarks/results/latest.json) and rendered deterministically by [`evals/render_figures.py`](evals/render_figures.py):

![Executable Suite 1 and Suite 3 Convergence](docs/assets/fig-suite1-3-convergence.svg)

| Verification Suite / Layer | Tier | Baseline (`ca6da4a`) | Converged `v3.1.0` (`HEAD`) | Scope & Key Invariant |
|---|---|---|---|---|
| **Suite 1 — Audit Detection** | `E1` | Rule F1 `0.5918` (`8` FP, `32` FN) | Rule F1 **`1.0000`** (`0` FP, `0` FN) | `50` workspaces (`37` traps, `13` clean), `33` rules (`1,650` checks) |
| **Suite 3 — Live Hook Payloads** | `E1` | `35.0%` (`55/157`) | **`100.0%` (`157/157`)** | `25` SessionStart, `107` PreToolUse, `5` PostToolUse, `20` Stop (`58.66` ms p50, `101.29` ms p95) |
| **Suite 4 — Plugin Contracts** | `E1` | N/A | `passed = true` (`0` fails) | `plugin.json` `3.1.0`, `3` skills, `4` Flash agents, `3` rules, `33,149`-B 3-way parity |
| **Suite 5 — ICM Context Graph** | `E1` | N/A | `passed = true` (`0` broken) | `534` links checked, `5,972`t max cold walk across `34` routes (`< 8,000`t cap) |
| **Suite 6 — Polyglot Fuzz** | `E1` | N/A | **`1.00` recall**, `0` FP, `0` crashes | `32` seeded multi-language repos across `7` mutation families |
| **Suite 7 — Dogfood & Scale** | `E1` | `288.03` ms (`6,943.7` t/s) | `427.24` ms (**`4,681.2` t/s**) | `5` isolated dogfood audits (`0` warns); `100` skills, `2,000` turns, `25,908` KB RSS |
| **Suite 2 — Cacheonomics** | `E3-model` | Unoptimized `R1` `8.27x` (`0.05x` read) | Managed `R6` **`1.00x`** reference | `11` parametric regimes using [`evals/model_constants.json`](evals/model_constants.json) |
| **Eval Loop & Corpus** | `E1` | N/A | **`113` unit tests**, `100%` dev/holdout | `18` dev + `15` locked SHA-256 holdout cases + monotonic ratchet floors |

![Suite 2 E3-model Parametric Cost Sensitivity](docs/assets/fig-suite2-sensitivity.svg)

---

## Quickstart & Local Verification

Install the plugin locally into `~/.gemini` using Python 3.12+ (only stdlib required for all audits, hooks, and CI gates):

```bash
git clone --depth 1 https://github.com/poferraz/max-agent
python3 max-agent/skills/max-agent/scripts/agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn
```

Run the full deterministic verification suite locally inside `poferraz/max-agent`:

```bash
python3 evals/checks/hooks_sync.py --verify
python3 -m unittest discover -s tests
python3 benchmarks/run_max_agent_benchmark.py --verify
python3 -I _tools/links.py
python3 evals/run_eval_loop.py run --mode ci --verify
```

For deep scholarly inspection using [`google-research/paper-orchestra`](https://github.com/google-research/paper-orchestra) (`Apache-2.0`, optional `GEMINI_API_KEY`):

```bash
python3 evals/run_eval_loop.py run --mode deep --check-urls --verify
```

---

## Repository Structure

- [`AGENTS.md`](AGENTS.md) & [`GEMINI.md`](GEMINI.md) — Compact always-on routing instructions (`465` est. tokens combined).
- [`plugin.json`](plugin.json) & [`hooks.json`](hooks.json) — Plugin manifest (`v3.1.0`) and compiled 3-way `hooks.json`.
- [`skills/`](skills/CONTEXT.md) — Three progressively disclosed skills (`max-agent`, `burnrate`, `antigravity-optimizer`) and stdlib audit CLI (`skills/max-agent/scripts/_audit/`).
- [`agents/`](agents/CONTEXT.md) & [`rules/`](rules/CONTEXT.md) — `4` read-only `flash` subagents and `3` `model_decision` rule files.
- [`sources/registry.json`](sources/registry.json) & [`SOURCES.md`](SOURCES.md) — Canonical source provenance registry (`45` entries) and BibTeX (`docs/references.bib`) / `CITATION.cff` outputs.
- [`evals/`](evals/CONTEXT.md) — Modular hook compiler (`hooks_src/`, `hooks_sync.py`), Layer 1–4 checks, SHA-256 `dev`/`holdout` corpus, monotonic `baseline_floors.json`, append-only `ledger.jsonl`, and `adapters/paper_orchestra_bridge.py`.
- [`benchmarks/`](benchmarks/CONTEXT.md) & [`tests/`](tests/CONTEXT.md) — 7-suite benchmark harness (`run_max_agent_benchmark.py`) and 113-test `unittest` suite.
- [`docs/`](docs/CONTEXT.md) & [`map/`](map/AGENTS.md) — PaperOrchestra LaTeX report (`docs/paper/max_agent_report.{tex,pdf}`), deterministic SVGs (`docs/assets/`), benchmark analysis, and L0–L4 ICM System Map.
