<div align="center">

<a href="https://poferraz.github.io/max-agent/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-banner-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-banner-light.svg">
    <img alt="max-agent v3.3.0 — Bounded Context, Verified Execution" src="docs/assets/hero-banner-light.svg" width="100%">
  </picture>
</a>

<br>

[![CI](https://github.com/poferraz/max-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/poferraz/max-agent/actions/workflows/ci.yml)
[![Release v3.3.0](https://img.shields.io/badge/release-v3.3.0-151515?style=flat-square)](https://github.com/poferraz/max-agent/releases/tag/v3.3.0)
[![GitHub Pages](https://img.shields.io/badge/site-GitHub_Pages-0E352C?style=flat-square)](https://poferraz.github.io/max-agent/)
[![Python 3.12 stdlib](https://img.shields.io/badge/python-3.12_stdlib-518DD2?style=flat-square)](skills/max-agent/scripts/agy_max_audit.py)
[![License: MIT](https://img.shields.io/badge/license-MIT-3F3F3D?style=flat-square)](LICENSE)
[![Provenance: 47 verified sources (zero E0)](https://img.shields.io/badge/provenance-47_sources_%C2%B7_zero_E0-151821?style=flat-square)](SOURCES.md)

**Context budget control, compiled 4-event execution guardrails, zero-`E0` source provenance, and a 5-layer continuous evaluation loop for Google Antigravity (`agy`).**

[Live Interactive Showcase](https://poferraz.github.io/max-agent/) ·
[15-Page Report (PDF)](docs/paper/max_agent_report.pdf) ·
[Benchmark Report](docs/benchmark-report.md) ·
[Source Registry (47)](SOURCES.md) ·
[Changelog](CHANGELOG.md)

[Architecture](#architecture) ·
[Benchmarks](#benchmarks) ·
[Quickstart](#quickstart) ·
[Verification](#verification) ·
[Citation](#citation) ·
[Repository Layout](#repository-layout)

</div>

---

## Core Principles

- **Bounded Always-On Prefix (`423t <= 480t`):** `AGENTS.md` (`420t`) and `GEMINI.md` (`3t`) hold strictly the routing index (`423t`), while specialized rules load dynamically under `rules/` (`model_decision`, `1,642t` combined across `3` files, each `< 600t`) and `skills/` (`3` skills, `231t` combined descriptions; `max-agent/SKILL.md` `2,437t`) to keep cold-start KV-cache prefixes compact.
- **Deterministic 4-Event Hook Firewall (`157/157`):** All `SessionStart`, `PreToolUse`, `PostToolUse`, and `Stop` hooks compile with byte-identical 3-way parity (`60,947` B via deterministic `zlib+base64` compression shrinking `PreToolUse[0]` `138,260` B -> `31,903` B `< 32,767` B, paired with `PreToolUse[1]` `12,105` B and bounded static decompression in `safety_impact.py`) across root [hooks.json](hooks.json), [.agents/hooks.json](.agents/hooks.json), and [skills/max-agent/assets/hooks.json](skills/max-agent/assets/hooks.json), normalizing leading redirections, nested subshells, `coproc`/`function case`, arithmetic/FD heredocs, deep/stepped braces, `xargs -a`, prefixed/triple-quoted interpreter literals, and Git pathspec/glob secrets while capping retry loops at `executionNum >= 5`.
- **Risk-Tiered Model & Subagent Routing:** Four `flash` subagents (`@repo-scout`, `@provenance-reviewer` with `commandExecutionPolicy: off`; `@diff-reviewer`, `@quota-auditor` retaining sandboxed `run_command` for read-only verification only) omit all file-creation/editing tools, preserving main-agent context (`< 120K` Orchestrator bursts; warm-compacting across the `120K–150K` swap band to avoid `> 150K` cache invalidations).
- **ICM System Map (`CONTEXT.md` + `map/`):** Repository structure encodes loading discipline directly via layered `CONTEXT.md` contracts, domain specs under [map/](map/CONTEXT.md), and automated broken-link and citation-bounds verification ([`_tools/links.py`](_tools/links.py)).
- **Zero-`E0` Provenance & Continuous Ratchets:** Every technical claim resolves to [sources/registry.json](sources/registry.json) (`47` verified entries: `2` `E1`, `34` `E2-primary`, `9` `E2-secondary`, `1` `E2-community-unreproduced`, `1` `E3-model`, zero ungrounded `E0`), audited continuously by a 5-layer offline eval pipeline (`198` unit tests across `11` modules + optional deep autorater layer) with monotonic floor locks in [evals/baseline_floors.json](evals/baseline_floors.json) (`unit_tests_min = 198`).

---

## Architecture

```mermaid
flowchart LR
  C["Prefix & ICM Graph (423t <= 480t)"] --> H["Compiled 4-Event Hooks (60,947 B)"]
  H --> A["Audit CLI & 4 Flash Subagents"]
  A --> E["5-Layer Eval Loop & Floor Ratchets"]
  E --> P["47 Zero-E0 Sources & 15p Report"]
```

- **Plugin Surface ([`plugin.json`](plugin.json)):** Declares version `3.3.0`, `3` skills ([max-agent](skills/max-agent/SKILL.md), [burnrate](skills/burnrate/SKILL.md), [antigravity-optimizer](skills/antigravity-optimizer/SKILL.md)), `4` `flash` subagents under [agents/](agents/CONTEXT.md), `3` `model_decision` rules under [rules/](rules/CONTEXT.md), and the compiled 4-event [hooks.json](hooks.json) manifest.
- **Zero External Runtime Dependencies:** Every audit CLI, hook handler, benchmark suite, eval layer, and ICM verifier runs exclusively on Python `3.12` stdlib (`0` third-party runtime packages).

---

## Benchmarks

Head-to-head comparison between baseline commit [`ca6da4a`](https://github.com/poferraz/max-agent/commit/ca6da4a61d584284b93b79cc5c370e00ba9c82c4) (`v1`) and `v3.3.0` (`HEAD`) recorded in [`benchmarks/results/latest.json`](benchmarks/results/latest.json) and documented in [`docs/benchmark-report.md`](docs/benchmark-report.md).

<div align="center">

![Suite 1 and Suite 3 Convergence](docs/assets/fig-suite1-3-convergence.svg)

</div>

| Suite | Evidence Tier | `v1` (`ca6da4a`) | `v3.3.0` (`HEAD`) | Scope & Sample Size |
|---|---|---|---|---|
| **Suite 1: Detection Audit** | `E1` | `0.5918` Rule F1 (`8` FP, `32` FN) | **`1.0000` Rule F1** (`0` FP, `0` FN) | `50` in-repo synthetic fixture repos (`37` traps, `13` clean), `33` audit rules, `1,650` decisions |
| **Suite 2: Cacheonomics Sensitivity** | `E3-model` | `8.27x` unoptimized `R1` (`0.05x` read) | **`1.00x` `R6` stack** (`87.9%` modeled cut) | `11` deterministic regimes (`280` out-tok); ratio vs `R6`, not live billing |
| **Suite 3: Live Hook Subprocesses** | `E1` | `35.0%` (`55/157`), `51.63` ms p50 / `158.14` ms p95 | **`100.0%` (`157/157`)**, **`129.96` ms p50 / `166.24` ms p95** | `157` live stdin JSON subprocess pipes across all `4` lifecycle events (`109.82` ms mean, `200.75` ms max, `Stop` p50 `80.73` ms) |
| **Suite 4: Contracts & Hook Parity** | `E1` | N/A | **`passed = true`** (`0` errors) | `plugin.json` `3.3.0`, `3` skills, `4` agents, `3` rules, `60,947`-B 3-way compressed hook parity |
| **Suite 5: ICM Context Graph** | `E1` | N/A | **`passed = true`** (`0` broken) | `75` files, `603` link/input checks, `228` citation bounds, `36` cold walks (`<= 4,776`t) |
| **Suite 6: Polyglot Fuzz Matrix** | `E1` | N/A | **`1.00` trap recall**, `0` FP, `0` crashes | `32` seeded multi-language workspaces (`18` rule TPs across `17` traps + `15` clean TNs) across `7` families |
| **Suite 7: Dogfood & Scale Stress** | `E1` | `277.79` ms (`7,199.7` turns/s) | `382.14` ms (**`5,233.7` turns/s**) | `5` isolated self-audits (`423`t always-on, `0` warns, `475.24` ms med.); `100` skills, `2,000` turns, `25,224` KB RSS |
| **External OOD (`ood_public`)** | `E1` | `0.7603` F1 (`10` syntax corruptions) | **`1.0000` F1** (`0` corruptions, `0` crashes) | `5` unseen polyglot repos (`29`), `autofix` (`9`), `30` live hook probes, `6` transcripts (`9`), `198` unit tests |

<div align="center">

![Suite 2 E3-model Parametric Sensitivity](docs/assets/fig-suite2-sensitivity.svg)

</div>

> **Methodology Boundaries:** Executable suites (`E1`) validate offline fixture repositories, adversarial shell payloads, and deterministic ICM/parity invariants. Suite 2 (`E3-model`) reports normalized parametric cost multipliers under [`evals/model_constants.json`](evals/model_constants.json) (`0.05x` primary / `0.10x` conservative cache-read weights) rather than empirical provider billing.

---

## Quickstart

Clone once and run an isolated workspace audit with live hook behavior verification:

```bash
git clone --depth 1 https://github.com/poferraz/max-agent.git
python3 max-agent/skills/max-agent/scripts/agy_max_audit.py all \
  --workspace /path/to/your/project \
  --isolated \
  --verify-hooks-behavior \
  --fail-on-warn
```

Audit a recorded `transcript.jsonl` session trace (or filter a brain directory with `--since`, `--session`, `--limit`):

```bash
python3 skills/max-agent/scripts/agy_max_audit.py session-autopsy \
  --transcript path/to/transcript.jsonl
```

### Install, Configure & Uninstall

- **Bootstrap a workspace (hooks + starter `.agyauditignore`):**
  ```bash
  python3 max-agent/skills/max-agent/scripts/agy_max_audit.py init --workspace /path/to/your/project --dry-run
  python3 max-agent/skills/max-agent/scripts/agy_max_audit.py init --workspace /path/to/your/project
  ```
- **Reusable GitHub Action with SARIF 2.1.0 ([`action.yml`](action.yml)):**
  ```yaml
  - uses: poferraz/max-agent@v3.3.0
    with:
      workspace: "."
      verify-hooks-behavior: "true"
      sarif-file: "max-agent.sarif"
  ```
- **Custom hook policy:** Pass `--policy .agents/max-agent.toml` to `evals/checks/hooks_sync.py --build` to extend `extra_priv_cmds`, `extra_env_exempt`, or `stop.max_retries` / `stop.timeout_seconds`.
- **Disable or uninstall:** Silence the `SessionStart` routing fence with `MAX_AGENT_DISABLE_HOOK=1` or `BURNRATE_DISABLE_HOOK=1`; remove workspace hooks by deleting `.agents/hooks.json` and `.agyauditignore` (and `~/.gemini/skills/{max-agent,burnrate,antigravity-optimizer}` if installed globally).

---

## Verification

Every check runs offline via Python `3.12` stdlib and fails closed on regressions:

```bash
python3 evals/checks/hooks_sync.py --verify
python3 -m unittest discover -s tests
python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn
python3 benchmarks/run_max_agent_benchmark.py --baseline-ref ca6da4a --verify
python3 _tools/links.py
python3 evals/checks/release_hygiene.py --strict
python3 evals/run_eval_loop.py run --mode ci --verify
```

---

## Citation

Full methodology, bounded recursive command parsing proofs, all 33 audit rule taxonomies, and adversarial peer-review evaluations ([`google-research/paper-orchestra`](https://github.com/google-research/paper-orchestra)) are published in [docs/paper/max_agent_report.pdf](docs/paper/max_agent_report.pdf) (`CITATION.cff` and `docs/references.bib` stay synced via `provenance_audit.py`).

<details>
<summary>Cite poferraz/max-agent (v3.3.0) in BibTeX</summary>

```bibtex
@techreport{poferraz2026maxagent,
  title   = {Max-Agent: Context Budget Control, Bounded Execution Guardrails, and Reproducible Evaluation for Agentic Coding},
  author  = {poferraz},
  year    = {2026},
  month   = {December},
  version = {3.3.0},
  url     = {https://github.com/poferraz/max-agent}
}
```

</details>

---

## Repository Layout

| Path | Responsibility | Guide |
|---|---|---|
| [`skills/`](skills/CONTEXT.md) | 3 workflow skills & zero-dep Python `3.12` audit/telemetry CLI | [skills/CONTEXT.md](skills/CONTEXT.md) |
| [`agents/`](agents/CONTEXT.md) | 4 `flash` delegation personas (zero write tools; 2 sandboxed cmd) | [agents/CONTEXT.md](agents/CONTEXT.md) |
| [`rules/`](rules/CONTEXT.md) | 3 scoped `model_decision` rules (`< 600`t each) | [rules/CONTEXT.md](rules/CONTEXT.md) |
| [`hooks.json`](hooks.json) | Compiled 4-event hook firewall (`60,947`-B 3-way compressed parity) | [.agents/hooks.json](.agents/hooks.json) |
| [`map/`](map/CONTEXT.md) | ICM System Map (architectures, objects, processes, effects) | [map/AGENTS.md](map/AGENTS.md) |
| [`sources/`](sources/CONTEXT.md) | Zero-`E0` source registry (`47` sources) rendering `SOURCES.md`, `.bib`, `.cff` | [SOURCES.md](SOURCES.md) |
| [`evals/`](evals/CONTEXT.md) | 5-layer CI eval loop, prose/metrics/release checks, monotonic floors | [evals/CONTEXT.md](evals/CONTEXT.md) |
| [`benchmarks/`](benchmarks/CONTEXT.md) | 7-suite `v1` (`ca6da4a`) vs `v3.3.0` reproducible harness | [docs/benchmark-report.md](docs/benchmark-report.md) |
| [`tests/`](tests/CONTEXT.md) | Stdlib `unittest` suite (`198` tests / `11` modules: `hooks`, `audit`, `ICM`, `evals`) | [tests/CONTEXT.md](tests/CONTEXT.md) |
| [`docs/`](docs/CONTEXT.md) | Technical paper (LaTeX/PDF), harmonized SVGs, social card, citations | [docs/paper/max_agent_report.pdf](docs/paper/max_agent_report.pdf) |
| [`site/`](site/CONTEXT.md) | GitHub Pages interactive showcase (Three.js 3D ISOM hero + workbench) | [site/CONTEXT.md](site/CONTEXT.md) |
| [`_tools/`](_tools/links.py) | Context graph validator (`_index.md`, links, line citations) | [CONTEXT.md](CONTEXT.md) |

---

## Contributing, Security & License

- **Design System:** [PRODUCT.md](PRODUCT.md) · [DESIGN.md](DESIGN.md)
- **Governance & Community:** [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) · [CHANGELOG.md](CHANGELOG.md)
- **License:** Released under the [MIT License](LICENSE).
