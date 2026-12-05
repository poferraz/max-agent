---
type: object
title: Public README
description: Root README.md landing page and 5 Alien Noir CTA PNG banners.
cluster: docs
universe: live
status: verified
verified_date: 2026-12-05
verified_commit: b92fee8
entity: README.md
---

# Public README (`README.md` and `docs/assets/01..05-*.png`)

`README.md` and the five `docs/assets/01..05-*.png` Alien Noir CTA banners present the onboarding UX, install snippets, benchmark proof table, and repository layout.

## Why this shape

Strict Alien Noir visual invariants replace noisy external badges and wordy diagrams with 5 sequential CTA image banners linked directly to the next `##` anchor, while grounding every reported token count and benchmark delta in verified repo artifacts.

## Shape

- **5 CTA `<img>` -> `##` pairs:** `01-audit-cta.png` -> `#run-the-10-second-quota-audit` (`README.md:3`, `:22`), `02-killers-cta.png` -> `#the-4-silent-quota-killers` (`:55`, `:60`), `03-firewall-cta.png` -> `#inside-the-context-firewall` (`:99`, `:104`), `04-deploy-cta.png` -> `#deploy-in-15-seconds` (`:151`, `:156`), `05-vault-cta.png` -> `#the-hyperresearch-evidence-vault` (`:227`, `:232`).
- **Alien Noir invariants (`docs/CONTEXT.md:13`):** exactly `5` `##` headings, `<=20` words inside each CTA PNG, `0` `![]()` markdown images, `0` shields.io badges, `0` Roman numerals (`I.–V.`), `0` decorative emojis/Unicode.
- **Grounded content:** Benchmark table (`README.md:84-96`), Navigable ICM Workspace Architecture (`142-149`), `cp` install commands (`158-173`), CLI Audit Reference (`175-186`), and `<details>` Repository Layout tree (`245-330`).

Citations: `README.md:1-22`, `README.md:54-60`, `README.md:84-104`, `README.md:142-149`, `README.md:151-186`, `README.md:226-244`, `README.md:245-330`, `docs/CONTEXT.md:12-14`

## Connected to

- **owns:** `docs/assets/01-audit-cta.png` .. `05-vault-cta.png` references, `cp` install snippets, `<details>` layout tree
- **owned-by:** `docs/` publishing surface (`docs/CONTEXT.md`)
- **joins:** [Evidence Vault](evidence-vault.md), [Benchmark Harness](../engine/benchmark-harness.md) (`latest.json`), [Skill Package](../skill/skill-package.md) (`skills/max-agent` install paths), [Workspace Invariants](../skill/workspace-invariants.md)
- **looks-like-but-is-not:** `docs/benchmark-report.md` (full empirical report) or `skills/max-agent/SKILL.md` (agent workflow instructions)

## If you change this

- **Hits:** `_tools/links.py` (checks every relative markdown link in `README.md`), Alien Noir layout checks (`docs/CONTEXT.md:13`), and external `cp` install instructions if `skills/max-agent` moves.
- **Does not hit:** `tests/test_agy_max_audit.py`, `.agents/hooks.json`, or `agy_max_audit.py` execution.

## Surfaces

| Surface | Role |
|---|---|
| GitHub repo landing page | Primary user onboarding & install guide |
| `_tools/links.py` | Validates all relative links inside `README.md` |
| `docs/CONTEXT.md` | Enforces Alien Noir & metric-grounding rules |

## See

- Source: [README.md](../../../README.md)
- Contract: [docs/CONTEXT.md](../../../docs/CONTEXT.md)
