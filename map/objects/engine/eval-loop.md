---
type: object
title: Eval Loop
description: Five-layer provenance, anti-slop, metrics-sync, SHA-256 corpus, ratchet, and PaperOrchestra eval orchestrator.
cluster: engine
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
entity: evals/run_eval_loop.py
---

# Eval Loop (`evals/run_eval_loop.py`)

Coordinates continuous self-verification, SHA-256 immutable dev/holdout regression checks, fail-closed monotonic baseline ratcheting, deterministic figure rendering, and PaperOrchestra critique ingestion under [evals/CONTEXT.md](../../../evals/CONTEXT.md).

## Why this shape

Separating deterministic Layers 0–4 (`run --mode ci --verify`, strictly read-only without mutating tracked `eval_latest.json` unless `--write-report` is passed) from external LLM autoraters (`--mode deep`) keeps PR checks fast, offline, and Python 3.12 stdlib-only while enabling weekly PaperOrchestra reviews (`AgentReview`, `LitReviewQuality`, `Citation F1`, `SxS`) to append newly uncovered defects to `evals/ledger.jsonl` for graduation into code checks.

## Shape

- **Orchestrator (`evals/run_eval_loop.py:40-467`):** Executes Layer 0 (`hooks_sync.py`, `unittest`), Layer 1 (`provenance_audit.py` with opt-out `P0` targets, per-`E0` safe spans, bounded `[M]-[N]` legacy ranges, and unregistered `[N]`/`[N, M]` validation, `prose_audit.py`, `metrics_sync.py`, `hygiene_audit.py`, `release_hygiene.py`, `render_figures.py --verify`), Layer 2 (`corpus_integrity.py`), Layer 3 (`agy_max_audit.py --isolated --verify-hooks-behavior`, `_tools/links.py`, `run_max_agent_benchmark.py --verify`), Layer 4 (`check_monotonic_ratchet`, fail-closed on missing metrics), and Layer 5 deep PaperOrchestra hooks; supports `graduate` and `ratchet --update`.
- **Immutable Corpus (`evals/checks/corpus_integrity.py:1-359`, `evals/corpus/manifest.json:1-58`):** Verifies exact SHA-256 checksums across `dev/` (`25` cases: `14` hook + `1` `prompt_bloat_sample.md` + `5` prose + `5` provenance) and locked `holdout/` (`23` cases; `48` total) against `hooks.json`, `prose_audit`, and `provenance_audit`.
- **Static Quality & Figure Renderers:** `evals/checks/prose_audit.py:1-205` + `evals/rules/slop_patterns.json:1-41` flag AI slop (requiring non-empty `eval:allow` `reason="..."` comments); `evals/checks/metrics_sync.py:13-289` verifies repo parity; `evals/render_figures.py:1-420` renders deterministic SVG and TikZ plots (incl. `R5` & `R8` `ref_x` clearance).
- **Learning & Ratchet State:** Append-only `evals/ledger.jsonl:1-22`, `evals/lessons.md:1-30`, `evals/baseline_floors.json:1-19` (`unit_tests_min = 198`), `evals/results/eval_latest.json:1-73`, and `evals/adapters/paper_orchestra_bridge.py:1-329`.

Citations: `evals/run_eval_loop.py:1-467`, `evals/checks/provenance_audit.py:1-733`, `evals/checks/corpus_integrity.py:1-359`, `evals/checks/prose_audit.py:1-205`, `evals/checks/metrics_sync.py:1-289`, `evals/checks/hygiene_audit.py:1-299`, `evals/adapters/paper_orchestra_bridge.py:1-329`, `evals/render_figures.py:1-420`, `evals/baseline_floors.json:1-19`, `evals/corpus/manifest.json:1-58`, `evals/ledger.jsonl:1-22`, `evals/lessons.md:1-30`, `evals/results/eval_latest.json:1-73`, `tests/test_eval_loop.py:1-479`

## Connected to

- **owns:** `evals/results/eval_latest.json`, `evals/baseline_floors.json`, `evals/ledger.jsonl`, `evals/lessons.md`, `evals/corpus/manifest.json`
- **owned-by:** repository `evals/` contract (`evals/CONTEXT.md`) and `.github/workflows/{ci,deep-eval}.yml`
- **joins:** [Source Registry](../docs/source-registry.md), [Hooks Contract](hooks-contract.md), [Audit CLI](audit-cli.md), [Benchmark Harness](benchmark-harness.md), [Public README](../docs/public-readme.md), [Run Eval Loop](../../processes/run-eval-loop.md)
- **looks-like-but-is-not:** `benchmarks/run_max_agent_benchmark.py` (handles 7-suite empirical performance/accuracy sweeps invoked by Layer 3 of this orchestrator)

## If you change this

- **Hits:** `evals/results/eval_latest.json`, `evals/baseline_floors.json` (on `ratchet --update`), `tests/test_eval_loop.py`, `.github/workflows/{ci,deep-eval}.yml`, and [Run Eval Loop](../../processes/run-eval-loop.md).
- **Does not hit:** Runtime `.agents/hooks.json` interception or `skills/*/SKILL.md` catalogs unless `slop_patterns.json` rules expand.

## Surfaces

| Surface | Role |
|---|---|
| GitHub Actions (`ci.yml`, `deep-eval.yml`) | Executes continuous offline Layer 0–4 verification and weekly deep autoraters |
| Developer CLI (`run_eval_loop.py`) | Runs `run --mode ci|deep --verify`, `graduate`, and monotonic `ratchet --update` |
| PaperOrchestra bridge (`paper_orchestra_bridge.py`) | Exports raw materials and ingests `AgentReview` / `LitReviewQuality` critiques into `ledger.jsonl` |

## See

- Orchestrator: [run_eval_loop.py](../../../evals/run_eval_loop.py)
- Corpus check: [corpus_integrity.py](../../../evals/checks/corpus_integrity.py)
- Monotonic floors: [baseline_floors.json](../../../evals/baseline_floors.json)
