#!/usr/bin/env python3
"""Build a standalone zero-dependency Python 3.12 zipapp (`dist/agy-max-audit.pyz`)."""

from __future__ import annotations

import argparse
import shutil
import tempfile
import zipapp
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "max-agent" / "scripts"
ASSETS_HOOKS = REPO_ROOT / "skills" / "max-agent" / "assets" / "hooks.json"

_MAIN_STUB = """from agy_max_audit import main

raise SystemExit(main())
"""


def build_zipapp(output_path: Path, *, workspace: Path = REPO_ROOT) -> Path:
    scripts_dir = workspace / "skills" / "max-agent" / "scripts"
    hooks_asset = workspace / "skills" / "max-agent" / "assets" / "hooks.json"
    if not (scripts_dir / "agy_max_audit.py").is_file():
        raise FileNotFoundError(f"Missing agy_max_audit.py under {scripts_dir}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="max_agent_zipapp_") as tmp:
        stage = Path(tmp) / "pkg"
        stage.mkdir()

        for mod_name in ("agy_max_audit.py", "session_fence.py"):
            src = scripts_dir / mod_name
            if src.is_file():
                shutil.copy2(src, stage / mod_name)

        audit_dst = stage / "_audit"
        audit_dst.mkdir()
        for py_file in sorted((scripts_dir / "_audit").glob("*.py")):
            shutil.copy2(py_file, audit_dst / py_file.name)

        if hooks_asset.is_file():
            assets_dst = stage / "assets"
            assets_dst.mkdir()
            shutil.copy2(hooks_asset, assets_dst / "hooks.json")

        (stage / "__main__.py").write_text(_MAIN_STUB, encoding="utf-8", newline="\n")
        zipapp.create_archive(
            stage,
            target=output_path,
            interpreter="/usr/bin/env python3",
            compressed=True,
        )
    return output_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build standalone dist/agy-max-audit.pyz zipapp (stdlib-only).")
    parser.add_argument(
        "--output",
        default=str(REPO_ROOT / "dist" / "agy-max-audit.pyz"),
        help="Output .pyz archive path (default: dist/agy-max-audit.pyz)",
    )
    parser.add_argument(
        "--workspace",
        default=str(REPO_ROOT),
        help="Repository root directory",
    )
    args = parser.parse_args(argv)
    out = build_zipapp(Path(args.output).expanduser().resolve(), workspace=Path(args.workspace).expanduser().resolve())
    print(f"ZIPAPP_OK: built {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
