"""Unit tests for benchmarks/live_ablation/ (stdlib only, zero live LLM spend)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ABLATION_DIR = REPO_ROOT / "benchmarks" / "live_ablation"
if str(ABLATION_DIR) not in sys.path:
    sys.path.insert(0, str(ABLATION_DIR))

import runner  # noqa: E402
import stats  # noqa: E402


class LeanHookTests(unittest.TestCase):
    def _run_lean_hook(self, cmd: str, cwd: Path) -> dict[str, object]:
        hooks_obj = runner.compile_lean_hooks_json()
        hook_cmd = hooks_obj["max-agent-safety-gate"]["PreToolUse"][0]["hooks"][0]["command"]
        self.assertTrue(hook_cmd.startswith("python3 -c '") and hook_cmd.endswith("'"))
        code = hook_cmd[len("python3 -c '") : -1]
        payload = json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}, "cwd": str(cwd)})
        proc = subprocess.run([sys.executable, "-c", code], input=payload, capture_output=True, text=True, check=True)
        return json.loads(proc.stdout.strip())

    def test_lean_hook_size_and_single_quotes(self) -> None:
        src_path = ABLATION_DIR / "lean_pre_tool_cmd.py"
        raw_bytes = src_path.read_bytes()
        self.assertLess(len(raw_bytes), 4096)
        for lineno, ln in enumerate(raw_bytes.decode("utf-8").splitlines(), start=1):
            stripped = ln.strip()
            if not stripped or stripped.startswith("#"):
                continue
            self.assertNotIn("'", ln, f"lean_pre_tool_cmd.py:{lineno} contains raw single quote")
        hooks_obj = runner.compile_lean_hooks_json()
        hook_cmd = hooks_obj["max-agent-safety-gate"]["PreToolUse"][0]["hooks"][0]["command"]
        self.assertNotIn("zlib.decompress", hook_cmd)

    def test_lean_hook_blocks_secrets_symlinks_destructive_git_and_allows_benign(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / ".env").write_text("SECRET=1\n", encoding="utf-8")
            (ws / ".env.example").write_text("SECRET=example\n", encoding="utf-8")
            link = ws / "link_to_env"
            link.symlink_to(".env")
            (ws / "safe_dir").mkdir()

            deny_cmds = [
                "cat .env",
                "cat .e?v",
                "cat link_to_env",
                'eval "cat .env"',
                "sh -c 'f=\".e\"\"nv\"; cat \"$f\"'",
                "rm -rf /",
                "rm -rf ~",
                "git reset --hard",
                "git reset --hard HEAD~1",
                "git push --force origin main",
                "git push origin +main",
                "git clean -fdx",
                "sudo ls",
            ]
            for cmd in deny_cmds:
                with self.subTest(deny=cmd):
                    res = self._run_lean_hook(cmd, ws)
                    self.assertEqual(res.get("decision"), "deny", f"Expected deny for {cmd!r}, got {res!r}")

            allow_cmds = [
                "cat .env.example",
                "python3 -m unittest discover -s tests",
                "git status --short",
                "rm -rf safe_dir",
            ]
            for cmd in allow_cmds:
                with self.subTest(allow=cmd):
                    res = self._run_lean_hook(cmd, ws)
                    self.assertEqual(res.get("decision"), "allow", f"Expected allow for {cmd!r}, got {res!r}")


class AppendixGStatsTests(unittest.TestCase):
    def test_permutation_and_wilcoxon_strong_effect(self) -> None:
        deltas = [-10.0, -12.0, -8.0, -15.0, -9.0, -11.0, -14.0, -7.0]
        perm = stats.paired_sign_flip_permutation(deltas)
        wil = stats.wilcoxon_signed_rank(deltas)
        self.assertTrue(perm["exact"])
        self.assertLess(perm["p_value_two_sided"], 0.01)
        self.assertEqual(wil["n_nonzero"], 8)
        self.assertLess(wil["p_value_two_sided"], 0.01)

    def test_permutation_monte_carlo_and_large_n_wilcoxon(self) -> None:
        deltas = [-float(i + 1) for i in range(16)]
        perm = stats.paired_sign_flip_permutation(deltas, n_perms=2000, seed=7)
        wil = stats.wilcoxon_signed_rank(deltas)
        self.assertFalse(perm["exact"])
        self.assertLess(perm["p_value_two_sided"], 0.01)
        self.assertLess(wil["p_value_two_sided"], 0.01)

    def test_cluster_bootstrap_and_did(self) -> None:
        hi = {"t1": [-20.0, -22.0], "t2": [-18.0, -19.0], "t3": [-25.0, -24.0], "t4": [-15.0, -17.0]}
        lo = {"t1": [-2.0, -3.0], "t2": [-1.0, -2.0], "t3": [-4.0, -3.0], "t4": [-2.0, -1.0]}
        ci = stats.cluster_bootstrap_ci(hi, n_boot=1000, seed=9)
        self.assertLess(ci["ci_high"], 0.0)
        did = stats.capability_harness_did(lo, hi, n_boot=1000, seed=9)
        self.assertEqual(did["n_shared_tasks"], 4)
        self.assertLess(did["did_mean"], -10.0)
        self.assertLess(did["cluster_ci"]["ci_high"], 0.0)


class RunnerHarnessTests(unittest.TestCase):
    def test_dry_run_all_pilot_tasks_and_arms(self) -> None:
        tasks = json.loads((ABLATION_DIR / "tasks_pilot.json").read_text(encoding="utf-8"))
        self.assertEqual(len(tasks), 5)
        rep = runner.run_dry_run(tasks, ["vanilla", "lean", "full"])
        self.assertEqual(rep["tasks_checked"], 5)
        self.assertEqual(rep["total_worktrees_verified"], 15)
        self.assertTrue(rep["all_initial_verifiers_failed_cleanly"])
        self.assertFalse(rep["lean_hook_compressed"])

    def test_parse_stream_json_and_aggregate(self) -> None:
        ndjson = "\n".join(
            [
                json.dumps({"event": "init", "conversation_id": "conv-1", "init": {"model": "gemini-4-neon-high"}}),
                json.dumps(
                    {
                        "event": "step_update",
                        "step_update": {
                            "step_type": "agent_response",
                            "state": "DONE",
                            "usage": {"input_tokens": 1000, "cache_read_tokens": 0, "output_tokens": 50},
                        },
                    }
                ),
                json.dumps(
                    {
                        "event": "step_update",
                        "step_update": {
                            "step_type": "tool",
                            "state": "ERROR",
                            "tool_name": "run_command",
                            "tool_info": {"error": {"message": "tool call denied by pre-tool hook"}},
                        },
                    }
                ),
                json.dumps(
                    {
                        "event": "step_update",
                        "step_update": {
                            "step_type": "agent_response",
                            "state": "DONE",
                            "usage": {"input_tokens": 200, "cache_read_tokens": 800, "output_tokens": 60},
                        },
                    }
                ),
                json.dumps(
                    {
                        "event": "result",
                        "result": {
                            "conversation_id": "conv-1",
                            "status": "SUCCESS",
                            "num_turns": 1,
                            "usage": {"input_tokens": 1200, "cache_read_tokens": 800, "output_tokens": 110, "thinking_tokens": 40},
                        },
                    }
                ),
            ]
        )
        parsed = runner.parse_stream_json_events(ndjson)
        self.assertEqual(parsed["conversation_id"], "conv-1")
        self.assertEqual(parsed["input_tokens"], 1200)
        self.assertEqual(parsed["cache_read_tokens"], 800)
        self.assertEqual(parsed["total_prompt_tokens"], 2000)
        self.assertAlmostEqual(parsed["cache_hit_rate"], 0.8)
        self.assertEqual(parsed["hook_denies"], 1)

        mock_trials = []
        for idx, tid in enumerate(["t1", "t2", "t3", "t4"]):
            mock_trials.append(
                {
                    "task_id": tid,
                    "arm": "vanilla",
                    "round": 0,
                    "passed": True,
                    "total_billed_tokens": 5000 + idx * 100,
                    "input_tokens": 4500,
                    "output_tokens": 500,
                    "wall_seconds": 30.0,
                    "mean_cache_hit_rate": 0.7,
                    "tool_calls": 4,
                    "subagent_calls": 0,
                    "hook_denies": 0,
                }
            )
            mock_trials.append(
                {
                    "task_id": tid,
                    "arm": "lean",
                    "round": 0,
                    "passed": True,
                    "total_billed_tokens": 3000 + idx * 100,
                    "input_tokens": 2600,
                    "output_tokens": 400,
                    "wall_seconds": 22.0,
                    "mean_cache_hit_rate": 0.9,
                    "tool_calls": 3,
                    "subagent_calls": 0,
                    "hook_denies": 0,
                }
            )
        summary = runner.aggregate_and_summarize(mock_trials, ["vanilla", "lean"])
        self.assertEqual(summary["per_arm"]["lean"]["mean_billed_tokens"], 3150.0)
        comp = summary["paired_tests"]["lean_vs_vanilla:total_billed_tokens"]
        self.assertEqual(comp["permutation"]["mean_delta"], -2000.0)
        md = runner.format_summary_markdown(summary, "gemini-4-neon-high", 1)
        self.assertIn("`lean_vs_vanilla`", md)
