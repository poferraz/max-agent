#!/usr/bin/env python3
"""Compile evals/hooks_src/*.py into byte-identical 3-way hooks.json files or verify parity."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
HOOKS_SRC_DIR = REPO_ROOT / "evals" / "hooks_src"
TARGETS = (
    REPO_ROOT / "hooks.json",
    REPO_ROOT / ".agents" / "hooks.json",
    REPO_ROOT / "skills" / "max-agent" / "assets" / "hooks.json",
)

SESSION_START_SRC = """import importlib.util, json, pathlib, sys
try:
    d = json.loads(sys.stdin.read() or "{}")
    d = d if isinstance(d, dict) else {}
    wd_raw = d.get("cwd")
    if not isinstance(wd_raw, str) or not wd_raw.strip():
        wps = d.get("workspacePaths")
        wd_raw = wps[0] if isinstance(wps, list) and wps and isinstance(wps[0], str) else "."
    wd = pathlib.Path(wd_raw or ".")
    cands = [
        pathlib.Path("skills/max-agent/scripts/session_fence.py"),
        wd / "skills/max-agent/scripts/session_fence.py",
        pathlib.Path(".agents/skills/max-agent/scripts/session_fence.py"),
        wd / ".agents/skills/max-agent/scripts/session_fence.py",
        pathlib.Path.home() / ".gemini/skills/max-agent/scripts/session_fence.py",
        pathlib.Path.home() / ".gemini/config/skills/max-agent/scripts/session_fence.py",
    ]
    p = next((c for c in cands if c.is_file()), None)
    if p is None:
        print("{}")
    else:
        spec = importlib.util.spec_from_file_location("session_fence", str(p))
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            out = mod.evaluate_session(d)
            print(json.dumps(out if isinstance(out, dict) else {}))
        else:
            print("{}")
except Exception:
    print("{}")"""

POST_TOOL_USE_SRC = """import json, sys
try:
    raw_in = sys.stdin.read()
    if raw_in.strip():
        json.loads(raw_in)
except Exception:
    pass
print("{}")"""


def _compile_inline_py(src_path: Path) -> str:
    lines: list[str] = []
    for raw_ln in src_path.read_text(encoding="utf-8").splitlines():
        stripped = raw_ln.strip()
        if not stripped or stripped.startswith("#"):
            continue
        lines.append(raw_ln.rstrip())
    body = "\n".join(lines)
    if "'" in body:
        raise ValueError(f"{src_path} contains raw single quote (must use chr(39) or double quotes)")
    return f"python3 -c '{body}'"


def build_hooks_dict(hooks_src_dir: Path = HOOKS_SRC_DIR) -> dict[str, Any]:
    if "'" in SESSION_START_SRC or "'" in POST_TOOL_USE_SRC:
        raise ValueError("Built-in hook inline source must not contain single quotes")
    pre_cmd = _compile_inline_py(hooks_src_dir / "pre_tool_cmd.py")
    pre_file = _compile_inline_py(hooks_src_dir / "pre_tool_file.py")
    stop_cmd = _compile_inline_py(hooks_src_dir / "stop_hook.py")

    return {
        "max-agent-session-fence": {
            "SessionStart": [
                {
                    "type": "command",
                    "command": f"python3 -c '{SESSION_START_SRC}'",
                    "timeout": 5,
                }
            ]
        },
        "max-agent-safety-gate": {
            "PreToolUse": [
                {
                    "matcher": "run_command",
                    "hooks": [
                        {
                            "type": "command",
                            "command": pre_cmd,
                            "timeout": 10,
                        }
                    ],
                },
                {
                    "matcher": "write_file|write_to_file|edit_file|replace_file_content|multi_replace_file_content|read_file|view_file",
                    "hooks": [
                        {
                            "type": "command",
                            "command": pre_file,
                            "timeout": 10,
                        }
                    ],
                },
            ]
        },
        "max-agent-post-edit": {
            "PostToolUse": [
                {
                    "matcher": "write_file|write_to_file|edit_file|replace_file_content|multi_replace_file_content",
                    "hooks": [
                        {
                            "type": "command",
                            "command": f"python3 -c '{POST_TOOL_USE_SRC}'",
                            "timeout": 15,
                        }
                    ],
                }
            ]
        },
        "max-agent-stop-verify": {
            "Stop": [
                {
                    "type": "command",
                    "command": stop_cmd,
                    "timeout": 120,
                }
            ]
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build or verify 3-way hooks.json parity from evals/hooks_src/.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--build", action="store_true", help="Compile evals/hooks_src/*.py to all 3 hooks.json copies")
    group.add_argument("--verify", action="store_true", help="Verify all 3 hooks.json copies match compiled output")
    parser.add_argument("--workspace", default=str(REPO_ROOT), help="Workspace root")
    args = parser.parse_args(argv)

    ws = Path(args.workspace).expanduser().resolve()
    src_dir = ws / "evals" / "hooks_src"
    targets = (
        ws / "hooks.json",
        ws / ".agents" / "hooks.json",
        ws / "skills" / "max-agent" / "assets" / "hooks.json",
    )

    rendered = json.dumps(build_hooks_dict(src_dir), indent=2) + "\n"
    if args.build:
        for t in targets:
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_text(rendered, encoding="utf-8", newline="\n")
        print(f"hooks_sync: built {len(targets)} byte-identical files ({len(rendered.encode('utf-8'))} bytes)")
        return 0

    mismatches: list[str] = []
    for t in targets:
        if not t.is_file():
            mismatches.append(f"missing:{t.relative_to(ws)}")
        elif t.read_text(encoding="utf-8") != rendered:
            mismatches.append(f"drift:{t.relative_to(ws)}")
    if mismatches:
        print(f"HOOKS_SYNC_FAIL: {', '.join(mismatches)}", file=sys.stderr)
        return 1
    print(f"HOOKS_SYNC_OK: 3-way parity verified ({len(rendered.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
