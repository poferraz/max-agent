"""Safe, dry-run-by-default autofixer for agy_max_audit (Python 3.12 stdlib only).

Handles three deterministic, low-risk fix categories without mutating always-on
prefix files (AGENTS.md / GEMINI.md):
  1. quiet-runners  -- add quiet test runner flags in package.json, Makefile,
                       .github/workflows/*.{yml,yaml}, pyproject.toml, pytest.ini
  2. rules-trigger  -- convert bloated `trigger: always_on` rules (>500t) to
                       `trigger: model_decision`
  3. hooks-parity   -- restore byte-identical 3-way hooks.json parity
"""

from __future__ import annotations

import difflib
import importlib.util
import json
import re
import tomllib
from pathlib import Path
from typing import Any

from .common import ALWAYS_ON_SINGLE_LIMIT, estimate_tokens, parse_frontmatter, safe_read_text
from .prompt_output import _check_noisy_command_line

AUTOFIX_CATEGORIES = ("quiet-runners", "rules-trigger", "hooks-parity")


def _unified_diff(rel_path: str, old_text: str, new_text: str) -> str:
    return "".join(
        difflib.unified_diff(
            old_text.splitlines(keepends=True),
            new_text.splitlines(keepends=True),
            fromfile=f"a/{rel_path}",
            tofile=f"b/{rel_path}",
        )
    )


def rewrite_noisy_command(command: str) -> str:
    """Apply targeted quiet-flag rewrites to a single command or shell line."""
    if not _check_noisy_command_line(command):
        return command

    updated = command

    # vitest
    if re.search(r"\bvitest\b", updated) and not re.search(r"--reporter(?:=|\s+)(?:dot|basic)\b|--silent\b", updated):
        if re.search(r"\bvitest\s+run\b", updated):
            updated = re.sub(r"\b(vitest\s+run)\b", r"\1 --reporter=dot", updated)
        else:
            updated = re.sub(r"\bvitest\b", "vitest run --reporter=dot", updated)

    # jest
    if re.search(r"\bjest\b", updated) and not re.search(r"--silent\b|--reporters(?:=|\s+)", updated):
        updated = re.sub(r"\bjest\b", "jest --silent", updated)

    # pytest / python -m pytest
    if re.search(r"(?:\bpytest\b|python3?\s+-m\s+pytest\b)", updated):
        updated = re.sub(r"\s+(?:-v{1,3}|--verbose)(?=$|\s|[`\"'),.;&|])", "", updated)
        has_q = bool(re.search(r"(?:^|[\s`\"'(=|;&,])(?:-q+|--quiet)(?=$|\s|[`\"'),.;&|])", updated))
        has_tb = bool(re.search(r"--tb=(?:short|line|no)\b", updated))
        if not (has_q or has_tb):
            updated = re.sub(r"\bpytest\b", "pytest -q --tb=short", updated)

    # go test -v
    if re.search(r"\bgo\s+test\b", updated) and re.search(r"(?:^|[\s`\"'(=|;&])(?:-v)(?=$|\s|[`\"'),.;&|])", updated):
        updated = re.sub(r"\s+-v(?=$|\s|[`\"'),.;&|])", "", updated)

    # cargo test
    if re.search(r"\bcargo\s+test\b", updated) and not re.search(
        r"(?:^|[\s`\"'(=|;&])(?:-q|--quiet)(?=$|\s|[`\"'),.;&|])", updated
    ):
        updated = re.sub(r"\b(cargo\s+test)\b", r"\1 -q", updated)

    # playwright test
    if re.search(r"\bplaywright\s+test\b", updated) and not re.search(
        r"--reporter(?:=|\s+)(?:dot|line|null|json)\b|--quiet\b", updated
    ):
        updated = re.sub(r"\b(playwright\s+test)\b", r"\1 --reporter=dot", updated)

    # mvn test
    if re.search(r"\bmvn\b[^\n]*\btest\b", updated) and not re.search(
        r"(?:^|[\s`\"'(=|;&])(?:-q|--quiet)(?=$|\s|[`\"'),.;&|])", updated
    ):
        updated = re.sub(r"\bmvn\b", "mvn -q", updated)

    # gradle / ./gradlew test
    if re.search(r"(?:\./)?\bgradlew?\b[^\n]*\btest\b", updated) and not re.search(
        r"(?:^|[\s`\"'(=|;&])(?:-q|--quiet|--console=plain)(?=$|\s|[`\"'),.;&|])", updated
    ):
        updated = re.sub(r"((?:\./)?\bgradlew?\b)", r"\1 -q", updated)

    # unittest -v / --verbose
    if re.search(r"\bunittest\b", updated) and re.search(
        r"(?:^|[\s`\"'(=|;&])(?:-v{1,3}|--verbose)(?=$|\s|[`\"'),.;&|])", updated
    ):
        updated = re.sub(r"\s+(?:-v{1,3}|--verbose)(?=$|\s|[`\"'),.;&|])", "", updated)

    # Only accept rewrite if it reduces or eliminates noisy command findings
    if len(_check_noisy_command_line(updated)) < len(_check_noisy_command_line(command)):
        return updated
    return command


def _plan_package_json_fix(path: Path) -> tuple[str, str] | None:
    raw = safe_read_text(path)
    try:
        pkg = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(pkg, dict) or not isinstance(pkg.get("scripts"), dict):
        return None

    changed_keys: list[str] = []
    scripts = dict(pkg["scripts"])
    for key, val in list(scripts.items()):
        if not isinstance(val, str):
            continue
        rewritten = rewrite_noisy_command(val)
        if rewritten != val:
            scripts[key] = rewritten
            changed_keys.append(key)

    if not changed_keys:
        return None
    pkg_new = dict(pkg)
    pkg_new["scripts"] = scripts
    new_text = json.dumps(pkg_new, indent=2) + "\n"
    return new_text, f"Added quiet runner flags to package.json script(s): {', '.join(changed_keys)}"


def _plan_makefile_fix(path: Path) -> tuple[str, str] | None:
    raw = safe_read_text(path)
    lines = raw.splitlines(keepends=True)
    changed = 0
    out_lines: list[str] = []

    for ln in lines:
        eol = "\r\n" if ln.endswith("\r\n") else ("\n" if ln.endswith("\n") else "")
        body = ln[:-len(eol)] if eol else ln
        stripped = body.lstrip(" \t")
        indent = body[: len(body) - len(stripped)]
        if not stripped or stripped.startswith("#"):
            out_lines.append(ln)
            continue
        # Only rewrite recipe lines (tab-indented) or variable test assignments
        if indent.startswith("\t") or re.match(r"^[A-Za-z0-9_]+\s*[:+?]?=", stripped):
            rewritten = rewrite_noisy_command(stripped)
            if rewritten != stripped:
                out_lines.append(indent + rewritten + eol)
                changed += 1
                continue
        out_lines.append(ln)

    if not changed:
        return None
    return "".join(out_lines), f"Added quiet runner flags on {changed} Makefile line(s)"


def _plan_workflow_fix(path: Path) -> tuple[str, str] | None:
    raw = safe_read_text(path)
    lines = raw.splitlines(keepends=True)
    out_lines: list[str] = []
    changed = 0
    i = 0
    n = len(lines)

    while i < n:
        ln = lines[i]
        eol = "\r\n" if ln.endswith("\r\n") else ("\n" if ln.endswith("\n") else "")
        body = ln[:-len(eol)] if eol else ln
        m_run = re.match(r"^(\s*(?:-\s*)?run\s*:\s*)(.*)$", body)
        if not m_run:
            out_lines.append(ln)
            i += 1
            continue

        prefix, rest = m_run.group(1), m_run.group(2)
        stripped_rest = rest.strip()
        base_indent = len(body) - len(body.lstrip(" "))
        if re.match(r"^[|>][+-]?\d*(?:\s+#.*)?$", stripped_rest):
            out_lines.append(ln)
            i += 1
            block_indent: int | None = None
            while i < n:
                sub_ln = lines[i]
                sub_eol = "\r\n" if sub_ln.endswith("\r\n") else ("\n" if sub_ln.endswith("\n") else "")
                sub_body = sub_ln[:-len(sub_eol)] if sub_eol else sub_ln
                if not sub_body.strip():
                    out_lines.append(sub_ln)
                    i += 1
                    continue
                cur_indent = len(sub_body) - len(sub_body.lstrip(" "))
                if block_indent is None:
                    if cur_indent <= base_indent:
                        break
                    block_indent = cur_indent
                elif cur_indent < block_indent:
                    break
                cmd_indent = sub_body[:cur_indent]
                cmd_text = sub_body[cur_indent:]
                if cmd_text.startswith("#"):
                    out_lines.append(sub_ln)
                else:
                    rewritten = rewrite_noisy_command(cmd_text)
                    if rewritten != cmd_text:
                        changed += 1
                        out_lines.append(cmd_indent + rewritten + sub_eol)
                    else:
                        out_lines.append(sub_ln)
                i += 1
            continue

        # Single-line run: command
        quote = ""
        inner = stripped_rest
        if len(inner) >= 2 and inner[0] == inner[-1] and inner[0] in ("'", '"'):
            quote = inner[0]
            inner = inner[1:-1]
        rewritten = rewrite_noisy_command(inner)
        if rewritten != inner:
            changed += 1
            out_lines.append(f"{prefix}{quote}{rewritten}{quote}{eol}")
        else:
            out_lines.append(ln)
        i += 1

    if not changed:
        return None
    return "".join(out_lines), f"Added quiet runner flags on {changed} workflow run line(s)"


def _plan_pyproject_fix(path: Path) -> tuple[str, str] | None:
    raw = safe_read_text(path)
    try:
        toml_data = tomllib.loads(raw)
    except tomllib.TOMLDecodeError:
        return None
    tool_cfg = toml_data.get("tool") if isinstance(toml_data, dict) else None
    if not (
        isinstance(tool_cfg, dict)
        and isinstance(tool_cfg.get("pytest"), dict)
        and isinstance(tool_cfg["pytest"].get("ini_options"), dict)
    ):
        return None

    pytest_opts = tool_cfg["pytest"]["ini_options"]
    addopts_val = pytest_opts.get("addopts", "")
    addopts_str = " ".join(str(x) for x in addopts_val) if isinstance(addopts_val, list) else str(addopts_val)
    has_q = bool(re.search(r"(?:^|\s)(?:-q+|--quiet)(?:\s|$)", addopts_str))
    has_tb = bool(re.search(r"--tb=(?:short|line|no)\b", addopts_str))
    has_v = bool(re.search(r"(?:^|\s)(?:-v{1,3}|--verbose)(?:\s|$)", addopts_str))
    if not has_v and (has_q or has_tb):
        return None

    lines = raw.splitlines(keepends=True)
    header_idx: int | None = None
    section_end = len(lines)
    for idx, ln in enumerate(lines):
        s = ln.strip()
        if header_idx is None:
            if s == "[tool.pytest.ini_options]":
                header_idx = idx
        elif s.startswith("["):
            section_end = idx
            break
    if header_idx is None:
        return None

    addopts_idx: int | None = None
    for idx in range(header_idx + 1, section_end):
        if re.match(r"^\s*addopts\s*=", lines[idx]):
            addopts_idx = idx
            break

    new_lines = list(lines)
    if addopts_idx is not None:
        eol = "\r\n" if new_lines[addopts_idx].endswith("\r\n") else "\n"
        indent = new_lines[addopts_idx][: len(new_lines[addopts_idx]) - len(new_lines[addopts_idx].lstrip(" "))]
        new_lines[addopts_idx] = f'{indent}addopts = "-q --tb=short"{eol}'
    else:
        eol = "\r\n" if new_lines[header_idx].endswith("\r\n") else "\n"
        if not new_lines[header_idx].endswith(("\n", "\r\n")):
            new_lines[header_idx] += eol
        new_lines.insert(header_idx + 1, f'addopts = "-q --tb=short"{eol}')

    new_text = "".join(new_lines)
    try:
        tomllib.loads(new_text)
    except tomllib.TOMLDecodeError:
        return None
    if new_text == raw:
        return None
    return new_text, 'Set quiet pytest addopts = "-q --tb=short" under [tool.pytest.ini_options]'


def _plan_pytest_ini_fix(path: Path) -> tuple[str, str] | None:
    raw = safe_read_text(path)
    lines = raw.splitlines(keepends=True)
    header_idx: int | None = None
    section_end = len(lines)
    for idx, ln in enumerate(lines):
        s = ln.strip()
        if header_idx is None:
            if s.lower() == "[pytest]":
                header_idx = idx
        elif s.startswith("["):
            section_end = idx
            break
    if header_idx is None:
        return None

    addopts_idx: int | None = None
    for idx in range(header_idx + 1, section_end):
        stripped = lines[idx].strip()
        if re.match(r"^addopts\s*=", stripped, re.IGNORECASE):
            val = stripped.split("=", 1)[1].strip()
            has_q = bool(re.search(r"(?:^|\s)(?:-q+|--quiet)(?:\s|$)", val))
            has_tb = bool(re.search(r"--tb=(?:short|line|no)\b", val))
            has_v = bool(re.search(r"(?:^|\s)(?:-v{1,3}|--verbose)(?:\s|$)", val))
            if not has_v and (has_q or has_tb):
                return None
            addopts_idx = idx
            break

    new_lines = list(lines)
    if addopts_idx is not None:
        eol = "\r\n" if new_lines[addopts_idx].endswith("\r\n") else "\n"
        new_lines[addopts_idx] = f"addopts = -q --tb=short{eol}"
    else:
        eol = "\r\n" if new_lines[header_idx].endswith("\r\n") else "\n"
        if not new_lines[header_idx].endswith(("\n", "\r\n")):
            new_lines[header_idx] += eol
        new_lines.insert(header_idx + 1, f"addopts = -q --tb=short{eol}")

    new_text = "".join(new_lines)
    if new_text == raw:
        return None
    return new_text, "Set quiet pytest addopts = -q --tb=short under [pytest]"


def _plan_quiet_runner_fixes(workspace: Path) -> list[dict[str, Any]]:
    planned: list[dict[str, Any]] = []
    fixed_targets: list[tuple[Path, Any]] = [
        (workspace / "package.json", _plan_package_json_fix),
        (workspace / "Makefile", _plan_makefile_fix),
        (workspace / "pyproject.toml", _plan_pyproject_fix),
        (workspace / "pytest.ini", _plan_pytest_ini_fix),
    ]
    wf_dir = workspace / ".github" / "workflows"
    if wf_dir.is_dir():
        for wf in sorted({*wf_dir.glob("*.yml"), *wf_dir.glob("*.yaml")}):
            fixed_targets.append((wf, _plan_workflow_fix))

    for path, planner in fixed_targets:
        if not path.is_file():
            continue
        res = planner(path)
        if res is None:
            continue
        new_text, summary = res
        old_text = safe_read_text(path)
        rel = path.relative_to(workspace).as_posix()
        planned.append(
            {
                "file": rel,
                "abs_path": path,
                "category": "quiet-runners",
                "rule_ids": ["NOISY_COMMAND_OUTPUT"],
                "summary": summary,
                "old_text": old_text,
                "new_text": new_text,
                "diff": _unified_diff(rel, old_text, new_text),
            }
        )
    return planned


def _plan_rules_trigger_fixes(workspace: Path) -> list[dict[str, Any]]:
    planned: list[dict[str, Any]] = []
    rule_dirs = [workspace / ".agents" / "rules"]
    if (workspace / "plugin.json").is_file():
        rule_dirs.append(workspace / "rules")

    seen: set[Path] = set()
    for rdir in rule_dirs:
        if not rdir.is_dir():
            continue
        for rule_md in sorted(rdir.glob("*.md")):
            if rule_md.name in ("CONTEXT.md", "_index.md"):
                continue
            rp = rule_md.resolve()
            if rp in seen:
                continue
            seen.add(rp)
            raw = safe_read_text(rule_md)
            fm, _body, has_fm = parse_frontmatter(raw)
            if not has_fm:
                continue
            trigger = str(fm.get("trigger", "")).strip().lower()
            if trigger != "always_on" or estimate_tokens(raw) <= ALWAYS_ON_SINGLE_LIMIT:
                continue

            m_fm = re.match(r"^(---\r?\n)(.*?)(\r?\n---\r?\n?)", raw, re.DOTALL)
            if not m_fm:
                continue
            fm_body = m_fm.group(2)
            new_fm_body, count = re.subn(
                r"^(\s*trigger\s*:\s*)(?:[\"']?always_on[\"']?)(\s*(?:#.*)?)$",
                r"\g<1>model_decision\g<2>",
                fm_body,
                count=1,
                flags=re.MULTILINE | re.IGNORECASE,
            )
            if count == 0 or new_fm_body == fm_body:
                continue
            new_text = m_fm.group(1) + new_fm_body + m_fm.group(3) + raw[m_fm.end() :]
            rel = rule_md.relative_to(workspace).as_posix()
            planned.append(
                {
                    "file": rel,
                    "abs_path": rule_md,
                    "category": "rules-trigger",
                    "rule_ids": ["ALWAYS_ON_FILE_BLOAT"],
                    "summary": f"Converted bloated always_on rule `{rule_md.name}` to `trigger: model_decision`",
                    "old_text": raw,
                    "new_text": new_text,
                    "diff": _unified_diff(rel, raw, new_text),
                }
            )
    return planned


def _canonical_hooks_text(workspace: Path) -> str | None:
    hooks_sync_path = workspace / "evals" / "checks" / "hooks_sync.py"
    hooks_src_dir = workspace / "evals" / "hooks_src"
    if hooks_sync_path.is_file() and hooks_src_dir.is_dir():
        try:
            spec = importlib.util.spec_from_file_location("hooks_sync_autofix", str(hooks_sync_path))
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return json.dumps(mod.build_hooks_dict(hooks_src_dir), indent=2) + "\n"
        except Exception:
            pass

    for cand in (
        workspace / "skills" / "max-agent" / "assets" / "hooks.json",
        workspace / "hooks.json",
        workspace / ".agents" / "hooks.json",
    ):
        if cand.is_file():
            text = safe_read_text(cand)
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                return text
    return None


def _plan_hooks_parity_fixes(workspace: Path) -> list[dict[str, Any]]:
    candidates = [
        workspace / "hooks.json",
        workspace / ".agents" / "hooks.json",
        workspace / "skills" / "max-agent" / "assets" / "hooks.json",
    ]
    existing = [p for p in candidates if p.is_file()]
    if not existing:
        return []

    is_plugin_repo = (workspace / "plugin.json").is_file() and (workspace / "skills" / "max-agent" / "SKILL.md").is_file()
    if not is_plugin_repo and len(existing) < 2:
        return []

    canonical = _canonical_hooks_text(workspace)
    if canonical is None:
        return []

    targets = candidates if is_plugin_repo else existing
    planned: list[dict[str, Any]] = []
    for path in targets:
        old_text = safe_read_text(path) if path.is_file() else ""
        if path.is_file() and old_text == canonical:
            continue
        rel = path.relative_to(workspace).as_posix()
        verb = "Restored missing" if not path.is_file() else "Synchronized drifted"
        planned.append(
            {
                "file": rel,
                "abs_path": path,
                "category": "hooks-parity",
                "rule_ids": ["HOOKS_PARITY_DRIFT"],
                "summary": f"{verb} `{rel}` to canonical byte-identical hooks.json",
                "old_text": old_text,
                "new_text": canonical,
                "diff": _unified_diff(rel, old_text, canonical),
            }
        )
    return planned


def run_autofix(
    workspace: Path,
    *,
    apply: bool = False,
    categories: list[str] | None = None,
) -> dict[str, Any]:
    """Plan (or apply) safe autofixes and return structured results with unified diffs."""
    selected = list(AUTOFIX_CATEGORIES) if not categories else [c for c in categories if c in AUTOFIX_CATEGORIES]
    planned: list[dict[str, Any]] = []
    if "quiet-runners" in selected:
        planned.extend(_plan_quiet_runner_fixes(workspace))
    if "rules-trigger" in selected:
        planned.extend(_plan_rules_trigger_fixes(workspace))
    if "hooks-parity" in selected:
        planned.extend(_plan_hooks_parity_fixes(workspace))

    changes: list[dict[str, Any]] = []
    for item in planned:
        if apply:
            target: Path = item["abs_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(item["new_text"], encoding="utf-8", newline="\n")
        changes.append(
            {
                "file": item["file"],
                "category": item["category"],
                "rule_ids": item["rule_ids"],
                "summary": item["summary"],
                "applied": apply,
                "diff": item["diff"],
            }
        )

    return {
        "tool": "agy_max_audit",
        "command": "fix",
        "workspace": str(workspace),
        "dry_run": not apply,
        "applied": apply,
        "categories": selected,
        "changes_count": len(changes),
        "changes": changes,
        "ok": True,
    }


def format_autofix_report(result: dict[str, Any]) -> str:
    mode = "APPLIED" if result["applied"] else "DRY-RUN"
    lines = [
        f"agy_max_audit [fix:{mode}] | workspace={result['workspace']} | changes={result['changes_count']}"
    ]
    if not result["changes"]:
        lines.append("NO_CHANGES: workspace already clean for selected autofix categories.")
        return "\n".join(lines)

    for idx, ch in enumerate(result["changes"], start=1):
        lines.append(f"  {idx}. [{ch['category']}] {ch['file']} — {ch['summary']}")
        if ch.get("diff"):
            lines.append(ch["diff"].rstrip("\n"))
    if result["dry_run"]:
        lines.append("Re-run with `--apply` to write the changes above.")
    return "\n".join(lines)
