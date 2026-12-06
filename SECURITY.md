# Security Policy

## Supported Versions

Security fixes, hook bypass patches, and provenance hygiene checks target the active `v3.1.x` release line:

| Version | Supported |
|---|---|
| `3.1.x` | Supported |
| `< 3.1.0` | Unsupported |

## Reporting a Vulnerability or Hook Bypass

Do **not** open a public GitHub issue for exploitable hook firewall bypasses, credential leak vectors, or unsafe code execution flaws.

1. Use GitHub's private vulnerability reporting channel via the repository **Security** tab (**Report a vulnerability**).
2. If private advisories are unavailable in your environment, open an issue with non-sensitive reproduction metadata using the Hook Bypass template **without** posting live credentials, secret values, or host paths.

### What to Include

- Affected hook event or script (`SessionStart`, `PreToolUse`, `PostToolUse`, `Stop`, or audit CLI subcommand).
- Minimal synthetic JSON payload reproducing the bypass or unexpected allow/deny decision (never real `.env` files or tokens).
- Expected guardrail outcome versus observed stdout/exit code.

## Scope & Defensive Boundaries

- `PreToolUse` guards (`hooks.json`) perform deterministic lexical and bounded recursive shell parsing (`evals` Suite 3, `157/157` verified test payloads) against destructive filesystem wipes, secret file reads/writes, force pushes, and ignored-file leakage.
- Decoded arbitrary byte execution streams (such as piped `base64 | sh` or compiled binary execution) fall outside static shell parsing (`wontfix_boundary`) and rely on OS-level container / Terminal Sandbox isolation.
- Never commit API keys, `.env*` secrets, devbox identifiers, or personal filesystem paths; CI enforces `evals/checks/hygiene_audit.py` on every push.
