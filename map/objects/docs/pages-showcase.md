---
type: object
title: Pages Showcase
description: Static GitHub Pages showcase under site/ styled in Option 4 Monolithic Instrument Workbench, 100% Core r170 3D Context-Budget Heap, 4-event workbench, SEO/JSON-LD, and release hygiene parity.
cluster: docs
universe: live
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
entity: site/index.html
---

# Pages Showcase (`site/`)

Self-hosted static web showcase deployed via `.github/workflows/pages.yml` to `https://poferraz.github.io/max-agent/`, styled in the Monolithic Instrument Workbench palette (`#151515` charcoal + `#E9EBDF` Mineral Bone, self-hosted `Figtree` + `Space Grotesk` + `JetBrains Mono`), featuring a 100% Core `r170` 3D Contiguous Context-Budget Heap & Invariant Lock hero, 4-stage pinned scroll reel, interactive 4-event Hook Firewall workbench, and 4-tab quickstart commands.

## Why this shape

Zero build steps and self-hosted SIL OFL fonts/vendor bundles (`site/vendor/`, `site/fonts/`) guarantee offline-verifiable GitHub Pages deploys with zero external CDN leaks, enforced by `evals/checks/release_hygiene.py --strict` and `evals/checks/hygiene_audit.py`.

## Shape

- **Markup & SEO (`site/index.html:1-524`, `site/404.html:1-26`, `site/robots.txt`, `site/sitemap.xml`, `site/llms.txt:1-20`):** Open Graph/Twitter tags (`og:description` `L15`: `423t`, `157/157` hooks, `47` sources, `15`-page report), JSON-LD `SoftwareSourceCode` (`L30-41`, `softwareVersion: "3.3.0"`) + `ScholarlyArticle` (`L42-48`), hero `#read-paper-link` (`L119`, `15-Page Paper`) and `.telemetry-line` (`L122-127`: `423t Prefix`, `157/157 Hooks`, `198 Tests`), pillars & stack reel (`L196-289`: `60,947 B` hooks [`31,903 B` `PreToolUse[0]` `zlib+b64`], `5,233.7 turns/s`, `198` tests / `11` modules), `#paper` (`L363-482`: Round-3 Stage-6 `AgentReview 7/10 (Accept)`, `LitReviewQuality 79.70/100 (0 penalties)`, `Citation F1 = 1.0000`, `SxS = +2`), and 7-suite verification table (`L417-480`: `198` tests / `11` modules incl. `tests/test_r4_remediation.py`, `48/48` corpus, `1.0000` `ood_public` F1).
- **Interactive Motion & WebGL (`site/js/scroll-math.js`, `site/js/scroll-engine.js`, `site/js/topo-hero.js:1-709`, `site/js/app.js:1-667`, `site/styles.css:1-1741`):** Three.js `r170` 3D context-budget heap (`423t`, `PACKED 088%`, `129.96ms p50`, `198 Tests`, `5,233.7 t/s`, `60,947 B`, `15 Pages`) with `IntersectionObserver` pause, `manualLock` pins, zero-error WebGL fallback probe, `prefers-reduced-motion` + `RESUME 3D`, scrollspy, roving-`tabindex` keyboard nav on tabs & hook listbox (`133.45`/`67.48`/`44.21`/`80.73` ms p50s), and 4-tab Quickstart.
- **Synced Assets (`site/og-card.png`, `site/assets/`):** Byte-identical parity with `docs/assets/{social-preview.png,logo.svg,fig-suite1-3-convergence.svg,fig-suite2-sensitivity.svg}` and 15-page `docs/paper/max_agent_report.pdf` (`279,320` B), verified by `evals/checks/release_hygiene.py --strict`.

Citations: `site/index.html:1-524`, `site/index.html:30-41`, `site/index.html:119-127`, `site/index.html:417-480`, `site/llms.txt:1-20`, `site/js/topo-hero.js:1-709`, `site/js/app.js:1-667`, `site/404.html:1-26`, `site/CONTEXT.md:1-20`, `evals/checks/release_hygiene.py:210-269`, `.github/workflows/pages.yml:1-65`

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
