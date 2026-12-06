#!/usr/bin/env python3
"""Tests for Wave 2D: multi-session cost-trend reporting, PEP 621 packaging, and zipapp distribution."""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
AUDIT_SCRIPT = REPO_ROOT / "skills" / "max-agent" / "scripts" / "agy_max_audit.py"
ZIPAPP_BUILDER = REPO_ROOT / "_tools" / "build_zipapp.py"


def _write_transcript(path: Path, records: list[dict[str, object]], utc_day: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    ts = dt.datetime.fromisoformat(f"{utc_day}T12:00:00+00:00").timestamp()
    os.utime(path, (ts, ts))


class TestWave2DTrendAndPackaging(unittest.TestCase):
    def test_cost_trend_subcommand_and_session_autopsy_trend_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            brain = Path(tmp) / "brain"
            ws = Path(tmp) / "ws"
            ws.mkdir()

            # Day 1: 2 sessions (one with logged tokens & 90% cache hit, one with a >150K ping-pong swap)
            _write_transcript(
                brain / "sess-day1-a" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {"step_index": 1, "turn": 1, "type": "USER_INPUT", "content": "Analyze module"},
                    {
                        "step_index": 2,
                        "turn": 1,
                        "type": "PLANNER_RESPONSE",
                        "model": "gemini-4-neon",
                        "input_tokens": 10000,
                        "cache_read_tokens": 90000,
                        "output_tokens": 2000,
                        "content": "Done.",
                    },
                ],
                "2026-04-01",
            )
            _write_transcript(
                brain / "sess-day1-b" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {"step_index": 1, "turn": 1, "type": "PLANNER_RESPONSE", "model": "gemini-4-neon", "input_tokens": 160000, "cache_read_tokens": 0, "output_tokens": 1000, "content": "a"},
                    {"step_index": 2, "turn": 2, "type": "PLANNER_RESPONSE", "model": "gemini-4-hydrogen", "input_tokens": 165000, "cache_read_tokens": 0, "output_tokens": 1000, "content": "b"},
                    {"step_index": 3, "turn": 3, "type": "PLANNER_RESPONSE", "model": "gemini-4-neon", "input_tokens": 170000, "cache_read_tokens": 0, "output_tokens": 1000, "content": "c"},
                ],
                "2026-04-01",
            )

            # Day 2: 1 session without logged token fields (falls back to estimated_tokens)
            _write_transcript(
                brain / "sess-day2-a" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {"step_index": 1, "turn": 1, "type": "USER_INPUT", "content": "Quick check"},
                    {"step_index": 2, "turn": 1, "type": "PLANNER_RESPONSE", "content": "All green."},
                ],
                "2026-04-02",
            )

            res_json = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), "cost-trend", "--workspace", str(ws), "--transcripts", str(brain), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_json.returncode, 0, res_json.stderr + res_json.stdout)
            data = json.loads(res_json.stdout)
            self.assertEqual(data["command"], "cost-trend")
            trend = data["cost_trend"]
            self.assertEqual(trend["model_tier"], "E3-model")
            self.assertEqual(trend["source_ref"], "SRC-038")
            self.assertIn("Not a provider billing invoice", trend["disclaimer"])

            days = trend["days"]
            self.assertEqual([d["date"] for d in days], ["2026-04-01", "2026-04-02"])
            self.assertEqual(days[0]["sessions"], 2)
            self.assertEqual(days[0]["ping_pong_swaps"], 1)
            self.assertEqual(days[0]["ping_pong_swap_rate_pct"], 50.0)
            self.assertIsNotNone(days[0]["cache_hit_pct"])
            self.assertEqual(days[0]["e3_basis"], "logged_tokens")
            self.assertGreater(days[0]["e3_normalized_units"], 0.0)

            self.assertEqual(days[1]["sessions"], 1)
            self.assertIsNone(days[1]["cache_hit_pct"])
            self.assertEqual(days[1]["e3_basis"], "estimated_tokens")

            # Human mode via session-autopsy --trend renders the table and E3 disclaimer
            res_human = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), "session-autopsy", "--workspace", str(ws), "--transcripts", str(brain), "--trend"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_human.returncode, 0, res_human.stderr + res_human.stdout)
            self.assertIn("[cost-trend]", res_human.stdout)
            self.assertIn("2026-04-01", res_human.stdout)
            self.assertIn("2026-04-02", res_human.stdout)
            self.assertIn("Not a provider billing invoice", res_human.stdout)

    def test_pyproject_toml_pep621_and_release_bump_parity(self) -> None:
        pyproject_path = REPO_ROOT / "pyproject.toml"
        self.assertTrue(pyproject_path.is_file())
        parsed = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
        plugin = json.loads((REPO_ROOT / "plugin.json").read_text(encoding="utf-8"))

        proj = parsed["project"]
        self.assertEqual(proj["name"], "max-agent")
        self.assertEqual(proj["version"], plugin["version"])
        self.assertEqual(proj["requires-python"], ">=3.12")
        self.assertEqual(proj["dependencies"], [])
        self.assertEqual(proj["scripts"]["agy-max-audit"], "agy_max_audit:main")

        # Verify release_bump.py plans a version bump for pyproject.toml
        bump_res = subprocess.run(
            [sys.executable, str(REPO_ROOT / "evals" / "release_bump.py"), "--version", "9.9.9", "--date", "2026-12-31", "--json"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(bump_res.returncode, 0, bump_res.stderr + bump_res.stdout)
        changed = json.loads(bump_res.stdout)["files_changed"]
        self.assertIn("pyproject.toml", changed)

    def test_build_zipapp_produces_runnable_standalone_archive(self) -> None:
        self.assertTrue(ZIPAPP_BUILDER.is_file())
        with tempfile.TemporaryDirectory() as tmp:
            pyz = Path(tmp) / "agy-max-audit.pyz"
            ws = Path(tmp) / "clean_ws"
            ws.mkdir()

            build_res = subprocess.run(
                [sys.executable, str(ZIPAPP_BUILDER), "--output", str(pyz)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(build_res.returncode, 0, build_res.stderr + build_res.stdout)
            self.assertTrue(pyz.is_file())
            self.assertIn("ZIPAPP_OK:", build_res.stdout)

            run_res = subprocess.run(
                [sys.executable, str(pyz), "prompt-audit", "--workspace", str(ws), "--isolated", "--json", "--fail-on-warn"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(run_res.returncode, 0, run_res.stderr + run_res.stdout)
            out = json.loads(run_res.stdout)
            self.assertEqual(out["tool"], "agy_max_audit")
            self.assertTrue(out["summary"]["passed"])

            init_res = subprocess.run(
                [sys.executable, str(pyz), "init", "--workspace", str(ws), "--dry-run", "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(init_res.returncode, 0, init_res.stderr + init_res.stdout)
            init_data = json.loads(init_res.stdout)
            self.assertTrue(init_data["ok"])
            self.assertEqual([a["file"] for a in init_data["actions"]], [".agents/hooks.json", ".agyauditignore"])

    def test_cli_help_exits_zero(self) -> None:
        res = subprocess.run(
            [sys.executable, str(AUDIT_SCRIPT), "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertIn("cost-trend", res.stdout)


if __name__ == "__main__":
    unittest.main()
