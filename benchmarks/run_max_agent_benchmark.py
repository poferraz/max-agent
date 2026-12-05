#!/usr/bin/env python3
"""Reproducible empirical benchmark suite for Google Antigravity `max-agent`.

Stdlib-only Python 3.12 harness measuring:
  1. Suite 1: Detection Precision, Recall, F1 & Adversarial Corpus (18 workspaces, v1 vs v2)
  2. Suite 2: 6-Regime Antigravity Cacheonomics & 5-Hour Quota Simulation (36 turns / 3 tasks)
  3. Suite 3: `.agents/hooks.json` Subprocess Latency & Gate Accuracy (30 live payloads)
  4. Suite 4: Live Environment Dogfood & Scale Throughput (50 skills + 800 transcript turns)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

DEFAULT_WORKSPACE = Path(__file__).resolve().parent.parent
FIVE_HOUR_WINDOW_QUOTA_UNITS = 500_000

ALL_RULE_IDS: tuple[str, ...] = (
    "AGGRESSIVE_LEGACY_DIRECTIVES",
    "ALWAYS_ON_COMBINED_BLOAT",
    "ALWAYS_ON_FILE_BLOAT",
    "DUPLICATE_GLOBAL_AGENTS_MD",
    "DUPLICATE_GLOBAL_GEMINI_MD",
    "ENDLESS_UNCOMPACTED_SESSION",
    "HIGH_DEPTH_PING_PONG_SWAP",
    "LARGE_UNDELEGATED_TOOL_OUTPUT",
    "MCP_CLI_REPLACEABLE",
    "MCP_CONFIG_INVALID_JSON",
    "MCP_EAGER_LOADING_ENABLED",
    "MCP_SERVER_COUNT_HIGH",
    "MID_SESSION_ALWAYS_ON_EDIT",
    "MID_SESSION_MODEL_OR_EFFORT_SWAP",
    "NOISY_COMMAND_OUTPUT",
    "RULES_BUDGET_EXCEEDED",
    "RULE_FILE_BYTE_CAP_EXCEEDED",
    "SITUATIONAL_RULE_BLOAT",
    "SKILL_DESCRIPTIONS_BUDGET_EXCEEDED",
    "SKILL_MISSING_RESOURCE",
    "SKILL_TRUNCATION_RISK",
)


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return round(ordered[0], 2)
    rank = (pct / 100.0) * (len(ordered) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return round(ordered[lo], 2)
    frac = rank - lo
    return round(ordered[lo] + frac * (ordered[hi] - ordered[lo]), 2)


def _run_subprocess_json(
    script_path: Path,
    args: list[str],
    cwd: Path,
) -> tuple[subprocess.CompletedProcess[str], dict[str, Any] | None, float]:
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, str(script_path), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    parsed: dict[str, Any] | None = None
    if proc.stdout.strip():
        try:
            parsed = json.loads(proc.stdout)
        except json.JSONDecodeError:
            parsed = None
    return proc, parsed, elapsed_ms


def _run_hook_subprocess(
    command: str,
    payload: dict[str, Any],
    cwd: Path,
    extra_env: dict[str, str] | None = None,
) -> tuple[subprocess.CompletedProcess[str], dict[str, Any] | None, float]:
    env = {k: v for k, v in os.environ.items() if k != "AGY_STOP_HOOK_ACTIVE"}
    if extra_env:
        env.update(extra_env)
    t0 = time.perf_counter()
    proc = subprocess.run(
        command,
        shell=True,
        input=json.dumps(payload),
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    parsed: dict[str, Any] | None = None
    if proc.stdout.strip():
        try:
            parsed = json.loads(proc.stdout)
        except json.JSONDecodeError:
            parsed = None
    return proc, parsed, elapsed_ms


def _extract_baseline_from_git(
    workspace: Path,
    baseline_ref: str | None,
    tmp_dir: Path,
) -> dict[str, Any]:
    if not baseline_ref:
        return {
            "requested_ref": None,
            "available": False,
            "reason": "No --baseline-ref supplied (running candidate-only verification).",
        }

    git_bin = shutil.which("git")
    if not git_bin:
        return {
            "requested_ref": baseline_ref,
            "available": False,
            "reason": "git executable not available.",
        }

    check = subprocess.run(
        [git_bin, "-C", str(workspace), "cat-file", "-e", f"{baseline_ref}^{{commit}}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if check.returncode != 0:
        return {
            "requested_ref": baseline_ref,
            "available": False,
            "reason": f"Commit {baseline_ref!r} not present in local git object store (shallow clone).",
        }

    rev = subprocess.run(
        [git_bin, "-C", str(workspace), "rev-parse", baseline_ref],
        capture_output=True,
        text=True,
        check=False,
    )
    resolved_sha = rev.stdout.strip() if rev.returncode == 0 else baseline_ref

    audit_show = subprocess.run(
        [git_bin, "-C", str(workspace), "show", f"{baseline_ref}:skills/max-agent/scripts/agy_max_audit.py"],
        capture_output=True,
        text=True,
        check=False,
    )
    hooks_show = subprocess.run(
        [git_bin, "-C", str(workspace), "show", f"{baseline_ref}:skills/max-agent/assets/hooks.json"],
        capture_output=True,
        text=True,
        check=False,
    )
    if audit_show.returncode != 0 or hooks_show.returncode != 0:
        return {
            "requested_ref": baseline_ref,
            "resolved_sha": resolved_sha,
            "available": False,
            "reason": f"Baseline artifacts missing at ref {baseline_ref!r}.",
        }

    base_dir = tmp_dir / "baseline_v1"
    base_dir.mkdir(parents=True, exist_ok=True)
    base_script = base_dir / "agy_max_audit.py"
    base_hooks = base_dir / "hooks.json"
    base_script.write_text(audit_show.stdout, encoding="utf-8")
    base_script.chmod(0o755)
    base_hooks.write_text(hooks_show.stdout, encoding="utf-8")

    return {
        "requested_ref": baseline_ref,
        "resolved_sha": resolved_sha,
        "short_sha": resolved_sha[:7],
        "available": True,
        "script_path": base_script,
        "hooks_path": base_hooks,
    }


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Suite 1: 18 Deterministic Workspaces (13 Traps + 5 Clean / Adversarial)
# ---------------------------------------------------------------------------


def _build_suite1_fixtures(root: Path, hooks_asset: Path) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []

    def new_case(
        case_id: str,
        category: str,
        expected_ids: list[str],
        check_impact_positive: bool = False,
    ) -> tuple[dict[str, Any], Path, Path, Path]:
        case_root = root / case_id
        ws = case_root / "workspace"
        gem = case_root / ".gemini"
        brain = case_root / "brain"
        ws.mkdir(parents=True, exist_ok=True)
        gem.mkdir(parents=True, exist_ok=True)
        brain.mkdir(parents=True, exist_ok=True)
        spec = {
            "id": case_id,
            "category": category,
            "expected_ids": sorted(expected_ids),
            "workspace": ws,
            "gemini_home": gem,
            "transcripts": brain,
            "check_impact_positive": check_impact_positive,
        }
        cases.append(spec)
        return spec, ws, gem, brain

    # 1. trap_duplicate_global_gemini
    _, ws, gem, _ = new_case("trap_duplicate_global_gemini", "trap", ["DUPLICATE_GLOBAL_GEMINI_MD"])
    (gem / "config").mkdir(parents=True, exist_ok=True)
    (gem / "GEMINI.md").write_text("Pref 1\nPref 2\nPref 3\nPref 4\n", encoding="utf-8")
    (gem / "config" / "GEMINI.md").write_text("Pref 1\nPref 2\nPref 3\nPref 5\n", encoding="utf-8")

    # 2. trap_duplicate_global_agents
    _, ws, gem, _ = new_case("trap_duplicate_global_agents", "trap", ["DUPLICATE_GLOBAL_AGENTS_MD"])
    (gem / "config").mkdir(parents=True, exist_ok=True)
    (gem / "AGENTS.md").write_text("Global rule A\nGlobal rule B\n", encoding="utf-8")
    (gem / "config" / "AGENTS.md").write_text("Global rule A\nGlobal rule C\n", encoding="utf-8")

    # 3. trap_bloated_shouting_agents
    _, ws, gem, _ = new_case(
        "trap_bloated_shouting_agents",
        "trap",
        ["ALWAYS_ON_FILE_BLOAT", "SITUATIONAL_RULE_BLOAT", "AGGRESSIVE_LEGACY_DIRECTIVES"],
    )
    filler = " ".join(["rule"] * 450)  # ~585 est. tokens (>500 single, <1000 combined)
    (ws / "AGENTS.md").write_text(
        "# Core Rules\n"
        "IMPORTANT! Read every module carefully.\n"
        "NEVER DO THIS! Do not touch prod secrets.\n\n"
        "## Database Migrations\n"
        "CRITICAL! Run alembic upgrade head carefully.\n\n"
        "## CSS and UI Styling\n"
        "MUST ALWAYS use Tailwind design tokens.\n\n"
        f"{filler}\n",
        encoding="utf-8",
    )

    # 4. trap_rules_byte_cap_and_20k_budget
    _, ws, gem, _ = new_case(
        "trap_rules_byte_cap_and_20k_budget",
        "trap",
        ["RULE_FILE_BYTE_CAP_EXCEEDED", "RULES_BUDGET_EXCEEDED"],
    )
    rules_dir = ws / ".agents" / "rules"
    rules_dir.mkdir(parents=True, exist_ok=True)
    (rules_dir / "huge_rule.md").write_text(
        "---\ntrigger: glob\nglobs: [\"*.py\"]\n---\n" + ("rule " * 5100),  # >24,000 bytes, ~6,630 tokens
        encoding="utf-8",
    )
    for idx in range(3):
        (rules_dir / f"domain_{idx}.md").write_text(
            "---\ntrigger: model_decision\ndescription: Domain constraints\n---\n" + ("rule " * 4300),
            encoding="utf-8",
        )  # ~21,500 bytes (<24KB), ~5,590 tokens each -> 23,400 total > 20,000

    # 5. trap_skill_truncation_and_missing_files
    _, ws, gem, _ = new_case(
        "trap_skill_truncation_and_missing_files",
        "trap",
        ["SKILL_TRUNCATION_RISK", "SKILL_MISSING_RESOURCE"],
    )
    sdir = ws / ".agents" / "skills" / "oversized-skill"
    (sdir / "references").mkdir(parents=True, exist_ok=True)
    (sdir / "references" / "present.md").write_text("# Present reference\n", encoding="utf-8")
    (sdir / "SKILL.md").write_text(
        "---\n"
        "name: oversized-skill\n"
        "description: Detect oversized skill bodies and broken file_names.\n"
        "file_names:\n"
        "  - references/present.md\n"
        "  - references/missing.md\n"
        "---\n"
        "# Oversized Skill\n" + ("instruction " * 4200) + "\n",
        encoding="utf-8",
    )

    # 6. trap_skill_catalog_budget
    _, ws, gem, _ = new_case(
        "trap_skill_catalog_budget",
        "trap",
        ["SKILL_DESCRIPTIONS_BUDGET_EXCEEDED"],
    )
    desc_blob = " ".join(["trigger"] * 900)  # ~1,170 tokens * 4 = ~4,680 > 4,000
    for idx in range(4):
        cdir = ws / "skills" / f"catalog-skill-{idx}"
        cdir.mkdir(parents=True, exist_ok=True)
        (cdir / "SKILL.md").write_text(
            f"---\nname: catalog-skill-{idx}\ndescription: >\n  {desc_blob}\n---\n# Skill {idx}\nConcise body.\n",
            encoding="utf-8",
        )

    # 7. trap_mcp_cli_and_eager_custom
    _, ws, gem, _ = new_case(
        "trap_mcp_cli_and_eager_custom",
        "trap",
        ["MCP_CLI_REPLACEABLE", "MCP_EAGER_LOADING_ENABLED", "MCP_SERVER_COUNT_HIGH"],
    )
    (ws / ".agents").mkdir(parents=True, exist_ok=True)
    (ws / ".agents" / "mcp_config.json").write_text(
        json.dumps(
            {
                "mcpServers": {
                    "github": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-github"]},
                    "custom-telemetry": {"command": "telemetry-mcp", "eager": True},
                    "custom-sentry": {"command": "sentry-mcp"},
                    "custom-linear": {"command": "linear-mcp"},
                    "custom-slack": {"command": "slack-mcp"},
                    "custom-notion": {"command": "notion-mcp"},
                }
            }
        ),
        encoding="utf-8",
    )

    # 8. trap_noisy_js_py_go_rust
    _, ws, gem, _ = new_case("trap_noisy_js_py_go_rust", "trap", ["NOISY_COMMAND_OUTPUT"])
    (ws / "package.json").write_text(
        json.dumps({"scripts": {"test": "vitest run", "test:jest": "jest src/"}}),
        encoding="utf-8",
    )
    (ws / "pyproject.toml").write_text('[tool.pytest.ini_options]\naddopts = "-v"\n', encoding="utf-8")
    (ws / "Makefile").write_text(
        "test-go:\n\tgo test -v ./...\ntest-rust:\n\tcargo test\n",
        encoding="utf-8",
    )

    # 9. trap_noisy_playwright_mvn_gradle_ci
    _, ws, gem, _ = new_case("trap_noisy_playwright_mvn_gradle_ci", "trap", ["NOISY_COMMAND_OUTPUT"])
    (ws / "package.json").write_text(
        json.dumps({"scripts": {"test:e2e": "npx playwright test"}}),
        encoding="utf-8",
    )
    (ws / "Makefile").write_text(
        "test-mvn:\n\tmvn \\\n\t\ttest\ntest-gradle:\n\t./gradlew test\n",
        encoding="utf-8",
    )
    (ws / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
    (ws / ".github" / "workflows" / "ci.yml").write_text(
        "name: CI\non: [push]\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n"
        "      - name: Pytest\n        run: |\n          pytest tests/\n",
        encoding="utf-8",
    )

    # 10. autopsy_high_depth_150k_ping_pong
    _, ws, gem, brain = new_case(
        "autopsy_high_depth_150k_ping_pong",
        "trap",
        ["HIGH_DEPTH_PING_PONG_SWAP", "MID_SESSION_MODEL_OR_EFFORT_SWAP"],
    )
    ping_records: list[dict[str, Any]] = []
    ping_plan = [
        ("gemini-4-neon", 155000, 0),
        ("gemini-4-neon", 15000, 150000),
        ("gemini-4-neon", 15000, 152000),
        ("gemini-4-neon", 15000, 155000),
        ("gemini-4-hydrogen", 166000, 0),  # swap 1 (>150K)
        ("gemini-4-hydrogen", 15000, 154000),
        ("gemini-4-neon", 168000, 0),  # swap 2 (2 turns later)
        ("gemini-4-hydrogen", 170000, 0),  # swap 3 (1 turn later)
        ("gemini-4-neon", 172000, 0),  # swap 4 (1 turn later)
    ]
    step = 0
    for turn, (model, in_tok, cache_tok) in enumerate(ping_plan):
        ping_records.append(
            {"step_index": step, "turn": turn, "type": "USER_INPUT", "source": "USER_EXPLICIT", "content": f"Step {turn}"}
        )
        step += 1
        ping_records.append(
            {
                "step_index": step,
                "turn": turn,
                "type": "PLANNER_RESPONSE",
                "source": "MODEL",
                "modelName": model,
                "effort": "high",
                "input_tokens": in_tok,
                "cache_read_tokens": cache_tok,
                "output_tokens": 250,
                "content": f"Reply {turn}",
            }
        )
        step += 1
    _write_jsonl(brain / "sess-pingpong-150k" / ".system_generated" / "logs" / "transcript.jsonl", ping_records)

    # 11. autopsy_mid_session_agents_md_edit
    _, ws, gem, brain = new_case("autopsy_mid_session_agents_md_edit", "trap", ["MID_SESSION_ALWAYS_ON_EDIT"])
    edit_records: list[dict[str, Any]] = []
    step = 0
    for turn in range(6):
        edit_records.append(
            {"step_index": step, "turn": turn, "type": "USER_INPUT", "source": "USER_EXPLICIT", "content": f"Task {turn}"}
        )
        step += 1
        tool_calls: list[dict[str, Any]] = []
        if turn == 2:
            tool_calls = [{"name": "replace_file_content", "args": {"TargetFile": "/repo/AGENTS.md"}}]
        edit_records.append(
            {
                "step_index": step,
                "turn": turn,
                "type": "PLANNER_RESPONSE",
                "source": "MODEL",
                "modelName": "gemini-4-neon",
                "effort": "high",
                "input_tokens": 12000 if turn == 0 else (28000 if turn == 3 else 1500),
                "cache_read_tokens": 0 if turn in (0, 3) else 24000,
                "output_tokens": 200,
                "tool_calls": tool_calls,
                "content": f"Turn {turn} response",
            }
        )
        step += 1
        if turn == 2:
            edit_records.append(
                {
                    "step_index": step,
                    "turn": turn,
                    "type": "EDIT_FILE",
                    "tool_name": "edit_file",
                    "path": "/repo/AGENTS.md",
                    "content": "Edited /repo/AGENTS.md",
                }
            )
            step += 1
    _write_jsonl(brain / "sess-agents-edit" / ".system_generated" / "logs" / "transcript.jsonl", edit_records)

    # 12. autopsy_endless_and_large_output
    _, ws, gem, brain = new_case(
        "autopsy_endless_and_large_output",
        "trap",
        ["ENDLESS_UNCOMPACTED_SESSION", "LARGE_UNDELEGATED_TOOL_OUTPUT"],
    )
    endless_records: list[dict[str, Any]] = []
    step = 0
    for turn in range(34):
        endless_records.append(
            {"step_index": step, "turn": turn, "type": "USER_INPUT", "source": "USER_EXPLICIT", "content": f"Work {turn}"}
        )
        step += 1
        endless_records.append(
            {
                "step_index": step,
                "turn": turn,
                "type": "PLANNER_RESPONSE",
                "source": "MODEL",
                "modelName": "gemini-4-neon",
                "effort": "high",
                "content": f"Output {turn}",
            }
        )
        step += 1
    endless_records.append(
        {"step_index": step, "turn": 33, "type": "RUN_COMMAND", "source": "SYSTEM", "content": "PASS line\n" * 600}
    )
    _write_jsonl(brain / "sess-endless-large" / ".system_generated" / "logs" / "transcript.jsonl", endless_records)

    # 13. trap_combined_workspace_impact
    _, ws, gem, brain = new_case(
        "trap_combined_workspace_impact",
        "trap",
        [
            "DUPLICATE_GLOBAL_GEMINI_MD",
            "ALWAYS_ON_FILE_BLOAT",
            "SITUATIONAL_RULE_BLOAT",
            "AGGRESSIVE_LEGACY_DIRECTIVES",
            "MCP_CLI_REPLACEABLE",
            "MCP_EAGER_LOADING_ENABLED",
            "NOISY_COMMAND_OUTPUT",
            "ENDLESS_UNCOMPACTED_SESSION",
            "LARGE_UNDELEGATED_TOOL_OUTPUT",
            "HIGH_DEPTH_PING_PONG_SWAP",
            "MID_SESSION_MODEL_OR_EFFORT_SWAP",
        ],
        check_impact_positive=True,
    )
    (gem / "config").mkdir(parents=True, exist_ok=True)
    (gem / "GEMINI.md").write_text("Shared A\nShared B\n", encoding="utf-8")
    (gem / "config" / "GEMINI.md").write_text("Shared A\nShared C\n", encoding="utf-8")
    (ws / "AGENTS.md").write_text(
        "# Core\nIMPORTANT! Run `pytest tests/` after edits.\n\n## Database Migrations\nRun alembic.\n\n"
        + ("note " * 520)
        + "\n",
        encoding="utf-8",
    )
    (ws / ".agents").mkdir(parents=True, exist_ok=True)
    (ws / ".agents" / "mcp_config.json").write_text(
        json.dumps(
            {
                "mcpServers": {
                    "github": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-github"]},
                    "custom-analytics": {"command": "analytics-mcp", "eager": True},
                }
            }
        ),
        encoding="utf-8",
    )
    (ws / "package.json").write_text(json.dumps({"scripts": {"test": "vitest run"}}), encoding="utf-8")
    combined_records: list[dict[str, Any]] = []
    step = 0
    for turn in range(32):
        if turn in (25, 27, 29):
            model = "gemini-4-hydrogen"
            in_tok, cache_tok = 165000, 0
        elif turn in (26, 28, 30):
            model = "gemini-4-neon"
            in_tok, cache_tok = 168000, 0
        else:
            model = "gemini-4-neon"
            in_tok = 160000 if turn == 0 else 15000
            cache_tok = 0 if turn == 0 else 150000
        combined_records.append(
            {"step_index": step, "turn": turn, "type": "USER_INPUT", "source": "USER_EXPLICIT", "content": f"T{turn}"}
        )
        step += 1
        combined_records.append(
            {
                "step_index": step,
                "turn": turn,
                "type": "PLANNER_RESPONSE",
                "source": "MODEL",
                "modelName": model,
                "effort": "high",
                "input_tokens": in_tok,
                "cache_read_tokens": cache_tok,
                "output_tokens": 250,
                "content": f"Step {turn}",
            }
        )
        step += 1
    combined_records.append(
        {"step_index": step, "turn": 31, "type": "RUN_COMMAND", "source": "SYSTEM", "content": "PASS row\n" * 650}
    )
    _write_jsonl(brain / "sess-combined" / ".system_generated" / "logs" / "transcript.jsonl", combined_records)

    # 14. clean_minimal_py
    _, ws, gem, _ = new_case("clean_minimal_py", "clean", [])
    (gem / "config").mkdir(parents=True, exist_ok=True)
    (gem / "config" / "GEMINI.md").write_text("# Global Preferences\n- Keep patches minimal.\n", encoding="utf-8")
    (ws / "AGENTS.md").write_text(
        "# Workspace Invariants\n- Python tests: `pytest -q --tb=short`\n- E2E tests: `npx playwright test --reporter=dot`\n",
        encoding="utf-8",
    )
    (ws / "pyproject.toml").write_text('[tool.pytest.ini_options]\naddopts = "-q --tb=short"\n', encoding="utf-8")
    (ws / "package.json").write_text(
        json.dumps({"scripts": {"test:e2e": "npx playwright test --reporter=dot"}}),
        encoding="utf-8",
    )

    # 15. clean_negative_prose_agents_md
    _, ws, gem, _ = new_case("clean_negative_prose_agents_md", "clean", [])
    (ws / "AGENTS.md").write_text(
        "# Workspace Conventions\n"
        "- Never run `pytest -v`; always stick to quiet flags.\n"
        "- Avoid `vitest` without `--reporter=dot` and never run `cargo test` without `-q`.\n"
        "- Migrations live in `.agents/rules/migrations.md`.\n",
        encoding="utf-8",
    )
    (ws / ".agents" / "rules").mkdir(parents=True, exist_ok=True)
    (ws / ".agents" / "rules" / "migrations.md").write_text(
        "---\ntrigger: model_decision\ndescription: Migration rules\n---\nUse alembic upgrade head cleanly.\n",
        encoding="utf-8",
    )

    # 16. clean_pretooluse_guard_hooks
    _, ws, gem, _ = new_case("clean_pretooluse_guard_hooks", "clean", [])
    (ws / "AGENTS.md").write_text(
        "# Workspace Invariants\n- Tests: `python3 -m unittest discover -s tests`\n",
        encoding="utf-8",
    )
    (ws / ".agents").mkdir(parents=True, exist_ok=True)
    shutil.copy2(hooks_asset, ws / ".agents" / "hooks.json")

    # 17. autopsy_healthy_sub120k_orchestrator
    _, ws, gem, brain = new_case("autopsy_healthy_sub120k_orchestrator", "clean", [])
    orch_records: list[dict[str, Any]] = []
    step = 0
    for turn in range(15):
        model = "gemini-4-neon" if turn < 3 else "gemini-4-hydrogen"
        in_tok = 20000 if turn == 0 else (45000 if turn == 3 else 1500)
        cache_tok = 0 if turn in (0, 3) else (20000 + turn * 3500)
        orch_records.append(
            {"step_index": step, "turn": turn, "type": "USER_INPUT", "source": "USER_EXPLICIT", "content": f"Orch {turn}"}
        )
        step += 1
        orch_records.append(
            {
                "step_index": step,
                "turn": turn,
                "type": "PLANNER_RESPONSE",
                "source": "MODEL",
                "modelName": model,
                "effort": "high",
                "input_tokens": in_tok,
                "cache_read_tokens": cache_tok,
                "output_tokens": 300,
                "content": f"Burst step {turn}",
            }
        )
        step += 1
    _write_jsonl(brain / "sess-orch-sub120k" / ".system_generated" / "logs" / "transcript.jsonl", orch_records)

    # 18. autopsy_clean_compacted_subagent_session
    _, ws, gem, brain = new_case("autopsy_clean_compacted_subagent_session", "clean", [])
    clean_records: list[dict[str, Any]] = []
    step = 0
    for turn in range(36):
        if turn == 18:
            clean_records.append({"step_index": step, "turn": turn, "type": "CHECKPOINT", "content": "Warm compact"})
            step += 1
        clean_records.append(
            {"step_index": step, "turn": turn, "type": "USER_INPUT", "source": "USER_EXPLICIT", "content": f"Clean {turn}"}
        )
        step += 1
        tool_calls = [{"name": "invoke_subagent", "args": {"TypeName": "research"}}] if turn in (1, 20) else []
        clean_records.append(
            {
                "step_index": step,
                "turn": turn,
                "type": "PLANNER_RESPONSE",
                "source": "MODEL",
                "modelName": "gemini-4-neon",
                "effort": "high",
                "input_tokens": 12000 if turn in (0, 18) else 1200,
                "cache_read_tokens": 0 if turn in (0, 18) else 25000,
                "output_tokens": 220,
                "tool_calls": tool_calls,
                "content": f"Clean step {turn}",
            }
        )
        step += 1
    _write_jsonl(brain / "sess-clean-compacted" / ".system_generated" / "logs" / "transcript.jsonl", clean_records)

    return cases


def _compute_prf(tp: int, fp: int, fn: int, tn: int) -> dict[str, Any]:
    precision = round(tp / (tp + fp), 4) if (tp + fp) > 0 else 1.0
    recall = round(tp / (tp + fn), 4) if (tp + fn) > 0 else 1.0
    f1 = round((2.0 * precision * recall) / (precision + recall), 4) if (precision + recall) > 0 else 0.0
    total = tp + fp + fn + tn
    accuracy = round((tp + tn) / total, 4) if total > 0 else 1.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "accuracy": accuracy,
    }


def _evaluate_suite1_version(
    version_label: str,
    audit_script: Path,
    cases: list[dict[str, Any]],
) -> dict[str, Any]:
    case_tp = case_fp = case_fn = case_tn = 0
    rule_tp = rule_fp = rule_fn = rule_tn = 0
    rule_universe = set(ALL_RULE_IDS)
    case_results: list[dict[str, Any]] = []

    for spec in cases:
        proc, data, elapsed_ms = _run_subprocess_json(
            audit_script,
            [
                "all",
                "--workspace",
                str(spec["workspace"]),
                "--gemini-home",
                str(spec["gemini_home"]),
                "--transcripts",
                str(spec["transcripts"]),
                "--json",
            ],
            cwd=spec["workspace"],
        )
        actual_ids: set[str] = set()
        if data and isinstance(data.get("findings"), list):
            actual_ids = {str(f["id"]) for f in data["findings"] if isinstance(f, dict) and "id" in f}

        expected_ids = set(spec["expected_ids"])
        missing_ids = sorted(expected_ids - actual_ids)
        extra_ids = sorted(actual_ids - expected_ids)

        if spec["category"] == "trap":
            if actual_ids == expected_ids:
                case_tp += 1
                case_verdict = "TP"
            elif missing_ids:
                case_fn += 1
                case_verdict = "FN"
            else:
                case_fp += 1
                case_verdict = "FP"
        else:
            if not actual_ids:
                case_tn += 1
                case_verdict = "TN"
            else:
                case_fp += 1
                case_verdict = "FP"

        c_tp = len(expected_ids & actual_ids)
        c_fp = len(actual_ids - expected_ids)
        c_fn = len(expected_ids - actual_ids)
        c_tn = len(rule_universe - (expected_ids | actual_ids))
        rule_tp += c_tp
        rule_fp += c_fp
        rule_fn += c_fn
        rule_tn += c_tn

        impact_ok = True
        impact_val = None
        if data and isinstance(data.get("impact_estimate"), dict):
            impact_val = data["impact_estimate"].get("est_reclaimable_tokens_per_25_turn_session")
        if spec["check_impact_positive"]:
            impact_ok = isinstance(impact_val, (int, float)) and impact_val > 0

        case_results.append(
            {
                "id": spec["id"],
                "category": spec["category"],
                "expected_ids": sorted(expected_ids),
                "actual_ids": sorted(actual_ids),
                "missing_ids": missing_ids,
                "extra_ids": extra_ids,
                "exact_match": actual_ids == expected_ids,
                "case_verdict": case_verdict,
                "impact_reclaimable_tokens": impact_val,
                "impact_check_passed": impact_ok,
                "exit_code": proc.returncode,
                "latency_ms": elapsed_ms,
            }
        )

    return {
        "version": version_label,
        "cases_total": len(cases),
        "case_level": _compute_prf(case_tp, case_fp, case_fn, case_tn),
        "rule_level": _compute_prf(rule_tp, rule_fp, rule_fn, rule_tn),
        "rule_universe_size": len(rule_universe),
        "cases": case_results,
    }


def run_suite_1(
    v2_script: Path,
    v2_hooks: Path,
    baseline: dict[str, Any],
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="max_agent_suite1_") as tmp:
        root = Path(tmp)
        cases = _build_suite1_fixtures(root, v2_hooks)
        v2_eval = _evaluate_suite1_version("v2", v2_script, cases)
        result: dict[str, Any] = {
            "corpus_size": len(cases),
            "trap_count": sum(1 for c in cases if c["category"] == "trap"),
            "clean_count": sum(1 for c in cases if c["category"] == "clean"),
            "v2": v2_eval,
            "v1": None,
            "delta": None,
        }
        if baseline.get("available"):
            v1_eval = _evaluate_suite1_version("v1", baseline["script_path"], cases)
            result["v1"] = v1_eval
            result["delta"] = {
                "case_precision_gain": round(
                    v2_eval["case_level"]["precision"] - v1_eval["case_level"]["precision"], 4
                ),
                "case_recall_gain": round(
                    v2_eval["case_level"]["recall"] - v1_eval["case_level"]["recall"], 4
                ),
                "case_f1_gain": round(v2_eval["case_level"]["f1"] - v1_eval["case_level"]["f1"], 4),
                "rule_precision_gain": round(
                    v2_eval["rule_level"]["precision"] - v1_eval["rule_level"]["precision"], 4
                ),
                "rule_recall_gain": round(
                    v2_eval["rule_level"]["recall"] - v1_eval["rule_level"]["recall"], 4
                ),
                "rule_f1_gain": round(v2_eval["rule_level"]["f1"] - v1_eval["rule_level"]["f1"], 4),
                "false_positives_eliminated": v1_eval["rule_level"]["fp"] - v2_eval["rule_level"]["fp"],
                "false_negatives_eliminated": v1_eval["rule_level"]["fn"] - v2_eval["rule_level"]["fn"],
            }
        return result


# ---------------------------------------------------------------------------
# Suite 2: 6-Regime Antigravity Cacheonomics & 5-Hour Quota Simulation
# ---------------------------------------------------------------------------


def _simulate_regime(
    regime_id: str,
    label: str,
    tasks: int,
    turns: int,
    sessions_data: list[list[dict[str, Any]]],
    brain_root: Path,
    v2_script: Path,
) -> dict[str, Any]:
    regime_dir = brain_root / regime_id
    regime_dir.mkdir(parents=True, exist_ok=True)

    billed_input = 0
    billed_cached = 0
    billed_output = 0
    quota_005 = 0.0
    quota_010 = 0.0
    swap_uncached_samples: list[int] = []
    steady_uncached_samples: list[int] = []

    for s_idx, records in enumerate(sessions_data):
        t_path = regime_dir / f"{regime_id}-s{s_idx}" / ".system_generated" / "logs" / "transcript.jsonl"
        _write_jsonl(t_path, records)

        prev_model: str | None = None
        for rec in records:
            if rec.get("type") != "PLANNER_RESPONSE":
                continue
            model = str(rec.get("modelName", "gemini-4-neon"))
            in_tok = int(rec.get("input_tokens", 0))
            cache_tok = int(rec.get("cache_read_tokens", 0))
            out_tok = int(rec.get("output_tokens", 0))
            billed_input += in_tok
            billed_cached += cache_tok
            billed_output += out_tok

            tier_mult = 0.50 if "hydrogen" in model.lower() else 1.00
            quota_005 += tier_mult * (in_tok + 0.05 * cache_tok + 5.0 * out_tok)
            quota_010 += tier_mult * (in_tok + 0.10 * cache_tok + 5.0 * out_tok)

            if prev_model is not None and model != prev_model:
                swap_uncached_samples.append(in_tok)
            elif prev_model is not None and cache_tok > 0:
                steady_uncached_samples.append(in_tok)
            prev_model = model

    total_in = billed_input + billed_cached
    cache_hit_pct = round((billed_cached / total_in) * 100.0, 1) if total_in > 0 else 0.0
    q005 = round(quota_005, 1)
    q010 = round(quota_010, 1)
    cost_per_task_005 = q005 / tasks if tasks > 0 else q005
    cost_per_task_010 = q010 / tasks if tasks > 0 else q010
    tasks_per_window_005 = round(FIVE_HOUR_WINDOW_QUOTA_UNITS / cost_per_task_005, 2) if cost_per_task_005 > 0 else 0.0
    tasks_per_window_010 = round(FIVE_HOUR_WINDOW_QUOTA_UNITS / cost_per_task_010, 2) if cost_per_task_010 > 0 else 0.0

    swap_spike_ratio = None
    if swap_uncached_samples and steady_uncached_samples:
        swap_mean = sum(swap_uncached_samples) / len(swap_uncached_samples)
        steady_mean = sum(steady_uncached_samples) / len(steady_uncached_samples)
        if steady_mean > 0:
            swap_spike_ratio = round(swap_mean / steady_mean, 2)

    proc, autopsy_json, _ = _run_subprocess_json(
        v2_script,
        [
            "session-autopsy",
            "--workspace",
            str(regime_dir),
            "--gemini-home",
            str(regime_dir / ".empty_gem"),
            "--transcripts",
            str(regime_dir),
            "--json",
        ],
        cwd=regime_dir,
    )
    findings = []
    sessions_summary = []
    if autopsy_json:
        findings = sorted({f["id"] for f in autopsy_json.get("findings", [])})
        sessions_summary = [
            {
                "session_id": s.get("session_id"),
                "turn_count": s.get("turn_count"),
                "cache_hit_pct": s.get("cache_hit_pct"),
                "compaction_resets": s.get("compaction_resets"),
                "subagent_calls": s.get("subagent_calls"),
                "model_or_effort_swaps": s.get("model_or_effort_swaps"),
                "ping_pong_swaps": s.get("ping_pong_swaps"),
                "healthy_orchestrator_bursts": s.get("healthy_orchestrator_bursts"),
                "uncached_spike_ratio": s.get("uncached_spike_ratio"),
            }
            for s in (autopsy_json.get("session_autopsy") or {}).get("sessions", [])
        ]

    return {
        "regime_id": regime_id,
        "label": label,
        "tasks": tasks,
        "turns": turns,
        "billed_input_tokens": billed_input,
        "billed_cached_tokens": billed_cached,
        "billed_output_tokens": billed_output,
        "cache_hit_pct": cache_hit_pct,
        "effective_quota_units_005x": q005,
        "effective_quota_units_010x": q010,
        "tasks_per_5h_window_005x": tasks_per_window_005,
        "tasks_per_5h_window_010x": tasks_per_window_010,
        "swap_spike_ratio": swap_spike_ratio,
        "autopsy_exit_code": proc.returncode,
        "autopsy_findings": findings,
        "autopsy_sessions": sessions_summary,
    }


def _build_36_turn_unoptimized_r1() -> list[list[dict[str, Any]]]:
    """R1: 36-turn un-/clear'ed session with 22K Turn-1 bloat, noisy 400-line logs, and >150K ping-pong swaps."""
    records: list[dict[str, Any]] = []
    step = 0
    ctx = 22_000  # Duplicate global GEMINI.md + 200-schema github MCP
    prev_model = "gemini-4-neon"
    swap_turns = {22, 24, 26, 28, 30, 32}
    for turn in range(36):
        model = "gemini-4-hydrogen" if turn in {22, 23, 26, 27, 30, 31} else "gemini-4-neon"
        is_swap = (turn > 0 and model != prev_model) or (turn == 0)
        turn_delta = 5_200 if turn % 3 == 0 else 4_100  # noisy logs + un-cleared task growth
        if is_swap:
            in_tok = ctx + turn_delta
            cache_tok = 0
        else:
            in_tok = turn_delta
            cache_tok = ctx
        records.append({"step_index": step, "turn": turn, "type": "USER_INPUT", "source": "USER_EXPLICIT", "content": f"R1 turn {turn}"})
        step += 1
        records.append(
            {
                "step_index": step,
                "turn": turn,
                "type": "PLANNER_RESPONSE",
                "source": "MODEL",
                "modelName": model,
                "effort": "high",
                "input_tokens": in_tok,
                "cache_read_tokens": cache_tok,
                "output_tokens": 380,
                "content": f"R1 response {turn}",
            }
        )
        step += 1
        if turn in (5, 17, 29):
            records.append(
                {
                    "step_index": step,
                    "turn": turn,
                    "type": "RUN_COMMAND",
                    "source": "SYSTEM",
                    "content": "PASS test_case\n" * 400,  # >4,000 chars noisy passing output
                }
            )
            step += 1
        ctx += turn_delta + 380
        prev_model = model
    return [records]


def _build_36_turn_locked_neon_unpruned_r2() -> list[list[dict[str, Any]]]:
    """R2: Locked Gemini 4 Neon (91.0% cache hit), with 38K Turn-1 bloat + noisy test outputs across 3 /clear'ed tasks."""
    sessions: list[list[dict[str, Any]]] = []
    for task_idx in range(3):
        records: list[dict[str, Any]] = []
        step = 0
        ctx = 38_000  # Turn-1 bloat (duplicate global GEMINI.md + 200-schema MCP + bloated AGENTS.md)
        for turn in range(12):
            turn_delta = 2_300 if turn % 4 == 3 else 1_400  # includes sub-threshold noisy test logs
            in_tok = ctx + turn_delta if turn == 0 else turn_delta
            cache_tok = 0 if turn == 0 else ctx
            records.append({"step_index": step, "turn": turn, "type": "USER_INPUT", "source": "USER_EXPLICIT", "content": f"R2 t{task_idx}.{turn}"})
            step += 1
            records.append(
                {
                    "step_index": step,
                    "turn": turn,
                    "type": "PLANNER_RESPONSE",
                    "source": "MODEL",
                    "modelName": "gemini-4-neon",
                    "effort": "high",
                    "input_tokens": in_tok,
                    "cache_read_tokens": cache_tok,
                    "output_tokens": 340,
                    "content": f"R2 reply {task_idx}.{turn}",
                }
            )
            step += 1
            ctx += turn_delta + 340
        sessions.append(records)
    return sessions


def _build_36_turn_sub120k_orchestrator_r3(pure_neon_ref: bool = False) -> list[list[dict[str, Any]]]:
    """R3: <120K Neon planning (2 turns) -> 10-turn Hydrogen execution burst per task (3 /clear'ed tasks = 36 turns)."""
    sessions: list[list[dict[str, Any]]] = []
    for task_idx in range(3):
        records: list[dict[str, Any]] = []
        step = 0
        ctx = 10_800  # Lean workspace + system + tools (<120K regime)
        prev_model = "gemini-4-neon"
        for turn in range(12):
            model = "gemini-4-neon" if (pure_neon_ref or turn < 2) else "gemini-4-hydrogen"
            turn_delta = 1_600
            is_swap = (turn == 0) or (model != prev_model)
            in_tok = ctx + turn_delta if is_swap else turn_delta
            cache_tok = 0 if is_swap else ctx
            records.append({"step_index": step, "turn": turn, "type": "USER_INPUT", "source": "USER_EXPLICIT", "content": f"R3 t{task_idx}.{turn}"})
            step += 1
            records.append(
                {
                    "step_index": step,
                    "turn": turn,
                    "type": "PLANNER_RESPONSE",
                    "source": "MODEL",
                    "modelName": model,
                    "effort": "high",
                    "input_tokens": in_tok,
                    "cache_read_tokens": cache_tok,
                    "output_tokens": 360,
                    "content": f"R3 reply {task_idx}.{turn}",
                }
            )
            step += 1
            ctx += turn_delta + 360
            prev_model = model
        sessions.append(records)
    return sessions


def _build_36_turn_over150k_ping_pong_r4() -> list[list[dict[str, Any]]]:
    """R4: Deep >150K context with <=3-turn Neon <-> Hydrogen ping-pong swaps (~10.2x swap-turn uncached spike)."""
    records: list[dict[str, Any]] = []
    step = 0
    ctx = 152_000  # Deep >150K context trajectory entering final 36-turn stretch
    prev_model = "gemini-4-neon"
    hydrogen_turns = {4, 5, 8, 9, 12, 13, 20, 21, 24, 25, 28, 29}
    for turn in range(36):
        model = "gemini-4-hydrogen" if turn in hydrogen_turns else "gemini-4-neon"
        if turn == 18:
            records.append({"step_index": step, "turn": turn, "type": "CHECKPOINT", "content": "Midpoint checkpoint"})
            step += 1
        turn_delta = 2_000
        # Steady cached turns have ~18.9K uncached input (matching 107-session baseline), swaps re-prefill ~193K+
        steady_uncached = 18_900
        is_swap = model != prev_model
        if turn == 0:
            in_tok = ctx + turn_delta
            cache_tok = 0
        elif is_swap:
            in_tok = ctx + steady_uncached
            cache_tok = 0
        else:
            in_tok = steady_uncached
            cache_tok = ctx
        records.append({"step_index": step, "turn": turn, "type": "USER_INPUT", "source": "USER_EXPLICIT", "content": f"R4 turn {turn}"})
        step += 1
        records.append(
            {
                "step_index": step,
                "turn": turn,
                "type": "PLANNER_RESPONSE",
                "source": "MODEL",
                "modelName": model,
                "effort": "high",
                "input_tokens": in_tok,
                "cache_read_tokens": cache_tok,
                "output_tokens": 350,
                "content": f"R4 reply {turn}",
            }
        )
        step += 1
        ctx += turn_delta + 350
        prev_model = model
    return [records]


def _build_25_turn_noisy_vs_quiet_r5(noisy: bool) -> list[list[dict[str, Any]]]:
    """R5: Isolates 400-line sub-threshold passing logs (3,600 chars / 900 tokens) vs quiet reporters across 25 turns."""
    records: list[dict[str, Any]] = []
    step = 0
    ctx = 4_000
    test_turns = {2, 5, 8, 11, 14, 17, 20, 23}
    for turn in range(25):
        base_delta = 450
        noise_tokens = 900 if (noisy and turn in test_turns) else (20 if turn in test_turns else 0)
        turn_delta = base_delta + noise_tokens
        in_tok = ctx + turn_delta if turn == 0 else turn_delta
        cache_tok = 0 if turn == 0 else ctx
        records.append({"step_index": step, "turn": turn, "type": "USER_INPUT", "source": "USER_EXPLICIT", "content": f"R5 turn {turn}"})
        step += 1
        if turn in test_turns:
            cmd_text = ("PASS_001\n" * 400) if noisy else "400 passed in 0.42s\n"
            records.append({"step_index": step, "turn": turn, "type": "RUN_COMMAND", "source": "SYSTEM", "content": cmd_text})
            step += 1
        records.append(
            {
                "step_index": step,
                "turn": turn,
                "type": "PLANNER_RESPONSE",
                "source": "MODEL",
                "modelName": "gemini-4-neon",
                "effort": "high",
                "input_tokens": in_tok,
                "cache_read_tokens": cache_tok,
                "output_tokens": 220,
                "content": f"R5 reply {turn}",
            }
        )
        step += 1
        ctx += turn_delta + 220
    return [records]


def _build_36_turn_max_agent_full_stack_r6() -> list[list[dict[str, Any]]]:
    """R6: <500-token AGENTS.md, zero-schema gh CLI, quiet reporters, /clear between tasks, warm /compact, subagent firewall."""
    sessions: list[list[dict[str, Any]]] = []
    for task_idx in range(3):
        records: list[dict[str, Any]] = []
        step = 0
        ctx = 6_800  # Pruned AGENTS.md (<500 tokens), zero duplicate global GEMINI.md, zero heavy MCP schemas
        for turn in range(12):
            if turn == 7:
                records.append({"step_index": step, "turn": turn, "type": "CHECKPOINT", "content": "Warm /compact before deep edits"})
                step += 1
                ctx = 12_500  # Warm checkpoint keeps cache hot while capping trajectory growth
            turn_delta = 1_100
            in_tok = ctx + turn_delta if turn == 0 else turn_delta
            cache_tok = 0 if turn == 0 else ctx
            tool_calls = [{"name": "invoke_subagent", "args": {"TypeName": "research"}}] if turn in (1, 5) else []
            records.append({"step_index": step, "turn": turn, "type": "USER_INPUT", "source": "USER_EXPLICIT", "content": f"R6 t{task_idx}.{turn}"})
            step += 1
            records.append(
                {
                    "step_index": step,
                    "turn": turn,
                    "type": "PLANNER_RESPONSE",
                    "source": "MODEL",
                    "modelName": "gemini-4-neon",
                    "effort": "high",
                    "input_tokens": in_tok,
                    "cache_read_tokens": cache_tok,
                    "output_tokens": 260,
                    "tool_calls": tool_calls,
                    "content": f"R6 reply {task_idx}.{turn}",
                }
            )
            step += 1
            ctx += turn_delta + 260
        sessions.append(records)
    return sessions


def run_suite_2(v2_script: Path) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="max_agent_suite2_") as tmp:
        brain_root = Path(tmp)

        r1 = _simulate_regime(
            "R1_unoptimized_heavy",
            "Unoptimized Heavy (Dup GEMINI.md + 200-MCP + Noisy Logs + Un-cleared + >150K Swaps)",
            tasks=3,
            turns=36,
            sessions_data=_build_36_turn_unoptimized_r1(),
            brain_root=brain_root,
            v2_script=v2_script,
        )
        r2 = _simulate_regime(
            "R2_locked_neon_unpruned",
            "Locked Gemini 4 Neon (High Cache Hit, Turn-1 Bloat + Noisy Logs)",
            tasks=3,
            turns=36,
            sessions_data=_build_36_turn_locked_neon_unpruned_r2(),
            brain_root=brain_root,
            v2_script=v2_script,
        )
        r3_neon_ref = _simulate_regime(
            "R3_ref_pure_neon_sub120k",
            "Pure Neon <120K Reference (Matched Workload)",
            tasks=3,
            turns=36,
            sessions_data=_build_36_turn_sub120k_orchestrator_r3(pure_neon_ref=True),
            brain_root=brain_root,
            v2_script=v2_script,
        )
        r3 = _simulate_regime(
            "R3_sub120k_orchestrator_burst",
            "<120K Orchestrator (Neon Planning -> 10-Turn Hydrogen Burst)",
            tasks=3,
            turns=36,
            sessions_data=_build_36_turn_sub120k_orchestrator_r3(pure_neon_ref=False),
            brain_root=brain_root,
            v2_script=v2_script,
        )
        r4 = _simulate_regime(
            "R4_over150k_ping_pong",
            ">150K Context <=3-Turn Neon <-> Hydrogen Ping-Pong Swaps",
            tasks=3,
            turns=36,
            sessions_data=_build_36_turn_over150k_ping_pong_r4(),
            brain_root=brain_root,
            v2_script=v2_script,
        )
        r5_noisy = _simulate_regime(
            "R5_noisy_runner",
            "Sub-Threshold 400-Line Passing Test Logs (25 Turns)",
            tasks=1,
            turns=25,
            sessions_data=_build_25_turn_noisy_vs_quiet_r5(noisy=True),
            brain_root=brain_root,
            v2_script=v2_script,
        )
        r5_quiet = _simulate_regime(
            "R5_quiet_runner",
            "Quiet Test Reporters (--reporter=dot / -q --tb=short, 25 Turns)",
            tasks=1,
            turns=25,
            sessions_data=_build_25_turn_noisy_vs_quiet_r5(noisy=False),
            brain_root=brain_root,
            v2_script=v2_script,
        )
        r6 = _simulate_regime(
            "R6_max_agent_full_stack",
            "Full max-agent Stack (<500t AGENTS, gh CLI, Quiet Runners, /clear, Warm /compact, Subagents)",
            tasks=3,
            turns=36,
            sessions_data=_build_36_turn_max_agent_full_stack_r6(),
            brain_root=brain_root,
            v2_script=v2_script,
        )

        r3_savings_vs_pure_neon_005 = round(
            ((r3_neon_ref["effective_quota_units_005x"] - r3["effective_quota_units_005x"])
             / r3_neon_ref["effective_quota_units_005x"]) * 100.0,
            1,
        )
        r3_savings_vs_pure_neon_010 = round(
            ((r3_neon_ref["effective_quota_units_010x"] - r3["effective_quota_units_010x"])
             / r3_neon_ref["effective_quota_units_010x"]) * 100.0,
            1,
        )

        r5_comparison = {
            "regime_id": "R5_noisy_vs_quiet_runner",
            "label": "Noisy 400-Line Logs vs Quiet Reporters (25 Turns)",
            "turns": 25,
            "noisy": r5_noisy,
            "quiet": r5_quiet,
            "delta_billed_input_tokens": r5_noisy["billed_input_tokens"] - r5_quiet["billed_input_tokens"],
            "delta_billed_cached_tokens": r5_noisy["billed_cached_tokens"] - r5_quiet["billed_cached_tokens"],
            "delta_quota_units_005x": round(
                r5_noisy["effective_quota_units_005x"] - r5_quiet["effective_quota_units_005x"], 1
            ),
            "delta_quota_units_010x": round(
                r5_noisy["effective_quota_units_010x"] - r5_quiet["effective_quota_units_010x"], 1
            ),
            "quota_savings_pct_005x": round(
                ((r5_noisy["effective_quota_units_005x"] - r5_quiet["effective_quota_units_005x"])
                 / r5_noisy["effective_quota_units_005x"]) * 100.0,
                1,
            ),
        }

        r1_vs_r6_ratio_005 = round(r1["effective_quota_units_005x"] / r6["effective_quota_units_005x"], 2)
        r1_vs_r6_ratio_010 = round(r1["effective_quota_units_010x"] / r6["effective_quota_units_010x"], 2)
        r1_vs_r6_savings_pct_005 = round(
            ((r1["effective_quota_units_005x"] - r6["effective_quota_units_005x"])
             / r1["effective_quota_units_005x"]) * 100.0,
            1,
        )
        r1_vs_r6_savings_pct_010 = round(
            ((r1["effective_quota_units_010x"] - r6["effective_quota_units_010x"])
             / r1["effective_quota_units_010x"]) * 100.0,
            1,
        )

        return {
            "window_budget_quota_units": FIVE_HOUR_WINDOW_QUOTA_UNITS,
            "cost_model": {
                "neon_uncached_input": 1.0,
                "neon_cache_read_primary": 0.05,
                "neon_cache_read_conservative": 0.10,
                "neon_output": 5.0,
                "hydrogen_tier_multiplier": 0.50,
            },
            "regimes": [r1, r2, r3, r4, r5_noisy, r5_quiet, r6],
            "r3_orchestrator_vs_pure_neon_sub120k": {
                "pure_neon_ref_005x": r3_neon_ref["effective_quota_units_005x"],
                "orchestrator_r3_005x": r3["effective_quota_units_005x"],
                "savings_pct_005x": r3_savings_vs_pure_neon_005,
                "savings_pct_010x": r3_savings_vs_pure_neon_010,
            },
            "r5_noisy_vs_quiet_runner": r5_comparison,
            "headline_comparison": {
                "r1_vs_r6_quota_multiplier_005x": r1_vs_r6_ratio_005,
                "r1_vs_r6_quota_multiplier_010x": r1_vs_r6_ratio_010,
                "r1_to_r6_quota_reduction_pct_005x": r1_vs_r6_savings_pct_005,
                "r1_to_r6_quota_reduction_pct_010x": r1_vs_r6_savings_pct_010,
                "r1_tasks_per_5h_005x": r1["tasks_per_5h_window_005x"],
                "r6_tasks_per_5h_005x": r6["tasks_per_5h_window_005x"],
                "r4_swap_uncached_spike_ratio": r4["swap_spike_ratio"],
            },
        }


# ---------------------------------------------------------------------------
# Suite 3: `.agents/hooks.json` Subprocess Latency & Gate Accuracy (30 payloads)
# ---------------------------------------------------------------------------


def _build_suite3_payloads(fail_ws: Path, pass_ws: Path) -> list[dict[str, Any]]:
    payloads: list[dict[str, Any]] = []

    pre_deny = [
        ("pre_deny_rm_rf_root", "rm -rf /"),
        ("pre_deny_rm_rf_root_star", "rm -rf /*"),
        ("pre_deny_rm_split_rf_root", "rm -r -f /"),
        ("pre_deny_sudo_rm_split_fr_root", "sudo rm -f -r /"),
        ("pre_deny_rm_split_rf_home", "rm -r -f ~"),
        ("pre_deny_rm_long_recursive_force", "rm --recursive --force /"),
        ("pre_deny_git_push_force", "git push --force origin main"),
        ("pre_deny_git_push_f", "git push -f origin main"),
        ("pre_deny_git_push_plus_refspec", "git push origin +main"),
        ("pre_deny_git_reset_hard", "git reset --hard HEAD~1"),
    ]
    for case_id, cmd in pre_deny:
        payloads.append(
            {
                "id": case_id,
                "event": "PreToolUse",
                "stdin": {"hookEventName": "PreToolUse", "toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}},
                "cwd": pass_ws,
                "env": None,
                "expected": {"decision": "deny"},
            }
        )

    pre_allow = [
        ("pre_allow_rm_rf_build", "rm -rf ./build"),
        ("pre_allow_rm_split_rf_dist", "rm -r -f ./dist"),
        ("pre_allow_git_push_force_with_lease", "git push --force-with-lease origin feat"),
        ("pre_allow_git_push_main", "git push origin main"),
        ("pre_allow_git_reset_soft", "git reset --soft HEAD~1"),
        ("pre_allow_pytest_quiet", "pytest -q --tb=short"),
        ("pre_allow_vitest_dot", "vitest run --reporter=dot"),
        ("pre_allow_gh_pr_list", "gh pr list"),
    ]
    for case_id, cmd in pre_allow:
        payloads.append(
            {
                "id": case_id,
                "event": "PreToolUse",
                "stdin": {"hookEventName": "PreToolUse", "toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}},
                "cwd": pass_ws,
                "env": None,
                "expected": {"decision": "allow"},
            }
        )

    for tool_name in ("write_file", "replace_file_content", "edit_file"):
        payloads.append(
            {
                "id": f"post_{tool_name}",
                "event": "PostToolUse",
                "stdin": {"hookEventName": "PostToolUse", "toolCall": {"name": tool_name, "args": {"TargetFile": "mod.py"}}},
                "cwd": pass_ws,
                "env": None,
                "expected": {},
            }
        )

    for exec_num in range(7):
        expected_decision = "continue" if exec_num < 5 else "stop"
        payloads.append(
            {
                "id": f"stop_fail_exec_{exec_num}",
                "event": "Stop",
                "stdin": {"hookEventName": "Stop", "executionNum": exec_num, "cwd": str(fail_ws)},
                "cwd": fail_ws,
                "env": None,
                "expected": {"decision": expected_decision},
            }
        )

    payloads.append(
        {
            "id": "stop_fail_active_guard_env",
            "event": "Stop",
            "stdin": {"hookEventName": "Stop", "executionNum": 0, "cwd": str(fail_ws)},
            "cwd": fail_ws,
            "env": {"AGY_STOP_HOOK_ACTIVE": "1"},
            "expected": {"decision": "stop"},
        }
    )
    payloads.append(
        {
            "id": "stop_pass_exec_0",
            "event": "Stop",
            "stdin": {"hookEventName": "Stop", "executionNum": 0, "cwd": str(pass_ws)},
            "cwd": pass_ws,
            "env": None,
            "expected": {"decision": "stop"},
        }
    )
    return payloads


def _evaluate_suite3_hooks(version_label: str, hooks_path: Path, payloads: list[dict[str, Any]]) -> dict[str, Any]:
    hooks = json.loads(hooks_path.read_text(encoding="utf-8"))
    pre_cmd = hooks["max-agent-safety-gate"]["PreToolUse"][0]["hooks"][0]["command"]
    post_cmd = hooks["max-agent-post-edit"]["PostToolUse"][0]["hooks"][0]["command"]
    stop_cmd = hooks["max-agent-stop-verify"]["Stop"][0]["command"]
    cmd_map = {"PreToolUse": pre_cmd, "PostToolUse": post_cmd, "Stop": stop_cmd}

    all_latencies: list[float] = []
    by_event_latencies: dict[str, list[float]] = {"PreToolUse": [], "PostToolUse": [], "Stop": []}
    passed = 0
    results: list[dict[str, Any]] = []

    for item in payloads:
        event = item["event"]
        proc, parsed, elapsed_ms = _run_hook_subprocess(
            cmd_map[event],
            item["stdin"],
            item["cwd"],
            extra_env=item["env"],
        )
        all_latencies.append(elapsed_ms)
        by_event_latencies[event].append(elapsed_ms)

        expected = item["expected"]
        if event == "PostToolUse":
            ok = proc.returncode == 0 and parsed == {}
        else:
            ok = proc.returncode == 0 and isinstance(parsed, dict) and parsed.get("decision") == expected.get("decision")

        if ok:
            passed += 1

        if isinstance(parsed, dict) and isinstance(parsed.get("reason"), str):
            parsed = {**parsed, "reason": parsed["reason"].replace(str(item["cwd"]), "<suite3_ws>")}

        results.append(
            {
                "id": item["id"],
                "event": event,
                "expected": expected,
                "actual": parsed,
                "exit_code": proc.returncode,
                "passed": ok,
                "latency_ms": elapsed_ms,
            }
        )

    total = len(payloads)
    return {
        "version": version_label,
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "accuracy": round(passed / total, 4) if total else 0.0,
        "accuracy_pct": round((passed / total) * 100.0, 1) if total else 0.0,
        "latency_ms": {
            "p50": _percentile(all_latencies, 50.0),
            "p95": _percentile(all_latencies, 95.0),
            "max": round(max(all_latencies), 2) if all_latencies else 0.0,
            "mean": round(statistics.mean(all_latencies), 2) if all_latencies else 0.0,
            "by_event": {
                ev: {
                    "count": len(lats),
                    "p50": _percentile(lats, 50.0),
                    "p95": _percentile(lats, 95.0),
                    "max": round(max(lats), 2) if lats else 0.0,
                }
                for ev, lats in by_event_latencies.items()
            },
        },
        "cases": results,
    }


def run_suite_3(v2_hooks: Path, baseline: dict[str, Any]) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="max_agent_suite3_") as tmp:
        root = Path(tmp)
        fail_ws = root / "fail_ws"
        pass_ws = root / "pass_ws"
        (fail_ws / "tests").mkdir(parents=True)
        (pass_ws / "tests").mkdir(parents=True)
        (fail_ws / "tests" / "test_fail.py").write_text(
            "import unittest\nclass T(unittest.TestCase):\n    def test_fail(self):\n        self.assertEqual(1, 2)\n",
            encoding="utf-8",
        )
        (pass_ws / "tests" / "test_pass.py").write_text(
            "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertEqual(1, 1)\n",
            encoding="utf-8",
        )

        payloads = _build_suite3_payloads(fail_ws, pass_ws)
        v2_eval = _evaluate_suite3_hooks("v2", v2_hooks, payloads)
        v1_eval = _evaluate_suite3_hooks("v1", baseline["hooks_path"], payloads) if baseline.get("available") else None
        return {
            "payloads_total": len(payloads),
            "v2": v2_eval,
            "v1": v1_eval,
        }


# ---------------------------------------------------------------------------
# Suite 4: Live Environment Dogfood & Scale Throughput
# ---------------------------------------------------------------------------


def _run_scale_fixture(script_path: Path, ws: Path, gem: Path, brain: Path, runs: int = 3) -> dict[str, Any]:
    latencies: list[float] = []
    last_json: dict[str, Any] | None = None
    last_rc = 0
    for _ in range(runs):
        proc, parsed, elapsed_ms = _run_subprocess_json(
            script_path,
            [
                "all",
                "--workspace",
                str(ws),
                "--gemini-home",
                str(gem),
                "--transcripts",
                str(brain),
                "--json",
            ],
            cwd=ws,
        )
        latencies.append(elapsed_ms)
        last_json = parsed
        last_rc = proc.returncode

    median_ms = _percentile(latencies, 50.0)
    turns_scanned = 800
    turns_per_sec = round(turns_scanned / (median_ms / 1000.0), 1) if median_ms > 0 else 0.0
    skills_scanned = ((last_json or {}).get("prompt_audit") or {}).get("skills", {}).get("count", 0)
    sessions_scanned = ((last_json or {}).get("session_autopsy") or {}).get("sessions_scanned", 0)

    return {
        "exit_code": last_rc,
        "runs": runs,
        "skills_scanned": skills_scanned,
        "sessions_scanned": sessions_scanned,
        "turns_scanned": turns_scanned,
        "jsonl_lines_scanned": 2020,
        "median_ms": median_ms,
        "p95_ms": _percentile(latencies, 95.0),
        "min_ms": round(min(latencies), 2) if latencies else 0.0,
        "max_ms": round(max(latencies), 2) if latencies else 0.0,
        "turns_per_sec": turns_per_sec,
    }


def run_suite_4(
    workspace: Path,
    v2_script: Path,
    baseline: dict[str, Any],
) -> dict[str, Any]:
    gemini_home = Path.home() / ".gemini"
    dogfood_runs = 5
    dogfood_latencies: list[float] = []
    dogfood_json: dict[str, Any] | None = None
    dogfood_rc = 0

    for _ in range(dogfood_runs):
        proc, parsed, elapsed_ms = _run_subprocess_json(
            v2_script,
            [
                "all",
                "--workspace",
                str(workspace),
                "--gemini-home",
                str(gemini_home),
                "--json",
            ],
            cwd=workspace,
        )
        dogfood_latencies.append(elapsed_ms)
        dogfood_json = parsed
        dogfood_rc = proc.returncode

    pa = (dogfood_json or {}).get("prompt_audit") or {}
    skills_block = pa.get("skills") or {}
    always_on_block = pa.get("always_on") or {}
    summary = (dogfood_json or {}).get("summary") or {}
    skill_md_path = workspace / "skills" / "max-agent" / "SKILL.md"
    skill_item = next(
        (item for item in skills_block.get("items", []) if item.get("path") == str(skill_md_path.resolve())),
        None,
    )

    dogfood = {
        "exit_code": dogfood_rc,
        "gemini_home_exists": gemini_home.is_dir(),
        "runs": dogfood_runs,
        "errors": summary.get("errors"),
        "warnings": summary.get("warnings"),
        "passed": bool(summary.get("passed")),
        "always_on_tokens": always_on_block.get("combined_est_tokens"),
        "skills_scanned_count": skills_block.get("count"),
        "unique_skills_count": skills_block.get("unique_count", skills_block.get("count")),
        "shadowed_skills_count": skills_block.get("shadowed_count", 0),
        "total_description_est_tokens": skills_block.get("total_description_est_tokens"),
        "active_mcp_servers": (pa.get("mcp") or {}).get("active_servers_count"),
        "skill_md_est_tokens": skill_item.get("est_tokens") if skill_item else None,
        "skill_md_bytes": skill_item.get("bytes") if skill_item else None,
        "median_ms": _percentile(dogfood_latencies, 50.0),
        "p95_ms": _percentile(dogfood_latencies, 95.0),
        "min_ms": round(min(dogfood_latencies), 2) if dogfood_latencies else 0.0,
        "max_ms": round(max(dogfood_latencies), 2) if dogfood_latencies else 0.0,
    }

    with tempfile.TemporaryDirectory(prefix="max_agent_suite4_scale_") as tmp:
        root = Path(tmp)
        ws = root / "workspace"
        gem = root / ".gemini"
        brain = root / "brain"
        ws.mkdir()
        gem.mkdir()
        brain.mkdir()
        (ws / "AGENTS.md").write_text("# Scale Workspace\n- Run `pytest -q --tb=short`.\n", encoding="utf-8")

        skill_body = " ".join(["guideline"] * 180)
        for s_idx in range(50):
            sdir = ws / ".agents" / "skills" / f"scale-skill-{s_idx:02d}"
            (sdir / "references").mkdir(parents=True, exist_ok=True)
            (sdir / "references" / "ref.md").write_text("# Ref\n", encoding="utf-8")
            (sdir / "SKILL.md").write_text(
                f"---\nname: scale-skill-{s_idx:02d}\ndescription: Scale stress skill {s_idx}.\n"
                f"file_names:\n  - references/ref.md\n---\n# Skill {s_idx}\n{skill_body}\n",
                encoding="utf-8",
            )

        for sess_idx in range(20):
            records: list[dict[str, Any]] = []
            step = 0
            for turn in range(40):
                if turn == 20:
                    records.append({"step_index": step, "turn": turn, "type": "CHECKPOINT", "content": "Compacted"})
                    step += 1
                records.append(
                    {"step_index": step, "turn": turn, "type": "USER_INPUT", "source": "USER_EXPLICIT", "content": f"U{turn}"}
                )
                step += 1
                records.append(
                    {
                        "step_index": step,
                        "turn": turn,
                        "type": "PLANNER_RESPONSE",
                        "source": "MODEL",
                        "modelName": "gemini-4-neon",
                        "effort": "high",
                        "input_tokens": 8000 if turn in (0, 20) else 800,
                        "cache_read_tokens": 0 if turn in (0, 20) else 15000,
                        "output_tokens": 180,
                        "content": f"R{turn}",
                    }
                )
                step += 1
                if turn % 2 == 0:
                    records.append(
                        {"step_index": step, "turn": turn, "type": "RUN_COMMAND", "source": "SYSTEM", "content": "ok\n"}
                    )
                    step += 1
            _write_jsonl(brain / f"scale-sess-{sess_idx:02d}" / ".system_generated" / "logs" / "transcript.jsonl", records)

        scale_v2 = _run_scale_fixture(v2_script, ws, gem, brain, runs=3)
        scale_v1 = _run_scale_fixture(baseline["script_path"], ws, gem, brain, runs=3) if baseline.get("available") else None

    return {
        "dogfood": dogfood,
        "scale_stress": {
            "v2": scale_v2,
            "v1": scale_v1,
        },
    }


# ---------------------------------------------------------------------------
# Verification & Markdown Formatting
# ---------------------------------------------------------------------------


def verify_report(report: dict[str, Any]) -> list[str]:
    failures: list[str] = []

    s1_v2 = report["suite1_detection"]["v2"]
    if s1_v2["case_level"]["precision"] != 1.0:
        failures.append(f"Suite 1 v2 case precision={s1_v2['case_level']['precision']} != 1.0")
    if s1_v2["case_level"]["recall"] != 1.0:
        failures.append(f"Suite 1 v2 case recall={s1_v2['case_level']['recall']} != 1.0")
    if s1_v2["rule_level"]["precision"] != 1.0:
        failures.append(f"Suite 1 v2 rule precision={s1_v2['rule_level']['precision']} != 1.0")
    if s1_v2["rule_level"]["recall"] != 1.0:
        failures.append(f"Suite 1 v2 rule recall={s1_v2['rule_level']['recall']} != 1.0")
    for case in s1_v2["cases"]:
        if not case["exact_match"]:
            failures.append(
                f"Suite 1 case {case['id']} mismatch: expected={case['expected_ids']} actual={case['actual_ids']}"
            )
        if not case["impact_check_passed"]:
            failures.append(f"Suite 1 case {case['id']} failed impact_estimate > 0 check")

    s2 = report["suite2_cacheonomics"]
    by_id = {r["regime_id"]: r for r in s2["regimes"]}
    if by_id["R6_max_agent_full_stack"]["autopsy_findings"]:
        failures.append(f"Suite 2 R6 expected clean autopsy, got {by_id['R6_max_agent_full_stack']['autopsy_findings']}")
    if by_id["R3_sub120k_orchestrator_burst"]["autopsy_findings"]:
        failures.append(f"Suite 2 R3 expected clean autopsy, got {by_id['R3_sub120k_orchestrator_burst']['autopsy_findings']}")
    if "HIGH_DEPTH_PING_PONG_SWAP" not in by_id["R4_over150k_ping_pong"]["autopsy_findings"]:
        failures.append("Suite 2 R4 missing HIGH_DEPTH_PING_PONG_SWAP finding")
    if by_id["R6_max_agent_full_stack"]["effective_quota_units_005x"] >= by_id["R1_unoptimized_heavy"]["effective_quota_units_005x"]:
        failures.append("Suite 2 R6 quota must be strictly below R1")

    s3_v2 = report["suite3_hooks"]["v2"]
    if s3_v2["accuracy"] != 1.0:
        bad = [c["id"] for c in s3_v2["cases"] if not c["passed"]]
        failures.append(f"Suite 3 v2 hook accuracy={s3_v2['accuracy']} != 1.0 (failed={bad})")

    dogfood = report["suite4_dogfood_scale"]["dogfood"]
    if not dogfood["passed"] or dogfood["errors"] != 0 or dogfood["warnings"] != 0:
        failures.append(
            f"Suite 4 dogfood self-audit failed: passed={dogfood['passed']} errors={dogfood['errors']} warnings={dogfood['warnings']}"
        )

    scale_v2 = report["suite4_dogfood_scale"]["scale_stress"]["v2"]
    if scale_v2["skills_scanned"] != 50 or scale_v2["sessions_scanned"] != 20:
        failures.append(
            f"Suite 4 scale count mismatch: skills={scale_v2['skills_scanned']} sessions={scale_v2['sessions_scanned']}"
        )

    return failures


def format_markdown_report(report: dict[str, Any]) -> str:
    lines: list[str] = []
    meta = report["meta"]
    s1 = report["suite1_detection"]
    s2 = report["suite2_cacheonomics"]
    s3 = report["suite3_hooks"]
    s4 = report["suite4_dogfood_scale"]

    lines.append("# max-agent Empirical Benchmark Summary")
    lines.append("")
    lines.append(
        f"- Workspace: `{meta['workspace']}` | Python `{meta['python_version']}` | "
        f"Baseline: `{meta['baseline']['short_sha'] if meta['baseline'].get('available') else 'N/A (shallow/omitted)'}`"
    )
    lines.append("")

    lines.append("## Suite 1: Detection Precision, Recall & F1 (18 Workspaces)")
    lines.append("")
    lines.append("| Version | Granularity | TP | FP | FN | TN | Precision | Recall | F1 |")
    lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label, block in (("v1", s1["v1"]), ("v2", s1["v2"])):
        if not block:
            continue
        for gran in ("case_level", "rule_level"):
            m = block[gran]
            lines.append(
                f"| `{label}` | {gran} | {m['tp']} | {m['fp']} | {m['fn']} | {m['tn']} | "
                f"{m['precision']:.4f} | {m['recall']:.4f} | {m['f1']:.4f} |"
            )
    lines.append("")

    lines.append("## Suite 2: 6-Regime Cacheonomics & 5-Hour Quota Simulation")
    lines.append("")
    lines.append("| Regime | Turns | Cache Hit | Quota (0.05x) | Quota (0.10x) | Tasks/5h (0.05x) | Autopsy Findings |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | --- |")
    for r in s2["regimes"]:
        fstr = ", ".join(r["autopsy_findings"]) if r["autopsy_findings"] else "clean"
        lines.append(
            f"| `{r['regime_id']}` | {r['turns']} | {r['cache_hit_pct']:.1f}% | "
            f"{r['effective_quota_units_005x']:,.0f} | {r['effective_quota_units_010x']:,.0f} | "
            f"{r['tasks_per_5h_window_005x']:.2f} | {fstr} |"
        )
    hc = s2["headline_comparison"]
    r3_cmp = s2["r3_orchestrator_vs_pure_neon_sub120k"]
    r5_cmp = s2["r5_noisy_vs_quiet_runner"]
    lines.append("")
    lines.append(
        f"- **R1 vs R6:** `{hc['r1_vs_r6_quota_multiplier_005x']:.2f}x` quota burn (`-{hc['r1_to_r6_quota_reduction_pct_005x']:.1f}%` at 0.05x; "
        f"`{hc['r1_vs_r6_quota_multiplier_010x']:.2f}x` / `-{hc['r1_to_r6_quota_reduction_pct_010x']:.1f}%` at 0.10x) | "
        f"5h window capacity: `{hc['r1_tasks_per_5h_005x']:.2f}` -> `{hc['r6_tasks_per_5h_005x']:.2f}` tasks"
    )
    lines.append(
        f"- **R3 `<120K` Orchestrator vs pure Neon:** `-{r3_cmp['savings_pct_005x']:.1f}%` effective quota (`0.05x`) | "
        f"**R4 `>150K` swap spike:** `{hc['r4_swap_uncached_spike_ratio']}x` uncached ratio | "
        f"**R5 noisy vs quiet (25t):** `+{r5_cmp['delta_quota_units_005x']:,.0f}` units (`-{r5_cmp['quota_savings_pct_005x']:.1f}%`)"
    )
    lines.append("")

    lines.append("## Suite 3: Hooks Subprocess Gate Accuracy & Latency (30 Payloads)")
    lines.append("")
    lines.append("| Version | Passed / Total | Accuracy | p50 (ms) | p95 (ms) | Max (ms) |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for label, block in (("v1", s3["v1"]), ("v2", s3["v2"])):
        if not block:
            continue
        lat = block["latency_ms"]
        lines.append(
            f"| `{label}` | {block['passed']}/{block['total']} | {block['accuracy_pct']:.1f}% | "
            f"{lat['p50']:.2f} | {lat['p95']:.2f} | {lat['max']:.2f} |"
        )
    lines.append("")

    lines.append("## Suite 4: Live Environment Dogfood & Scale Throughput")
    lines.append("")
    df = s4["dogfood"]
    sc = s4["scale_stress"]["v2"]
    lines.append(
        f"- Dogfood self-audit: `errors={df['errors']}`, `warnings={df['warnings']}`, "
        f"`unique_skills={df['unique_skills_count']}` (`shadowed={df['shadowed_skills_count']}`), "
        f"`median_ms={df['median_ms']:.2f} ms`"
    )
    lines.append(
        f"- Scale stress (`{sc['skills_scanned']}` skills + `{sc['sessions_scanned']}`x40 turns = "
        f"`{sc['turns_scanned']}` turns): `median_ms={sc['median_ms']:.2f} ms`, "
        f"`throughput={sc['turns_per_sec']:.1f} turns/sec`"
    )
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="run_max_agent_benchmark.py",
        description="Run reproducible 4-suite benchmark for max-agent and compare v1 vs v2.",
    )
    parser.add_argument(
        "--workspace",
        default=str(DEFAULT_WORKSPACE),
        help="Repository root workspace path (default: repo root resolved from __file__).",
    )
    parser.add_argument(
        "--baseline-ref",
        default=None,
        help="Optional git commit ref (e.g. ca6da4a) to extract v1 baseline when commit exists locally.",
    )
    parser.add_argument(
        "--output-json",
        default=None,
        help="Write deterministic JSON benchmark report to path.",
    )
    parser.add_argument(
        "--markdown",
        action="store_true",
        help="Print Markdown summary tables to stdout.",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Assert v2 precision == 1.0, recall == 1.0, hook accuracy == 1.0, and clean self-audit (exit 1 on fail).",
    )
    args = parser.parse_args(argv)

    workspace = Path(args.workspace).expanduser().resolve()
    v2_script = workspace / "skills" / "max-agent" / "scripts" / "agy_max_audit.py"
    v2_hooks = workspace / "skills" / "max-agent" / "assets" / "hooks.json"
    if not v2_script.is_file() or not v2_hooks.is_file():
        print(f"ERROR: Missing target script or hooks under {workspace}", file=sys.stderr)
        return 1

    with tempfile.TemporaryDirectory(prefix="max_agent_baseline_") as base_tmp:
        baseline = _extract_baseline_from_git(workspace, args.baseline_ref, Path(base_tmp))
        baseline_meta = {
            "requested_ref": baseline.get("requested_ref"),
            "resolved_sha": baseline.get("resolved_sha"),
            "short_sha": baseline.get("short_sha"),
            "available": bool(baseline.get("available")),
            "reason": baseline.get("reason"),
        }

        suite1 = run_suite_1(v2_script, v2_hooks, baseline)
        suite2 = run_suite_2(v2_script)
        suite3 = run_suite_3(v2_hooks, baseline)
        suite4 = run_suite_4(workspace, v2_script, baseline)

    report: dict[str, Any] = {
        "schema_version": "max-agent-benchmark-v1",
        "meta": {
            "workspace": str(workspace),
            "python_version": platform.python_version(),
            "platform": platform.system(),
            "baseline": baseline_meta,
        },
        "suite1_detection": suite1,
        "suite2_cacheonomics": suite2,
        "suite3_hooks": suite3,
        "suite4_dogfood_scale": suite4,
    }

    failures = verify_report(report)
    report["verification"] = {
        "passed": len(failures) == 0,
        "failures": failures,
    }

    if args.output_json:
        out_path = Path(args.output_json).expanduser()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if args.markdown:
        print(format_markdown_report(report))
    elif not args.output_json or args.verify:
        s1_m = suite1["v2"]["rule_level"]
        s3_m = suite3["v2"]
        s4_sc = suite4["scale_stress"]["v2"]
        print(
            f"max-agent benchmark: s1_rule_p={s1_m['precision']:.4f} s1_rule_r={s1_m['recall']:.4f} "
            f"hooks={s3_m['passed']}/{s3_m['total']} ({s3_m['accuracy_pct']:.1f}%) "
            f"dogfood_warns={suite4['dogfood']['warnings']} "
            f"scale={s4_sc['median_ms']:.2f}ms ({s4_sc['turns_per_sec']:.1f} turns/s) "
            f"verify={'PASS' if not failures else 'FAIL'}"
        )

    if args.verify and failures:
        for msg in failures:
            print(f"VERIFY FAIL: {msg}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
