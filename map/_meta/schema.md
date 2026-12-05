# System Map Node Schema

Closed node types for `map/`: **`object`** and **`process`**. No other `type:` values are permitted inside `map/`. Filenames use kebab-case `.md` slugs (`audit-cli.md`, `run-audit.md`). Generated folder listings are named `_index.md` and built strictly by `_tools/index.py`.

## Node Type 1: `object`

Copy starter from `../_templates/object.md`. Used under `map/objects/<cluster>/`.

### Required Frontmatter (`object`)

```yaml
---
type: object
title: Audit CLI
description: One-line summary shown in _index.md and viz.html.
cluster: engine        # closed enum: engine | plugin | skill | docs
universe: live         # closed enum: live | leftover | ghost
status: verified       # closed enum: stub | verified | stale
verified_date: 2026-12-05
verified_commit: e4cceae
entity: skills/max-agent/scripts/agy_max_audit.py
---
```

`status: verified` requires non-empty `verified_date`, `verified_commit`, and verified `path:line` citations in the body.

### Required Sections (`object`, exact order)

1. `# {Name}` + one-sentence lead (state product name and code/file name if they differ)
2. `## Why this shape`
3. `## Shape` (include `Citations: \`path:line\``)
4. `## Connected to` (`**owns:**`, `**owned-by:**`, `**joins:**`, `**looks-like-but-is-not:**`)
5. `## If you change this` (first-order `**Hits:**` and `**Does not hit:**`)
6. `## Surfaces` (Markdown table `| Surface | Role |`)
7. `## See` (relative Markdown links to owning source files)

## Node Type 2: `process`

Copy starter from `../_templates/process.md`. Used under `map/processes/`.

### Required Frontmatter (`process`)

```yaml
---
type: process
title: Run Audit
description: One-line movement summary shown in _index.md and viz.html.
status: verified       # closed enum: stub | verified | stale
verified_date: 2026-12-05
verified_commit: b92fee8
consumes: [../objects/engine/audit-cli.md]
produces: []
---
```

Use inline YAML lists (`consumes: [...]`, `produces: [...]`) with `.md` paths relative to `map/processes/` so `_tools/links.py` parses and validates every graph edge.

### Required Sections (`process`, exact order)

1. `# {process-name}` + one-sentence movement summary
2. `## Input → Movement → Output`
3. `## Why this shape`
4. `## Steps` (numbered steps with `{path}:{line}` citations)
5. `## If you change this` (first-order `**Hits:**` and `**Does not hit:**`)
6. `## Surfaces` (Markdown table `| Surface | Role |`)
7. `## See` (links to `Objects` cards and `Source` files)
