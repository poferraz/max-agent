"""Regression tests for M2-M5 evidence-driven fixes implemented in M6."""

from __future__ import annotations

import ast
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "max-agent" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _audit import autofix, common, prompt_output, safety_impact, session_route  # noqa: E402


class M6RegressionsTests(unittest.TestCase):
    def test_estimate_gemini_tokens_calibration_vs_audit_heuristic(self) -> None:
        dense_code = "def f(x): return {'k': x+1, 'v': [1,2,3]}\n" * 10
        self.assertEqual(common.estimate_tokens(dense_code), max(len(dense_code) // 4, int(len(dense_code.split()) * 1.3)))
        est_table = common.estimate_gemini_tokens(dense_code, content_kind="table")
        est_code = common.estimate_gemini_tokens(dense_code, content_kind="code")
        est_prose = common.estimate_gemini_tokens(dense_code, content_kind="prose")
        est_json = common.estimate_gemini_tokens(dense_code, content_kind="json")
        self.assertGreater(est_table, est_code)
        self.assertGreater(est_code, est_prose)
        self.assertGreater(est_prose, est_json)
        self.assertGreater(est_json, len(dense_code) // 4)

    def test_extract_model_and_effort_ignores_tool_output_code_strings(self) -> None:
        tool_rec = {
            "type": "GENERIC",
            "content": 'if "USER_SETTINGS_CHANGE":\n    effort = e_match.group(1).strip()\n# Model Selection: evil(foo)',
        }
        self.assertEqual(session_route._extract_model_and_effort(tool_rec, rec_type="GENERIC"), (None, None))

        view_rec = {
            "type": "VIEW_FILE",
            "content": "USER_SETTINGS_CHANGE Model Selection: hack() Thinking Effort: bogus_expr()",
        }
        self.assertEqual(session_route._extract_model_and_effort(view_rec, rec_type="VIEW_FILE"), (None, None))

        settings_rec = {
            "type": "USER_SETTINGS_CHANGE",
            "content": "Model Selection: gemini-4-neon\nThinking Effort: high",
        }
        self.assertEqual(
            session_route._extract_model_and_effort(settings_rec, rec_type="USER_SETTINGS_CHANGE"),
            ("gemini-4-neon", "high"),
        )

    def test_small_truncated_metadata_does_not_flag_large_undelegated_tool_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log_dir = root / "brain" / "sess-small-clip" / ".system_generated" / "logs"
            log_dir.mkdir(parents=True)
            lines = [
                json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "hi"}),
                json.dumps({"step_index": 1, "type": "PLANNER_RESPONSE", "modelName": "gemini-4-hydrogen-low", "content": "ok"}),
                json.dumps(
                    {
                        "step_index": 2,
                        "type": "GENERIC",
                        "content": "short 120 char output",
                        "truncated_fields": ["thinking"],
                    }
                ),
            ]
            (log_dir / "transcript.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
            autopsy = session_route.run_session_autopsy(root / "brain")
            self.assertEqual(autopsy["sessions"][0]["large_tool_outputs_count"], 0)
            self.assertNotIn("LARGE_UNDELEGATED_TOOL_OUTPUT", [f["id"] for f in autopsy["findings"]])

    def test_pyproject_metadata_keys_and_watch_scripts_and_cargo_norun_and_gha_expr(self) -> None:
        gha_cmd = "mvn test ${{ matrix.extra-mvn-args || '' }}"
        self.assertEqual(
            prompt_output.split_command_spans(gha_cmd),
            [(gha_cmd, 0, len(gha_cmd))],
        )
        self.assertEqual(prompt_output._check_noisy_command_line("cargo test --workspace --no-run"), [])
        self.assertEqual(prompt_output._check_noisy_command_line("cargo test --list"), [])
        noisy_cargo = prompt_output._check_noisy_command_line("cargo test --workspace")
        self.assertEqual(len(noisy_cargo), 1)
        self.assertEqual(autofix.rewrite_noisy_command("cargo test --workspace"), "cargo test -q --workspace")

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "pyproject.toml").write_text(
                '[tool.tox.env.py312]\ndescription = "pytest on Python 3.12"\n',
                encoding="utf-8",
            )
            (ws / "package.json").write_text(
                json.dumps(
                    {
                        "name": "sample",
                        "scripts": {
                            "test": "vitest",
                            "test:vitest:watch": "vitest",
                            "test:watch": "jest --watch",
                        },
                    }
                ),
                encoding="utf-8",
            )
            out_data = prompt_output.run_output_audit(ws)
            self.assertEqual(out_data["noisy_commands_count"], 1)
            self.assertEqual(len(out_data["findings"]), 1)
            self.assertEqual(out_data["findings"][0]["metrics"]["location"], "scripts.test")

            fix_plan = autofix._plan_package_json_fix(ws / "package.json")
            self.assertIsNotNone(fix_plan)
            new_pkg_raw, _summary = fix_plan
            new_pkg = json.loads(new_pkg_raw)
            self.assertEqual(new_pkg["scripts"]["test"], "vitest run --reporter=dot")
            self.assertEqual(new_pkg["scripts"]["test:vitest:watch"], "vitest")
            self.assertEqual(new_pkg["scripts"]["test:watch"], "jest --watch")

    def test_safety_impact_has_no_shell_true_and_verifies_hooks(self) -> None:
        si_path = SCRIPTS_DIR / "_audit" / "safety_impact.py"
        tree = ast.parse(si_path.read_text(encoding="utf-8"), filename=str(si_path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                for kw in node.keywords:
                    if kw.arg == "shell":
                        self.assertIsInstance(kw.value, ast.Constant)
                        self.assertIs(kw.value.value, False)
        hooks_obj = json.loads((REPO_ROOT / "hooks.json").read_text(encoding="utf-8"))
        entries_by_event = safety_impact._collect_hook_entries_by_event(hooks_obj)
        beh = safety_impact.verify_hooks_behavior(entries_by_event)
        self.assertTrue(beh["passed"], beh)

    def test_skills_have_no_escaping_relative_links(self) -> None:
        for skill in ("max-agent", "burnrate", "antigravity-optimizer"):
            text = (REPO_ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertNotIn("../", text, f"{skill}/SKILL.md contains escaping ../ link")
