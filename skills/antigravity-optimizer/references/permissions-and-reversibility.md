# Permissions, Reversibility Test, and Isolation

Configure deterministic boundaries so Antigravity can execute safe work autonomously without putting secrets, git history, or host environments at risk.

## 1. Permission Presets & Explicit Rules

| Surface / Tier | Setting / Command | Behavior |
| --- | --- | --- |
| **Antigravity App (`Pro`/`Ultra`)** | `Settings > General > Global Permissions > Permission Preset` -> **`Auto`** (or composer picker) | Runs workspace edits and sandboxed commands without prompting; pauses for risky or irreversible host actions. |
| **Antigravity CLI (`v1.5.7+`)** | `Shift+Tab` -> **`auto`** (default where sandbox is available) | Same `Auto` boundary inside Terminal sandbox. |
| **Business / Enterprise** | **`Proceed in Sandbox`** | Legacy preset equivalent when `Auto` is not enabled on managed accounts. |
| **Remote Agents** | Defaults to **`always-proceed (turbo)`** | No `Auto` mode; must be constrained via Remote `/permissions` and `.agents/hooks.json`. |

### Eliminating Repeat Prompts (`Allow` / `Ask` / `Deny`)

Rule precedence is strictly **`Deny > Ask > Allow`** across every preset (including `Auto` and `Turbo`). When `Auto` interrupts safe recurring workflows, add targeted `Allow` rules in `Settings > Permissions` (App) or `/permissions` (CLI) rather than disabling safeguards:

- **Routine verification commands:** `command(npm test)`, `command(pytest -q --tb=short)`, `command(cargo test -q)`
- **Trusted documentation fetches:** `read_url(docs.example.com)`
- **Browser allowlists:** Permit trusted local preview origins and doc domains instead of disabling browser prompts globally.

---

## 2. The Reversibility Test & Standing `Deny` Rules

Before granting autonomy, apply the **Reversibility Test**:

> *"If the agent gets this wrong once, can I take it back?"*

- **Reversible mistakes** (wrong refactor, broken test, messy code) -> recover via Git, `/rewind`, and `Stop` verification gates.
- **Irreversible mistakes** (destructive filesystem wipes, rewritten shared git history, leaked credentials, root escalation) -> block deterministically with standing `Deny` rules **and** `PreToolUse` `.agents/hooks.json` gates (see [hooks-and-verification-loops.md](hooks-and-verification-loops.md)):

| Pattern | Protected Target | Why `Auto` Alone Is Insufficient |
| --- | --- | --- |
| `command(rm -rf)` | Host/workspace paths (`rm -rf /`, `~`, `$HOME`, split `-r -f`, `sudo rm -f -r`) | Probabilistic classifiers can miss shell wrappers (`sh -c`) or split flags (`-r -f`); enforce AST/`shlex` check in `PreToolUse` too. |
| `command(git push --force*)` & `+refspec` | Shared remote branches (`--force`, `-f`, `+main`, `+HEAD:main`) | Rewrites remote history irreversibly; allow `--force-with-lease` only where branch policy permits. |
| `command(git reset --hard*)` | Uncommitted working-tree changes | Destroys unindexed local work permanently. |
| `command(sudo)` | Host OS privileges | Bypasses user-level filesystem and sandbox expectations. |
| `write_file(.git/)` | Git refs, config, and hooks | Prevents silent tampering with repo history or local git hooks. |
| `read_file(.env*)` / `write_file(~/.ssh)` | Local secrets & SSH private keys | Keeps credentials out of `transcript.jsonl` and prevents key tampering. |

---

## 3. Terminal Sandbox vs. Remote Agents

Choose the isolation boundary that matches threat surface and run duration:

| Dimension | Local **Terminal Sandbox** | **Remote Agents** (Cloud VM) |
| --- | --- | --- |
| **Activation** | Automatic in `Default` and `Auto` modes; CLI `agy --sandbox` or `"enableTerminalSandbox": true` | Launch remote session from Antigravity App/CLI (`--remote-agent`) |
| **Mechanism** | OS-level isolation: Linux namespaces, macOS `sandbox-exec`, Windows 11 `24H2+` | Dedicated, disposable Linux VM with a fresh repo clone |
| **Child processes** | Isolates command *and* child processes (e.g., compromised dependencies in `npm test`) | Isolated inside disposable VM |
| **Filesystem / Secrets** | Restricts `~/.ssh` and `.env` inside sandboxed shell commands | Zero local `.env`, SSH keys, or laptop filesystem exposure; connected plugins use proxy stand-in tokens in `/opt/antigravity/tokens` |
| **Network** | Outbound blocked by default except allowlisted `read_url` domains | Outside `Turbo`, limited to connected plugin hosts and `allowed_hosts` |
| **Default Preset** | `Auto` (or `Default` / `Proceed in Sandbox`) | **`always-proceed (turbo)`** |
| **What It Does NOT Isolate** | **Does NOT isolate MCP servers, lifecycle hooks, or Antigravity's own files** | **Does NOT undo permanent remote side effects** (`git push`, PR comments, connector messages) |

### Hardening Checklist for Remote Agents (`always-proceed (turbo)`)

1. **Commit `.agents/hooks.json`** (`PreToolUse` safety gate + `Stop` test cap) so every fresh cloud clone enforces deterministic checks even under `Turbo`.
2. **Audit Remote `/permissions`** separately from local rules—standing `Deny` rules block permanent outbound writes or force-pushes.
3. **Restrict `allowed_hosts` & plugins** to the minimal hosts and connectors required for the task (see `max-agent` `references/team-and-enterprise-governance.md` for enterprise regional & credit caps).

---

## 4. Rule Pruning Boundary (`max-agent` Cross-Reference)

- Keep `AGENTS.md` and `GEMINI.md` strictly to invisible repo invariants (no codebase maps, stack summaries, or shouting directives like `IMPORTANT!`).
- Move path- or task-specific guidance to `.agents/rules/<topic>.md` with `glob`, `model_decision`, or `manual` YAML frontmatter triggers; inspect active rules/skills/hooks with `/agy-customizations`.
- For `<500`/`<1,000`-token budgets, duplicate `~/.gemini/GEMINI.md` detection, and `24 KB` / `20,000`-token rules ceilings, run `max-agent`'s `agy_max_audit.py prompt-audit`.
