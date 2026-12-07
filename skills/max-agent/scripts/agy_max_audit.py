#!/usr/bin/env python3
"""Antigravity (`agy`) context-hygiene, noisy-output, routing, safety, and transcript auditor.

Zero-dependency Python 3.12 CLI adapting Lydia Hallie's token & KV-cache
optimization framework plus Burnrate routing fences and Reversibility safety
gates to Google Antigravity (`AGENTS.md`, `GEMINI.md`, `.agents/rules/*.md`,
`rules/*.md`, `agents/*.md`, `hooks.json`, `plugin.json`, Skills, `/mcp`, and
`transcript.jsonl`).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from _audit.common import (  # noqa: E402, F401
    ALWAYS_ON_COMBINED_LIMIT,
    ALWAYS_ON_SINGLE_LIMIT,
    ANTIGRAVITY_FILE_BYTE_CAP,
    CLI_REPLACEABLE_MCPS,
    ENDLESS_SESSION_TURN_LIMIT,
    EXIT_CODE_2_RE,
    HIGH_DEPTH_SWAP_CONTEXT_LIMIT,
    HOOK_EVENT_NAMES,
    LARGE_TOOL_OUTPUT_CHAR_LIMIT,
    LARGE_TOOL_OUTPUT_TOKEN_LIMIT,
    MCP_HIGH_SERVER_COUNT,
    ORCHESTRATOR_MIN_BURST_TURNS,
    PING_PONG_MAX_TURNS_BETWEEN_SWAPS,
    ROUTE_MIN_EDIT_CMD_STEPS,
    ROUTE_SWARM_MIN_WORKERS,
    ROUTE_TELEPHONE_CHAR_LIMIT,
    ROUTE_TELEPHONE_MIN_COUNT,
    RULES_COMBINED_TOKEN_LIMIT,
    SHOUTING_PATTERNS,
    SITUATIONAL_PATTERNS,
    SKILL_BODY_LIMIT,
    SKILL_DESC_COMBINED_LIMIT,
    Finding,
    _discover_agents,
    _get_session_fence_patterns,
    _is_heavy_reasoning_prompt,
    _load_session_fence_module,
    _normalize_str_list,
    _strip_yaml_inline_comment,
    _strip_yaml_quotes,
    estimate_tokens,
    filter_suppressed_findings,
    load_audit_ignore,
    parse_frontmatter,
    safe_read_text,
)
from _audit.prompt_output import (  # noqa: E402, F401
    _check_noisy_command_line,
    _extract_workflow_run_blocks,
    run_output_audit,
    run_prompt_audit,
)
from _audit.safety_impact import (  # noqa: E402, F401
    _missing_reversibility_gates,
    _stop_hook_is_uncapped,
    compute_impact_estimate,
    run_safety_audit,
    verify_hooks_behavior,
)
from _audit.session_route import (  # noqa: E402, F401
    compute_cost_trend,
    format_cost_trend_report,
    run_route_audit,
    run_session_autopsy,
    run_session_autopsy_and_route,
)


def _add_common_flags(parser: argparse.ArgumentParser, use_suppress: bool) -> None:
    def _d(val: Any) -> Any:
        return argparse.SUPPRESS if use_suppress else val

    parser.add_argument(
        "--workspace",
        default=_d("."),
        help="Workspace root directory to audit (default: .)",
    )
    parser.add_argument(
        "--gemini-home",
        default=_d("~/.gemini"),
        help="Global Gemini/Antigravity config directory (default: ~/.gemini)",
    )
    parser.add_argument(
        "--isolated",
        action="store_true",
        default=_d(False),
        help="Use an empty temporary directory as --gemini-home so host globals never leak",
    )
    parser.add_argument(
        "--transcripts",
        default=_d(None),
        help="Transcripts root directory or single transcript.jsonl file (default: <gemini-home>/jetski/brain, plus antigravity*/brain if present)",
    )
    parser.add_argument(
        "--transcript",
        default=_d(None),
        help="Single transcript.jsonl file to audit (errors if the file does not exist)",
    )
    parser.add_argument(
        "--since",
        default=_d(None),
        help="Filter transcripts modified on or after YYYY-MM-DD (UTC)",
    )
    parser.add_argument(
        "--session",
        default=_d(None),
        help="Filter transcripts whose session ID or path contains this substring",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=_d(None),
        help="Limit transcript scans to the N most recently modified matching sessions",
    )
    parser.add_argument(
        "--trend",
        action="store_true",
        default=_d(False),
        help="Aggregate multi-session transcript metrics chronologically by UTC date (E3-model proxy units)",
    )
    parser.add_argument(
        "--prompt",
        default=_d(None),
        help="Optional prompt text for pre-flight route-audit diagnosis",
    )
    parser.add_argument(
        "--model",
        default=_d(None),
        help="Optional active model name for pre-flight route-audit diagnosis",
    )
    parser.add_argument(
        "--verify-hooks-behavior",
        action="store_true",
        default=_d(False),
        help="Execute live subprocess allow/deny probes against active PreToolUse and Stop hooks",
    )
    parser.add_argument(
        "--no-ignore",
        action="store_true",
        default=_d(False),
        help="Ignore workspace .agyauditignore suppression rules",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=_d(False),
        help="Emit machine-readable JSON output",
    )
    parser.add_argument(
        "--sarif",
        action="store_true",
        default=_d(False),
        help="Emit SARIF 2.1.0 JSON for GitHub Code Scanning",
    )
    parser.add_argument(
        "--fail-on-warn",
        action="store_true",
        default=_d(False),
        help="Exit with code 1 if any warnings or errors are found",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agy_max_audit.py",
        description="Audit Google Antigravity (`agy`) cold-start context, noisy test output, routing, safety, and transcripts.",
    )
    _add_common_flags(parser, use_suppress=False)
    parser.add_argument(
        "--fix",
        action="store_true",
        default=False,
        help="Run safe autofixer (dry-run by default; pass --apply to write changes)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Preview autofix/init diffs without modifying files",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        default=False,
        help="Apply safe autofix changes to disk (default is dry-run preview)",
    )
    parser.add_argument(
        "--only",
        default=None,
        help="Comma-separated autofix categories (quiet-runners,rules-trigger,hooks-parity)",
    )
    subparsers = parser.add_subparsers(dest="command", required=False)

    for name, help_text in [
        ("prompt-audit", "Audit always-on GEMINI.md/AGENTS.md, duplicate global files, rules, agents, skills, and MCP weight."),
        ("output-audit", "Audit test/hook/manifest configs for sub-threshold noisy test commands."),
        ("session-autopsy", "Inspect transcript.jsonl sessions for >30-turn bloat, large outputs, and swaps."),
        ("cost-trend", "Aggregate multi-session transcript cache-hit %%, ping-pong swap rate, and E3-model units by UTC date."),
        ("route-audit", "Audit pre-flight model/effort, agents/*.md tiers, and transcript routing/delegation leaks."),
        ("safety-audit", "Audit hooks.json parity, JSON-stdout contracts, Stop caps, reversibility gates, and plugin.json."),
        ("all", "Run prompt-audit, output-audit, session-autopsy, route-audit, and safety-audit (default)."),
    ]:
        sub = subparsers.add_parser(name, help=help_text)
        _add_common_flags(sub, use_suppress=True)

    p_init = subparsers.add_parser(
        "init",
        help="Bootstrap .agents/hooks.json and starter .agyauditignore in a target workspace.",
    )
    _add_common_flags(p_init, use_suppress=True)
    p_init.add_argument("--dry-run", action="store_true", default=argparse.SUPPRESS, help="Preview files that would be created without writing")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing .agents/hooks.json or .agyauditignore")

    p_fix = subparsers.add_parser(
        "fix",
        help="Preview (dry-run default) or apply safe autofixes for quiet runners, bloated always_on rules, and hooks parity.",
    )
    _add_common_flags(p_fix, use_suppress=True)
    p_fix.add_argument("--dry-run", action="store_true", default=argparse.SUPPRESS, help="Preview unified diffs without writing files (default)")
    p_fix.add_argument("--apply", action="store_true", default=argparse.SUPPRESS, help="Write safe autofixes to disk")
    p_fix.add_argument("--only", default=argparse.SUPPRESS, help="Comma-separated autofix categories (quiet-runners,rules-trigger,hooks-parity)")

    return parser


def format_human_report(report: dict[str, Any]) -> str:
    lines: list[str] = []
    summary = report["summary"]
    lines.append(
        f"agy_max_audit [{report['command']}] | workspace={report['workspace']} | "
        f"errors={summary['errors']} warnings={summary['warnings']}"
    )
    lines.append("-" * 72)

    if "prompt_audit" in report and report["prompt_audit"] is not None:
        pa = report["prompt_audit"]
        sk = pa["skills"]
        lines.append(
            f"[prompt-audit] always-on={pa['always_on']['combined_est_tokens']} est. tokens | "
            f"skills={sk.get('unique_count', sk['count'])}/{sk['count']} (desc={sk['total_description_est_tokens']} tokens) | "
            f"active MCPs={pa['mcp']['active_servers_count']}"
        )

    if "output_audit" in report and report["output_audit"] is not None:
        oa = report["output_audit"]
        lines.append(
            f"[output-audit] checked={len(oa['files_checked'])} files | "
            f"noisy_commands={oa['noisy_commands_count']}"
        )

    if "session_autopsy" in report and report["session_autopsy"] is not None:
        sa = report["session_autopsy"]
        lines.append(
            f"[session-autopsy] transcripts_dir={sa['transcripts_dir']} | "
            f"sessions_scanned={sa['sessions_scanned']}"
        )

    if "cost_trend" in report and report["cost_trend"] is not None:
        lines.append(format_cost_trend_report(report["cost_trend"]))

    if "route_audit" in report and report["route_audit"] is not None:
        ra = report["route_audit"]
        lines.append(
            f"[route-audit] agents={ra.get('agents_scanned', 0)} | "
            f"sessions={ra.get('sessions_scanned', 0)} | "
            f"findings={len(ra.get('findings', []))}"
        )
        preflight = ra.get("preflight")
        if isinstance(preflight, dict) and preflight.get("ephemeral_message"):
            lines.append(f"  preflight fence: {preflight['ephemeral_message']}")

    if "safety_audit" in report and report["safety_audit"] is not None:
        sfa = report["safety_audit"]
        lines.append(
            f"[safety-audit] checked={len(sfa.get('files_checked', []))} files | "
            f"findings={len(sfa.get('findings', []))}"
        )

    imp = report.get("impact_estimate")
    if imp and (summary["errors"] + summary["warnings"]) > 0:
        lines.append(
            f"Est. Reclaimable Tokens (25-turn session): "
            f"{imp['est_reclaimable_tokens_per_25_turn_session']:,} [E3-model heuristic] "
            f"(cold_start={imp['cold_start_excess_tokens_per_reset']:,}, "
            f"noisy_runner={imp['noisy_runner_rebilled_tokens_per_25_turns']:,}, "
            f"autopsy={imp['autopsy_excess_uncached_tokens']:,}, "
            f"route={imp.get('route_reclaimable_tokens', 0):,})"
        )

    findings = report.get("findings", [])
    if not findings:
        lines.append("PASS: No warnings or errors detected.")
    else:
        lines.append("")
        lines.append("Findings:")
        for idx, item in enumerate(findings, start=1):
            lines.append(
                f"  {idx}. [{item['severity'].upper()}] {item['id']} ({item['section']}) - {item['file']}"
            )
            lines.append(f"     {item['message']}")
            lines.append(f"     Fix: {item['recommendation']}")

    return "\n".join(lines)


def format_sarif_report(report: dict[str, Any], workspace: Path) -> dict[str, Any]:
    """Convert an agy_max_audit report dict into SARIF 2.1.0 JSON."""
    plugin_ver = "0.0.0"
    plugin_path = _SCRIPT_DIR.parent.parent.parent / "plugin.json"
    if plugin_path.is_file():
        try:
            plugin_ver = str(json.loads(plugin_path.read_text(encoding="utf-8")).get("version", plugin_ver))
        except Exception:
            pass

    ws_resolved = workspace.resolve()
    rules_by_id: dict[str, dict[str, Any]] = {}
    results: list[dict[str, Any]] = []
    sev_to_level = {"error": "error", "warn": "warning", "info": "note"}

    for f in report.get("findings") or []:
        rid = str(f.get("id", "MAX_AGENT_FINDING"))
        sev = str(f.get("severity", "warn")).lower()
        level = sev_to_level.get(sev, "warning")
        msg = str(f.get("message", ""))
        rec = str(f.get("recommendation", ""))
        if rid not in rules_by_id:
            rules_by_id[rid] = {
                "id": rid,
                "name": rid,
                "shortDescription": {"text": f"{rid} ({f.get('section', 'audit')})"},
                "fullDescription": {"text": rec or msg},
                "defaultConfiguration": {"level": level},
            }

        raw_file = str(f.get("file", "."))
        slash_file = raw_file.replace("\\", "/")
        uri = slash_file
        try:
            import re as _re
            from urllib.parse import quote as _url_quote

            if raw_file.startswith("\\\\") or (
                slash_file.startswith("//")
                and not slash_file.startswith("///")
                and len(slash_file) > 2
                and "/" in slash_file[2:]
            ):
                uri = "file://" + _url_quote(slash_file[2:], safe="/:")
            else:
                p_obj = Path(raw_file)
                if p_obj.is_absolute():
                    try:
                        uri = p_obj.resolve().relative_to(ws_resolved).as_posix()
                    except ValueError:
                        uri = p_obj.resolve().as_uri()
                elif _re.match(r"^[A-Za-z]:/", slash_file):
                    uri = "file:///" + _url_quote(slash_file, safe="/:")
        except Exception:
            pass
        if not uri:
            uri = "."

        results.append(
            {
                "ruleId": rid,
                "level": level,
                "message": {"text": f"{msg} Fix: {rec}".strip()},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": uri},
                        }
                    }
                ],
            }
        )

    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "max-agent",
                        "version": plugin_ver,
                        "informationUri": "https://poferraz.github.io/max-agent/",
                        "rules": [rules_by_id[k] for k in sorted(rules_by_id)],
                    }
                },
                "results": results,
            }
        ],
    }


_STARTER_IGNORE = """# max-agent audit suppressions (.agyauditignore)
# Supported formats:
#   RULE_ID              (suppress a rule workspace-wide)
#   RULE_ID:path/glob    (suppress a rule on matching paths)
#   path/glob            (suppress all rules on matching paths)
"""


def _load_bundled_hooks_text() -> str:
    hooks_src = _SCRIPT_DIR.parent / "assets" / "hooks.json"
    if hooks_src.is_file():
        return hooks_src.read_text(encoding="utf-8")
    root_hooks = _SCRIPT_DIR.parent.parent.parent / "hooks.json"
    if root_hooks.is_file():
        return root_hooks.read_text(encoding="utf-8")
    if _SCRIPT_DIR.is_file():
        import zipfile

        with zipfile.ZipFile(_SCRIPT_DIR, "r") as zf:
            if "assets/hooks.json" in zf.namelist():
                return zf.read("assets/hooks.json").decode("utf-8")
    raise FileNotFoundError(f"Bundled hooks.json template not found near {_SCRIPT_DIR}")


def run_init_workspace(workspace: Path, *, dry_run: bool = False, force: bool = False) -> dict[str, Any]:
    """Bootstrap .agents/hooks.json and starter .agyauditignore in target workspace."""
    hooks_text = _load_bundled_hooks_text()

    targets = [
        (workspace / ".agents" / "hooks.json", hooks_text),
        (workspace / ".agyauditignore", _STARTER_IGNORE),
    ]
    actions: list[dict[str, str]] = []
    for dst, content in targets:
        rel = dst.relative_to(workspace).as_posix()
        exists = dst.is_file()
        if exists and not force:
            actions.append({"file": rel, "action": "skipped_exists"})
            continue
        act = "would_overwrite" if (dry_run and exists) else ("would_create" if dry_run else ("overwritten" if exists else "created"))
        if not dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(content, encoding="utf-8", newline="\n")
        actions.append({"file": rel, "action": act})

    return {
        "tool": "agy_max_audit",
        "command": "init",
        "workspace": str(workspace),
        "dry_run": dry_run,
        "force": force,
        "actions": actions,
        "ok": True,
    }


def _run_audits(args: argparse.Namespace, workspace: Path, gemini_home: Path) -> dict[str, Any]:
    command = args.command or "all"
    want_trend = bool(getattr(args, "trend", False) or command == "cost-trend")
    explicit_transcript_arg = args.transcript or args.transcripts
    if explicit_transcript_arg:
        transcripts_dir = Path(explicit_transcript_arg).expanduser().resolve()
        extra_transcript_dirs: list[Path] | None = None
    else:
        transcripts_dir = gemini_home / "jetski" / "brain"
        extra_transcript_dirs = [
            gemini_home / "antigravity" / "brain",
            gemini_home / "antigravity-cli" / "brain",
            gemini_home / "antigravity-ide" / "brain",
        ]

    transcript_cache: dict[Path, dict[str, Any]] = {}
    prompt_res: dict[str, Any] | None = None
    output_res: dict[str, Any] | None = None
    autopsy_res: dict[str, Any] | None = None
    route_res: dict[str, Any] | None = None
    safety_res: dict[str, Any] | None = None
    all_findings: list[dict[str, Any]] = []

    if command in ("prompt-audit", "all"):
        prompt_res = run_prompt_audit(workspace, gemini_home)
        all_findings.extend(prompt_res["findings"])
    if command in ("output-audit", "all"):
        output_res = run_output_audit(workspace)
        all_findings.extend(output_res["findings"])
    if command == "all":
        autopsy_res, route_res = run_session_autopsy_and_route(
            workspace,
            transcripts_dir,
            extra_transcript_dirs=extra_transcript_dirs,
            prompt_text=args.prompt,
            model_name=args.model,
            transcript_cache=transcript_cache,
            since_date=getattr(args, "since", None),
            session_filter=getattr(args, "session", None),
            limit=getattr(args, "limit", None),
            include_trend=want_trend,
        )
        all_findings.extend(autopsy_res["findings"])
        all_findings.extend(route_res["findings"])
    elif command in ("session-autopsy", "cost-trend"):
        autopsy_res = run_session_autopsy(
            transcripts_dir,
            extra_transcript_dirs=extra_transcript_dirs,
            transcript_cache=transcript_cache,
            since_date=getattr(args, "since", None),
            session_filter=getattr(args, "session", None),
            limit=getattr(args, "limit", None),
            include_trend=want_trend,
        )
        all_findings.extend(autopsy_res["findings"])
    elif command == "route-audit":
        route_res = run_route_audit(
            workspace,
            transcripts_dir,
            extra_transcript_dirs=extra_transcript_dirs,
            prompt_text=args.prompt,
            model_name=args.model,
            transcript_cache=transcript_cache,
            since_date=getattr(args, "since", None),
            session_filter=getattr(args, "session", None),
            limit=getattr(args, "limit", None),
        )
        all_findings.extend(route_res["findings"])
    if command in ("safety-audit", "all"):
        safety_res = run_safety_audit(
            workspace,
            verify_hooks_behavior_flag=bool(args.verify_hooks_behavior),
        )
        all_findings.extend(safety_res["findings"])

    suppressed_count = 0
    if not getattr(args, "no_ignore", False):
        ignore_rules = load_audit_ignore(workspace)
        if ignore_rules:
            all_findings, suppressed_count = filter_suppressed_findings(all_findings, ignore_rules, workspace)

    errors = sum(1 for f in all_findings if f["severity"] == "error")
    warnings = sum(1 for f in all_findings if f["severity"] == "warn")
    info = sum(1 for f in all_findings if f["severity"] == "info")

    report: dict[str, Any] = {
        "tool": "agy_max_audit",
        "command": command,
        "workspace": str(workspace),
        "gemini_home": "<isolated>" if args.isolated else str(gemini_home),
        "transcripts_dir": "<isolated>" if (args.isolated and not explicit_transcript_arg) else str(transcripts_dir),
        "summary": {
            "errors": errors,
            "warnings": warnings,
            "info": info,
            "suppressed": suppressed_count,
            "passed": (errors + warnings) == 0,
        },
        "findings": all_findings,
        "impact_estimate": compute_impact_estimate(prompt_res, output_res, autopsy_res, route_res, safety_res),
    }
    if prompt_res is not None:
        if args.isolated:
            prompt_res["gemini_home"] = "<isolated>"
        report["prompt_audit"] = prompt_res
    if output_res is not None:
        report["output_audit"] = output_res
    if autopsy_res is not None:
        if args.isolated and not explicit_transcript_arg:
            autopsy_res["transcripts_dir"] = "<isolated>"
        report["session_autopsy"] = autopsy_res
        if want_trend and "cost_trend" in autopsy_res:
            report["cost_trend"] = autopsy_res["cost_trend"]
    if route_res is not None:
        if args.isolated and not explicit_transcript_arg:
            route_res["transcripts_dir"] = "<isolated>"
        report["route_audit"] = route_res
    if safety_res is not None:
        report["safety_audit"] = safety_res
    return report


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    workspace = Path(args.workspace).expanduser().resolve()
    if not workspace.is_dir():
        print(f"ERROR: Workspace directory does not exist: {workspace}", file=sys.stderr)
        return 2

    if args.command == "init":
        init_res = run_init_workspace(
            workspace,
            dry_run=bool(getattr(args, "dry_run", False)),
            force=bool(getattr(args, "force", False)),
        )
        if args.json:
            print(json.dumps(init_res, indent=2))
        else:
            mode = "DRY-RUN" if init_res["dry_run"] else "APPLIED"
            print(f"agy_max_audit [init:{mode}] | workspace={workspace}")
            for act in init_res["actions"]:
                print(f"  {act['action']}: {act['file']}")
        return 0

    if args.command == "fix" or bool(getattr(args, "fix", False)):
        from _audit.autofix import AUTOFIX_CATEGORIES, format_autofix_report, run_autofix

        raw_only = getattr(args, "only", None)
        categories: list[str] | None = None
        if raw_only:
            categories = [part.strip() for part in str(raw_only).split(",") if part.strip()]
            invalid = [c for c in categories if c not in AUTOFIX_CATEGORIES]
            if invalid:
                print(
                    f"ERROR: Unknown --only autofix category: {', '.join(invalid)} "
                    f"(allowed: {', '.join(AUTOFIX_CATEGORIES)})",
                    file=sys.stderr,
                )
                return 2
        should_apply = bool(getattr(args, "apply", False)) and not bool(getattr(args, "dry_run", False))
        fix_res = run_autofix(workspace, apply=should_apply, categories=categories)
        if args.json:
            print(json.dumps(fix_res, indent=2))
        else:
            print(format_autofix_report(fix_res))
        return 0

    if args.transcript:
        explicit_file = Path(args.transcript).expanduser().resolve()
        if not explicit_file.is_file():
            print(f"ERROR: Transcript file does not exist: {explicit_file}", file=sys.stderr)
            return 2
    elif args.transcripts and str(args.transcripts).endswith(".jsonl"):
        explicit_file = Path(args.transcripts).expanduser().resolve()
        if not explicit_file.is_file():
            print(f"ERROR: Transcript file does not exist: {explicit_file}", file=sys.stderr)
            return 2

    if args.isolated:
        import tempfile

        with tempfile.TemporaryDirectory(prefix="agy_isolated_home_") as tmp_gem:
            report = _run_audits(args, workspace, Path(tmp_gem).resolve())
    else:
        gemini_home = Path(args.gemini_home).expanduser().resolve()
        report = _run_audits(args, workspace, gemini_home)

    if getattr(args, "sarif", False):
        print(json.dumps(format_sarif_report(report, workspace), indent=2))
    elif args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_human_report(report))

    errors = report["summary"]["errors"]
    warnings = report["summary"]["warnings"]
    if errors > 0:
        return 1
    if args.fail_on_warn and warnings > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
