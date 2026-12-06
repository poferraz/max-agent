#!/usr/bin/env python3
"""Anti-slop and writing hygiene auditor (Python 3.12 stdlib only)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ALLOW_COMMENT_RE = re.compile(
    r"(?:<!--|#|%)\s*eval:allow\s+([A-Z0-9_]+)\s+reason=\"([^\"]+)\""
)


def load_rules(rules_path: Path) -> list[dict[str, Any]]:
    data = json.loads(rules_path.read_text(encoding="utf-8"))
    rules = data.get("rules", [])
    compiled: list[dict[str, Any]] = []
    for r in rules:
        compiled.append(
            {
                "id": r["id"],
                "severity": r.get("severity", "warn"),
                "description": r.get("description", ""),
                "regex": re.compile(r["pattern"], re.IGNORECASE),
            }
        )
    return compiled


def _line_allowed(rule_id: str, line: str, prev_line: str) -> bool:
    for candidate in (line, prev_line):
        for match in ALLOW_COMMENT_RE.finditer(candidate):
            if match.group(1) == rule_id and match.group(2).strip():
                return True
    return False


def _iter_target_files(workspace: Path) -> list[Path]:
    files: list[Path] = []
    for rel in (
        "README.md",
        "SOURCES.md",
        "AGENTS.md",
        "CONTEXT.md",
        "PRODUCT.md",
        "DESIGN.md",
        "CHANGELOG.md",
        "site/llms.txt",
    ):
        p = workspace / rel
        if p.is_file():
            files.append(p)
    for folder in ("docs", "skills", "rules", "agents"):
        root = workspace / folder
        if not root.is_dir():
            continue
        for ext in ("*.md", "*.tex"):
            for p in sorted(root.rglob(ext)):
                if "docs/paper/build" in p.as_posix():
                    continue
                files.append(p)
    seen: set[Path] = set()
    result: list[Path] = []
    for p in files:
        rp = p.resolve()
        if rp not in seen:
            seen.add(rp)
            result.append(p)
    return result


def scan_text(
    text: str,
    rel_name: str,
    rules: list[dict[str, Any]],
    is_tex: bool = False,
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    lines = text.splitlines()
    in_fence = False
    in_tex_verbatim = False

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not is_tex and stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if is_tex:
            if re.search(r"\\begin\{(?:verbatim|lstlisting|minted)\}", line):
                in_tex_verbatim = True
                continue
            if re.search(r"\\end\{(?:verbatim|lstlisting|minted)\}", line):
                in_tex_verbatim = False
                continue
            if stripped.startswith("%"):
                continue
        if in_fence or in_tex_verbatim:
            continue

        # Also ignore malformed eval:allow with empty reason
        prev_line = lines[lineno - 2] if lineno >= 2 else ""
        line_no_code = re.sub(r"`[^`]*`", "", line)
        if "eval:allow" in line_no_code and not ALLOW_COMMENT_RE.search(line_no_code):
            findings.append(
                {
                    "rule_id": "SLOP_BAD_ALLOW_SYNTAX",
                    "severity": "error",
                    "file": rel_name,
                    "line": lineno,
                    "match": line.strip()[:120],
                    "message": "eval:allow comment must include non-empty reason=\"...\"",
                }
            )

        for rule in rules:
            m = rule["regex"].search(line)
            if not m:
                continue
            if _line_allowed(rule["id"], line, prev_line):
                continue
            findings.append(
                {
                    "rule_id": rule["id"],
                    "severity": rule["severity"],
                    "file": rel_name,
                    "line": lineno,
                    "match": m.group(0),
                    "message": rule["description"],
                }
            )
    return findings


def audit_prose(
    workspace: Path,
    rules_path: Path | None = None,
    strict: bool = False,
) -> dict[str, Any]:
    rpath = rules_path or (workspace / "evals" / "rules" / "slop_patterns.json")
    if not rpath.is_file():
        return {"ok": False, "errors": [f"Missing rules file: {rpath}"], "warnings": [], "findings": []}

    rules = load_rules(rpath)
    all_findings: list[dict[str, Any]] = []
    for path in _iter_target_files(workspace):
        rel = path.relative_to(workspace).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        all_findings.extend(scan_text(text, rel, rules, is_tex=(path.suffix == ".tex")))

    errors: list[str] = []
    warnings: list[str] = []
    for f in all_findings:
        msg = f"[{f['rule_id']}] {f['file']}:{f['line']} matched '{f['match']}'"
        if strict or f["severity"] == "error" or f["rule_id"] == "SLOP_BAD_ALLOW_SYNTAX":
            errors.append(msg)
        else:
            warnings.append(msg)

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "findings": all_findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan repository prose for AI slop and hype claims.")
    parser.add_argument("--workspace", default=".", help="Workspace root")
    parser.add_argument("--rules", default=None, help="Optional path to slop_patterns.json")
    parser.add_argument("--strict", action="store_true", help="Escalate all prose findings to errors")
    parser.add_argument("--fail-on-warn", action="store_true", help="Fail if warnings are emitted")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    workspace = Path(args.workspace).resolve()
    rpath = Path(args.rules).resolve() if args.rules else None
    result = audit_prose(workspace, rules_path=rpath, strict=args.strict)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        status = "PROSE_OK" if result["ok"] else "PROSE_FAIL"
        print(
            f"{status}: errors={len(result['errors'])} warnings={len(result['warnings'])} "
            f"total_findings={len(result['findings'])}"
        )
        for err in result["errors"]:
            print(f"ERROR: {err}", file=sys.stderr)
        for warn in result["warnings"]:
            print(f"WARN: {warn}", file=sys.stderr)

    if not result["ok"]:
        return 1
    if args.fail_on_warn and result["warnings"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
