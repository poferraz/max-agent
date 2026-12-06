---
type: object
title: Pages Showcase
description: Static GitHub Pages showcase under site/ styled in Option 4 Monolithic Instrument Workbench, 100% Core r170 3D Context-Budget Heap, 4-event workbench, SEO/JSON-LD, and release hygiene parity.
cluster: docs
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: 35437ad
entity: site/index.html
---

# Pages Showcase (`site/`)

Self-hosted static web showcase deployed via `.github/workflows/pages.yml` to `https://poferraz.github.io/max-agent/`, styled in the Monolithic Instrument Workbench palette (`#151515` charcoal + `#E9EBDF` Mineral Bone, self-hosted `Figtree` + `Space Grotesk` + `JetBrains Mono`), featuring a 100% Core `r170` 3D Contiguous Context-Budget Heap & Invariant Lock hero, 4-stage pinned scroll reel, interactive 4-event Hook Firewall workbench, and 4-tab quickstart commands.

## Why this shape

Zero build steps and self-hosted SIL OFL fonts/vendor bundles (`site/vendor/`, `site/fonts/`) guarantee offline-verifiable GitHub Pages deploys with zero external CDN leaks, enforced by `evals/checks/release_hygiene.py --strict` and `evals/checks/hygiene_audit.py`.

## Shape

- **Markup & SEO (`site/index.html`, `site/404.html`, `site/robots.txt`, `site/sitemap.xml`, `site/llms.txt`):** Canonical Open Graph/Twitter cards, JSON-LD `SoftwareSourceCode` synced to `plugin.json` version (`v3.2.0`, `47` sources, `149` unit tests, `13`-page paper), mobile nav drawer, skip-link target, and accessible `#live-announcer`.
- **Interactive Motion & WebGL (`site/js/scroll-math.js`, `site/js/scroll-engine.js`, `site/js/topo-hero.js`, `site/js/app.js`, `site/styles.css`):** Three.js `r170` 3D context-budget heap with `IntersectionObserver` off-screen pause, `manualLock` pin clicks, zero-error WebGL fallback probe, `prefers-reduced-motion: reduce` support with opt-in `RESUME 3D`, scrollspy + progress hairline, clickable `01`–`04` reel step jumps, 4-event Hook Firewall (`SessionStart`, `PreToolUse`, `PostToolUse`, `Stop`), and 4-tab Quickstart (`fix --dry-run` / `cost-trend`).
- **Synced Assets (`site/og-card.png`, `site/assets/`):** Byte-identical parity with `docs/assets/{social-preview.png,logo.svg,fig-suite1-3-convergence.svg,fig-suite2-sensitivity.svg}` and `docs/paper/max_agent_report.pdf`, verified by `evals/checks/release_hygiene.py --strict`.

Citations: `site/index.html:1-120`, `site/404.html:1-26`, `evals/checks/release_hygiene.py:210-275`, `.github/workflows/pages.yml:1-65`

## Connected to

- **owns:** `site/index.html`, `site/404.html`, `site/styles.css`, `site/js/*.js`, `site/llms.txt`, `site/sitemap.xml`, `site/robots.txt`
- **owned-by:** GitHub Pages workflow (`.github/workflows/pages.yml`) and `DESIGN.md` / `PRODUCT.md`
- **joins:** [Public README](public-readme.md), [Evidence Vault](evidence-vault.md), [Eval Loop](../engine/eval-loop.md) (`release_hygiene.py`, `hygiene_audit.py`, `prose_audit.py`)
- **looks-like-but-is-not:** `docs/assets/` (canonical source visual assets synced into `site/assets/` and `site/og-card.png`)

## If you change this

- **Hits:** `.github/workflows/pages.yml`, `evals/checks/release_hygiene.py --strict`, `evals/checks/hygiene_audit.py`, `evals/checks/prose_audit.py`, and `evals/release_bump.py`.
- **Does not hit:** `hooks.json` runtime execution or Python audit CLI tests.

## Surfaces

| Surface | Role |
|---|---|
| `https://poferraz.github.io/max-agent/` | Public documentation & benchmark showcase |
| `.github/workflows/pages.yml` | Runs `render_figures.py --verify`, `release_hygiene.py --strict`, and deploys `site/` |

## See

- Entry: [site/index.html](../../../site/index.html)
- Design spec: [DESIGN.md](../../../DESIGN.md)
- Product spec: [PRODUCT.md](../../../PRODUCT.md)
