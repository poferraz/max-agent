# benchmarks - measure v1 vs v3 performance

One job: maintain the 7-suite empirical benchmark harness (`run_max_agent_benchmark.py`, factory), the headless paired ablation harness ([live_ablation/runner.py](live_ablation/runner.py), [live_ablation/tasks_m9.json](live_ablation/tasks_m9.json)), and emit verified product snapshots (`results/latest.json`, `results/live_ablation_m9.json`, `results/loop-history.json`).

## Inputs
- Working (this run): target suite slice in `run_max_agent_benchmark.py` (Suites 1–7) or `results/loop-history.json`
- Reference (every run): `../AGENTS.md`, `../evals/model_constants.json`, `../evals/results/eval_latest.json`

Do NOT load: `results/latest.json` (`58.5k`t product snapshot), full `run_max_agent_benchmark.py` (`44k`t — read targeted suite ranges: Suite 1 `L270-1348`, Suite 2 `L1350-2098`, Suite 3 `L2100-2685`, Suites 4–5 `L2687-2976`, Suites 6–7 `L2981-3513`, verify/CLI `L3521-3895`), `../skills/max-agent/assets/hooks.json`, `../hooks.json`, `../.agents/hooks.json`, `../docs/hyperresearch-antigravity-adaptation.md`, `../docs/assets/`, or live `~/.gemini/jetski/brain` transcripts.

## Process
1. Keep `run_max_agent_benchmark.py` Python 3.12 stdlib-only and shallow-clone safe (`--verify` passes all 7 suites even when `--baseline-ref ca6da4a` is absent from git objects).
2. Run candidate verification in CI or shallow clones with `python3 benchmarks/run_max_agent_benchmark.py --verify`.
3. When regenerating `results/latest.json` or recording round `<N>` into `results/loop-history.json` on a full clone with `ca6da4a`, run `python3 benchmarks/run_max_agent_benchmark.py --baseline-ref ca6da4a --round <N> --record-round --output-json benchmarks/results/latest.json --verify` and sync downstream metrics in `docs/benchmark-report.md` and `README.md`.

## Outputs
- Factory harness updates (`run_max_agent_benchmark.py`, `live_ablation/`) and/or regenerated product snapshots (`results/latest.json`, `results/live_ablation_m9.json`, `results/loop-history.json`)

## Check
Run from repo root: `python3 benchmarks/run_max_agent_benchmark.py --verify` (and `--baseline-ref ca6da4a --verify` when `ca6da4a` is present); must exit `0` with `7/7` suites passing (Suite 1 P/R/F1 `1.0`, Suite 3 `157/157` `1.0`, Suite 4/5 contract & ICM gates green, Suite 6 polyglot fuzz `recall=1.0` / `fp=0`, Suite 7 `0` dogfood warnings & `shallow_clone_safe=true`).
