#!/usr/bin/env python3
"""Workspace hygiene, leak, and privacy boundary checker (Python 3.12 stdlib only)."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

# Build patterns safely so this file never triggers self-matches cleanly
HOME_URI_RE = re.compile(
    r"file://" + r"/home/(?!<user>|\.\.\.|[`\"'\s])|file://" + r"/Users/(?!<user>|\.\.\.|[`\"'\s])",
    re.IGNORECASE,
)
ABS_HOME_PATH_RE = re.compile(r"(?<![A-Za-z0-9_])/(?:home|Users)/(?!<user>|\.\.\.)[A-Za-z0-9._-]+/")
GEMINI_JETSKI_RE = re.compile(
    r"(?:\.gemini/jetski/" + r"brain/v\d+/(?!<)[A-Za-z0-9_-]{3,}|jetski_remote_agents(?:_3p_devbox)?/[0-9a-f-]{8,})"
)
SECRET_PREFIX_RE = re.compile(r"(?:AIza[0-9A-Za-z_-]{20,}|gh[ps]_[A-Za-z0-9]{20,}|-----BEGIN [A-Z ]+PRIVATE KEY-----)")
FORBIDDEN_TOP_FILES = ("PLAN.md", "NOTES.md", "TODO.md", "docs/improved-prompt.md")
TEX_JUNK_EXTS = {".aux", ".bbl", ".blg", ".fdb_latexmk", ".fls", ".out", ".toc", ".synctex.gz"}
REQUIRED_GITIGNORE_TOKENS = ("PLAN.md", ".gemini/", "transcript*.jsonl", ".env", "docs/paper/build/")

ALLOW_HYGIENE_RE = re.compile(r"(?:#|<!--|%)\s*eval:allow\s+([A-Z0-9_]+)\s+reason=\"([^\"]+)\"")


def _estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(len(text) // 4, int(len(text.split()) * 1.3))


def _scan_file_for_leaks(path: Path, rel: str) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    if path.name == "hygiene_audit.py":
        return hits
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return hits

    is_test_or_fixture = rel.startswith(("tests/", "evals/corpus/")) or rel in {
        "skills/max-agent/scripts/_audit/common.py",
        "benchmarks/run_max_agent_benchmark.py",
    }
    is_bench_snapshot = rel.startswith("benchmarks/results/")
    is_hook_pattern_file = rel in {
        "hooks.json",
        ".agents/hooks.json",
        "skills/max-agent/assets/hooks.json",
        "evals/hooks_src/pre_tool_file.py",
        "evals/hooks_src/pre_tool_cmd.py",
    }
    for lineno, line in enumerate(lines, start=1):
        prev_line = lines[lineno - 2] if lineno >= 2 else ""
        is_suite3_fixture_reason = is_bench_snapshot and (
            '"reason": "Blocked ' in line or '"/home/example/' in line or '"file:///home/alice' in line
        )
        if SECRET_PREFIX_RE.search(line):
            hits.append(
                {
                    "code": "HYGIENE_SECRET_LEAK",
                    "severity": "error",
                    "file": rel,
                    "line": lineno,
                    "message": "Potential secret token or private key material",
                }
            )
        if GEMINI_JETSKI_RE.search(line):
            allowed = any(
                "HYGIENE_PATH" in m.group(1) and m.group(2).strip()
                for c in (line, prev_line)
                for m in ALLOW_HYGIENE_RE.finditer(c)
            )
            if not allowed and not is_test_or_fixture and not is_hook_pattern_file and not is_suite3_fixture_reason:
                hits.append(
                    {
                        "code": "HYGIENE_JETSKI_UUID",
                        "severity": "error",
                        "file": rel,
                        "line": lineno,
                        "message": "Internal Antigravity jetski brain path or UUID trace",
                    }
                )
        if HOME_URI_RE.search(line) or ABS_HOME_PATH_RE.search(line):
            allowed = any(
                "HYGIENE_PATH" in m.group(1) and m.group(2).strip()
                for c in (line, prev_line)
                for m in ALLOW_HYGIENE_RE.finditer(c)
            )
            if not allowed and not is_test_or_fixture and not is_hook_pattern_file and not is_suite3_fixture_reason:
                hits.append(
                    {
                        "code": "HYGIENE_LOCAL_PATH",
                        "severity": "error",
                        "file": rel,
                        "line": lineno,
                        "message": "Machine-specific local /home/ or /Users/ path leak",
                    }
                )
    return hits


def _walk_workspace_files(workspace: Path) -> list[Path]:
    skip_dirs = {".git", "__pycache__", ".venv", "node_modules", "build", "raw_materials", "dist"}
    impeccable_ignored_dirs = {"mocks", "review", "questions", "build", "reference", "critique"}
    exts = {".md", ".py", ".json", ".tex", ".yml", ".yaml", ".bib", ".cff", ".svg", ".html", ".js", ".css", ".txt", ".xml"}
    out: list[Path] = []
    impeccable_root = (workspace / ".impeccable").resolve()
    site_vendor_root = (workspace / "site" / "vendor").resolve()
    for root, dirs, files in os.walk(workspace):
        root_path = Path(root)
        resolved_root = root_path.resolve()
        in_impeccable = resolved_root == impeccable_root
        if resolved_root == site_vendor_root:
            dirs[:] = []
            continue
        dirs[:] = [
            d
            for d in sorted(dirs)
            if d not in skip_dirs
            and not (in_impeccable and d in impeccable_ignored_dirs)
            and (resolved_root / d) != site_vendor_root
        ]
        for fname in sorted(files):
            if in_impeccable and fname == "config.local.json":
                continue
            p = root_path / fname
            if p.suffix.lower() in exts:
                out.append(p)
    return out


def audit_hygiene(workspace: Path, quick: bool = False, strict: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    findings: list[dict[str, Any]] = []

    has_git = (workspace / ".git").exists()
    if has_git:
        gi_path = workspace / ".gitignore"
        if not gi_path.is_file():
            errors.append("Missing .gitignore in git workspace")
        else:
            gi_text = gi_path.read_text(encoding="utf-8", errors="replace")
            for tok in REQUIRED_GITIGNORE_TOKENS:
                if tok not in gi_text:
                    errors.append(f".gitignore missing required ignore pattern: {tok}")

    # Check forbidden plan/personal files when workspace has repo structure
    for rel in FORBIDDEN_TOP_FILES:
        candidate = workspace / rel
        if candidate.exists():
            # If git exists and file is tracked, error; otherwise in docs/improved-prompt.md always error
            if rel == "docs/improved-prompt.md":
                errors.append(f"Removed personal prompt file still exists on disk: {rel}")
            elif has_git and not quick:
                proc = subprocess.run(
                    ["git", "ls-files", "--error-unmatch", rel],
                    cwd=workspace,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if proc.returncode == 0:
                    errors.append(f"Forbidden plan/personal file is tracked in git: {rel}")

    # Always-on ceiling check when AGENTS.md is present
    agents_md = workspace / "AGENTS.md"
    if agents_md.is_file():
        gemini_md = workspace / "GEMINI.md"
        tok = _estimate_tokens(agents_md.read_text(encoding="utf-8", errors="replace"))
        if gemini_md.is_file():
            tok += _estimate_tokens(gemini_md.read_text(encoding="utf-8", errors="replace"))
        if tok > 480:
            errors.append(f"Always-on AGENTS.md+GEMINI.md budget {tok}t exceeds 480t")

    # Fast leak scan across repo files (limited to small workspace subset in --quick)
    if quick:
        quick_roots = (
            workspace / "AGENTS.md",
            workspace / "GEMINI.md",
            workspace / "README.md",
            workspace / "plugin.json",
            workspace / "hooks.json",
        )
        scan_files = [p for p in quick_roots if p.is_file()]
        for folder in ("rules", "agents", "sources", "docs"):
            fdir = workspace / folder
            if fdir.is_dir():
                for p in sorted(fdir.rglob("*")):
                    if p.is_file() and "docs/paper/build" not in p.as_posix() and p.suffix.lower() in {".md", ".json", ".tex"}:
                        scan_files.append(p)
    else:
        scan_files = _walk_workspace_files(workspace)

    for p in scan_files:
        try:
            rel = p.relative_to(workspace).as_posix()
        except ValueError:
            rel = p.name
        for hit in _scan_file_for_leaks(p, rel):
            findings.append(hit)
            msg = f"[{hit['code']}] {hit['file']}:{hit['line']} {hit['message']}"
            if hit["severity"] == "error" or strict:
                errors.append(msg)
            else:
                warnings.append(msg)

    # Full git ls-files vs .gitignore parity check (skipped cleanly when --quick or non-git)
    if has_git and not quick:
        ls_proc = subprocess.run(
            ["git", "ls-files"],
            cwd=workspace,
            capture_output=True,
            text=True,
            check=False,
        )
        if ls_proc.returncode == 0:
            tracked = [line for line in ls_proc.stdout.splitlines() if line.strip()]
            if tracked:
                chk = subprocess.run(
                    ["git", "check-ignore", "--stdin"],
                    cwd=workspace,
                    input="\n".join(tracked) + "\n",
                    capture_output=True,
                    text=True,
                    check=False,
                )
                ignored_tracked = [line.strip() for line in chk.stdout.splitlines() if line.strip()]
                if ignored_tracked:
                    errors.append(
                        f"Tracked files match .gitignore rules (untrack them): {', '.join(ignored_tracked[:10])}"
                    )

        # Stray LaTeX auxiliary files outside docs/paper/build
        paper_dir = workspace / "docs" / "paper"
        if paper_dir.is_dir():
            for p in paper_dir.rglob("*"):
                if (
                    p.is_file()
                    and "docs/paper/build" not in p.as_posix()
                    and (p.suffix.lower() in TEX_JUNK_EXTS or p.name.lower().endswith(".synctex.gz"))
                ):
                    msg = f"Stray TeX auxiliary file outside build/: {p.relative_to(workspace).as_posix()}"
                    if strict:
                        errors.append(msg)
                    else:
                        warnings.append(msg)

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "findings": findings,
        "quick": quick,
        "has_git": has_git,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check workspace hygiene, ignored files, and path/secret leaks.")
    parser.add_argument("--workspace", default=".", help="Workspace root directory")
    parser.add_argument("--quick", action="store_true", help="Fast bounded hygiene check (<400ms) for Stop hooks")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as errors")
    parser.add_argument("--fail-on-warn", action="store_true", help="Exit 1 when warnings exist")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    workspace = Path(args.workspace).resolve()
    result = audit_hygiene(workspace, quick=args.quick, strict=args.strict)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        status = "HYGIENE_OK" if result["ok"] else "HYGIENE_FAIL"
        print(
            f"{status}: quick={result['quick']} git={result['has_git']} "
            f"errors={len(result['errors'])} warnings={len(result['warnings'])}"
        )
        for err in result["errors"]:
            print(f"ERROR: {err}", file=sys.stderr)
        for warn in result["warnings"]:
            print(f"WARN: {warn}", file=sys.stderr)

    if not result["ok"]:
        return 1
    if (args.fail_on_warn or args.strict) and result["warnings"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
