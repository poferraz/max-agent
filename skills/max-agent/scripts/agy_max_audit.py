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
import tempfile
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
    run_route_audit,
    run_session_autopsy,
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
        "--json",
        action="store_true",
        default=_d(False),
        help="Emit machine-readable JSON output",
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
    subparsers = parser.add_subparsers(dest="command", required=False)

    for name, help_text in [
        ("prompt-audit", "Audit always-on GEMINI.md/AGENTS.md, duplicate global files, rules, agents, skills, and MCP weight."),
        ("output-audit", "Audit test/hook/manifest configs for sub-threshold noisy test commands."),
        ("session-autopsy", "Inspect transcript.jsonl sessions for >30-turn bloat, large outputs, and swaps."),
        ("route-audit", "Audit pre-flight model/effort, agents/*.md tiers, and transcript routing/delegation leaks."),
        ("safety-audit", "Audit hooks.json parity, JSON-stdout contracts, Stop caps, reversibility gates, and plugin.json."),
        ("all", "Run prompt-audit, output-audit, session-autopsy, route-audit, and safety-audit (default)."),
    ]:
        sub = subparsers.add_parser(name, help=help_text)
        _add_common_flags(sub, use_suppress=True)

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


def _run_audits(args: argparse.Namespace, workspace: Path, gemini_home: Path) -> dict[str, Any]:
    command = args.command or "all"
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
    if command in ("session-autopsy", "all"):
        autopsy_res = run_session_autopsy(
            transcripts_dir,
            extra_transcript_dirs=extra_transcript_dirs,
            transcript_cache=transcript_cache,
        )
        all_findings.extend(autopsy_res["findings"])
    if command in ("route-audit", "all"):
        route_res = run_route_audit(
            workspace,
            transcripts_dir,
            extra_transcript_dirs=extra_transcript_dirs,
            prompt_text=args.prompt,
            model_name=args.model,
            transcript_cache=transcript_cache,
        )
        all_findings.extend(route_res["findings"])
    if command in ("safety-audit", "all"):
        safety_res = run_safety_audit(
            workspace,
            verify_hooks_behavior_flag=bool(args.verify_hooks_behavior),
        )
        all_findings.extend(safety_res["findings"])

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
        with tempfile.TemporaryDirectory(prefix="agy_isolated_home_") as tmp_gem:
            report = _run_audits(args, workspace, Path(tmp_gem).resolve())
    else:
        gemini_home = Path(args.gemini_home).expanduser().resolve()
        report = _run_audits(args, workspace, gemini_home)

    if args.json:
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
