# site - serve static Three.js GitHub Pages showcase & discovery files

One job: maintain the zero-CDN GitHub Pages marketing showcase (`index.html`, `styles.css`, `js/scroll-math.js`, `js/scroll-engine.js`, `js/topo-hero.js`, `js/app.js`, self-hosted `fonts/`, vendored `vendor/three.module.min.js`, synced `assets/`, and SEO/discovery files).

## Inputs
- Working (this run): `index.html`, `styles.css`, `js/scroll-math.js`, `js/scroll-engine.js`, `js/topo-hero.js`, `js/app.js`, `404.html`, `robots.txt`, `sitemap.xml`, `llms.txt`
- Reference (every run): `../DESIGN.md`, `../PRODUCT.md`, `../benchmarks/results/latest.json`, `../docs/assets/fig-suite1-3-convergence.svg`, `../docs/assets/fig-suite2-sensitivity.svg`, `../docs/paper/max_agent_report.pdf`, `../docs/assets/social-preview.png`

Do NOT load: `../skills/max-agent/scripts/`, `../evals/corpus/`, or `.impeccable/mocks/` during routine copy sync.

## Process
1. Sync version tags (`v3.1.0`, JSON-LD `softwareVersion`) and benchmark/corpus figures cleanly with `../plugin.json`, `../benchmarks/results/latest.json`, and `../docs/benchmark-report.md`.
2. Preserve zero-CDN self-hosting (`fonts/*.woff2`, `vendor/three.module.min.js`), copying regenerated `../docs/assets/logo.svg`, `../docs/assets/fig-*.svg`, `../docs/assets/social-preview.png` -> `og-card.png`, and `../docs/paper/max_agent_report.pdf` into `site/`.
3. Keep `index.html` SEO meta tags, Open Graph/Twitter card tags, canonical URL, JSON-LD `@graph`, single-rAF scroll engine with `prefers-reduced-motion` support, WebGL Three.js fallback, zero console errors, and `impeccable detect --json` clean (`[]`).

## Outputs
- `index.html`, `404.html`, `styles.css`, `js/scroll-math.js`, `js/scroll-engine.js`, `js/topo-hero.js`, `js/app.js`, `og-card.png`, `assets/`, `robots.txt`, `sitemap.xml`, `llms.txt`, and `.nojekyll`

## Check
Run from repo root: `python3 evals/checks/release_hygiene.py --strict` and `python3 -I _tools/links.py`.
