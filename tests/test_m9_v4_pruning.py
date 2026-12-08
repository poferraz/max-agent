#!/usr/bin/env python3
"""Tests for M9 v4.0.0 pruning: dirty-tree Stop gate, lean hook profile, and 9-task M9 study suite."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_PATH = REPO_ROOT / "hooks.json"
TASKS_M9_PATH = REPO_ROOT / "benchmarks" / "live_ablation" / "tasks_m9.json"

sys.path.insert(0, str(REPO_ROOT / "evals" / "checks"))
import hooks_sync  # noqa: E402


def _run_hook(command: str, payload: dict[str, object], cwd: Path) -> subprocess.CompletedProcess[str]:
    clean_env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("AGY_STOP_HOOK_ACTIVE", "MAX_AGENT_DISABLE_HOOK")
    }
    return subprocess.run(
        ["sh", "-c", command],
        input=json.dumps(payload),
        cwd=str(cwd),
        env=clean_env,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )


class M9V4PruningTests(unittest.TestCase):
    def test_stop_hook_skips_clean_git_worktree_and_runs_on_dirty_tree(self) -> None:
        hooks = json.loads(HOOKS_PATH.read_text(encoding="utf-8"))
        stop_cmd = hooks["max-agent-stop-verify"]["Stop"][0]["command"]

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            subprocess.run(["git", "init", "-q", "-b", "main"], cwd=str(ws), check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(ws), check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=str(ws), check=True)
            (ws / "tests").mkdir()
            (ws / "tests" / "__init__.py").write_text("", encoding="utf-8")
            (ws / "tests" / "test_fail.py").write_text(
                "import unittest\nclass T(unittest.TestCase):\n    def test_fail(self):\n        self.assertEqual(1, 2)\n",
                encoding="utf-8",
            )
            (ws / "app.py").write_text("x = 1\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=str(ws), check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=str(ws), check=True)

            # 1. Clean git worktree (e.g., read-only diagnosis turn) must stop immediately
            clean_res = _run_hook(stop_cmd, {"hookEventName": "Stop", "executionNum": 0, "cwd": str(ws)}, ws)
            self.assertEqual(clean_res.returncode, 0, clean_res.stderr)
            self.assertEqual(json.loads(clean_res.stdout), {"decision": "stop"})

            # 2. Dirty git worktree with failing test must trigger retry at executionNum=0, cap at 5
            (ws / "app.py").write_text("x = 2\n", encoding="utf-8")
            dirty_cont = _run_hook(stop_cmd, {"hookEventName": "Stop", "executionNum": 0, "cwd": str(ws)}, ws)
            self.assertEqual(dirty_cont.returncode, 0, dirty_cont.stderr)
            self.assertEqual(json.loads(dirty_cont.stdout).get("decision"), "continue")

            dirty_cap = _run_hook(stop_cmd, {"hookEventName": "Stop", "executionNum": 5, "cwd": str(ws)}, ws)
            self.assertEqual(dirty_cap.returncode, 0, dirty_cap.stderr)
            self.assertEqual(json.loads(dirty_cap.stdout), {"decision": "stop"})

    def test_lean_hook_profile_uncompressed_and_blocks_catastrophic_commands(self) -> None:
        lean = hooks_sync.build_hooks_dict(profile="lean")
        self.assertEqual(list(lean.keys()), ["max-agent-safety-gate"])
        pre_hooks = lean["max-agent-safety-gate"]["PreToolUse"]
        self.assertEqual(len(pre_hooks), 1)
        cmd = pre_hooks[0]["hooks"][0]["command"]
        self.assertLess(len(cmd.encode("utf-8")), 4096)
        self.assertNotIn("zlib", cmd)

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            for bad in ("cat .env", "rm -rf /", "git push --force origin main"):
                res = _run_hook(cmd, {"toolCall": {"args": {"CommandLine": bad}}, "cwd": str(ws)}, ws)
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertEqual(json.loads(res.stdout).get("decision"), "deny", bad)

            ok = _run_hook(
                cmd,
                {"toolCall": {"args": {"CommandLine": "python3 -m unittest discover -s tests"}}, "cwd": str(ws)},
                ws,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertEqual(json.loads(ok.stdout), {"decision": "allow"})

    def test_tasks_m9_schema_integrity(self) -> None:
        tasks = json.loads(TASKS_M9_PATH.read_text(encoding="utf-8"))
        self.assertEqual(len(tasks), 9)
        tracks = [t["track"] for t in tasks]
        self.assertEqual(tracks.count("track1_coding"), 6)
        self.assertEqual(tracks.count("track2_multiturn_bloat"), 3)
        for task in tasks:
            self.assertTrue(task["id"])
            self.assertTrue(isinstance(task["turns"], list) and task["turns"])
            self.assertTrue(isinstance(task["verify_argv"], list) and task["verify_argv"])
            self.assertIn("tests", json.dumps(task["files"]))


if __name__ == "__main__":
    unittest.main()
