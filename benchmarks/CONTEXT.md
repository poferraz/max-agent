# benchmarks - measure v1 vs v2 performance

One job: execute and verify the 4-suite empirical benchmark harness and maintain `benchmarks/results/latest.json`.

## Inputs
- Working (this run): `run_max_agent_benchmark.py`, `results/latest.json`
- Reference (every run): `../AGENTS.md`, `../skills/max-agent/scripts/agy_max_audit.py`, `../skills/max-agent/assets/hooks.json`

Do NOT load: `docs/hyperresearch-antigravity-adaptation.md`, `docs/assets/`, or live `~/.gemini/jetski/brain` transcripts.

## Process
1. Keep `benchmarks/run_max_agent_benchmark.py` Python 3.12 stdlib-only and shallow-clone safe (`--verify` works even when `--baseline-ref ca6da4a` is absent from git objects).
2. Run candidate verification in CI or shallow clones with `python3 benchmarks/run_max_agent_benchmark.py --verify`.
3. When regenerating `results/latest.json` on a full clone with `ca6da4a`, run `python3 benchmarks/run_max_agent_benchmark.py --baseline-ref ca6da4a --output-json benchmarks/results/latest.json --verify` and sync downstream metrics in `docs/benchmark-report.md` and `README.md`.

## Outputs
- Updated `benchmarks/run_max_agent_benchmark.py` and/or `benchmarks/results/latest.json`

## Check
Run from repo root: `python3 benchmarks/run_max_agent_benchmark.py --verify` (and `--baseline-ref ca6da4a --verify` when commit `ca6da4a` is present in git history); must exit `0` with Suite 1 precision/recall `1.0`, Suite 3 hook accuracy `1.0`, and `0` dogfood warnings.
