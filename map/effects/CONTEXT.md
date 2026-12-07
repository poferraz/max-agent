# Change-Impact Index (`poferraz/max-agent`)

Open the listed object and process cards *before* editing an area. If this index disagrees with a card, the card wins—fix the card.

## Outward Change-Impact Routing

| If you are changing | Open these cards first |
|---|---|
| **Plugin manifest** (`plugin.json`) | [Plugin Manifest](../objects/plugin/plugin-manifest.md), [Sync Skill](../processes/sync-skill.md) |
| **Audit CLI** (`skills/max-agent/scripts/agy_max_audit.py` + `_audit/`) | [Audit CLI](../objects/engine/audit-cli.md), [Run Audit](../processes/run-audit.md) |
| **Session Fence** (`skills/max-agent/scripts/session_fence.py`) | [Session Fence](../objects/plugin/session-fence.md), [Hooks Contract](../objects/engine/hooks-contract.md) |
| **Hooks Source & JSON** (`evals/hooks_src/*`, `hooks.json`, `.agents/hooks.json`, `skills/max-agent/assets/hooks.json`) | [Hooks Contract](../objects/engine/hooks-contract.md), [Sync Skill](../processes/sync-skill.md) |
| **Flash Subagents** (`agents/*.md`) | [Flash Subagents](../objects/plugin/flash-subagents.md), [Run Audit](../processes/run-audit.md) |
| **Guardrail Rules** (`rules/*.md`) | [Guardrail Rules](../objects/plugin/guardrail-rules.md), [Run Audit](../processes/run-audit.md) |
| **Sources & Provenance** (`sources/registry.json`, `provenance_audit.py`) | [Source Registry](../objects/docs/source-registry.md), [Eval Loop](../objects/engine/eval-loop.md), [Run Eval Loop](../processes/run-eval-loop.md) |
| **5-Layer Eval Loop & Corpus** (`evals/*`) | [Eval Loop](../objects/engine/eval-loop.md), [Run Eval Loop](../processes/run-eval-loop.md), [Release Verify](../processes/release-verify.md) |
| **Skill bundles** (`skills/{max-agent,burnrate,antigravity-optimizer}/`) | [Skill Package](../objects/skill/skill-package.md), [Burnrate Skill](../objects/skill/burnrate-skill.md), [Optimizer Skill](../objects/skill/optimizer-skill.md), [Sync Skill](../processes/sync-skill.md) |
| **Benchmark suite** (`benchmarks/run_max_agent_benchmark.py`, `results/latest.json`, `evals/model_constants.json`) | [Benchmark Harness](../objects/engine/benchmark-harness.md), [Run Benchmark](../processes/run-benchmark.md) |
| **Docs, Paper & Vector Assets** (`README.md`, `docs/*.md`, `docs/paper/`, `docs/assets/*.svg`) | [Public README](../objects/docs/public-readme.md), [Evidence Vault](../objects/docs/evidence-vault.md), [Source Registry](../objects/docs/source-registry.md) |
| **GitHub Pages Showcase** (`site/**`, `.impeccable/`, `DESIGN.md`, `PRODUCT.md`) | [Pages Showcase](../objects/docs/pages-showcase.md), [Public README](../objects/docs/public-readme.md) |
| **Workspace invariants / ICM map** (`AGENTS.md`, `GEMINI.md`, `CONTEXT.md`, `*/CONTEXT.md`, `map/**`) | [Workspace Invariants](../objects/skill/workspace-invariants.md), [Release Verify](../processes/release-verify.md) |
| **CI & Release workflows** (`.github/workflows/{ci,deep-eval,pages,release}.yml`, `.github/dependabot.yml`) | [Release Verify](../processes/release-verify.md), [Eval Loop](../objects/engine/eval-loop.md), [Pages Showcase](../objects/docs/pages-showcase.md) |

## External Consumers (What Outside This Repo Points In)

| External Consumer | Target Path(s) Read / Invoked | Silent Failure Mode If Moved or Changed | Landing Card |
|---|---|---|---|
| **Antigravity unified plugin loader** | [plugin.json](../../plugin.json) -> `skills/`, `agents/`, `rules/`, [hooks.json](../../hooks.json) | Plugin install breaks or loads stale rules/hooks on `PLUGIN_SCHEMA_INVALID` / `HOOKS_PARITY_DRIFT` | [Plugin Manifest](../objects/plugin/plugin-manifest.md), [Hooks Contract](../objects/engine/hooks-contract.md) |
| **Installed global skills** | `~/.gemini/skills/{max-agent,burnrate,antigravity-optimizer}` synced from `skills/*` | Global Antigravity sessions run stale scripts/hooks or fail `agy_max_audit.py --gemini-home ~/.gemini` catalog dedup | [Skill Package](../objects/skill/skill-package.md), [Sync Skill](../processes/sync-skill.md) |
| **GitHub Actions CI & Deep Eval** | `.github/workflows/{ci,deep-eval}.yml` invokes `hooks_sync.py`, `tests`, `agy_max_audit.py`, benchmark, `_tools/links.py`, `evals/run_eval_loop.py` | CI breaks on push/PR if script/test paths move or `--baseline-ref` is required | [Release Verify](../processes/release-verify.md), [Eval Loop](../objects/engine/eval-loop.md) |
| **Antigravity runtime & `<user_rules>`** | Auto-loads root [AGENTS.md](../../AGENTS.md), `GEMINI.md` (`@./AGENTS.md`), [.agents/hooks.json](../../.agents/hooks.json), `rules/*.md`, and `agents/*.md` | Bloating `AGENTS.md` taxes Turn 1; broken 4-event `hooks.json` blocks calls, panics `ScrubInternalFields`, or loops `Stop` | [Workspace Invariants](../objects/skill/workspace-invariants.md), [Hooks Contract](../objects/engine/hooks-contract.md) |
| **`--baseline-ref ca6da4a` git objects** | `benchmarks/run_max_agent_benchmark.py:190-260` reads `ca6da4a:skills/max-agent/scripts/agy_max_audit.py` and `ca6da4a:skills/max-agent/assets/hooks.json` via `git show` | Rewriting history or breaking CLI JSON compatibility desynchronizes `v1` vs. `v3` comparisons | [Benchmark Harness](../objects/engine/benchmark-harness.md), [Run Benchmark](../processes/run-benchmark.md) |
