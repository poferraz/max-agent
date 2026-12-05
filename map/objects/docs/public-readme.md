---
type: object
title: Public README
description: Root README.md landing page and 6 Evolved Alien Noir CTA PNG banners.
cluster: docs
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: e4cceae
entity: README.md
---

# Public README (`README.md` and `docs/assets/01..06-*.png`)

`README.md` and the six `docs/assets/01..06-*.png` Evolved Alien Noir CTA banners present the v3.0.0 plugin onboarding UX, Three Pillars, 7-suite convergence proof, firewall architecture, install snippets, and repository layout.

## Why this shape

Strict Evolved Alien Noir visual invariants replace noisy external badges and wordy diagrams with 6 sequential CTA image banners (`1376x768` PNGs) linked directly to the next `##` anchor, while grounding every reported token count and benchmark delta verbatim in `latest.json` and `loop-history.json`.

## Shape

- **6 CTA `<img>` -> `##` pairs:** `01-audit-cta.png` -> `#run-the-10-second-full-stack-audit` (`README.md:3`, `:22`), `02-triad-cta.png` -> `#the-three-pillars-of-quota-and-autonomy` (`:60`, `:65`), `03-proof-cta.png` -> `#empirical-loop-benchmark-and-proof` (`:104`, `:109`), `04-firewall-cta.png` -> `#inside-the-context-routing-and-safety-firewall` (`:135`, `:140`), `05-deploy-cta.png` -> `#deploy-plugin-skills-and-ci-in-15-seconds` (`:182`, `:187`), `06-vault-cta.png` -> `#evidence-vault-and-icm-system-map` (`:266`, `:271`).
- **Alien Noir invariants (`docs/CONTEXT.md:13-14`):** exactly `6` `##` headings, `<=20` words inside each CTA PNG (`02-killers-cta.png` retired), `0` `![]()` markdown images, `0` shields.io badges, `0` Roman numerals (`I.–VI.`), `0` decorative emojis/Unicode.
- **Grounded content:** Three Pillars & Six Silent Leaks (`README.md:65-101`), 7-suite & 3-round convergence tables (`109-132`), Five Defense Layers & Mermaid diagram (`140-171`), Navigable ICM Workspace Architecture (`173-179`), `cp` install commands (`189-208`), CLI/unittest/benchmark reference (`212-225`), and `<details>` Repository Layout tree (`283-403`).

Citations: `README.md:1-22`, `README.md:59-101`, `README.md:103-132`, `README.md:134-179`, `README.md:181-225`, `README.md:265-281`, `README.md:283-403`, `docs/CONTEXT.md:12-14`

## Connected to

- **owns:** `docs/assets/01-audit-cta.png` .. `06-vault-cta.png` references, `cp` install snippets, `<details>` layout tree
- **owned-by:** `docs/` publishing surface (`docs/CONTEXT.md`)
- **joins:** [Evidence Vault](evidence-vault.md), [Benchmark Harness](../engine/benchmark-harness.md) (`latest.json`, `loop-history.json`), [Plugin Manifest](../plugin/plugin-manifest.md), [Skill Package](../skill/skill-package.md), [Workspace Invariants](../skill/workspace-invariants.md)
- **looks-like-but-is-not:** `docs/benchmark-report.md` (full empirical report) or `skills/max-agent/SKILL.md` (agent workflow instructions)

## If you change this

- **Hits:** `_tools/links.py` (checks every relative markdown link in `README.md`), Alien Noir 6-banner layout checks (`docs/CONTEXT.md:13-14`), and external `cp` install instructions if `skills/`, `agents/`, `rules/`, or `hooks.json` move.
- **Does not hit:** `tests/test_agy_max_audit.py`, `.agents/hooks.json`, or `agy_max_audit.py` execution.

## Surfaces

| Surface | Role |
|---|---|
| GitHub repo landing page | Primary user onboarding & install guide |
| `_tools/links.py` | Validates all relative links inside `README.md` |
| `docs/CONTEXT.md` | Enforces 6-CTA Alien Noir & metric-grounding rules |

## See

- Source: [README.md](../../../README.md)
- Contract: [docs/CONTEXT.md](../../../docs/CONTEXT.md)
