#!/usr/bin/env python3
"""Unit and integration tests for agy_max_audit.py and assets/hooks.json."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "skills" / "max-agent" / "scripts" / "agy_max_audit.py"
HOOKS_PATH = REPO_ROOT / "skills" / "max-agent" / "assets" / "hooks.json"


def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        cwd=str(cwd or REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )


def run_hook_command(command: str, payload: dict[str, object], cwd: Path) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k != "AGY_STOP_HOOK_ACTIVE"}
    return subprocess.run(
        command,
        shell=True,
        input=json.dumps(payload),
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


class TestAgyMaxAudit(unittest.TestCase):
    def test_script_is_executable_with_python3_shebang(self) -> None:
        self.assertTrue(SCRIPT_PATH.is_file())
        first_line = SCRIPT_PATH.read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(first_line, "#!/usr/bin/env python3")
        self.assertTrue(os.access(SCRIPT_PATH, os.X_OK), "agy_max_audit.py must be chmod +x")

    def test_clean_workspace_exits_zero_with_fail_on_warn(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            ws.mkdir()
            gem.mkdir()

            res = run_cli(
                "all",
                "--workspace",
                str(ws),
                "--gemini-home",
                str(gem),
                "--json",
                "--fail-on-warn",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            self.assertTrue(data["summary"]["passed"])
            self.assertEqual(data["summary"]["warnings"], 0)
            self.assertEqual(data["summary"]["errors"], 0)
            self.assertEqual(data["findings"], [])

    def test_duplicate_global_gemini_md_cold_start_trap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            (ws).mkdir()
            (gem / "config").mkdir(parents=True)

            (gem / "GEMINI.md").write_text("Line A\nLine B\nLine C\n", encoding="utf-8")
            (gem / "config" / "GEMINI.md").write_text("Line A\nLine B\nLine D\n", encoding="utf-8")

            res = run_cli("prompt-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            self.assertEqual(res.returncode, 0)
            data = json.loads(res.stdout)
            dup = data["prompt_audit"]["always_on"]["duplicate_global_gemini"]
            self.assertTrue(dup["detected"])
            self.assertEqual(dup["overlap_pct"], 50.0)
            ids = [f["id"] for f in data["findings"]]
            self.assertIn("DUPLICATE_GLOBAL_GEMINI_MD", ids)
            msg = next(f["message"] for f in data["findings"] if f["id"] == "DUPLICATE_GLOBAL_GEMINI_MD")
            self.assertIn("Turn 1", msg)

    def test_always_on_single_and_combined_bloat(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            ws.mkdir()
            gem.mkdir()

            # ~600 words -> >780 est. tokens (>500 single limit); two files -> >1,500 (>1,000 combined)
            filler = " ".join(["architecture"] * 600)
            (ws / "AGENTS.md").write_text(f"# Project Facts\n{filler}\n", encoding="utf-8")
            (ws / "GEMINI.md").write_text(f"# Extra Facts\n{filler}\n", encoding="utf-8")

            res = run_cli("prompt-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            self.assertEqual(res.returncode, 0)
            data = json.loads(res.stdout)
            ids = [f["id"] for f in data["findings"]]
            self.assertEqual(ids.count("ALWAYS_ON_FILE_BLOAT"), 2)
            self.assertIn("ALWAYS_ON_COMBINED_BLOAT", ids)
            self.assertGreater(data["prompt_audit"]["always_on"]["combined_est_tokens"], 1000)

    def test_situational_bloat_and_aggressive_shouting_directives(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            ws.mkdir()
            gem.mkdir()

            (ws / "AGENTS.md").write_text(
                "# Core\n"
                "IMPORTANT! Read every file carefully.\n"
                "NEVER DO THIS! Do not mutate prod.\n\n"
                "## Database Migrations\n"
                "CRITICAL! Run alembic upgrade head carefully.\n\n"
                "## CSS and UI Styling\n"
                "MUST ALWAYS use Tailwind design tokens.\n\n"
                "## Release Playbook\n"
                "Follow the PR template and deployment checklist.\n",
                encoding="utf-8",
            )

            res = run_cli("prompt-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            self.assertEqual(res.returncode, 0)
            data = json.loads(res.stdout)
            by_id = {f["id"]: f for f in data["findings"]}
            self.assertIn("SITUATIONAL_RULE_BLOAT", by_id)
            self.assertIn("AGGRESSIVE_LEGACY_DIRECTIVES", by_id)
            topics = by_id["SITUATIONAL_RULE_BLOAT"]["metrics"]["topics"]
            self.assertIn("migrations", topics)
            self.assertIn("css-ui-styling", topics)
            self.assertIn("release-playbook", topics)
            directives = by_id["AGGRESSIVE_LEGACY_DIRECTIVES"]["metrics"]["directives"]
            self.assertIn("IMPORTANT!", directives)
            self.assertIn("CRITICAL!", directives)
            self.assertIn("MUST ALWAYS", directives)

    def test_skill_truncation_warning_and_missing_file_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            skill_dir = ws / ".agents" / "skills" / "bloated-skill"
            (skill_dir / "references").mkdir(parents=True)
            gem.mkdir()

            (skill_dir / "references" / "present.md").write_text("# Present\n", encoding="utf-8")
            long_body = " ".join(["instruction"] * 4200)  # >5,460 est. tokens
            (skill_dir / "SKILL.md").write_text(
                "---\n"
                "name: bloated-skill\n"
                "description: Detect oversized skills and missing bundled files.\n"
                "file_names:\n"
                "  - references/present.md\n"
                "  - references/missing.md\n"
                "  - scripts/nonexistent.py\n"
                "---\n"
                f"# Bloated Skill\n{long_body}\n",
                encoding="utf-8",
            )

            res = run_cli("prompt-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            self.assertEqual(res.returncode, 0)
            data = json.loads(res.stdout)
            by_id = {f["id"]: f for f in data["findings"]}
            self.assertIn("SKILL_TRUNCATION_RISK", by_id)
            self.assertIn("SKILL_MISSING_RESOURCE", by_id)
            self.assertEqual(by_id["SKILL_MISSING_RESOURCE"]["severity"], "error")
            missing = by_id["SKILL_MISSING_RESOURCE"]["metrics"]["missing_file_names"]
            self.assertEqual(missing, ["references/missing.md", "scripts/nonexistent.py"])

    def test_skill_descriptions_budget_exceeded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            skills_root = ws / "skills"
            gem.mkdir()

            desc_words = " ".join(["trigger"] * 900)  # ~1,170 tokens per skill * 4 = ~4,680 > 4,000
            for idx in range(4):
                sdir = skills_root / f"skill-{idx}"
                sdir.mkdir(parents=True)
                (sdir / "SKILL.md").write_text(
                    f"---\nname: skill-{idx}\ndescription: >\n  {desc_words}\n---\n# Skill {idx}\n",
                    encoding="utf-8",
                )

            res = run_cli("prompt-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            data = json.loads(res.stdout)
            ids = [f["id"] for f in data["findings"]]
            self.assertIn("SKILL_DESCRIPTIONS_BUDGET_EXCEEDED", ids)
            self.assertGreater(data["prompt_audit"]["skills"]["total_description_est_tokens"], 4000)

    def test_mcp_cli_replaceable_and_high_server_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            (ws / ".agents").mkdir(parents=True)
            (gem / "config").mkdir(parents=True)

            (ws / ".agents" / "mcp_config.json").write_text(
                json.dumps(
                    {
                        "mcpServers": {
                            "github": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-github"], "eager": True},
                            "aws-tools": {"command": "uvx", "args": ["aws-mcp-server"]},
                            "fs": {"command": "npx", "args": ["@modelcontextprotocol/server-filesystem", "."]},
                        }
                    }
                ),
                encoding="utf-8",
            )
            (gem / "config" / "settings.json").write_text(
                json.dumps(
                    {
                        "mcpServers": {
                            "gcloud": {"command": "gcloud-mcp"},
                            "git-helper": {"command": "mcp-server-git"},
                            "custom-db": {"command": "db-mcp"},
                            "disabled-aws": {"command": "aws-mcp", "disabled": True},
                        }
                    }
                ),
                encoding="utf-8",
            )

            res = run_cli("prompt-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            data = json.loads(res.stdout)
            self.assertEqual(data["prompt_audit"]["mcp"]["active_servers_count"], 6)
            ids = [f["id"] for f in data["findings"]]
            self.assertIn("MCP_SERVER_COUNT_HIGH", ids)
            cli_cats = {h["category"] for h in data["prompt_audit"]["mcp"]["cli_replaceable"]}
            self.assertEqual(cli_cats, {"github", "aws", "filesystem", "gcloud", "git"})

    def test_output_audit_detects_noisy_commands_and_accepts_quiet_ones(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            (ws / ".agents").mkdir(parents=True)
            gem.mkdir()

            (ws / "package.json").write_text(
                json.dumps(
                    {
                        "scripts": {
                            "test:noisy-vitest": "vitest run",
                            "test:quiet-vitest": "vitest run --reporter=dot",
                            "test:noisy-jest": "jest src/",
                            "test:quiet-jest": "jest --silent src/",
                        }
                    }
                ),
                encoding="utf-8",
            )
            (ws / "pyproject.toml").write_text(
                "[tool.pytest.ini_options]\naddopts = \"-v\"\n",
                encoding="utf-8",
            )
            (ws / "Makefile").write_text(
                "test-go:\n\tgo test -v ./...\n"
                "test-go-ok:\n\tgo test ./...\n"
                "test-rust:\n\tcargo test\n"
                "test-rust-ok:\n\tcargo test -q\n",
                encoding="utf-8",
            )
            (ws / "AGENTS.md").write_text("Run `pytest tests/` after edits.\n", encoding="utf-8")
            (ws / ".agents" / "hooks.json").write_text(
                json.dumps({"check": {"Stop": [{"type": "command", "command": "python3 -m pytest"}]}}),
                encoding="utf-8",
            )

            res = run_cli("output-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            data = json.loads(res.stdout)
            tools_flagged = [f["metrics"]["tool"] for f in data["findings"]]
            self.assertIn("vitest", tools_flagged)
            self.assertIn("jest", tools_flagged)
            self.assertIn("pytest", tools_flagged)
            self.assertIn("go test", tools_flagged)
            self.assertIn("cargo test", tools_flagged)
            # Specifically verify quiet variants were NOT flagged (1 vitest, 1 jest, 1 go test, 1 cargo test)
            self.assertEqual(tools_flagged.count("vitest"), 1)
            self.assertEqual(tools_flagged.count("jest"), 1)
            self.assertEqual(tools_flagged.count("go test"), 1)
            self.assertEqual(tools_flagged.count("cargo test"), 1)
            self.assertEqual(tools_flagged.count("pytest"), 3)

    def test_session_autopsy_endless_session_and_large_tool_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            log_dir = root / "brain" / "sess-endless-1" / ".system_generated" / "logs"
            ws.mkdir()
            gem.mkdir()
            log_dir.mkdir(parents=True)

            lines: list[str] = []
            step = 0
            for turn in range(34):
                lines.append(
                    json.dumps(
                        {
                            "step_index": step,
                            "type": "USER_INPUT",
                            "source": "USER_EXPLICIT",
                            "content": f"<USER_REQUEST>Turn {turn} work</USER_REQUEST>",
                        }
                    )
                )
                step += 1
                lines.append(
                    json.dumps(
                        {
                            "step_index": step,
                            "type": "PLANNER_RESPONSE",
                            "source": "MODEL",
                            "modelName": "gemini-4-neon-high",
                            "content": f"Response {turn}",
                            "tool_calls": [{"name": "invoke_subagent", "args": {"TypeName": "research"}}] if turn == 0 else [],
                        }
                    )
                )
                step += 1

            # Inject large (>4,000 chars) non-subagent tool output
            lines.append(
                json.dumps(
                    {
                        "step_index": step,
                        "type": "RUN_COMMAND",
                        "source": "SYSTEM",
                        "content": "PASS line\n" * 600,  # 6,000 chars
                    }
                )
            )
            (log_dir / "transcript.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

            res = run_cli(
                "session-autopsy",
                "--workspace",
                str(ws),
                "--gemini-home",
                str(gem),
                "--transcripts",
                str(root / "brain"),
                "--json",
            )
            self.assertEqual(res.returncode, 0)
            data = json.loads(res.stdout)
            sa = data["session_autopsy"]
            self.assertEqual(sa["sessions_scanned"], 1)
            sess = sa["sessions"][0]
            self.assertEqual(sess["session_id"], "sess-endless-1")
            self.assertEqual(sess["turn_count"], 34)
            self.assertTrue(sess["monotonic"])
            self.assertEqual(sess["subagent_calls"], 1)
            self.assertEqual(sess["large_tool_outputs_count"], 1)
            self.assertGreater(sess["trajectory_samples"][-1]["cumulative_bytes"], sess["trajectory_samples"][0]["cumulative_bytes"])

            ids = [f["id"] for f in data["findings"]]
            self.assertIn("ENDLESS_UNCOMPACTED_SESSION", ids)
            self.assertIn("LARGE_UNDELEGATED_TOOL_OUTPUT", ids)

    def test_session_autopsy_compacted_session_and_model_swap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            log_dir = root / "brain" / "sess-swap-2" / ".system_generated" / "logs"
            ws.mkdir()
            gem.mkdir()
            log_dir.mkdir(parents=True)

            lines: list[str] = []
            for idx in range(32):
                lines.append(
                    json.dumps(
                        {
                            "step_index": idx,
                            "type": "PLANNER_RESPONSE",
                            "modelName": "gemini-4-neon" if idx < 16 else "gemini-4-hydrogen",
                            "effort": "high" if idx < 16 else "medium",
                            "content": "step text",
                        }
                    )
                )
                if idx == 15:
                    lines.append(json.dumps({"step_index": 999, "type": "CHECKPOINT", "content": "Compacted"}))

            (log_dir / "transcript.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

            res = run_cli(
                "session-autopsy",
                "--workspace",
                str(ws),
                "--gemini-home",
                str(gem),
                "--transcripts",
                str(root / "brain"),
                "--json",
            )
            data = json.loads(res.stdout)
            sess = data["session_autopsy"]["sessions"][0]
            self.assertEqual(sess["compaction_resets"], 1)
            self.assertFalse(sess["monotonic"])
            self.assertEqual(sess["model_or_effort_swaps"], 2)
            ids = [f["id"] for f in data["findings"]]
            self.assertNotIn("ENDLESS_UNCOMPACTED_SESSION", ids)
            self.assertIn("MID_SESSION_MODEL_OR_EFFORT_SWAP", ids)

    def test_session_autopsy_missing_and_empty_transcripts_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            missing = root / "does-not-exist"
            res_missing = run_cli("session-autopsy", "--transcripts", str(missing), "--json", "--fail-on-warn")
            self.assertEqual(res_missing.returncode, 0)
            data_missing = json.loads(res_missing.stdout)
            self.assertFalse(data_missing["session_autopsy"]["dir_exists"])
            self.assertEqual(data_missing["session_autopsy"]["sessions_scanned"], 0)

            empty = root / "empty-brain"
            empty.mkdir()
            res_empty = run_cli("session-autopsy", "--transcripts", str(empty), "--json", "--fail-on-warn")
            self.assertEqual(res_empty.returncode, 0)
            data_empty = json.loads(res_empty.stdout)
            self.assertTrue(data_empty["session_autopsy"]["dir_exists"])
            self.assertEqual(data_empty["session_autopsy"]["sessions_scanned"], 0)

    def test_omitted_subcommand_defaults_to_all_and_fail_on_warn_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            ws.mkdir()
            gem.mkdir()
            (ws / "AGENTS.md").write_text("IMPORTANT! Always run `pytest`.\n", encoding="utf-8")

            # Without subcommand -> runs `all`
            res_ok = run_cli("--workspace", str(ws), "--gemini-home", str(gem), "--json")
            self.assertEqual(res_ok.returncode, 0)
            data = json.loads(res_ok.stdout)
            self.assertEqual(data["command"], "all")
            self.assertIn("prompt_audit", data)
            self.assertIn("output_audit", data)
            self.assertIn("session_autopsy", data)
            self.assertFalse(data["summary"]["passed"])
            self.assertGreater(data["summary"]["warnings"], 0)

            # With --fail-on-warn -> exits 1
            res_fail = run_cli("--workspace", str(ws), "--gemini-home", str(gem), "--json", "--fail-on-warn")
            self.assertEqual(res_fail.returncode, 1)

    def test_session_autopsy_discovers_antigravity_cli_brain_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            cli_logs = gem / "antigravity-cli" / "brain" / "cli-sess-1" / ".system_generated" / "logs"
            ws.mkdir()
            cli_logs.mkdir(parents=True)
            (cli_logs / "transcript.jsonl").write_text(
                json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "hi"}) + "\n",
                encoding="utf-8",
            )

            res = run_cli("session-autopsy", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            self.assertEqual(data["session_autopsy"]["sessions_scanned"], 1)
            self.assertEqual(data["session_autopsy"]["sessions"][0]["session_id"], "cli-sess-1")

    def test_hooks_json_pre_tool_use_and_post_tool_use_contracts(self) -> None:
        hooks = json.loads(HOOKS_PATH.read_text(encoding="utf-8"))
        self.assertIn("max-agent-safety-gate", hooks)
        self.assertIn("max-agent-post-edit", hooks)
        self.assertIn("max-agent-stop-verify", hooks)

        pre_cmd = hooks["max-agent-safety-gate"]["PreToolUse"][0]["hooks"][0]["command"]
        post_cmd = hooks["max-agent-post-edit"]["PostToolUse"][0]["hooks"][0]["command"]

        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            for dangerous in ["rm -rf /", "git push --force origin main", "git reset --hard HEAD~1"]:
                res = run_hook_command(
                    pre_cmd,
                    {"hookEventName": "PreToolUse", "toolCall": {"name": "run_command", "args": {"CommandLine": dangerous}}},
                    cwd,
                )
                self.assertEqual(res.returncode, 0, res.stderr)
                out = json.loads(res.stdout)
                self.assertEqual(out.get("decision"), "deny", f"Expected deny for {dangerous}: {out}")
                self.assertTrue(out.get("reason"))

            for safe in ["pytest -q --tb=short", "git push --force-with-lease origin feat", "rm -rf ./build"]:
                res = run_hook_command(
                    pre_cmd,
                    {"hookEventName": "PreToolUse", "toolCall": {"name": "run_command", "args": {"CommandLine": safe}}},
                    cwd,
                )
                self.assertEqual(res.returncode, 0, res.stderr)
                out = json.loads(res.stdout)
                self.assertEqual(out.get("decision"), "allow", f"Expected allow for {safe}: {out}")

            post_res = run_hook_command(
                post_cmd,
                {"hookEventName": "PostToolUse", "toolCall": {"name": "write_file", "args": {"Path": "foo.py"}}},
                cwd,
            )
            self.assertEqual(post_res.returncode, 0, post_res.stderr)
            self.assertEqual(json.loads(post_res.stdout), {})

    def test_hooks_json_stop_gate_and_execution_num_retry_cap(self) -> None:
        hooks = json.loads(HOOKS_PATH.read_text(encoding="utf-8"))
        stop_cmd = hooks["max-agent-stop-verify"]["Stop"][0]["command"]

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            tests_dir = ws / "tests"
            tests_dir.mkdir()
            test_file = tests_dir / "test_demo.py"

            # 1. Failing test + executionNum 0 -> {"decision": "continue", "reason": ...}
            test_file.write_text(
                "import unittest\nclass T(unittest.TestCase):\n    def test_fail(self):\n        self.assertEqual(1, 2)\n",
                encoding="utf-8",
            )
            res_cont = run_hook_command(stop_cmd, {"hookEventName": "Stop", "executionNum": 0, "cwd": str(ws)}, ws)
            self.assertEqual(res_cont.returncode, 0, res_cont.stderr)
            out_cont = json.loads(res_cont.stdout)
            self.assertEqual(out_cont.get("decision"), "continue")
            self.assertIn("Verification failed", out_cont.get("reason", ""))

            # 2. Same failing test + executionNum 5 -> capped at {"decision": "stop"}
            res_cap = run_hook_command(stop_cmd, {"hookEventName": "Stop", "executionNum": 5, "cwd": str(ws)}, ws)
            self.assertEqual(res_cap.returncode, 0, res_cap.stderr)
            out_cap = json.loads(res_cap.stdout)
            self.assertEqual(out_cap, {"decision": "stop"})

            # 3. Passing test + executionNum 0 -> {"decision": "stop"}
            test_file.write_text(
                "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertEqual(1, 1)\n",
                encoding="utf-8",
            )
            res_pass = run_hook_command(stop_cmd, {"hookEventName": "Stop", "executionNum": 0, "cwd": str(ws)}, ws)
            self.assertEqual(res_pass.returncode, 0, res_pass.stderr)
            out_pass = json.loads(res_pass.stdout)
            self.assertEqual(out_pass, {"decision": "stop"})

            # Ensure hooks.json avoids PreInvocation metadata.user_markdown panic
            raw_hooks = HOOKS_PATH.read_text(encoding="utf-8")
            self.assertNotIn("user_markdown", raw_hooks)

    def test_rules_byte_cap_and_duplicate_global_agents_md(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            (ws / ".agents" / "rules").mkdir(parents=True)
            (gem / "config").mkdir(parents=True)

            (gem / "AGENTS.md").write_text("Shared rule\n", encoding="utf-8")
            (gem / "config" / "AGENTS.md").write_text("Shared rule\n", encoding="utf-8")
            (ws / ".agents" / "rules" / "huge.md").write_text("x" * 25000, encoding="utf-8")

            res = run_cli("prompt-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            ids = [f["id"] for f in data["findings"]]
            self.assertIn("DUPLICATE_GLOBAL_AGENTS_MD", ids)
            self.assertIn("RULE_FILE_BYTE_CAP_EXCEEDED", ids)

    def test_session_autopsy_cache_hit_pct_telemetry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log_dir = root / "brain" / "sess-cache-1" / ".system_generated" / "logs"
            log_dir.mkdir(parents=True)
            (log_dir / "transcript.jsonl").write_text(
                "\n".join(
                    [
                        json.dumps({"step_index": 0, "type": "PLANNER_RESPONSE", "input_tokens": 1000, "cache_read_tokens": 9000, "output_tokens": 200}),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            res = run_cli("session-autopsy", "--transcripts", str(root / "brain"), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            sess = data["session_autopsy"]["sessions"][0]
            self.assertEqual(sess["logged_input_tokens"], 1000)
            self.assertEqual(sess["logged_cache_read_tokens"], 9000)
            self.assertEqual(sess["cache_hit_pct"], 90.0)

    def test_rules_20k_budget_and_always_on_rule_bloat(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            (ws / ".agents" / "rules").mkdir(parents=True)
            (gem / "config" / "rules").mkdir(parents=True)

            # Workspace AGENTS.md (450 words -> ~585 tokens, <= 1000 alone, >500 single)
            # Better: keep AGENTS.md at 380 words (~494 tokens <= 500) + always_on rule at 400 words (~520? >500)
            # Let's keep both < 500 single so ONLY ALWAYS_ON_COMBINED_BLOAT triggers from combining them!
            (ws / "AGENTS.md").write_text(" ".join(["fact"] * 380) + "\n", encoding="utf-8")
            (ws / ".agents" / "rules" / "core.md").write_text(
                "---\ntrigger: always_on\n---\n" + " ".join(["rule"] * 420) + "\n",
                encoding="utf-8",
            )
            # Add scoped rules across workspace and global config/rules pushing total > 20,000 tokens
            # Each file ~4,200 words (~5,460 tokens, ~21KB < 24KB byte cap) x 4 = ~21,840 > 20,000
            for idx in range(3):
                (ws / ".agents" / "rules" / f"topic-{idx}.md").write_text(
                    "---\ntrigger: model_decision\n---\n" + " ".join(["guideline"] * 3800) + "\n",
                    encoding="utf-8",
                )
            (gem / "config" / "rules" / "global-topic.md").write_text(
                "---\ntrigger: glob\nglobs: ['*.py']\n---\n" + " ".join(["globalrule"] * 3800) + "\n",
                encoding="utf-8",
            )

            res = run_cli("prompt-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            ids = [f["id"] for f in data["findings"]]
            self.assertIn("RULES_BUDGET_EXCEEDED", ids)
            self.assertIn("ALWAYS_ON_COMBINED_BLOAT", ids)
            self.assertGreater(data["prompt_audit"]["rules"]["total_est_tokens"], 20000)
            self.assertGreater(data["prompt_audit"]["always_on"]["combined_est_tokens"], 1000)

    def test_situational_bloat_pointer_exemption_vs_real_bloat(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            ws.mkdir()
            gem.mkdir()

            # 1. Pure short pointers to .agents/rules/ and .agents/skills/ -> zero situational bloat
            (ws / "AGENTS.md").write_text(
                "# Workspace Invariants\n"
                "- Tests: `pytest -q --tb=short`\n"
                "- Migrations rules live in `.agents/rules/migrations.md`.\n\n"
                "## Deployment\n"
                "See `.agents/skills/deploy/SKILL.md` for release checklist.\n",
                encoding="utf-8",
            )
            res_clean = run_cli("prompt-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            self.assertEqual(res_clean.returncode, 0, res_clean.stderr)
            clean_ids = [f["id"] for f in json.loads(res_clean.stdout)["findings"]]
            self.assertNotIn("SITUATIONAL_RULE_BLOAT", clean_ids)

            # 2. Mixed section with non-pointer situational instructions still gets flagged
            (ws / "AGENTS.md").write_text(
                "# Workspace Invariants\n"
                "- Migrations rules live in `.agents/rules/migrations.md`.\n"
                "- Use Tailwind design tokens and CSS color palette everywhere.\n",
                encoding="utf-8",
            )
            res_dirty = run_cli("prompt-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            dirty_data = json.loads(res_dirty.stdout)
            by_id = {f["id"]: f for f in dirty_data["findings"]}
            self.assertIn("SITUATIONAL_RULE_BLOAT", by_id)
            self.assertEqual(by_id["SITUATIONAL_RULE_BLOAT"]["metrics"]["topics"], ["css-ui-styling"])

    def test_skills_catalog_deduplication_by_name_still_checks_shadowed_resources(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            ws_skill = ws / "skills" / "shared-skill"
            glob_skill = gem / "skills" / "shared-skill"
            ws_skill.mkdir(parents=True)
            glob_skill.mkdir(parents=True)

            # Each description is ~1,900 words (~2,470 tokens). Together = ~4,940 > 4,000, deduplicated = ~2,470 <= 4,000!
            ws_desc = " ".join(["wtag"] * 1900)
            glob_desc = " ".join(["gtag"] * 1900)
            (ws_skill / "SKILL.md").write_text(
                f"---\nname: shared-skill\ndescription: >\n  {ws_desc}\n---\n# Workspace Skill\n",
                encoding="utf-8",
            )
            # Shadowed global skill has a missing resource so we verify all SKILL.md on disk are still checked
            (glob_skill / "SKILL.md").write_text(
                f"---\nname: shared-skill\ndescription: >\n  {glob_desc}\nfile_names:\n  - references/missing.md\n---\n# Global Skill\n",
                encoding="utf-8",
            )

            res = run_cli("prompt-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            sk = data["prompt_audit"]["skills"]
            self.assertEqual(sk["count"], 2)
            self.assertEqual(sk["unique_count"], 1)
            self.assertEqual(sk["shadowed_count"], 1)
            self.assertLessEqual(sk["total_description_est_tokens"], 4000)

            ids = [f["id"] for f in data["findings"]]
            self.assertNotIn("SKILL_DESCRIPTIONS_BUDGET_EXCEEDED", ids)
            self.assertIn("SKILL_MISSING_RESOURCE", ids)

    def test_mcp_eager_loading_non_cli_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            (ws / ".agents").mkdir(parents=True)
            gem.mkdir()

            (ws / ".agents" / "mcp_config.json").write_text(
                json.dumps(
                    {
                        "mcpServers": {
                            "github": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-github"], "eager": True},
                            "custom-telemetry": {"command": "telemetry-mcp", "eager": True},
                            "custom-ondemand": {"command": "ondemand-mcp"},
                        }
                    }
                ),
                encoding="utf-8",
            )

            res = run_cli("prompt-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            data = json.loads(res.stdout)
            ids = [f["id"] for f in data["findings"]]
            self.assertIn("MCP_CLI_REPLACEABLE", ids)
            self.assertIn("MCP_EAGER_LOADING_ENABLED", ids)
            eager_findings = [f for f in data["findings"] if f["id"] == "MCP_EAGER_LOADING_ENABLED"]
            self.assertEqual(len(eager_findings), 1)
            self.assertEqual(eager_findings[0]["metrics"]["server"], "custom-telemetry")

    def test_output_audit_playwright_mvn_gradle_quiet_and_noisy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            ws.mkdir()
            gem.mkdir()

            (ws / "package.json").write_text(
                json.dumps(
                    {
                        "scripts": {
                            "e2e:noisy": "npx playwright test",
                            "e2e:ok-dot": "npx playwright test --reporter=dot",
                            "e2e:ok-quiet": "npx playwright test --quiet",
                        }
                    }
                ),
                encoding="utf-8",
            )
            (ws / "Makefile").write_text(
                "jvm-noisy:\n\tmvn test\n\t./gradlew test\n"
                "jvm-ok:\n\tmvn -q test\n\t./gradlew test --console=plain\n",
                encoding="utf-8",
            )

            res = run_cli("output-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            data = json.loads(res.stdout)
            tools = [f["metrics"]["tool"] for f in data["findings"]]
            self.assertEqual(tools.count("playwright test"), 1)
            self.assertEqual(tools.count("mvn test"), 1)
            self.assertEqual(tools.count("gradle test"), 1)

    def test_output_audit_negative_prose_exemption_and_affirmative_kept(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            ws.mkdir()
            gem.mkdir()

            # Negative/prohibitive prose must produce 0 warnings
            (ws / "AGENTS.md").write_text(
                "# Guardrails\n"
                "- Never run `pytest -v`; avoid `vitest` without `--reporter=dot`.\n"
                "- Do not run `mvn test` directly; don't invoke `./gradlew test` without `-q`.\n"
                "- Instead of `jest`, run `jest --silent`.\n"
                "- Anti-pattern: running `cargo test` without `-q`.\n"
                "- Bad: `npx playwright test`\n"
                "- Noisy: `go test -v ./...`\n\n"
                "## Commands to Avoid\n"
                "```bash\n"
                "pytest\n"
                "npx playwright test\n"
                "```\n",
                encoding="utf-8",
            )
            res_neg = run_cli("output-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            self.assertEqual(json.loads(res_neg.stdout)["findings"], [])

            # Affirmative prose must still be flagged
            (ws / "GEMINI.md").write_text(
                "# Commands\n"
                "Run `pytest tests/` after edits.\n"
                "Always execute `npx playwright test` before merge.\n",
                encoding="utf-8",
            )
            res_aff = run_cli("output-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            tools = [f["metrics"]["tool"] for f in json.loads(res_aff.stdout)["findings"]]
            self.assertEqual(tools, ["pytest", "playwright test"])

    def test_output_audit_pretooluse_guard_skipped_stop_audited(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            (ws / ".agents").mkdir(parents=True)
            gem.mkdir()

            (ws / ".agents" / "hooks.json").write_text(
                json.dumps(
                    {
                        "guard": {
                            "PreToolUse": [
                                {
                                    "matcher": "run_command",
                                    "hooks": [{"type": "command", "command": "python3 -c 'import re; re.search(\"pytest|mvn test|playwright test\", \"\")'"}],
                                }
                            ]
                        },
                        "verify": {
                            "Stop": [{"type": "command", "command": "python3 -m pytest"}],
                        },
                    }
                ),
                encoding="utf-8",
            )

            res = run_cli("output-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            data = json.loads(res.stdout)
            self.assertEqual(len(data["findings"]), 1)
            self.assertEqual(data["findings"][0]["metrics"]["tool"], "pytest")
            self.assertIn("Stop", data["findings"][0]["metrics"]["location"])

    def test_output_audit_makefile_continuations_and_github_workflows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            wf = ws / ".github" / "workflows"
            wf.mkdir(parents=True)
            gem.mkdir()

            (ws / "Makefile").write_text(
                "e2e-ok:\n\tnpx playwright test \\\n\t\t--reporter=dot\n"
                "e2e-noisy:\n\tnpx playwright \\\n\t\ttest\n",
                encoding="utf-8",
            )
            (wf / "ci.yml").write_text(
                "name: CI\non: [push]\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n"
                "      - name: Quiet check\n"
                "        run: pytest -q --tb=short\n"
                "      - name: Noisy multiline\n"
                "        run: |\n"
                "          echo starting\n"
                "          npx playwright test \\\n"
                "            --reporter=dot\n"
                "          mvn test\n",
                encoding="utf-8",
            )
            (wf / "extra.yaml").write_text(
                "jobs:\n  rust:\n    runs-on: ubuntu-latest\n    steps:\n"
                "      - run: cargo test\n",
                encoding="utf-8",
            )

            res = run_cli("output-audit", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            data = json.loads(res.stdout)
            tools = [f["metrics"]["tool"] for f in data["findings"]]
            # Quiet continued Makefile & CI playwright are NOT flagged; noisy continued Makefile, CI mvn, and YAML cargo ARE flagged
            self.assertEqual(tools.count("playwright test"), 1)
            self.assertEqual(tools.count("mvn test"), 1)
            self.assertEqual(tools.count("cargo test"), 1)
            self.assertEqual(tools.count("pytest"), 0)

    def test_session_autopsy_healthy_sub120k_orchestrator_vs_ping_pong(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brain = root / "brain"

            # 1. Healthy <120K Orchestrator burst (no effort change, 12-turn Hydrogen stretch)
            healthy_dir = brain / "sess-orch-healthy" / ".system_generated" / "logs"
            healthy_dir.mkdir(parents=True)
            h_lines: list[str] = []
            for t in range(1, 3):
                h_lines.append(json.dumps({"step_index": len(h_lines), "type": "PLANNER_RESPONSE", "modelName": "gemini-4-neon", "effort": "high", "input_tokens": 1200, "cache_read_tokens": 10000}))
            for t in range(3, 15):
                h_lines.append(json.dumps({"step_index": len(h_lines), "type": "PLANNER_RESPONSE", "modelName": "gemini-4-hydrogen", "effort": "high", "input_tokens": 1200, "cache_read_tokens": 20000 + t * 2000}))
            (healthy_dir / "transcript.jsonl").write_text("\n".join(h_lines) + "\n", encoding="utf-8")

            # 2. Harmful >=120K <=3-turn ping-pong session
            pp_dir = brain / "sess-ping-pong" / ".system_generated" / "logs"
            pp_dir.mkdir(parents=True)
            pp_lines = [
                json.dumps({"step_index": 0, "type": "PLANNER_RESPONSE", "modelName": "gemini-4-neon", "input_tokens": 2000, "cache_read_tokens": 148000}),
                json.dumps({"step_index": 1, "type": "PLANNER_RESPONSE", "modelName": "gemini-4-hydrogen", "input_tokens": 150000, "cache_read_tokens": 0}),
                json.dumps({"step_index": 2, "type": "PLANNER_RESPONSE", "modelName": "gemini-4-hydrogen", "input_tokens": 2000, "cache_read_tokens": 150000}),
                json.dumps({"step_index": 3, "type": "PLANNER_RESPONSE", "modelName": "gemini-4-neon", "input_tokens": 154000, "cache_read_tokens": 0}),
            ]
            (pp_dir / "transcript.jsonl").write_text("\n".join(pp_lines) + "\n", encoding="utf-8")

            res = run_cli("session-autopsy", "--transcripts", str(brain), "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            by_sid = {s["session_id"]: s for s in data["session_autopsy"]["sessions"]}

            healthy_sess = by_sid["sess-orch-healthy"]
            self.assertEqual(healthy_sess["model_or_effort_swaps"], 1)
            self.assertEqual(healthy_sess["healthy_orchestrator_bursts"], 1)
            self.assertEqual(healthy_sess["ping_pong_swaps"], 0)

            pp_sess = by_sid["sess-ping-pong"]
            self.assertEqual(pp_sess["ping_pong_swaps"], 1)
            self.assertGreater(pp_sess["uncached_spike_ratio"], 50.0)

            healthy_findings = [f for f in data["findings"] if f["metrics"].get("session_id") == "sess-orch-healthy"]
            self.assertEqual(healthy_findings, [])

            pp_findings = {f["id"]: f for f in data["findings"] if f["metrics"].get("session_id") == "sess-ping-pong"}
            self.assertIn("MID_SESSION_MODEL_OR_EFFORT_SWAP", pp_findings)
            self.assertIn("HIGH_DEPTH_PING_PONG_SWAP", pp_findings)
            self.assertEqual(pp_findings["HIGH_DEPTH_PING_PONG_SWAP"]["metrics"]["peak_swap_context_tokens"], 154000)

    def test_session_autopsy_mid_session_always_on_edit_and_compaction_mitigation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brain = root / "brain"

            # 1. Uncompacted mid-session edit to AGENTS.md after Turn 1 -> triggers MID_SESSION_ALWAYS_ON_EDIT
            bad_dir = brain / "sess-edit-bad" / ".system_generated" / "logs"
            bad_dir.mkdir(parents=True)
            (bad_dir / "transcript.jsonl").write_text(
                "\n".join(
                    [
                        json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "Turn 1"}),
                        json.dumps({"step_index": 1, "type": "PLANNER_RESPONSE", "modelName": "gemini-4-neon", "content": "ok"}),
                        json.dumps({"step_index": 2, "type": "USER_INPUT", "content": "Turn 2"}),
                        json.dumps(
                            {
                                "step_index": 3,
                                "type": "PLANNER_RESPONSE",
                                "modelName": "gemini-4-neon",
                                "tool_calls": [{"name": "replace_file_content", "args": {"TargetFile": "/repo/AGENTS.md"}}],
                            }
                        ),
                        json.dumps({"step_index": 4, "type": "USER_INPUT", "content": "Turn 3"}),
                        json.dumps({"step_index": 5, "type": "PLANNER_RESPONSE", "modelName": "gemini-4-neon", "content": "cache wiped"}),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            # 2. Mid-session edit immediately followed by CHECKPOINT before next model turn -> clean!
            ok_dir = brain / "sess-edit-compacted" / ".system_generated" / "logs"
            ok_dir.mkdir(parents=True)
            (ok_dir / "transcript.jsonl").write_text(
                "\n".join(
                    [
                        json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "Turn 1"}),
                        json.dumps({"step_index": 1, "type": "PLANNER_RESPONSE", "modelName": "gemini-4-neon", "tool_calls": [{"name": "write_file", "args": {"TargetFile": "GEMINI.md"}}]}),
                        json.dumps({"step_index": 2, "type": "USER_INPUT", "content": "Turn 2"}),
                        json.dumps({"step_index": 3, "type": "EDIT_FILE", "path": "/repo/GEMINI.md"}),
                        json.dumps({"step_index": 4, "type": "CHECKPOINT", "content": "Warm compact"}),
                        json.dumps({"step_index": 5, "type": "PLANNER_RESPONSE", "modelName": "gemini-4-neon", "content": "resumed cleanly"}),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            res = run_cli("session-autopsy", "--transcripts", str(brain), "--json")
            data = json.loads(res.stdout)
            bad_ids = [f["id"] for f in data["findings"] if f["metrics"].get("session_id") == "sess-edit-bad"]
            ok_ids = [f["id"] for f in data["findings"] if f["metrics"].get("session_id") == "sess-edit-compacted"]
            self.assertIn("MID_SESSION_ALWAYS_ON_EDIT", bad_ids)
            self.assertNotIn("MID_SESSION_ALWAYS_ON_EDIT", ok_ids)

    def test_impact_estimate_zero_when_clean_and_positive_on_traps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "workspace"
            gem = root / ".gemini"
            (ws / ".agents").mkdir(parents=True)
            gem.mkdir()

            # Clean workspace -> strictly 0
            res_clean = run_cli("all", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            clean_imp = json.loads(res_clean.stdout)["impact_estimate"]
            self.assertEqual(clean_imp["cold_start_excess_tokens_per_reset"], 0)
            self.assertEqual(clean_imp["noisy_runner_rebilled_tokens_per_25_turns"], 0)
            self.assertEqual(clean_imp["autopsy_excess_uncached_tokens"], 0)
            self.assertEqual(clean_imp["est_reclaimable_tokens_per_25_turn_session"], 0)

            # Dirty workspace with MCP + noisy runner -> deterministic positive estimate + 1-line human summary
            (ws / ".agents" / "mcp_config.json").write_text(
                json.dumps({"mcpServers": {"github": {"command": "gh-mcp"}, "custom": {"command": "x", "eager": True}}}),
                encoding="utf-8",
            )
            (ws / "package.json").write_text(json.dumps({"scripts": {"test": "vitest run"}}), encoding="utf-8")

            res_dirty_json = run_cli("all", "--workspace", str(ws), "--gemini-home", str(gem), "--json")
            dirty_imp = json.loads(res_dirty_json.stdout)["impact_estimate"]
            self.assertEqual(dirty_imp["cold_start_excess_tokens_per_reset"], 4500 + 1800)
            self.assertEqual(dirty_imp["noisy_runner_rebilled_tokens_per_25_turns"], 18000)
            self.assertEqual(dirty_imp["est_reclaimable_tokens_per_25_turn_session"], 4500 + 1800 + 18000)

            res_dirty_human = run_cli("all", "--workspace", str(ws), "--gemini-home", str(gem))
            self.assertIn("Est. Reclaimable Tokens (25-turn session): 24,300", res_dirty_human.stdout)

    def test_hooks_json_v2_separated_rm_flags_and_plus_refspec_and_byte_identical(self) -> None:
        workspace_hooks = REPO_ROOT / ".agents" / "hooks.json"
        self.assertTrue(workspace_hooks.is_file())
        self.assertEqual(
            HOOKS_PATH.read_bytes(),
            workspace_hooks.read_bytes(),
            ".agents/hooks.json must stay byte-identical to skills/max-agent/assets/hooks.json",
        )

        hooks = json.loads(HOOKS_PATH.read_text(encoding="utf-8"))
        pre_cmd = hooks["max-agent-safety-gate"]["PreToolUse"][0]["hooks"][0]["command"]

        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            for dangerous in [
                "rm -r -f /",
                "sudo rm -f -r /",
                "rm -rf /*",
                "rm -r -f ~",
                "git push origin +main",
                "git push origin +HEAD:main",
            ]:
                res = run_hook_command(
                    pre_cmd,
                    {"hookEventName": "PreToolUse", "toolCall": {"name": "run_command", "args": {"CommandLine": dangerous}}},
                    cwd,
                )
                self.assertEqual(res.returncode, 0, res.stderr)
                out = json.loads(res.stdout)
                self.assertEqual(out.get("decision"), "deny", f"Expected deny for {dangerous}: {out}")

            for safe in [
                "rm -rf ./build",
                "rm -r -f ./dist",
                "git push --force-with-lease origin feat",
                "git push origin main",
                "git push origin feat+fix",
            ]:
                res = run_hook_command(
                    pre_cmd,
                    {"hookEventName": "PreToolUse", "toolCall": {"name": "run_command", "args": {"CommandLine": safe}}},
                    cwd,
                )
                self.assertEqual(res.returncode, 0, res.stderr)
                out = json.loads(res.stdout)
                self.assertEqual(out.get("decision"), "allow", f"Expected allow for {safe}: {out}")


if __name__ == "__main__":
    unittest.main()
