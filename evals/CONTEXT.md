# evals - run 5-layer evaluation, provenance, anti-slop & ratchet loop

One job: execute 5-layer continuous verification across hooks parity, provenance/anti-slop/metrics checks, SHA-256 dev/holdout regression cases, monotonic baseline floors, and PaperOrchestra autoraters.

## Inputs
- Working (this run): `run_eval_loop.py`, `checks/release_hygiene.py`, `release_bump.py`, `model_constants.json`, `rules/slop_patterns.json`, `corpus/manifest.json`, `baseline_floors.json`, `ledger.jsonl`, `lessons.md`
- Reference (every run): `../AGENTS.md`, `../sources/registry.json`, `../benchmarks/results/latest.json`

Do NOT load: `../benchmarks/results/loop-history.json`, `../docs/paper/build/`, or raw session JSONL logs during fast CI checks.

## Process
1. Compile/verify 3-way hooks (`hooks_sync.py --verify`) and run stdlib unit tests (`tests/`).
2. Run Layer 1 static checks: `provenance_audit.py --strict-headlines`, `prose_audit.py --strict`, `metrics_sync.py --strict`, `hygiene_audit.py`, and `release_hygiene.py --strict`.
3. Run Layer 2 immutable dev/holdout regression suite (`corpus_integrity.py --verify`).
4. Run Layer 3/4 behavioral audit (`agy_max_audit.py --isolated --verify-hooks-behavior`), 7-suite benchmark, `_tools/links.py`, and `baseline_floors.json` ratchet check.
5. In `--mode deep`, run PaperOrchestra autoraters via `adapters/paper_orchestra_bridge.py` and ingest critiques into `ledger.jsonl` and `lessons.md`; use `release_bump.py --version X.Y.Z` for dry-run SemVer synchronization.

## Outputs
- Rendered provenance artifacts (`../SOURCES.md`, `../docs/references.bib`, `../CITATION.cff`), `results/eval_latest.json`, `ledger.jsonl`, and `lessons.md`

## Check
Run from repo root: `python3 evals/run_eval_loop.py run --mode ci --verify`.
