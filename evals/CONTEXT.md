# evals - run 5-layer evaluation, provenance, anti-slop & ratchet loop

One job: execute 5-layer continuous verification across hooks compilation/parity, provenance/anti-slop/metrics checks, SHA-256 dev/holdout regression cases, monotonic baseline floors, figure generation, and PaperOrchestra autoraters.

## Inputs
- Working (this run): target file under `run_eval_loop.py`, `checks/hooks_sync.py`, `checks/provenance_audit.py`, `checks/prose_audit.py`, `checks/metrics_sync.py`, `checks/hygiene_audit.py`, `checks/corpus_integrity.py`, `checks/release_hygiene.py`, `adapters/paper_orchestra_bridge.py`, `render_figures.py`, `release_bump.py`, `hooks_src/pre_tool_cmd.py`, `hooks_src/lean_pre_tool_cmd.py`, `hooks_src/pre_tool_file.py`, `hooks_src/post_tool_edit.py`, `hooks_src/stop_hook.py`, `rules/slop_patterns.json`, or `corpus/manifest.json`
- Reference (every run): `../AGENTS.md`, `results/eval_latest.json`, `baseline_floors.json`, `model_constants.json`

Do NOT load: `../benchmarks/results/latest.json` (`58.5k`t), `../benchmarks/results/loop-history.json`, `../sources/registry.json` (`11.3k`t), `../docs/paper/build/`, `corpus/holdout/`, or raw session JSONL logs during fast CI checks.

## Process
1. Load only the target check or hook source under edit; read large modules (`hooks_src/pre_tool_cmd.py` `3,108`L, `checks/provenance_audit.py` `733`L) by targeted line range.
2. Compile/verify 3-way hooks (`hooks_sync.py --verify`) and run stdlib unit tests (`tests/`).
3. Run Layer 1 static checks: `provenance_audit.py --strict-headlines`, `prose_audit.py --strict`, `metrics_sync.py --strict`, `hygiene_audit.py`, `release_hygiene.py --strict`, and `render_figures.py --verify`.
4. Run Layer 2 immutable dev/holdout suite (`corpus_integrity.py --verify`), Layer 3/4 behavioral gates (`agy_max_audit.py --isolated --verify-hooks-behavior`, `_tools/links.py`, `run_max_agent_benchmark.py --verify`, `baseline_floors.json` ratchet), and optional `--mode deep` PaperOrchestra critiques (`adapters/paper_orchestra_bridge.py`) or dry-run `release_bump.py --version X.Y.Z`.

## Outputs
- Evaluation run ledger & ratchet artifacts: `results/eval_latest.json`, `ledger.jsonl`, `lessons.md`, `baseline_floors.json` (on `ratchet --update`), and `corpus/manifest.json`

## Check
Run from repo root: `python3 evals/run_eval_loop.py run --mode ci --verify`.
