# System Map — How to Walk and Maintain

Walk the map on demand rather than loading whole folders: open root `AGENTS.md` -> [AGENTS.md](AGENTS.md) (or `map/effects/CONTEXT.md` before an edit) -> the single relevant card -> its `See` source link. Keep any loaded step context under ~8,000 tokens.

## Citation and Verification Rules

- **Source wins:** Code and committed config files are authoritative over comments, cards, or prose docs. If they disagree, follow the code and update the card.
- **Verified status:** Set `status: verified` only with `verified_date` (`YYYY-MM-DD`), `verified_commit`, and verified `path:line` citations. Use `stub` or `stale` rather than guessing dates or line numbers.
- **Relative links:** Links inside `map/objects/<cluster>/<card>.md` point to repo root with `../../../<path>`; links inside `map/processes/<card>.md` use `../../<path>` for repo root and `../objects/<cluster>/<card>.md` for `consumes`/`produces`.
- **Templates & schema:** New cards are copied from `_templates/object.md` or `_templates/process.md` and must satisfy [_meta/schema.md](_meta/schema.md).

## Tooling (`_tools/`, run from repo root)

- **Regenerate `_index.md` (never hand-edit):**
  `python3 -I _tools/index.py map/objects/engine map/objects/plugin map/objects/skill map/objects/docs map/processes`
- **Validate all markdown links, frontmatter edges, `@` imports & `## Inputs` paths:**
  `python3 -I _tools/links.py`
- **Render interactive HTML graph:**
  `python3 -I _tools/links.py --graph /tmp/max-agent-graph.jsonl && python3 -I _tools/viz.py /tmp/max-agent-graph.jsonl -o /tmp/max-agent-viz.html`
