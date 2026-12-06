# Distilled Engineering & Evaluation Lessons

Append-only machine record lives in [ledger.jsonl](ledger.jsonl). Entries graduate here only after a concrete test, hook rule, or static check is in place.

1. **`EV-001` — Zero local-path or draft leaks:** Keep personal prompts (`PLAN.md`, `NOTES.md`), devbox UUIDs, and `file:///home/<user>/` URIs out of tracked files via `.gitignore`, `PreToolUse[1]`, `_tools/links.py`, and `hygiene_audit.py`.
2. **`EV-002` — Explicit evidence tiers, zero `E0`:** Separate executable `E1` checks from primary/secondary literature (`E2-primary`/`E2-secondary`), isolate parametric sensitivity (`E3-model`), and ban unreproduced community posts (`SRC-007`) from product headlines.
3. **`EV-003` — Normalize modeled cost curves honestly:** Fix uniform `r7_output_tokens_per_turn=280` without double-scaling and replace unverified synthetic quota denominators with `relative_cost_vs_r6_*` ratios.
4. **`EV-004` — Compile and parity-check complex hooks:** Maintain readable Python sources in `evals/hooks_src/` compiled deterministically across all 3 copies by `hooks_sync.py`, preventing unanchored regex regressions.
5. **`EV-005` — Verify ICM citations after every structural edit:** Shrinking `AGENTS.md` or refactoring scripts breaks `map/` line-bound citations unless `_tools/links.py` and Suite 5 run after edits.
6. **`EV-006` — Brace institutional BibTeX authors & avoid overclaims:** Wrap corporate authors in `{{...}}` for `plainnat` compatibility and keep repository titles strictly within empirical scope.

7. **`EV-007` — Ground claims in peer-reviewed systems literature:** Pair practitioner harness guidance with canonical NeurIPS/ICLR/TACL/MLSys studies (`SRC-039`–`SRC-045` in `sources/registry.json`), avoiding documentation-heavy related work.
8. **`EV-008` — Specify algorithms formally & compare concrete peers:** Present explicit finite-state/normalization steps (`pre_tool_cmd.py`), complete 33-rule predicate tables, and concrete comparisons (`SWE-agent`, `OpenHands`, `ToolEmu`, `AgentDojo`) rather than summary prose.
9. **`EV-009` — Keep internal artifacts out of scholarly bibliographies:** Omit self-repository scripts (`SRC-036`–`038`) and redundant vendor doc pages from academic `references.bib` paper citations while preserving full tracking in `SOURCES.md`.
10. **`EV-011` — Ground shell firewalls in POSIX semantics & keep BibTeX clean:** Position bounded lexical normalization against Smoosh (POPL 2020, `SRC-046`) and ShellCheck (`SRC-047`), and omit internal CI tier/ID note suffixes from `docs/references.bib` while keeping full provenance tables in `SOURCES.md`.

## Boundaries & Roadmap

- `EV-010` (`wontfix_boundary` — PaperOrchestra `v2_review`): Live end-to-end SWE-bench trajectories, wild external repo benchmarks, and dynamic shell expansion semantics lie outside deterministic stdlib CI and are mitigated by Antigravity OS Terminal Sandbox (`Threat #1/#2/#5`).
