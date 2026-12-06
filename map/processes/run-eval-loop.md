---
type: process
title: Run Eval Loop
description: Execute the 5-layer evaluation pipeline, immutable corpus checks, monotonic ratchets, and PaperOrchestra integration.
status: verified
verified_date: 2026-12-05
verified_commit: 8d11339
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

1. **Layer 0 (Parity & Unit Tests):** Verify 3-way compiled hooks parity (`hooks_sync.py --verify`) and run `python3 -m unittest discover -s tests` (`evals/run_eval_loop.py:95-109`).
2. **Layer 1 (Provenance, Anti-Slop, Metrics Sync & Hygiene):** Execute `provenance_audit.verify_provenance` (`strict_headlines=True`), `prose_audit.audit_prose` (`strict=True`), `metrics_sync.audit_metrics_sync` (`strict=True`), and `hygiene_audit.audit_hygiene` (`evals/run_eval_loop.py:111-144`, `evals/checks/provenance_audit.py:438-480`).
3. **Layer 2 (Immutable Corpus):** Verify SHA-256 checksums and evaluate 18 `dev/` + 15 locked `holdout/` cases via `corpus_integrity.verify_corpus` (`evals/run_eval_loop.py:146-157`, `evals/checks/corpus_integrity.py:1-340`).
4. **Layers 3–4 (Behavioral & Monotonic Ratchet):** Run `agy_max_audit.py --isolated --verify-hooks-behavior`, `_tools/links.py`, `run_max_agent_benchmark.py --verify`, and `check_monotonic_ratchet` against `evals/baseline_floors.json` (`evals/run_eval_loop.py:159-246`).
5. **Layer 5 & Graduation:** In `--mode deep`, run `AgentReview` and `LitReviewQuality` on `docs/paper/max_agent_report.pdf` (`evals/run_eval_loop.py:248-285`), write `evals/results/eval_latest.json` (`evals/run_eval_loop.py:304-306`), and promote floors via `ratchet --update` (`evals/run_eval_loop.py:311-325`).

## If you change this

- **Hits:** `evals/results/eval_latest.json`, `evals/baseline_floors.json`, `evals/ledger.jsonl`, `evals/lessons.md`, `tests/test_eval_loop.py`, and `.github/workflows/{ci,deep-eval}.yml`.
- **Does not hit:** Runtime `.agents/hooks.json` interception or `skills/*/SKILL.md` catalogs until rules/corpus patterns change.

## Surfaces

| Surface | Role |
|---|---|
| GitHub Actions (`ci.yml`, `deep-eval.yml`) | Automates offline Layers 0–4 per commit and weekly Layer 5 deep reviews |
| Maintainer release check | Runs `python3 evals/run_eval_loop.py run --mode ci --verify` & `ratchet --update` |

## See

- Objects: [Eval Loop](../objects/engine/eval-loop.md), [Source Registry](../objects/docs/source-registry.md), [Hooks Contract](../objects/engine/hooks-contract.md), [Audit CLI](../objects/engine/audit-cli.md), [Benchmark Harness](../objects/engine/benchmark-harness.md), [Evidence Vault](../objects/docs/evidence-vault.md)
- Source: [run_eval_loop.py](../../evals/run_eval_loop.py), [evals/CONTEXT.md](../../evals/CONTEXT.md)
