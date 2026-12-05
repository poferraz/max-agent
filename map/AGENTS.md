# System Map (`poferraz/max-agent`)

Walkable edit graph of nouns (`objects/`), verbs (`processes/`), and change impact (`effects/`) for `poferraz/max-agent`. Source files remain the single source of truth; the map cites them and never replaces them.

## Universes

| Universe | Meaning | Editing rule |
|---|---|---|
| `live` | Active in the main codebase and CI | Implement and cite against these |
| `leftover` | Present on disk, off the main path | Touch only if explicitly in scope |
| `ghost` | Planned, named, or stubbed without wiring | Do not implement against these |

## Name Collisions (Product vs. Code)

| Concept | Workspace Source / Live Target | Notes |
|---|---|---|
| `max-agent plugin` | `plugin.json` (root manifest) vs `skills/`, `agents/`, `rules/`, `hooks.json` | Unified v3.0.0 plugin bundling `max-agent`, `burnrate`, `antigravity-optimizer` |
| `skill bundles` | `skills/{max-agent,burnrate,antigravity-optimizer}/` vs `~/.gemini/skills/*` | Workspace `skills/CONTEXT.md` stays outside all 3 skill subdirs; `save_skill` strips `file_names:` |
| `hooks.json` (3-way) | `hooks.json` (plugin root) == `.agents/hooks.json` (live) == `skills/max-agent/assets/hooks.json` (template) | Must remain byte-identical (`cmp -s`, `25,147` bytes, 4 events, zero exit-code-`2` / `user_markdown`) |
| `canonical rules/` | `rules/{quota,reversibility}-guardrails.md` (plugin) vs `.agents/rules/*.md` (workspace) | Both scanned by `prompt-audit` when `plugin.json` exists (`CONTEXT.md`/`_index.md` skipped) |
| `session fence` | `skills/max-agent/scripts/session_fence.py` (Python 3.12 stdlib) vs legacy `session-fence.mjs` (Burnrate v1.1) | Ported cleanly to stdlib Python; `route-audit` shares its regex/classifier heuristics |
| `Flash subagents` | `agents/{repo-scout,diff-reviewer,quota-auditor}.md` (`model: flash`) vs `.agents/agents/*.md` | Read-only scouts/reviewers/auditors; never frontier models or file-write tools |
| `audit CLI` | `skills/max-agent/scripts/agy_max_audit.py` | Python 3.12 stdlib CLI (`prompt-audit`, `output-audit`, `session-autopsy`, `route-audit`, `safety-audit`, `all`) |
| `ICM links gate` | `_tools/links.py` | Validates `.md` links, `consumes`/`produces`, `@imports`, and `## Inputs` paths |

## Map Routing

| Need | Open |
|---|---|
| Walking rules, citation rules & `_tools/` commands | [CONTEXT.md](CONTEXT.md) |
| Closed node types, frontmatter & required headings | [_meta/schema.md](_meta/schema.md) |
| Object cards (`engine`, `plugin`, `skill`, `docs`) | [objects/CONTEXT.md](objects/CONTEXT.md) |
| Process cards (`run-audit`, `run-benchmark`, `sync-skill`, `release-verify`) | [processes/CONTEXT.md](processes/CONTEXT.md) |
| Outward change-impact index & external consumers | [effects/CONTEXT.md](effects/CONTEXT.md) |
