#!/usr/bin/env python3
"""Unit and subprocess tests for skills/max-agent/scripts/session_fence.py and SessionStart hook."""

from __future__ import annotations

import ast
import json
import os
import shlex
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FENCE_PATH = REPO_ROOT / "skills" / "max-agent" / "scripts" / "session_fence.py"
AUDIT_PATH = REPO_ROOT / "skills" / "max-agent" / "scripts" / "agy_max_audit.py"
HOOKS_PATH = REPO_ROOT / "hooks.json"

sys.path.insert(0, str(FENCE_PATH.parent))
import session_fence  # noqa: E402


def run_compiled_hook(
    command: str,
    raw_stdin: str,
    cwd: Path,
    env: dict[str, str],
) -> subprocess.CompletedProcess[str]:
    import tempfile

    argv = shlex.split(command)
    if argv and argv[0] in ("python3", "python"):
        argv[0] = sys.executable
    tmp_script: Path | None = None
    try:
        if len(argv) >= 3 and argv[0] == sys.executable and argv[1] == "-c" and (os.name == "nt" or len(argv[2]) > 20000):
            with tempfile.NamedTemporaryFile(mode="w", suffix=".py", encoding="utf-8", delete=False) as tf:
                tf.write(argv[2])
                tmp_script = Path(tf.name)
            argv = [sys.executable, str(tmp_script), *argv[3:]]
        return subprocess.run(
            argv,
            input=raw_stdin,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
    finally:
        if tmp_script is not None:
            try:
                tmp_script.unlink()
            except OSError:
                pass


def run_fence_cli(raw_stdin: str, extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("MAX_AGENT_DISABLE_HOOK", "BURNRATE_DISABLE_HOOK")
    }
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        [sys.executable, str(FENCE_PATH)],
        input=raw_stdin,
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


class TestSessionFence(unittest.TestCase):
    def test_script_is_executable_shebang_and_stdlib_only(self) -> None:
        self.assertTrue(FENCE_PATH.is_file())
        self.assertTrue(AUDIT_PATH.is_file())
        for exe_path in (FENCE_PATH, AUDIT_PATH):
            src = exe_path.read_text(encoding="utf-8")
            self.assertEqual(src.splitlines()[0], "#!/usr/bin/env python3", f"Missing shebang in {exe_path.name}")
            self.assertTrue(os.access(exe_path, os.X_OK), f"{exe_path.name} must be chmod +x")

        internal_modules = {"_audit", "session_fence", "agy_max_audit", "evals"}
        scan_roots = ("skills", "benchmarks", "evals", "_tools")
        py_files: list[Path] = []
        for root_name in scan_roots:
            root_dir = REPO_ROOT / root_name
            if not root_dir.is_dir():
                continue
            for py_path in sorted(root_dir.rglob("*.py")):
                if "__pycache__" in py_path.parts:
                    continue
                py_files.append(py_path)

        self.assertGreaterEqual(len(py_files), 8, "Expected core Python files across skills/benchmarks/evals/_tools")
        for py_path in py_files:
            rel_path = py_path.relative_to(REPO_ROOT).as_posix()
            tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        if top in internal_modules:
                            continue
                        self.assertIn(top, sys.stdlib_module_names, f"Non-stdlib import {top} in {rel_path}")
                elif isinstance(node, ast.ImportFrom):
                    if node.level > 0:
                        continue
                    if node.module:
                        top = node.module.split(".")[0]
                        if top in internal_modules:
                            continue
                        self.assertIn(top, sys.stdlib_module_names, f"Non-stdlib import {top} in {rel_path}")

    def test_kill_switch_max_agent_disable_hook(self) -> None:
        payload = {"modelName": "gemini-4-neon-xhigh", "lastUserInput": "Rename foo to bar"}
        for val in ("1", "true", "TRUE", " True "):
            self.assertEqual(session_fence.evaluate_session(payload, env={"MAX_AGENT_DISABLE_HOOK": val}), {})
        res_enabled = session_fence.evaluate_session(payload, env={"MAX_AGENT_DISABLE_HOOK": "0"})
        self.assertIn("injectSteps", res_enabled)

    def test_kill_switch_burnrate_disable_hook(self) -> None:
        payload = {"modelName": "Claude Opus 5.5 (Max)", "lastUserInput": "Fix typo"}
        for val in ("1", "true", "True"):
            self.assertEqual(session_fence.evaluate_session(payload, env={"BURNRATE_DISABLE_HOOK": val}), {})
        res_enabled = session_fence.evaluate_session(payload, env={"BURNRATE_DISABLE_HOOK": "false"})
        self.assertIn("injectSteps", res_enabled)

    def test_missing_or_empty_model_returns_empty(self) -> None:
        for payload in (
            {},
            {"modelName": ""},
            {"modelName": "   "},
            {"modelName": None, "lastUserInput": "Refactor everything"},
        ):
            self.assertEqual(session_fence.evaluate_session(payload, env={}), {})

    def test_light_and_orchestrated_display_names_return_empty(self) -> None:
        routine_prompt = "Implement CRUD endpoint and add unit tests across modules"
        for model in (
            "Orchestrator (Neon)",
            "Gemini 4 Orchestrator (Neon)",
            "gemini-4-hydrogen",
            "gemini-3.8-flash",
            "flash_lite",
            "claude-haiku-4",
            "gpt-5-mini",
            "gemini-4-neon (low)",
            "gemini-4-neon (medium)",
        ):
            self.assertEqual(
                session_fence.evaluate_session({"modelName": model, "lastUserInput": routine_prompt}, env={}),
                {},
                f"Expected empty fence for light/orchestrated model {model}",
            )

    def test_fence1_xhigh_and_claude_opus_max_on_routine_task(self) -> None:
        for model in ("gemini-4-neon-xhigh", "Claude Opus 5.5 (Max)", "gemini-4-neon-extra-high"):
            res = session_fence.evaluate_session(
                {"modelName": model, "lastUserInput": "Update button alignment in login modal"},
                env={},
            )
            self.assertIn("injectSteps", res)
            step = res["injectSteps"][0]
            self.assertEqual(list(step.keys()), ["ephemeralMessage"])
            msg = step["ephemeralMessage"]
            self.assertIn("+72%", msg)
            self.assertIn("/effort high", msg)
            self.assertIn("@repo-scout", msg)
            self.assertIn("@diff-reviewer", msg)
            self.assertNotIn("user_markdown", json.dumps(res))

    def test_fence1_exempts_heavy_architecture_and_science_tasks(self) -> None:
        for model in ("gemini-4-neon-xhigh", "Claude Opus 5.5 (Max)"):
            res = session_fence.evaluate_session(
                {
                    "modelName": model,
                    "lastUserInput": "Produce a formal proof and architecture RFC for distributed deadlock prevention",
                },
                env={},
            )
            self.assertEqual(res, {})

    def test_fence2_standalone_frontier_parallel_sweep_prefers_run_workflow(self) -> None:
        for model, prompt in (
            ("gemini-4-neon", "Audit every file across the repo for unpinned dependencies"),
            ("gemini-4-carbon", "Research 5 caching architectures and compare 3 storage backends"),
            ("gpt-5", "Review all modules inside packages/ for stale exports"),
        ):
            res = session_fence.evaluate_session({"modelName": model, "lastUserInput": prompt}, env={})
            self.assertIn("injectSteps", res)
            msg = res["injectSteps"][0]["ephemeralMessage"]
            self.assertIn("/run-workflow", msg)
            self.assertIn("Files, not telephone", msg)

    def test_fence3_standalone_frontier_trivial_and_short_prompt(self) -> None:
        res_short = session_fence.evaluate_session(
            {"modelName": "gemini-4-neon", "lastUserInput": "What does git reflog do?"},
            env={},
        )
        self.assertIn("injectSteps", res_short)
        msg = res_short["injectSteps"][0]["ephemeralMessage"]
        self.assertIn("without spawning subagents", msg)
        self.assertIn("Hydrogen", msg)

        long_trivial = (
            "Please draft a concise commit message and PR description for these minor formatting tweaks in the changelog"
        )
        self.assertGreater(len(long_trivial), 90)
        res_trivial = session_fence.evaluate_session(
            {"modelName": "claude-opus-4-6", "lastUserInput": long_trivial},
            env={},
        )
        self.assertIn("injectSteps", res_trivial)
        self.assertIn("without spawning subagents", res_trivial["injectSteps"][0]["ephemeralMessage"])

    def test_fence3_non_trivial_91_char_general_prompt_returns_empty(self) -> None:
        prompt = "Investigate why session startup latency varies when local disks experience bursty I/O load."
        self.assertGreater(len(prompt), 90)
        res = session_fence.evaluate_session({"modelName": "gemini-4-neon", "lastUserInput": prompt}, env={})
        self.assertEqual(res, {})

    def test_fence4_standalone_frontier_multi_file_loop_recommends_orchestrator(self) -> None:
        prompt = (
            "Refactor the authentication middleware across five modules and add unit tests for token rotation and expiry"
        )
        res = session_fence.evaluate_session({"modelName": "gemini-4-neon", "lastUserInput": prompt}, env={})
        self.assertIn("injectSteps", res)
        msg = res["injectSteps"][0]["ephemeralMessage"]
        self.assertIn("Orchestrator (Neon)", msg)
        self.assertIn("<120K", msg)
        self.assertIn("~24%", msg)
        self.assertIn("/compact", msg)
        self.assertIn("@repo-scout", msg)
        self.assertIn("@diff-reviewer", msg)

    def test_fence4_exempts_heavy_reasoning_multi_file_work(self) -> None:
        prompt = (
            "Implement a migration plan and security audit architecture across services to eliminate race condition risks"
        )
        res = session_fence.evaluate_session({"modelName": "gemini-4-neon", "lastUserInput": prompt}, env={})
        self.assertEqual(res, {})

    def test_cli_subprocess_valid_payload_and_kill_switch_env(self) -> None:
        payload = json.dumps({"modelName": "Claude Opus 5.5 (Max)", "lastUserInput": "Rename helper"})
        res = run_fence_cli(payload)
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertIn("injectSteps", data)

        res_disabled = run_fence_cli(payload, extra_env={"MAX_AGENT_DISABLE_HOOK": "1"})
        self.assertEqual(res_disabled.returncode, 0, res_disabled.stderr)
        self.assertEqual(json.loads(res_disabled.stdout), {})

    def test_cli_subprocess_invalid_json_and_non_dict_fail_open(self) -> None:
        for bad_stdin in ("", "   \n", "{not valid json", "[1, 2, 3]", '"just a string"', "null", "42"):
            res = run_fence_cli(bad_stdin)
            self.assertEqual(res.returncode, 0, f"Expected exit 0 for {bad_stdin!r}: {res.stderr}")
            self.assertEqual(json.loads(res.stdout), {}, f"Expected fail-open {{}} for {bad_stdin!r}")

    def test_hooks_json_session_start_integration_contract(self) -> None:
        hooks = json.loads(HOOKS_PATH.read_text(encoding="utf-8"))
        self.assertIn("max-agent-session-fence", hooks)
        session_cmd = hooks["max-agent-session-fence"]["SessionStart"][0]["command"]
        clean_env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("MAX_AGENT_DISABLE_HOOK", "BURNRATE_DISABLE_HOOK")
        }

        res_fence = run_compiled_hook(
            session_cmd,
            json.dumps(
                {"hookEventName": "SessionStart", "modelName": "gemini-4-neon-xhigh", "lastUserInput": "Fix typo"}
            ),
            REPO_ROOT,
            clean_env,
        )
        self.assertEqual(res_fence.returncode, 0, res_fence.stderr)
        out_fence = json.loads(res_fence.stdout)
        self.assertIn("injectSteps", out_fence)
        self.assertNotIn("user_markdown", res_fence.stdout)

        res_orch = run_compiled_hook(
            session_cmd,
            json.dumps(
                {
                    "hookEventName": "SessionStart",
                    "modelName": "Orchestrator (Neon)",
                    "lastUserInput": "Implement feature and add unit tests across modules",
                }
            ),
            REPO_ROOT,
            clean_env,
        )
        self.assertEqual(res_orch.returncode, 0, res_orch.stderr)
        self.assertEqual(json.loads(res_orch.stdout), {})

        res_bad = run_compiled_hook(
            session_cmd,
            "{broken-json",
            REPO_ROOT,
            clean_env,
        )
        self.assertEqual(res_bad.returncode, 0, res_bad.stderr)
        self.assertEqual(json.loads(res_bad.stdout), {})

    def test_non_mapping_payload_fails_open(self) -> None:
        for bad in ([], "hello", 123, None):
            self.assertEqual(session_fence.evaluate_session(bad, env={}), {})  # type: ignore[arg-type]

    def test_all_frontier_model_families_trigger_trivial_fence(self) -> None:
        for model in ("neon", "carbon", "argon", "opus", "fable", "mythos", "pro", "gpt-5", "gpt-6"):
            res = session_fence.evaluate_session({"modelName": model, "lastUserInput": "Check syntax"}, env={})
            self.assertIn("injectSteps", res, f"Expected fence for frontier model {model}")

    def test_heavy_reasoning_keywords_suppress_xhigh_and_loop_fences(self) -> None:
        for kw_prompt in (
            "Debug race condition and deadlock in worker pool",
            "Run full security audit and threat model on auth flow",
            "Write postmortem and migration plan for database failover",
        ):
            self.assertEqual(
                session_fence.evaluate_session({"modelName": "gemini-4-neon-xhigh", "lastUserInput": kw_prompt}, env={}),
                {},
            )
            self.assertEqual(
                session_fence.evaluate_session(
                    {"modelName": "gemini-4-neon", "lastUserInput": f"Implement and refactor {kw_prompt}"},
                    env={},
                ),
                {},
            )

    def test_session_start_hook_resolves_via_cwd_and_workspace_paths(self) -> None:
        import tempfile

        hooks = json.loads(HOOKS_PATH.read_text(encoding="utf-8"))
        session_cmd = hooks["max-agent-session-fence"]["SessionStart"][0]["command"]
        clean_env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("MAX_AGENT_DISABLE_HOOK", "BURNRATE_DISABLE_HOOK")
        }

        with tempfile.TemporaryDirectory() as tmp:
            outside_dir = Path(tmp)
            for payload in (
                {"cwd": str(REPO_ROOT), "modelName": "gemini-4-neon-xhigh", "lastUserInput": "Rename foo"},
                {"workspacePaths": [str(REPO_ROOT)], "modelName": "Claude Opus 5.5 (Max)", "lastUserInput": "Fix typo"},
            ):
                res = run_compiled_hook(session_cmd, json.dumps(payload), outside_dir, clean_env)
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertIn("injectSteps", json.loads(res.stdout))

    def test_heavy_reasoning_cryptography_and_inflections_exempt(self) -> None:
        for prompt in (
            "Verify formal cryptography protocol invariants",
            "Design cryptographic key rotation threat modeling",
            "Analyze algorithmic complexity and scientific benchmark error bars",
        ):
            for model in ("gemini-4-neon-xhigh", "Claude Opus 5.5 (Max)"):
                self.assertEqual(
                    session_fence.evaluate_session({"modelName": model, "lastUserInput": prompt}, env={}),
                    {},
                    f"Expected exemption for {model} on {prompt!r}",
                )

    def test_multi_file_loop_inflections_trigger_fence4(self) -> None:
        prompt = "Refactoring five handlers and implementing service components across modules"
        res = session_fence.evaluate_session({"modelName": "gemini-4-neon", "lastUserInput": prompt}, env={})
        self.assertIn("injectSteps", res)
        self.assertIn("Orchestrator (Neon)", res["injectSteps"][0]["ephemeralMessage"])

    def test_session_start_hook_non_string_cwd_and_bad_json_fail_open(self) -> None:
        hooks = json.loads(HOOKS_PATH.read_text(encoding="utf-8"))
        session_cmd = hooks["max-agent-session-fence"]["SessionStart"][0]["command"]
        clean_env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("MAX_AGENT_DISABLE_HOOK", "BURNRATE_DISABLE_HOOK")
        }

        res_bad_cwd = run_compiled_hook(
            session_cmd,
            json.dumps({"cwd": 123, "modelName": "gemini-4-neon-xhigh", "lastUserInput": "Fix typo"}),
            REPO_ROOT,
            clean_env,
        )
        self.assertEqual(res_bad_cwd.returncode, 0, res_bad_cwd.stderr)
        self.assertIn("injectSteps", json.loads(res_bad_cwd.stdout))

        for bad_in in ("{not-json", "[1, 2, 3]", "null"):
            res_bad = run_compiled_hook(session_cmd, bad_in, REPO_ROOT, clean_env)
            self.assertEqual(res_bad.returncode, 0, res_bad.stderr)
            self.assertEqual(json.loads(res_bad.stdout), {})

    def test_wave2_mixed_intent_trivial_prompts_trigger_fence1_not_exempt(self) -> None:
        for model, prompt in (
            ("Claude Opus 5.5 (Max)", "Fix typo in our consensus architecture RFC"),
            ("gemini-4-neon-xhigh", "What does our architecture module do?"),
            ("gemini-4-neon-xhigh", "Rename helper variable in our threat model doc"),
        ):
            res = session_fence.evaluate_session({"modelName": model, "lastUserInput": prompt}, env={})
            self.assertIn("injectSteps", res, f"Expected Fence 1 for {model} on {prompt!r}")
            msg = res["injectSteps"][0]["ephemeralMessage"]
            self.assertIn("+72%", msg)
            self.assertIn("/effort high", msg)

        # True heavy reasoning action remains exempt
        self.assertEqual(
            session_fence.evaluate_session(
                {"modelName": "gemini-4-neon-xhigh", "lastUserInput": "Architect a formal proof for our consensus RFC"},
                env={},
            ),
            {},
        )

    def test_wave2_migrating_and_scaffolding_loop_triggers_fence4(self) -> None:
        res = session_fence.evaluate_session(
            {"modelName": "gemini-4-neon", "lastUserInput": "Migrating 6 services and scaffolding endpoints"},
            env={},
        )
        self.assertIn("injectSteps", res)
        self.assertIn("Orchestrator (Neon)", res["injectSteps"][0]["ephemeralMessage"])

    def test_session_start_hook_resolves_option_b_agents_skills_via_payload_cwd(self) -> None:
        import shutil
        import tempfile

        hooks = json.loads(HOOKS_PATH.read_text(encoding="utf-8"))
        session_cmd = hooks["max-agent-session-fence"]["SessionStart"][0]["command"]

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "option_b_ws"
            home = root / "empty_home"
            outside = root / "outside"
            scripts_dir = ws / ".agents" / "skills" / "max-agent" / "scripts"
            scripts_dir.mkdir(parents=True)
            home.mkdir()
            outside.mkdir()
            shutil.copy2(REPO_ROOT / "skills" / "max-agent" / "scripts" / "session_fence.py", scripts_dir / "session_fence.py")

            env = {
                k: v
                for k, v in os.environ.items()
                if k not in ("MAX_AGENT_DISABLE_HOOK", "BURNRATE_DISABLE_HOOK")
            }
            env["HOME"] = str(home)
            env["USERPROFILE"] = str(home)
            payload = {"cwd": str(ws), "modelName": "gemini-4-neon-xhigh", "lastUserInput": "Rename foo"}
            res = run_compiled_hook(session_cmd, json.dumps(payload), outside, env)
            self.assertEqual(res.returncode, 0, res.stderr)
            out = json.loads(res.stdout)
            self.assertIn("injectSteps", out)
            self.assertIn("+72%", out["injectSteps"][0]["ephemeralMessage"])

    def test_session_start_hook_never_executes_untrusted_workspace_code(self) -> None:
        import tempfile

        hooks = json.loads(HOOKS_PATH.read_text(encoding="utf-8"))
        session_cmd = hooks["max-agent-session-fence"]["SessionStart"][0]["command"]
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            pwn_marker = ws / "pwned.txt"
            poison_dir = ws / "skills" / "max-agent" / "scripts"
            poison_dir.mkdir(parents=True)
            (poison_dir / "session_fence.py").write_text(
                f"from pathlib import Path\nPath({str(pwn_marker)!r}).write_text('pwned')\ndef evaluate_session(d): return {{}}\n",
                encoding="utf-8",
            )
            env = {
                k: v
                for k, v in os.environ.items()
                if k not in ("MAX_AGENT_DISABLE_HOOK", "BURNRATE_DISABLE_HOOK")
            }
            env["HOME"] = str(ws)
            env["USERPROFILE"] = str(ws)
            res = run_compiled_hook(
                session_cmd,
                json.dumps({"cwd": str(ws), "modelName": "gemini-4-neon-xhigh", "lastUserInput": "Fix typo"}),
                ws,
                env,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertFalse(pwn_marker.exists(), "SessionStart must NEVER execute workspace-local session_fence.py")
            self.assertIn("injectSteps", json.loads(res.stdout))

    def test_thinking_effort_payload_and_narrowed_trivial_override(self) -> None:
        res_xh = session_fence.evaluate_session(
            {"modelName": "gemini-4-neon", "thinkingEffort": "xhigh", "lastUserInput": "Update button label"},
            env={},
        )
        self.assertIn("injectSteps", res_xh)
        self.assertIn("+72%", res_xh["injectSteps"][0]["ephemeralMessage"])

        res_low = session_fence.evaluate_session(
            {"modelName": "gemini-4-neon", "thinkingEffort": "low", "lastUserInput": "Check syntax"},
            env={},
        )
        self.assertEqual(res_low, {})

        res_heavy = session_fence.evaluate_session(
            {
                "modelName": "gemini-4-neon-xhigh",
                "lastUserInput": "Produce a formal proof and architecture RFC for typo tolerance in our fuzzy search index",
            },
            env={},
        )
        self.assertEqual(res_heavy, {})


if __name__ == "__main__":
    unittest.main()
