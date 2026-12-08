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
| `max-agent plugin` | `plugin.json` (root manifest) vs `skills/`, `agents/`, `rules/`, `hooks.json` | Unified v4.0.0 plugin bundling `max-agent`, `burnrate`, `antigravity-optimizer` |
| `skill bundles` | `skills/{max-agent,burnrate,antigravity-optimizer}/` vs `~/.gemini/skills/*` | Workspace `skills/CONTEXT.md` stays outside all 3 skill subdirs; `save_skill` strips `file_names:` |
| `hooks.json` (3-way) | `hooks.json` (plugin root) == `.agents/hooks.json` (live) == `skills/max-agent/assets/hooks.json` (template) | Compiled from `evals/hooks_src/*` via `evals/checks/hooks_sync.py` (`cmp -s`, `61,318` B full parity or `--profile lean` `<4 KB`, zero exit-code-`2` / `user_markdown`) |
| `canonical rules/` | `rules/{quota,reversibility,provenance-and-hygiene}-guardrails.md` (plugin) vs `.agents/rules/*.md` (workspace) | Both scanned by `prompt-audit` when `plugin.json` exists (`CONTEXT.md`/`_index.md` skipped) |
| `session fence` | `skills/max-agent/scripts/session_fence.py` (Python 3.12 stdlib) vs legacy `session-fence.mjs` (Burnrate v1.1) | Ported cleanly to stdlib Python; `route-audit` shares its regex/classifier heuristics |
| `Flash subagents` | `agents/{repo-scout,diff-reviewer,quota-auditor,provenance-reviewer}.md` (`model: flash`) vs `.agents/agents/*.md` | Read-only scouts/reviewers/auditors; zero file-write tools |
| `audit CLI` | `skills/max-agent/scripts/agy_max_audit.py` + `scripts/_audit/*.py` + `pyproject.toml` | Python 3.12 stdlib CLI (`prompt-audit`, `output-audit`, `session-autopsy`, `cost-trend`, `route-audit`, `safety-audit`, `fix`, `init`, `all`; zipapp via `_tools/build_zipapp.py`) |
| `eval loop` | `evals/run_eval_loop.py` + `sources/registry.json` + `evals/checks/*.py` | 5-layer provenance, anti-slop, metrics sync, SHA-256 dev/holdout corpus, ratchet & PaperOrchestra bridge |
| `pages showcase` | `site/` (`index.html`, `og-card.png`, `assets/`) vs `docs/assets/` + `.impeccable/` | Self-hosted showcase syncing `docs/assets/` & `max_agent_report.pdf` via `release_hygiene.py --strict` |
| `ICM links gate` | `_tools/links.py` | Validates `.md` links, `consumes`/`produces`, `@imports`, and `## Inputs` paths (`file:` rejected) |

## Map Routing

| Need | Open |
|---|---|
| Walking rules, citation rules & `_tools/` commands | [CONTEXT.md](CONTEXT.md) |
| Closed node types, frontmatter & required headings | [_meta/schema.md](_meta/schema.md) |
| Object cards (`engine`, `plugin`, `skill`, `docs`) | [objects/CONTEXT.md](objects/CONTEXT.md) |
| Process cards (`run-audit`, `run-benchmark`, `run-eval-loop`, `sync-skill`, `release-verify`) | [processes/CONTEXT.md](processes/CONTEXT.md) |
| Outward change-impact index & external consumers | [effects/CONTEXT.md](effects/CONTEXT.md) |
