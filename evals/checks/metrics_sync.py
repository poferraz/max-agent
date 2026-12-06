#!/usr/bin/env python3
"""Verify live metrics synchronization between code/results and docs (Python 3.12 stdlib only)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

STALE_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "STALE_HOOK_BYTES_28819",
        re.compile(r"\b28,?819\b"),
        "Stale pre-v3.1 hooks.json byte size (28,819); live compiled hooks.json is checked dynamically",
    ),
    (
        "STALE_PLUGIN_V3_0_0",
        re.compile(r"\bv?3\.0\.0\b"),
        "Stale v3.0.0 version string (superseded by current plugin.json release)",
    ),
    (
        "STALE_HOOK_COUNT_140",
        re.compile(r"\b140/140\b"),
        "Stale 140/140 hook assertion count (live Suite 3 has 157/157 assertions)",
    ),
    (
        "STALE_AGENT_OR_RULE_COUNT",
        re.compile(r"(?:`?3`?\s+(?:read-only\s+)?`?flash`?\s+(?:agents|subagents)|`?2`?\s+`?model_decision`?\s+rules)"),
        "Stale pre-v3.1 agent/rule count (live workspace has 4 flash agents and 3 model_decision rules)",
    ),
    (
        "STALE_TEST_COUNT_94",
        re.compile(r"\b94/94\b"),
        "Stale 94/94 unit test count",
    ),
    (
        "STALE_SYNTHETIC_5H_WINDOW",
        re.compile(r"(?:500,?000\s+(?:effective\s+)?quota|\+115\.5%|tasks?_per_5h)"),
        "Retired ungrounded Suite 2 metric (replaced by E3-model relative_cost_vs_r6 ratios)",
    ),
]

ALLOW_SYNC_RE = re.compile(r"(?:<!--|%)\s*eval:allow\s+([A-Z0-9_]+)\s+reason=\"([^\"]+)\"")


def _estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(len(text) // 4, int(len(text.split()) * 1.3))


def gather_live_facts(workspace: Path) -> dict[str, Any]:
    plugin = json.loads((workspace / "plugin.json").read_text(encoding="utf-8"))
    hooks_bytes = (workspace / "hooks.json").read_bytes()
    agents_count = (
        len([p for p in (workspace / "agents").glob("*.md") if p.name != "CONTEXT.md"])
        if (workspace / "agents").is_dir()
        else 0
    )
    rules_count = (
        len([p for p in (workspace / "rules").glob("*.md") if p.name != "CONTEXT.md"])
        if (workspace / "rules").is_dir()
        else 0
    )
    skills_count = (
        len([p for p in (workspace / "skills").iterdir() if p.is_dir() and (p / "SKILL.md").is_file()])
        if (workspace / "skills").is_dir()
        else 0
    )
    agents_md = (workspace / "AGENTS.md").read_text(encoding="utf-8") if (workspace / "AGENTS.md").is_file() else ""
    gemini_md = (workspace / "GEMINI.md").read_text(encoding="utf-8") if (workspace / "GEMINI.md").is_file() else ""
    always_on_tokens = _estimate_tokens(agents_md) + _estimate_tokens(gemini_md)

    bench: dict[str, Any] = {}
    bench_path = workspace / "benchmarks" / "results" / "latest.json"
    if bench_path.is_file():
        try:
            bench = json.loads(bench_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            bench = {}

    bench_suites = [
        k
        for k in (
            "suite1_detection",
            "suite2_cacheonomics",
            "suite3_hooks",
            "suite4_contracts",
            "suite5_icm",
            "suite6_polyglot_fuzz",
            "suite7_dogfood_scale",
        )
        if k in bench
    ]

    reg_path = workspace / "sources" / "registry.json"
    registry_version = ""
    if reg_path.is_file():
        try:
            registry_version = str(json.loads(reg_path.read_text(encoding="utf-8")).get("version", ""))
        except json.JSONDecodeError:
            registry_version = ""

    return {
        "plugin_version": str(plugin.get("version", "")),
        "registry_version": registry_version,
        "hooks_bytes": len(hooks_bytes),
        "agents_count": agents_count,
        "rules_count": rules_count,
        "skills_count": skills_count,
        "always_on_tokens": always_on_tokens,
        "benchmark_version": str(bench.get("schema_version") or bench.get("version") or ""),
        "benchmark_suites_present": len(bench_suites),
        "benchmark_suite3_passed": (
            bench.get("suite3_hooks", {}).get("v3", {}).get("passed")
            if isinstance(bench.get("suite3_hooks", {}).get("v3"), dict)
            else bench.get("suite3_hooks", {}).get("passed")
        )
        if isinstance(bench.get("suite3_hooks"), dict)
        else None,
    }


def _iter_docs(workspace: Path) -> list[Path]:
    files: list[Path] = []
    for rel in (
        "README.md",
        "CONTEXT.md",
        "PRODUCT.md",
        "tests/CONTEXT.md",
        "site/llms.txt",
        "docs/CONTEXT.md",
        "docs/benchmark-report.md",
        "docs/hyperresearch-antigravity-adaptation.md",
    ):
        p = workspace / rel
        if p.is_file():
            files.append(p)
    for folder in ("skills", "map", "docs/paper"):
        root = workspace / folder
        if not root.is_dir():
            continue
        for ext in ("*.md", "*.tex"):
            for p in sorted(root.rglob(ext)):
                if "docs/paper/build" in p.as_posix():
                    continue
                files.append(p)
    seen: set[Path] = set()
    out: list[Path] = []
    for p in files:
        rp = p.resolve()
        if rp not in seen:
            seen.add(rp)
            out.append(p)
    return out


def audit_metrics_sync(workspace: Path, strict: bool = False) -> dict[str, Any]:
    facts = gather_live_facts(workspace)
    findings: list[dict[str, Any]] = []
    errors: list[str] = []
    warnings: list[str] = []

    if facts["always_on_tokens"] > 480:
        errors.append(
            f"Always-on AGENTS.md+GEMINI.md tokens ({facts['always_on_tokens']}) exceed ceiling 480"
        )

    if facts["registry_version"] and facts["plugin_version"] != facts["registry_version"]:
        errors.append(
            f"Version mismatch: plugin.json={facts['plugin_version']} vs sources/registry.json={facts['registry_version']}"
        )

    bench_path = workspace / "benchmarks" / "results" / "latest.json"
    if not bench_path.is_file():
        errors.append("Missing benchmarks/results/latest.json")
    else:
        if facts["benchmark_suites_present"] != 7:
            errors.append(
                f"benchmarks/results/latest.json missing suites: found {facts['benchmark_suites_present']}/7"
            )
        mc_path = workspace / "evals" / "model_constants.json"
        if mc_path.is_file():
            try:
                bench = json.loads(bench_path.read_text(encoding="utf-8"))
                mc = json.loads(mc_path.read_text(encoding="utf-8"))
                s2 = bench.get("suite2_cacheonomics", {})
                cost_model = s2.get("cost_model", {})
                mc_s2 = mc.get("suite2_cacheonomics", {})
                stale_bench_reasons: list[str] = []
                if "suite4_dogfood_scale" in bench:
                    stale_bench_reasons.append("legacy duplicate key suite4_dogfood_scale present")
                if "window_budget_quota_units" in s2:
                    stale_bench_reasons.append("retired window_budget_quota_units key in suite2_cacheonomics")
                if bench.get("meta", {}).get("workspace") not in (".", None, ""):
                    if str(bench.get("meta", {}).get("workspace", "")).startswith("/"):
                        stale_bench_reasons.append("machine-specific meta.workspace path in latest.json")
                if mc_s2.get("effort_multipliers_vs_high", {}).get("xhigh") != cost_model.get(
                    "xhigh_effort_multiplier_vs_high",
                    mc_s2.get("effort_multipliers_vs_high", {}).get("xhigh"),
                ):
                    stale_bench_reasons.append("suite2 effort_xhigh_multiplier mismatch vs evals/model_constants.json")
                for reason in stale_bench_reasons:
                    msg = f"[STALE_LATEST_JSON] benchmarks/results/latest.json needs refresh: {reason}"
                    if strict:
                        errors.append(msg)
                    else:
                        warnings.append(msg)
            except json.JSONDecodeError as exc:
                errors.append(f"Invalid JSON in latest.json or model_constants.json: {exc}")

    for path in _iter_docs(workspace):
        rel = path.relative_to(workspace).as_posix()
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        for lineno, line in enumerate(lines, start=1):
            prev_line = lines[lineno - 2] if lineno >= 2 else ""
            for code, rx, desc in STALE_PATTERNS:
                m = rx.search(line)
                if not m:
                    continue
                allowed = False
                for candidate in (line, prev_line):
                    for am in ALLOW_SYNC_RE.finditer(candidate):
                        if am.group(1) == code and am.group(2).strip():
                            allowed = True
                if allowed:
                    continue
                findings.append(
                    {
                        "code": code,
                        "file": rel,
                        "line": lineno,
                        "match": m.group(0),
                        "message": desc,
                    }
                )
                msg = f"[{code}] {rel}:{lineno} matched '{m.group(0)}' ({desc})"
                if strict:
                    errors.append(msg)
                else:
                    warnings.append(msg)

    return {
        "ok": not errors,
        "facts": facts,
        "errors": errors,
        "warnings": warnings,
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify doc metrics match live workspace artifacts.")
    parser.add_argument("--workspace", default=".", help="Workspace root")
    parser.add_argument("--strict", action="store_true", help="Treat stale doc numbers as errors")
    parser.add_argument("--fail-on-warn", action="store_true", help="Exit 1 on warnings")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    workspace = Path(args.workspace).resolve()
    result = audit_metrics_sync(workspace, strict=args.strict)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        status = "METRICS_SYNC_OK" if result["ok"] else "METRICS_SYNC_FAIL"
        f = result["facts"]
        print(
            f"{status}: v={f['plugin_version']} hooks_bytes={f['hooks_bytes']} "
            f"always_on={f['always_on_tokens']}t agents={f['agents_count']} rules={f['rules_count']} "
            f"errors={len(result['errors'])} warnings={len(result['warnings'])}"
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
