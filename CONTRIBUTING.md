# Contributing to `poferraz/max-agent`

Thank you for helping keep `poferraz/max-agent` deterministic, source-grounded, and verifiable. Every pull request passes automated CI invariants before merge.

## Development Invariants

1. **Zero external runtime dependencies:** Scripts under `skills/`, `evals/`, `benchmarks/`, and `_tools/` must use Python `3.12` standard library modules only (`0` third-party `pip` imports in plugin runtime paths).
2. **Always-on token ceiling (`<= 480t`):** Keep `AGENTS.md` and `GEMINI.md` strictly as compact routing indices (`<= 480t` combined, currently `465t`). Move domain procedures into `rules/`, `skills/`, or `map/`.
3. **Zero-`E0` source provenance:** Do not add ungrounded marketing claims or fabricated metrics. Document primary or empirical evidence in [`sources/registry.json`](sources/registry.json) and regenerate derived metadata:

```bash
python3 evals/checks/provenance_audit.py --render
```

4. **Compiled hook 3-way parity:** After editing hook templates or Python hook handlers, recompile and verify identical bytes across root `hooks.json`, `.agents/hooks.json`, and `skills/max-agent/assets/hooks.json`:

```bash
python3 evals/checks/hooks_sync.py --build
python3 evals/checks/hooks_sync.py --verify
```

5. **ICM context graph integrity:** Keep folder `CONTEXT.md` files and `map/` specifications synchronized with directory changes and update generated `_index.md` files before committing (`python3 _tools/links.py`).
6. **Gitignore boundary:** Personal notes, raw scratch outputs, plan drafts, and `.impeccable/` transient build directories must stay untracked.
7. **SemVer version bumps:** Use the dry-run-first bump helper when preparing a new release:

```bash
python3 evals/release_bump.py --version X.Y.Z
python3 evals/release_bump.py --version X.Y.Z --apply
```

## Verification Checklist (Run Before Opening a PR)

```bash
python3 evals/checks/hooks_sync.py --verify
python3 -m unittest discover -s tests
python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn
python3 benchmarks/run_max_agent_benchmark.py --baseline-ref ca6da4a --verify
python3 _tools/links.py
python3 evals/checks/release_hygiene.py --strict
python3 evals/run_eval_loop.py run --mode ci --verify
```

## Pull Request Process

1. Fork or branch cleanly from `main`.
2. Make focused, atomic commits matching the scope described in your PR template.
3. Run the verification commands above cleanly with zero warnings or skipped suites.
4. Open a pull request against `main` filling out [`.github/PULL_REQUEST_TEMPLATE.md`](.github/PULL_REQUEST_TEMPLATE.md).
