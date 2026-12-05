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
| `max-agent skill` | `skills/max-agent/` (source) vs `~/.gemini/skills/max-agent` (installed copy) | Synced externally via `save_skill` or `cp -R`; `README.md` also documents `.agents/skills/max-agent` |
| `hooks template` | `skills/max-agent/assets/hooks.json` (template) vs `.agents/hooks.json` (live) | Must remain byte-identical (`cmp -s`) |
| `audit CLI` | `skills/max-agent/scripts/agy_max_audit.py` | Python 3.12 stdlib CLI (`prompt-audit`, `output-audit`, `session-autopsy`, `all`) |
| `ICM links gate` | `_tools/links.py` | Validates `.md` links, `consumes`/`produces`, `@imports`, and `## Inputs` paths |

## Map Routing

| Need | Open |
|---|---|
| Walking rules, citation rules & `_tools/` commands | [CONTEXT.md](CONTEXT.md) |
| Closed node types, frontmatter & required headings | [_meta/schema.md](_meta/schema.md) |
| Object cards (`engine`, `skill`, `docs`) | [objects/CONTEXT.md](objects/CONTEXT.md) |
| Process cards (`run-audit`, `run-benchmark`, `sync-skill`, `release-verify`) | [processes/CONTEXT.md](processes/CONTEXT.md) |
| Outward change-impact index & external consumers | [effects/CONTEXT.md](effects/CONTEXT.md) |
