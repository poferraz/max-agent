---
type: object
title: Source Registry
description: Canonical JSON provenance SSOT (sources/registry.json) rendering SOURCES.md, docs/references.bib, and CITATION.cff.
cluster: docs
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
entity: sources/registry.json
---

# Source Registry (`sources/registry.json`)

Tracks every primary, secondary, modeled, and excluded external citation in [registry.json](../../../sources/registry.json) (`49` entries) and verifies strict provenance across documentation and PaperOrchestra outputs via [provenance_audit.py](../../../evals/checks/provenance_audit.py).

## Why this shape

Single-source JSON prevents hand-edited bibliography drift, bans unverified (`E0`) claims statically, braces institutional BibTeX authors cleanly for `plainnat`, keeps internal CI tier/ID tags out of academic `references.bib` notes (`EV-011`), and enforces `banned_from_headlines: true` on unreproduced community posts (`SRC-007`) across `README.md`, `SKILL.md`, and paper sections outside Limitations.

## Shape

- **Registry SSOT (`sources/registry.json:1-1095`):** Stores `SRC-001`–`SRC-049` (including Smoosh POPL 2020 `SRC-046`, ShellCheck v0.12.0 `SRC-047`, Freehand `SRC-048`, and M9 live ablation `SRC-049`) with valid `evidence_tier` (`E1`, `E2-primary`, `E2-secondary`, `E2-community-unreproduced`, `E3-model`), `priority` (`P0`/`P1`), `scoped_claims`, and explicit `limitations`.
- **Renderer & Verifier (`evals/checks/provenance_audit.py:149-326`, `366-431`, `450-669`):** Deterministically generates [`SOURCES.md`](../../../SOURCES.md) (`1-278`), clean academic [`docs/references.bib`](../../../docs/references.bib) (`1-394`), and [`CITATION.cff`](../../../CITATION.cff) (`1-67`); verifies byte parity, opt-out `P0` target coverage (`not banned_from_headlines` & non-`E1`/`E3-model`), zero dangling `\cite{}`/`SRC-*`, zero unregistered `[N]`/`[N, M]` citations across all `.md`/`.txt`/`.html` scan files (exempting start-of-line `[id]: url` defs and bounding `[M]-[N]` ranges to registered `legacy_ref`s), per-`E0` token `E0_SAFE_CONTEXT_RE` (+ `agents/` rubric exemption), headline bans (`--strict-headlines` incl. `PRODUCT.md`, `site/index.html`, `site/llms.txt`), and deterministic Citation F1.

Citations: `sources/registry.json:1-1095`, `evals/checks/provenance_audit.py:1-733`, `SOURCES.md:1-278`, `docs/references.bib:1-394`, `CITATION.cff:1-67`

## Connected to

- **owns:** `SOURCES.md`, `docs/references.bib`, `CITATION.cff`
- **owned-by:** `sources/` provenance contract (`sources/CONTEXT.md`) and `evals/checks/provenance_audit.py`
- **joins:** [Eval Loop](../engine/eval-loop.md), [Evidence Vault](evidence-vault.md), [Public README](public-readme.md), [Guardrail Rules](../plugin/guardrail-rules.md) (`provenance-and-hygiene-guardrails.md`), [Run Eval Loop](../../processes/run-eval-loop.md)
- **looks-like-but-is-not:** `evals/model_constants.json` (parameterizes synthetic Suite 2 constants (`SRC-038`) rather than external literature provenance)

## If you change this

- **Hits:** `SOURCES.md`, `docs/references.bib`, `CITATION.cff`, `docs/paper/max_agent_report.{tex,pdf}` (`Citation F1`), headline checks across `README.md` and `SKILL.md`, and Layer 1 `provenance_audit.py --strict-headlines`.
- **Does not hit:** `hooks.json` runtime firewall rules, `skills/max-agent/scripts/agy_max_audit.py`, or `tests/test_session_fence.py`.

## Surfaces

| Surface | Role |
|---|---|
| `provenance_audit.py --render` | Regenerates `SOURCES.md`, `docs/references.bib`, and `CITATION.cff` from `sources/registry.json` |
| PaperOrchestra `Citation F1` & `run_eval_loop.py` | Verifies zero `E0`, zero dangling keys, and headline exclusion of `SRC-007` |
| Maintainers & `@provenance-reviewer` | Audits new source entries and scoped claims before publication |

## See

- Source SSOT: [registry.json](../../../sources/registry.json)
- Renderer: [provenance_audit.py](../../../evals/checks/provenance_audit.py)
