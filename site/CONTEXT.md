# site - serve static Three.js GitHub Pages showcase & discovery files

One job: maintain the zero-CDN GitHub Pages showcase (`index.html`, `styles.css`, `js/scroll-math.js`, `js/scroll-engine.js`, `js/topo-hero.js`, `js/app.js`, self-hosted `fonts/`, vendored `vendor/three.module.min.js`, synced `assets/`, and SEO/discovery files).

## Inputs
- Working (this run): target file under `index.html`, `styles.css`, `js/scroll-math.js`, `js/scroll-engine.js`, `js/topo-hero.js`, `js/app.js`, `404.html`, `robots.txt`, `sitemap.xml`, or `llms.txt`
- Reference (every run): `../AGENTS.md`, `../plugin.json`, `../evals/results/eval_latest.json`, `../.impeccable/surfaces/site-index-html.md`, `../.impeccable/design.json`

Do NOT load: `../benchmarks/results/latest.json` (`58.5k`t), `../docs/paper/max_agent_report.pdf` (`70k`t), `assets/max_agent_report.pdf`, `../docs/assets/social-preview.png` (`16.5k`t), `og-card.png`, `fonts/`, `vendor/three.module.min.js`, `../skills/max-agent/scripts/`, or `../evals/corpus/`.

## Process
1. Load `../DESIGN.md`, `../PRODUCT.md`, or `../docs/benchmark-report.md` on demand when updating narrative copy or palette tokens; query `../benchmarks/results/latest.json` via Python/jq when syncing Suite 1–7 figures alongside `../plugin.json`.
2. Preserve zero-CDN self-hosting (`fonts/*.woff2`, `vendor/three.module.min.js`), copying regenerated `../docs/assets/logo.svg`, `../docs/assets/fig-*.svg`, `../docs/assets/social-preview.png` -> `og-card.png`, and `../docs/paper/max_agent_report.pdf` -> `assets/max_agent_report.pdf`.
3. Keep `index.html` SEO meta tags, Open Graph/Twitter card tags, canonical URL, JSON-LD `@graph`, single-rAF scroll engine with `prefers-reduced-motion` support, WebGL Three.js fallback, zero console errors, and `impeccable detect --json` clean (`[]`).

## Outputs
- `index.html`, `404.html`, `styles.css`, `js/scroll-math.js`, `js/scroll-engine.js`, `js/topo-hero.js`, `js/app.js`, `og-card.png`, `assets/`, `robots.txt`, `sitemap.xml`, `llms.txt`, and `.nojekyll`

## Check
Run from repo root: `python3 evals/checks/release_hygiene.py --strict` and `python3 -I _tools/links.py`.
