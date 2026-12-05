# skills - develop unified max-agent, burnrate, and antigravity-optimizer skills

One job: maintain the three companion skill bundles (`skills/max-agent/`, `skills/burnrate/`, `skills/antigravity-optimizer/`), Python 3.12 stdlib CLI/hook scripts, and canonical hook template outside any skill subdirectory.

## Inputs
- Working (this run): `max-agent/SKILL.md`, `max-agent/scripts/agy_max_audit.py`, `max-agent/scripts/session_fence.py`, `max-agent/assets/hooks.json`, `burnrate/SKILL.md`, `antigravity-optimizer/SKILL.md`
- Working (bundle docs): `max-agent/references/cacheonomics-and-prefix-mechanics.md`, `max-agent/references/prompt-and-mcp-audit-playbook.md`, `max-agent/references/team-and-enterprise-governance.md`, `burnrate/references/model-and-mode-matrix.md`, `burnrate/references/cli-and-context-hygiene.md`, `burnrate/references/quota-audit-rubric.md`, `antigravity-optimizer/references/permissions-and-reversibility.md`, `antigravity-optimizer/references/hooks-and-verification-loops.md`, `antigravity-optimizer/references/ci-and-multi-agent-scaling.md`
- Reference (every run): `../AGENTS.md`, `../plugin.json`, `../hooks.json`, `../.agents/hooks.json`, `../map/_meta/schema.md`

Do NOT load: `docs/`, `benchmarks/results/latest.json`, `~/.gemini/jetski/brain` transcripts (unless running `session-autopsy` or `route-audit`), or unrelated skills under `~/.gemini/skills/`.

## Process
1. Read `map/effects/CONTEXT.md` before modifying `agy_max_audit.py`, `session_fence.py`, `assets/hooks.json`, or any `SKILL.md` so downstream tests, 3-way hooks parity, and `~/.gemini/skills/{max-agent,burnrate,antigravity-optimizer}` stay aligned.
2. Keep `max-agent/scripts/agy_max_audit.py` and `max-agent/scripts/session_fence.py` (`chmod +x`) strictly Python 3.12 stdlib-only (`sys.stdlib_module_names`, zero `.mjs`/Node deps) and keep single-home facts consistent across all 3 skills.
3. Keep each `SKILL.md` under `2,500` est. tokens (`< 24,000` bytes), front-loaded in the top 120 lines, with every `file_names:` entry existing under its skill directory and zero `CONTEXT.md` inside skill subdirs.
4. Whenever `max-agent/assets/hooks.json` changes, copy it byte-for-byte to `hooks.json` and `.agents/hooks.json`, preserving 4-event JSON stdout contracts (`SessionStart`, `PreToolUse` `[0]`/`[1]` allow/deny, `PostToolUse` `{}`, `Stop` `executionNum >= 5`), zero exit-code-`2`, and zero `user_markdown`.

## Outputs
- Updated `skills/max-agent/`, `skills/burnrate/`, or `skills/antigravity-optimizer/` bundles (plus byte-identical `hooks.json` and `.agents/hooks.json` if `assets/hooks.json` changed)

## Check
Run from repo root: `cmp -s hooks.json .agents/hooks.json && cmp -s hooks.json skills/max-agent/assets/hooks.json`, `python3 -m unittest discover -s tests`, `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --gemini-home ~/.gemini --fail-on-warn`, `python3 benchmarks/run_max_agent_benchmark.py --verify`, and `python3 -I _tools/links.py`.
