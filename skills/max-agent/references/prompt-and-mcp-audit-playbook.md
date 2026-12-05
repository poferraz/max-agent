# Cold-Start Prompt, Skill, MCP, and Output Audit Playbook

Cold-start bloat taxes **Turn 1**, **every `0%`-cache model/effort swap**, and **every cold session resume**. Run the zero-dependency audit CLI before large runs or as a CI check:

```bash
python3 <skill_dir>/scripts/agy_max_audit.py all --workspace .
# Targeted subcommands & CI flags:
python3 <skill_dir>/scripts/agy_max_audit.py prompt-audit --workspace . --gemini-home ~/.gemini --json
python3 <skill_dir>/scripts/agy_max_audit.py output-audit --workspace . --fail-on-warn
```

*(Omit the subcommand to default to `all`. Exit code `1` triggers with `--fail-on-warn` whenever warnings or errors exist.)*

---

## 1. Always-On File Budgets & Duplicate Global `GEMINI.md` Trap

Antigravity reads **both** root `AGENTS.md` and `GEMINI.md` unconditionally (`always_on`, no YAML frontmatter), plus global files under `~/.gemini/` and `~/.gemini/config/`.

### Audited Budgets (`agy_max_audit.py prompt-audit`)
- **Single always-on file (`AGENTS.md`, `GEMINI.md`, global `GEMINI.md`, or `trigger: always_on` rule):** `< 500` estimated tokens (`ALWAYS_ON_FILE_BLOAT`).
- **Combined always-on files (including `trigger: always_on` `.agents/rules/*.md`):** `< 1,000` estimated tokens (`ALWAYS_ON_COMBINED_BLOAT`).
- **Combined rules budget (`<workspace>/.agents/rules/*.md` + `~/.gemini/config/rules/*.md`):** `< 20,000` estimated tokens (`RULES_BUDGET_EXCEEDED`).
- **Token estimator formula:** `max(len(text) // 4, int(len(words) * 1.3))`.
- **Platform hard ceiling:** Antigravity truncates any rule or preloaded skill body at **`24,000` bytes (`24 KB`)** (`RULE_FILE_BYTE_CAP_EXCEEDED`) and enforces a **`20,000`-token** aggregate rules budget plus a separate **`20,000`-token** customization budget (skills + subagents + workflows + MCPs).

### Duplicate Global `GEMINI.md` (and `AGENTS.md`) Cold-Start Bug
If **both** `~/.gemini/GEMINI.md` and `~/.gemini/config/GEMINI.md` (or both global `AGENTS.md` locations) exist and are non-empty, they resolve to distinct paths and Antigravity injects **both** on Turn 1 and every `0%`-cache swap (observed in telemetry with `82%` line overlap adding ~20 KB of dead cold-start weight).

**Fix:**
1. Run `agy_max_audit.py prompt-audit --workspace .` to inspect line-overlap percentage (`DUPLICATE_GLOBAL_GEMINI_MD` / `DUPLICATE_GLOBAL_AGENTS_MD`) and `.agents/rules/*.md` `24 KB` / `always_on` / `20,000`-token budget warnings (`RULE_FILE_BYTE_CAP_EXCEEDED`, `RULES_BUDGET_EXCEEDED`).
2. Merge enduring cross-project rules (`<500` tokens total) into `~/.gemini/config/GEMINI.md` (shared across App, CLI, and IDE), remove the legacy `~/.gemini/GEMINI.md` duplicate, and re-run `prompt-audit`.

---

## 2. Pruning `AGENTS.md` / `GEMINI.md` -> `.agents/rules/*.md`

Modern Gemini 4 models (`Neon` and `Hydrogen`) infer repo layout, frameworks, and test runners from `package.json`, `pyproject.toml`, `Cargo.toml`, and directory reads.

| Content Category | Audit Finding | Remediation |
| --- | --- | --- |
| Directory maps, tech-stack lists, generic coding advice | Context noise | **Delete** — model infers directly from repo |
| Shouting (`IMPORTANT!`, `CRITICAL!`, `NEVER DO THIS!`, `MUST ALWAYS`) | `AGGRESSIVE_LEGACY_DIRECTIVES` | **Rewrite** as a concise invariant, or enforce via `Deny` rule / `.agents/hooks.json` |
| Invisible invariants (non-obvious legacy flags, env constraints, quiet test command) | Keep lean | **Keep** in `AGENTS.md` / `GEMINI.md` (`<500` tokens) |
| Situational workflows (migrations, release playbooks, CSS/UI tokens, PR templates, DB schemas, deployment) | `SITUATIONAL_RULE_BLOAT` | **Demote** to `.agents/rules/<topic>.md` (`glob`, `model_decision`, `manual`) or `.agents/skills/` (short pointer lines to `.agents/rules/` or `.agents/skills/` are exempt) |

### Concrete Migration Diff

**Before (`AGENTS.md` — bloated & shouting):**
```markdown
## CRITICAL! NEVER VIOLATE THESE RULES!
- IMPORTANT! Always run alembic migrations cleanly and NEVER edit old revisions!
- MUST ALWAYS use Tailwind design tokens in src/ui/**/*.tsx CSS styling!
- Tech Stack: Next.js 15, TypeScript, Vitest, PostgreSQL, Prisma...
```

**After (`AGENTS.md` — `<150` tokens, invisible facts only):**
```markdown
# Workspace Invariants
- Tests: `npx vitest run --reporter=dot <file>`
- Legacy ledger worker (`services/ledger/`) requires `TZ=UTC`.
- Migrations rules live in `.agents/rules/migrations.md`.
```

**After (`.agents/rules/ui-styling.md` — loaded only for matching paths):**
```markdown
---
trigger: glob
globs: ["src/ui/**/*.tsx", "src/ui/**/*.css"]
---
Use tokens from `src/ui/design.css`; avoid raw hex color literals.
```

*(Inspect active rules, skills, and hooks anytime with `/agy-customizations`, `/rules`, `/skills`, and `/context`.)*

---

## 3. `<5,000`-Token Skill Bottom-Truncation Law & `file_names` Integrity

- **Bottom-truncation & read bounds:** Antigravity truncates preloaded skill bodies at **`24,000` bytes** from the bottom (preserving the top) and caps on-demand `view_file` reads at **`800` lines / `46,080` bytes (`45 KiB`)**.
- **Size discipline:** Keep `SKILL.md` under **`5,000` est. tokens** (`1,500–2,200` ideal, `<2,500` target ceiling) so `SKILL_TRUNCATION_RISK` never fires. Front-load highest-leverage routing rules and CLI flags in the **first 120 lines**.
- **Catalog budget & name deduplication:** Every active skill's `name` + `description` sits in the Turn-1 prefix. When a workspace skill (`skills/<name>` or `.agents/skills/<name>`) shares a `skill_name` with a global skill (`~/.gemini/skills/<name>`), Antigravity deduplicates the active catalog (`unique_count` vs `shadowed_count` in `prompt_audit["skills"]`), preferring workspace over global. `agy_max_audit.py` deduplicates `total_description_est_tokens` (`<4,000` limit -> `SKILL_DESCRIPTIONS_BUDGET_EXCEEDED`) while still scanning **every** `SKILL.md` on disk for `SKILL_TRUNCATION_RISK` and `SKILL_MISSING_RESOURCE`.
- **Resource integrity:** List every bundled script, asset, and reference in YAML `file_names:` and verify none are missing (`SKILL_MISSING_RESOURCE`).
- **Cache edit safety:** Editing a `SKILL.md` body mid-session causes **zero** cache invalidation (only `name`/`description` sit at the top of the prefix), whereas editing `GEMINI.md` or `AGENTS.md` wipes the next turn's cache completely (`MID_SESSION_ALWAYS_ON_EDIT`).

---

## 4. `/mcp` Audit: Swapping Heavy MCPs for Zero-Schema CLIs

`agy_max_audit.py prompt-audit` inspects `settings.json` and `mcp_config.json` across `<workspace>/.agents/`, `<gemini-home>/`, and `<gemini-home>/config/`. Every enabled MCP server injects full JSON tool schemas on Turn 1—even if never called—and flags three conditions:
- `MCP_SERVER_COUNT_HIGH`: `> 5` active MCP servers.
- `MCP_CLI_REPLACEABLE`: Active MCPs duplicating fast zero-schema CLIs (estimates `4,500` tokens for `github`/`aws`/`gcloud`, `1,800` for `git`/`filesystem`).
- `MCP_EAGER_LOADING_ENABLED`: Custom non-CLI MCP servers setting `"eager": true` (estimates `1,800` tokens), bypassing on-demand MCP discovery.

| Replaceable MCP Category | Zero-Schema CLI / Built-In Replacement | Action |
| --- | --- | --- |
| `github` MCP | `gh` CLI (`gh pr`, `gh issue`, `gh api`) | Disable MCP via `/mcp`; invoke `gh` on demand |
| `aws` / `gcloud` MCP | `aws` CLI / `gcloud` CLI | Eliminate huge cloud API schema payloads from Turn 1 |
| `git` MCP | Shell `git` | Remove redundant schema layer |
| `filesystem` MCP | Built-in `read_file`, `edit_file`, `find_by_name`, `grep_search` | Zero schema cost; already native |
| `gdrive` / Workspace MCP (when CLIs installed) | `gdrive`, `gdocs`, `gsheets` (`/opt/antigravity/bin`) | Run CLI only when task requires Docs/Drive |

---

## 5. Cross-Language Quiet Test-Reporter Catalog (`output-audit`)

`agy_max_audit.py output-audit` scans `package.json`, `pyproject.toml`, `pytest.ini`, `Makefile` (joining backslash `\` line continuations), `Cargo.toml`, `AGENTS.md`, `GEMINI.md`, `.agents/hooks.json` + root `hooks.json` (auditing `Stop`/`PostToolUse` while skipping `PreToolUse` guard regexes), and `.github/workflows/*.yml|*.yaml` (`run:` single-line and multiline `|`/`>` blocks) for sub-threshold noisy commands (`NOISY_COMMAND_OUTPUT`). In `AGENTS.md`/`GEMINI.md`, lines and blocks governed by negative/prohibitive prose (`never`, `don't`, `do not`, `avoid`, `without`, `instead of`, `anti-pattern`, `bad:`, `noisy:`) are skipped while affirmative instructions remain enforced.

| Tool / Ecosystem | Noisy Pattern Flagged | Recommended Quiet Replacement |
| --- | --- | --- |
| **Vitest** | `vitest` without `--reporter=dot` / `basic` / `--silent` | `vitest run --reporter=dot` |
| **Jest** | `jest` without `--silent` or `--reporters` | `jest --silent` |
| **Pytest** | `pytest` (or `[tool.pytest.ini_options] addopts`) lacking `-q`/`--tb=short` or using `-v` | `pytest -q --tb=short` (`addopts = "-q --tb=short"`) |
| **Python `unittest`** | `unittest` with `-v` / `--verbose` | `python3 -m unittest discover -s tests` (dot reporter) |
| **Go** | `go test` with `-v` | `go test ./...` (omit `-v` except targeted `-run TestName` debugging) |
| **Rust** | `cargo test` without `-q` / `--quiet` | `cargo test -q` |
| **Playwright** | `playwright test` without `--reporter=dot|line|null|json` or `--quiet` | `npx playwright test --reporter=dot` |
| **Maven / Gradle** | `mvn ... test` without `-q`/`--quiet`; `gradle`/`gradlew ... test` without `-q`/`--quiet`/`--console=plain` | `mvn test -q`, `./gradlew test -q` |
