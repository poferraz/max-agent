# skills - develop max-agent skill and tooling

One job: maintain the `max-agent` skill bundle (`SKILL.md`, references, audit CLI, and hook template) in `skills/max-agent/`.

## Inputs
- Working (this run): `max-agent/SKILL.md`, `max-agent/scripts/agy_max_audit.py`, `max-agent/assets/hooks.json`
- Working (this run): `max-agent/references/cacheonomics-and-prefix-mechanics.md`, `max-agent/references/prompt-and-mcp-audit-playbook.md`, `max-agent/references/team-and-enterprise-governance.md`
- Reference (every run): `../AGENTS.md`, `../.agents/hooks.json`, `../map/_meta/schema.md`

Do NOT load: `docs/`, `benchmarks/results/latest.json`, `~/.gemini/jetski/brain` transcripts (unless running `session-autopsy`), or unrelated skills under `~/.gemini/skills/`.

## Process
1. Read `map/effects/CONTEXT.md` before modifying `agy_max_audit.py`, `assets/hooks.json`, or `SKILL.md` so downstream tests, hooks, and external consumers (`~/.gemini/skills/max-agent`) stay aligned.
2. Keep `max-agent/scripts/agy_max_audit.py` strictly Python 3.12 standard-library only (`sys.stdlib_module_names`).
3. Keep `max-agent/SKILL.md` under `2,500` est. tokens (`< 24,000` bytes), front-load key workflows in the top 120 lines, and ensure every `file_names:` entry exists under `skills/max-agent/`.
4. Whenever `max-agent/assets/hooks.json` changes, copy it byte-for-byte to `.agents/hooks.json` (`cp skills/max-agent/assets/hooks.json .agents/hooks.json`) and preserve JSON stdout contracts (`PreToolUse` allow/deny, `PostToolUse` `{}`, `Stop` capped at `executionNum >= 5`).

## Outputs
- Updated `skills/max-agent/` skill files (and byte-identical `.agents/hooks.json` if `assets/hooks.json` changed)

## Check
Run from repo root: `cmp -s skills/max-agent/assets/hooks.json .agents/hooks.json`, `python3 -m unittest discover -s tests`, `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --gemini-home ~/.gemini --fail-on-warn`, and `python3 benchmarks/run_max_agent_benchmark.py --verify`.
