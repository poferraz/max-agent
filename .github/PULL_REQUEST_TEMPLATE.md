## Summary

<!-- Describe what changed, which problem or invariant it addresses, and why. -->

## Linked Issue / Scope

- Fixes / Related:

## Checklist

- [ ] **Runtime zero-deps preserved:** No third-party runtime imports added under `skills/`, `evals/`, `benchmarks/`, or `_tools/` (Python 3.12 stdlib only).
- [ ] **Always-on ceiling preserved (`<= 480t`):** Checked `AGENTS.md` + `GEMINI.md` budget.
- [ ] **3-way hook parity verified:** `python3 evals/checks/hooks_sync.py --verify` passes (`hooks.json`, `.agents/hooks.json`, `skills/max-agent/assets/hooks.json`).
- [ ] **Provenance grounded (zero `E0`):** Updated `sources/registry.json` and rendered `SOURCES.md`, `docs/references.bib`, and `CITATION.cff` if claims changed.
- [ ] **ICM Map & links verified:** `python3 _tools/links.py` reports `0` broken links; updated relevant `CONTEXT.md` / `map/`.
- [ ] **Full verification passed:**
  - `python3 -m unittest discover -s tests`
  - `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn`
  - `python3 benchmarks/run_max_agent_benchmark.py --baseline-ref ca6da4a --verify`
  - `python3 evals/checks/release_hygiene.py --strict`
  - `python3 evals/run_eval_loop.py run --mode ci --verify`
