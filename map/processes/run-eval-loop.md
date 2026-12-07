---
type: process
title: Run Eval Loop
description: Execute the 5-layer evaluation pipeline, immutable corpus checks, monotonic ratchets, and PaperOrchestra integration.
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
consumes: [../objects/engine/eval-loop.md, ../objects/docs/source-registry.md, ../objects/engine/hooks-contract.md, ../objects/engine/audit-cli.md, ../objects/engine/benchmark-harness.md, ../objects/docs/evidence-vault.md]
produces: [../objects/engine/eval-loop.md, ../objects/docs/source-registry.md]
---

# run-eval-loop

Runs the 5-layer evaluation orchestrator verifying hooks parity, unit tests, provenance/anti-slop/metrics/hygiene gates, SHA-256 locked dev/holdout regression cases, monotonic baseline floors, and optional PaperOrchestra autorater critiques.

## Input → Movement → Output

Inputs are `sources/registry.json`, `evals/model_constants.json`, `evals/rules/slop_patterns.json`, `evals/corpus/{dev,holdout,manifest.json}`, `evals/baseline_floors.json`, `benchmarks/results/latest.json`, and documentation/paper artifacts. `evals/run_eval_loop.py` sequentially runs Layer 0–4 offline gates (`--mode ci`) plus optional live URL and PaperOrchestra autoraters (`--mode deep`), writing `evals/results/eval_latest.json` and updating `evals/ledger.jsonl` / `evals/lessons.md` or `evals/baseline_floors.json` on graduation/ratchet commands.

## Why this shape

Separating fast, deterministic stdlib checks (`ci`) from credentialed PaperOrchestra LLM reviews (`deep`) guarantees deterministic gating on every push while allowing scholarly critique findings to graduate incrementally into code rules, SHA-256 locked corpus cases, and monotonic floors.

## Steps

1. **Layer 0 (Parity & Unit Tests):** Verify 3-way compiled hooks parity (`hooks_sync.py --verify`) and run `python3 -m unittest discover -s tests` (`evals/run_eval_loop.py:104-118`).
2. **Layer 1 (Provenance, Anti-Slop, Metrics Sync & Hygiene):** Execute `provenance_audit.verify_provenance` (`strict_headlines=True`, opt-out `P0` targets, per-`E0` safe spans, bounded `[M]-[N]` ranges, & unregistered `[N]`/`[N, M]` validation), `prose_audit.audit_prose` (`strict=True`), `metrics_sync.audit_metrics_sync` (`strict=True`), `hygiene_audit.audit_hygiene`, `release_hygiene.audit_release_hygiene`, and `render_figures.py --verify` (`evals/run_eval_loop.py:120-162`, `evals/checks/provenance_audit.py:450-669`).
3. **Layer 2 (Immutable Corpus):** Verify SHA-256 checksums and evaluate `25` `dev/` (`14` hook + `1` `prompt_bloat_sample.md` + `5` prose + `5` provenance) + `23` locked `holdout/` cases (`48` total) via `corpus_integrity.verify_corpus` (`evals/run_eval_loop.py:164-175`, `evals/checks/corpus_integrity.py:1-359`).
4. **Layers 3–4 (Behavioral & Monotonic Ratchet):** Run `agy_max_audit.py --isolated --verify-hooks-behavior`, `_tools/links.py`, `run_max_agent_benchmark.py --verify`, and `check_monotonic_ratchet` against `evals/baseline_floors.json` (`evals/run_eval_loop.py:177-267`).
5. **Layer 5 & Graduation:** In `--mode deep`, run `AgentReview` and `LitReviewQuality` on `docs/paper/max_agent_report.pdf` (`evals/run_eval_loop.py:269-306`), write `evals/results/eval_latest.json:1-73` (`evals/run_eval_loop.py:325-327`), and promote floors via `ratchet --update` (`evals/run_eval_loop.py:332-346`).

## If you change this

- **Hits:** `evals/results/eval_latest.json:1-73`, `evals/baseline_floors.json`, `evals/ledger.jsonl:1-22`, `evals/lessons.md:1-30`, `tests/test_eval_loop.py:1-479` (`18` tests), and `.github/workflows/{ci,deep-eval}.yml`.
- **Does not hit:** Runtime `.agents/hooks.json` interception or `skills/*/SKILL.md` catalogs until rules/corpus patterns change.

## Surfaces

| Surface | Role |
|---|---|
| GitHub Actions (`ci.yml`, `deep-eval.yml`) | Automates offline Layers 0–4 per commit and weekly Layer 5 deep reviews |
| Maintainer release check | Runs `python3 evals/run_eval_loop.py run --mode ci --verify` & `ratchet --update` |

## See

- Objects: [Eval Loop](../objects/engine/eval-loop.md), [Source Registry](../objects/docs/source-registry.md), [Hooks Contract](../objects/engine/hooks-contract.md), [Audit CLI](../objects/engine/audit-cli.md), [Benchmark Harness](../objects/engine/benchmark-harness.md), [Evidence Vault](../objects/docs/evidence-vault.md)
- Source: [run_eval_loop.py](../../evals/run_eval_loop.py), [baseline_floors.json](../../evals/baseline_floors.json)
