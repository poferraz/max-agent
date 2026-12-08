#!/usr/bin/env python3
"""Compile evals/hooks_src/*.py into byte-identical 3-way hooks.json files or verify parity."""

from __future__ import annotations

import argparse
import base64
import json
import sys
import zlib
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
HOOKS_SRC_DIR = REPO_ROOT / "evals" / "hooks_src"
TARGETS = (
    REPO_ROOT / "hooks.json",
    REPO_ROOT / ".agents" / "hooks.json",
    REPO_ROOT / "skills" / "max-agent" / "assets" / "hooks.json",
)

POST_TOOL_USE_SRC = """import json, sys
try:
    raw_in = sys.stdin.read()
    if raw_in.strip():
        json.loads(raw_in)
except Exception:
    pass
print("{}")"""


def _compile_inline_py(src_path: Path, replacements: dict[str, str] | None = None) -> str:
    lines: list[str] = []
    for raw_ln in src_path.read_text(encoding="utf-8").splitlines():
        stripped = raw_ln.strip()
        if not stripped or stripped.startswith("#"):
            continue
        lines.append(raw_ln.rstrip())
    body = "\n".join(lines)
    if replacements:
        for old, new in replacements.items():
            if old in body:
                body = body.replace(old, new, 1)
    if "'" in body:
        raise ValueError(f"{src_path} contains raw single quote (must use chr(39) or double quotes)")
    raw_bytes = body.encode("utf-8")
    if len(raw_bytes) > 24000:
        comp = base64.b64encode(zlib.compress(raw_bytes, 9)).decode("ascii")
        return f"python3 -c 'import base64,zlib;exec(zlib.decompress(base64.b64decode(\"{comp}\")))'"
    return f"python3 -c '{body}'"


def load_hook_policy(policy_path: Path) -> dict[str, Any]:
    """Load and validate an optional .agents/max-agent.toml hook policy using stdlib tomllib."""
    import tomllib

    data = tomllib.loads(policy_path.read_text(encoding="utf-8"))
    hooks_cfg = data.get("hooks", {})
    if not isinstance(hooks_cfg, dict):
        raise ValueError("Policy [hooks] section must be a table")
    out: dict[str, Any] = {}

    pre_cmd_cfg = hooks_cfg.get("pre_tool_cmd", {})
    if isinstance(pre_cmd_cfg, dict):
        for list_key in ("extra_priv_cmds", "extra_env_exempt"):
            vals = pre_cmd_cfg.get(list_key)
            if vals is not None:
                if not isinstance(vals, list) or not all(isinstance(v, str) and v.strip() and "'" not in v for v in vals):
                    raise ValueError(f"Policy [hooks.pre_tool_cmd].{list_key} must be a list of strings without single quotes")
                out[list_key] = [v.strip() for v in vals]

    stop_cfg = hooks_cfg.get("stop", {})
    if isinstance(stop_cfg, dict):
        if "max_retries" in stop_cfg:
            mr = stop_cfg["max_retries"]
            if isinstance(mr, bool) or not isinstance(mr, int) or not (1 <= mr <= 25):
                raise ValueError("Policy [hooks.stop].max_retries must be an integer between 1 and 25")
            out["stop_max_retries"] = mr
        if "timeout_seconds" in stop_cfg:
            ts = stop_cfg["timeout_seconds"]
            if isinstance(ts, bool) or not isinstance(ts, (int, float)) or not (15 <= float(ts) <= 115):
                raise ValueError("Policy [hooks.stop].timeout_seconds must be between 15 and 115")
            out["stop_timeout_seconds"] = float(ts)

    return out


def build_hooks_dict(
    hooks_src_dir: Path = HOOKS_SRC_DIR,
    policy: dict[str, Any] | None = None,
    profile: str = "full",
) -> dict[str, Any]:
    if profile not in ("full", "lean"):
        raise ValueError(f"Unsupported hook profile {profile!r}; expected 'full' or 'lean'")
    pol = policy or {}
    ws_root = hooks_src_dir.parent.parent
    if profile == "lean":
        lean_src = hooks_src_dir / "lean_pre_tool_cmd.py"
        if not lean_src.is_file():
            lean_src = REPO_ROOT / "evals" / "hooks_src" / "lean_pre_tool_cmd.py"
        pre_cmd_repl_lean: dict[str, str] = {}
        if pol.get("extra_env_exempt"):
            base_ex = [".env.example", ".env.sample", ".env.template"]
            merged_ex = sorted(set(base_ex + [x.lower() for x in pol["extra_env_exempt"]]))
            lit = "{" + ", ".join(json.dumps(x) for x in merged_ex) + "}"
            pre_cmd_repl_lean['EX={".env.example",".env.sample",".env.template"}'] = f"EX={lit}"
        lean_cmd = _compile_inline_py(lean_src, pre_cmd_repl_lean or None)
        return {
            "max-agent-safety-gate": {
                "PreToolUse": [
                    {
                        "matcher": "run_command",
                        "hooks": [
                            {
                                "type": "command",
                                "command": lean_cmd,
                                "timeout": 10,
                            }
                        ],
                    }
                ]
            }
        }
    session_fence_src = ws_root / "skills" / "max-agent" / "scripts" / "session_fence.py"
    if not session_fence_src.is_file():
        session_fence_src = REPO_ROOT / "skills" / "max-agent" / "scripts" / "session_fence.py"

    pre_cmd_repl: dict[str, str] = {}
    pre_file_repl: dict[str, str] = {}
    stop_repl: dict[str, str] = {}

    if pol.get("extra_priv_cmds"):
        base_priv = ["sudo", "doas", "pkexec", "su"]
        merged_priv = sorted(set(base_priv + list(pol["extra_priv_cmds"])))
        lit = "{" + ", ".join(json.dumps(x) for x in merged_priv) + "}"
        pre_cmd_repl['priv_cmds = {"sudo", "doas", "pkexec", "su"}'] = f"priv_cmds = {lit}"

    if pol.get("extra_env_exempt"):
        base_ex = [".env.example", ".env.sample", ".env.template"]
        merged_ex = sorted(set(base_ex + [x.lower() for x in pol["extra_env_exempt"]]))
        lit = "{" + ", ".join(json.dumps(x) for x in merged_ex) + "}"
        pre_cmd_repl['env_exempt = {".env.example", ".env.sample", ".env.template"}'] = f"env_exempt = {lit}"
        pre_file_repl['env_exempt = {".env.example", ".env.sample", ".env.template"}'] = f"env_exempt = {lit}"

    if "stop_max_retries" in pol:
        mr = int(pol["stop_max_retries"])
        stop_repl["if exec_num < 0 or exec_num >= 5 "] = f"if exec_num < 0 or exec_num >= {mr} "
    if "stop_timeout_seconds" in pol:
        ts = float(pol["stop_timeout_seconds"])
        stop_repl["deadline = time.monotonic() + 105.0"] = f"deadline = time.monotonic() + {ts:.1f}"

    session_cmd = _compile_inline_py(session_fence_src)
    pre_cmd = _compile_inline_py(hooks_src_dir / "pre_tool_cmd.py", pre_cmd_repl or None)
    pre_file = _compile_inline_py(hooks_src_dir / "pre_tool_file.py", pre_file_repl or None)
    post_edit_src = hooks_src_dir / "post_tool_edit.py"
    if post_edit_src.is_file():
        post_cmd = _compile_inline_py(post_edit_src)
    else:
        if "'" in POST_TOOL_USE_SRC:
            raise ValueError("Built-in hook inline source must not contain single quotes")
        post_cmd = f"python3 -c '{POST_TOOL_USE_SRC}'"
    stop_cmd = _compile_inline_py(hooks_src_dir / "stop_hook.py", stop_repl or None)

    return {
        "max-agent-session-fence": {
            "SessionStart": [
                {
                    "type": "command",
                    "command": session_cmd,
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
                    "matcher": "write_file|write_to_file|edit_file|replace_file_content|multi_replace_file_content|read_file|view_file|grep_search|find_by_name|list_dir",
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
                            "command": post_cmd,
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
    parser.add_argument("--policy", default=None, help="Optional .agents/max-agent.toml policy override file")
    parser.add_argument(
        "--profile",
        choices=("full", "lean"),
        default="full",
        help="Hook profile to build/verify: 'full' (default 4-event suite) or 'lean' (<4 KB PreToolUse[0] only)",
    )
    args = parser.parse_args(argv)

    ws = Path(args.workspace).expanduser().resolve()
    src_dir = ws / "evals" / "hooks_src"
    policy = load_hook_policy(Path(args.policy).expanduser().resolve()) if args.policy else None
    targets = (
        ws / "hooks.json",
        ws / ".agents" / "hooks.json",
        ws / "skills" / "max-agent" / "assets" / "hooks.json",
    )

    rendered = json.dumps(build_hooks_dict(src_dir, policy=policy, profile=args.profile), indent=2) + "\n"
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
