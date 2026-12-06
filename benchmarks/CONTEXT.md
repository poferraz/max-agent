# benchmarks - measure v1 vs v3 performance

One job: execute and verify the 7-suite empirical benchmark harness and maintain both product snapshots (`benchmarks/results/latest.json` and `benchmarks/results/loop-history.json`).

## Inputs
- Working (this run): `run_max_agent_benchmark.py`, `results/latest.json`, `results/loop-history.json`
- Reference (every run): `../AGENTS.md`, `../evals/model_constants.json`, `../skills/max-agent/scripts/agy_max_audit.py`, `../skills/max-agent/scripts/session_fence.py`, `../skills/max-agent/assets/hooks.json`

Do NOT load: `docs/hyperresearch-antigravity-adaptation.md`, `docs/assets/`, or live `~/.gemini/jetski/brain` transcripts.

## Process
1. Keep `benchmarks/run_max_agent_benchmark.py` Python 3.12 stdlib-only and shallow-clone safe (`--verify` passes all 7 suites even when `--baseline-ref ca6da4a` is absent from git objects).
2. Run candidate verification in CI or shallow clones with `python3 benchmarks/run_max_agent_benchmark.py --verify`.
3. When regenerating `results/latest.json` or recording red-team rounds into `results/loop-history.json` on a full clone with `ca6da4a`, run `python3 benchmarks/run_max_agent_benchmark.py --baseline-ref ca6da4a --round 3 --record-round --output-json benchmarks/results/latest.json --verify` and sync downstream metrics in `docs/benchmark-report.md` and `README.md`.

## Outputs
- Updated `benchmarks/run_max_agent_benchmark.py`, `benchmarks/results/latest.json`, and/or `benchmarks/results/loop-history.json`

## Check
Run from repo root: `python3 benchmarks/run_max_agent_benchmark.py --verify` (and `--baseline-ref ca6da4a --verify` when commit `ca6da4a` is present in git history); must exit `0` with `7/7` suites passing (Suite 1 P/R/F1 `1.0`, Suite 3 `157/157` `1.0`, Suite 4/5 contract & ICM gates green, Suite 6 polyglot fuzz `recall=1.0` / `fp=0`, Suite 7 `0` dogfood warnings & `shallow_clone_safe=true`).
