---
type: process
title: Sync Skill
description: Synchronize 3-way hooks parity and install all 3 skill bundles into runtime homes.
status: verified
verified_date: 2026-12-06
verified_commit: 7186e6c
consumes: [../objects/skill/skill-package.md, ../objects/skill/burnrate-skill.md, ../objects/skill/optimizer-skill.md, ../objects/engine/hooks-contract.md, ../objects/plugin/plugin-manifest.md, ../objects/plugin/session-fence.md]
produces: [../objects/engine/hooks-contract.md, ../objects/skill/skill-package.md, ../objects/skill/burnrate-skill.md, ../objects/skill/optimizer-skill.md]
---

# sync-skill

Synchronizes 3-way `hooks.json` parity (`hooks.json`, `.agents/hooks.json`, and `skills/max-agent/assets/hooks.json`) and installs all three companion skills (`max-agent`, `burnrate`, `antigravity-optimizer`) into Antigravity's global (`~/.gemini/skills/*`) or workspace (`.agents/skills/*`) runtime directories.

## Input → Movement → Output

Inputs are edited files inside `skills/max-agent/`, `skills/burnrate/`, and `skills/antigravity-optimizer/` (`SKILL.md`, `references/*.md`, `scripts/{agy_max_audit.py,session_fence.py}`, `_audit/*.py`) plus `evals/hooks_src/*.py`. Rebuilding via `evals/checks/hooks_sync.py --build` syncs byte-identical `hooks.json`, `.agents/hooks.json`, and `skills/max-agent/assets/hooks.json` (`61,318` B; `PreToolUse[0]` `138,260 -> 31,903` B `zlib+b64`, `PreToolUse[1]` `12,105` B; `--profile lean` compiles `lean_pre_tool_cmd.py` `<4 KB` uncompressed), and each bundle deploys to `~/.gemini/skills/<name>` via `save_skill` or `cp -R`. Output is verified 3-way hooks parity plus clean `agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn`.

## Why this shape

`skills/{max-agent,burnrate,antigravity-optimizer}/` and `hooks.json` are the canonical repo sources, while `.agents/hooks.json` and `~/.gemini/skills/*` drift silently without explicit parity sync; `save_skill` strips `file_names:` frontmatter in installed `SKILL.md` copies while keeping `assets/`, `references/`, and `scripts/` byte-identical (`skills/CONTEXT.md:11-15`).

## Steps

1. Edit strictly inside each skill directory (keep `skills/CONTEXT.md` outside all 3 skill dirs), keep `skills/max-agent/SKILL.md` under `2,500` est. tokens and all skills under `24,000` bytes with valid `file_names:`, and keep `session_fence.py` (`chmod +x`) + `agy_max_audit.py` Python 3.12 stdlib-only (`skills/CONTEXT.md:12-14`, `skills/max-agent/SKILL.md:1-18`, `skills/burnrate/SKILL.md:1-8`, `skills/antigravity-optimizer/SKILL.md:1-8`).
2. Whenever `evals/hooks_src/*` or `skills/max-agent/scripts/session_fence.py` changes, recompile and verify all 3 destinations via `python3 evals/checks/hooks_sync.py --build && python3 evals/checks/hooks_sync.py --verify` and confirm `cmp -s hooks.json .agents/hooks.json && cmp -s hooks.json skills/max-agent/assets/hooks.json` exits `0` (`skills/CONTEXT.md:15`, `tests/test_agy_max_audit.py:1104-1118`).
3. Sync `skills/max-agent`, `skills/burnrate`, and `skills/antigravity-optimizer` to `~/.gemini/skills/` cleanly without `__pycache__` artifacts.
4. Run `python3 skills/max-agent/scripts/agy_max_audit.py all --workspace . --isolated --verify-hooks-behavior --fail-on-warn` (plus `--gemini-home ~/.gemini` locally) to verify `0` errors and `0` warnings across catalogs and 3-way hooks parity (`skills/CONTEXT.md:21`).

## If you change this

- **Hits:** `hooks.json`, `.agents/hooks.json`, `~/.gemini/skills/{max-agent,burnrate,antigravity-optimizer}/`, `tests/test_agy_max_audit.py` + `tests/test_r2_remediation.py` + `tests/test_r3_remediation.py` + `tests/test_r4_remediation.py` parity checks, and `safety-audit` (`HOOKS_PARITY_DRIFT`).
- **Does not hit:** `docs/hyperresearch-antigravity-adaptation.md` or `map/_meta/schema.md`.

## Surfaces

| Surface | Role |
|---|---|
| Maintainers / coordinator | Syncs 3-way `hooks.json` parity and runs `save_skill` |
| External users (`plugin.json` / `README.md`) | Installs unified plugin or copies skill bundles globally/locally |

## See

- Objects: [Skill Package](../objects/skill/skill-package.md), [Burnrate Skill](../objects/skill/burnrate-skill.md), [Optimizer Skill](../objects/skill/optimizer-skill.md), [Hooks Contract](../objects/engine/hooks-contract.md), [Plugin Manifest](../objects/plugin/plugin-manifest.md), [Session Fence](../objects/plugin/session-fence.md)
- Source: [plugin.json](../../plugin.json), [hooks_sync.py](../../evals/checks/hooks_sync.py)
