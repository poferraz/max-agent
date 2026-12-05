---
type: process
title: Sync Skill
description: Synchronize hooks parity and install skills/max-agent into runtime homes.
status: verified
verified_date: 2026-12-05
verified_commit: b92fee8
consumes: [../objects/skill/skill-package.md, ../objects/engine/hooks-contract.md]
produces: [../objects/engine/hooks-contract.md, ../objects/skill/skill-package.md]
---

# sync-skill

Synchronizes `skills/max-agent/assets/hooks.json` with `.agents/hooks.json` and installs `skills/max-agent/` into Antigravity's global (`~/.gemini/skills/max-agent`) or per-workspace (`.agents/skills/max-agent`) runtime directories.

## Input → Movement → Output

Inputs are edited files inside `skills/max-agent/` (`SKILL.md`, `references/*.md`, `scripts/agy_max_audit.py`, `assets/hooks.json`). Hook edits copy byte-for-byte to `.agents/hooks.json`, and the bundle deploys to `~/.gemini/skills/max-agent` via Antigravity `save_skill` (or `cp -R`). Output is byte-identical hooks parity plus a live skill install passing `agy_max_audit.py all --gemini-home ~/.gemini --fail-on-warn`.

## Why this shape

`skills/max-agent/` is the canonical repo source, while `.agents/hooks.json` and `~/.gemini/skills/max-agent` are runtime copies that drift silently without explicit parity sync; `save_skill` also strips the 6-line `file_names:` block in `~/.gemini/skills/max-agent/SKILL.md` while keeping bundled assets, scripts, and references byte-identical.

## Steps

1. Edit files strictly inside `skills/max-agent/` (never place `CONTEXT.md` inside `skills/max-agent/`) and keep `SKILL.md` under `2,500` est. tokens / `24,000` bytes with valid `file_names:` (`skills/CONTEXT.md:13-16`, `skills/max-agent/SKILL.md:1-10`).
2. If `skills/max-agent/assets/hooks.json` changed, copy it byte-for-byte to `.agents/hooks.json` and verify `cmp -s skills/max-agent/assets/hooks.json .agents/hooks.json` (`skills/CONTEXT.md:16`, `tests/test_agy_max_audit.py:1030-1037`).
3. Sync `skills/max-agent` to `~/.gemini/skills/max-agent` via `save_skill` (or `README.md:151-156` `cp -R`) and optionally `.agents/skills/max-agent` (`README.md:160-164`).
4. Run `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --gemini-home ~/.gemini --fail-on-warn` to verify `0` warnings across workspace and global skills (`skills/CONTEXT.md:22`).

## If you change this

- **Hits:** `.agents/hooks.json`, `~/.gemini/skills/max-agent/`, `tests/test_agy_max_audit.py` byte-parity check, and `prompt-audit` skill catalog counts.
- **Does not hit:** `docs/hyperresearch-antigravity-adaptation.md`, `docs/improved-prompt.md`, or `map/_meta/schema.md`.

## Surfaces

| Surface | Role |
|---|---|
| Maintainers / coordinator | Syncs `.agents/hooks.json` and runs `save_skill` |
| External users (`README.md`) | Runs `cp -R` install commands from `Deploy in 15 Seconds` |

## See

- Objects: [Skill Package](../objects/skill/skill-package.md), [Hooks Contract](../objects/engine/hooks-contract.md)
- Source: [skills/CONTEXT.md](../../skills/CONTEXT.md), [README.md](../../README.md)
