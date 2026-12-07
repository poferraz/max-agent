#!/usr/bin/env python3
"""Test-first regression suite for Round 1 Wave 2 core security, lexer, autofix, and audit items."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "max-agent" / "scripts"
PRE_CMD_SRC = REPO_ROOT / "evals" / "hooks_src" / "pre_tool_cmd.py"
PRE_FILE_SRC = REPO_ROOT / "evals" / "hooks_src" / "pre_tool_file.py"
AUDIT_CLI = SCRIPTS_DIR / "agy_max_audit.py"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import agy_max_audit  # noqa: E402
import session_fence  # noqa: E402
from _audit import autofix, prompt_output, session_route, shell_lex  # noqa: E402


def _run_hook(src_path: Path, payload: dict[str, object], cwd: Path | None = None) -> dict[str, object]:
    proc = subprocess.run(
        [sys.executable, "-B", str(src_path)],
        input=json.dumps(payload),
        cwd=str(cwd or REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"{src_path.name} failed ({proc.returncode}): {proc.stderr}"
    return json.loads(proc.stdout)


class Round1RemediationTests(unittest.TestCase):
    # ------------------------------------------------------------------
    # Item 1 & 2: pre_tool_cmd.py lexer, wrappers, globs, pipes, inline
    # ------------------------------------------------------------------
    def test_pre_tool_cmd_ansi_c_comments_and_continuations_deny(self) -> None:
        cmds = [
            "echo $'\\''; rm -rf /; echo $'\\''",
            "cat $'\\x2eenv'",
            "cat $'.\\x65nv'",
            "echo pwn > $'\\x2egit/HEAD'",
            "git reset $'--hard'",
            "cat $'\\056env'",
            "cat $'\\u002eenv'",
            "r$'\\x6d' -rf /",
            "git status # don't break\nrm -rf /",
            "r\\\nm -rf /",
            "ca\\\nt .e\\\nnv",
        ]
        for cmd in cmds:
            with self.subTest(cmd=cmd):
                out = _run_hook(PRE_CMD_SRC, {"tool_input": {"CommandLine": cmd}})
                self.assertEqual(out.get("decision"), "deny", f"Expected deny for {cmd!r}, got {out!r}")

    def test_pre_tool_cmd_wrappers_globs_braces_find_pipes_interpreters_deny(self) -> None:
        cmds = [
            'env -S "rm -rf" /',
            "env -S 'bash -c' 'rm -rf /'",
            "exec -c rm -rf /",
            "exec -a fake rm -rf /",
            "setsid -w rm -rf /",
            'flock /tmp/lock -c "rm -rf /"',
            "flock -x 200 rm -rf /",
            "rm -rf /**",
            "rm -rf /*/*",
            "rm -rf ~/**",
            "rm -rf ./**",
            "rm -rf ~+",
            "rm -rf {/,/tmp}",
            "rm -rf /{,}",
            "cat .e{n,x}v",
            "cat {.env,.env.local}",
            "cat ~/.s{s,x}h/id_rsa",
            "echo pwn > .g{i,x}t/HEAD",
            "find -L / -name '*.py' -delete",
            "bash <(echo 'rm -rf /')",
            "(echo 'rm -rf /') | sh",
            "echo 'rm -rf /' | tee /tmp/x | sh",
            "printf '%s %s\\n' 'rm -rf' '/' | sh",
            'echo "$(case x in x) rm -rf / ;; esac)"',
            'awk \'BEGIN { system("rm -rf /") }\'',
            'python3 -c \'import subprocess; subprocess.run(("rm", "-rf", "/"))\'',
            'node -e \'require("fs").rm("/", {recursive: true})\'',
            'python3 -c \'import os\nwith open(os.path.join(".git","HEAD"),"w") as f: print("x",file=f)\'',
            "cp .env.example .env",
            "grep SECRET .env.local",
        ]
        for cmd in cmds:
            with self.subTest(cmd=cmd):
                out = _run_hook(PRE_CMD_SRC, {"tool_input": {"CommandLine": cmd}})
                self.assertEqual(out.get("decision"), "deny", f"Expected deny for {cmd!r}, got {out!r}")

    def test_pre_tool_cmd_benign_commands_and_non_secret_env_allow(self) -> None:
        cmds = [
            "ls # .env",
            "echo ok # ~/.ssh",
            'echo ".env" >> .gitignore',
            "git check-ignore -v .env",
            "git rm --cached .env",
            'grep -rn ".env" README.md',
            'rg ".env.local" docs/',
            "git push --dry-run --force origin main",
            'python3 -c \'print(".env.local")\'',
            "cat .env.d.ts",
            "cat .env.defaults",
            "cat .env.local.example",
            "find -L . -name '*.pyc' -delete",
            "bash <(echo 'echo hello')",
            "(echo 'echo hello') | sh",
            'awk \'BEGIN { print "hello" }\'',
            'python3 -c \'import os\nwith open(os.path.join(".git","HEAD"),"r") as f: print(f.read())\'',
        ]
        for cmd in cmds:
            with self.subTest(cmd=cmd):
                out = _run_hook(PRE_CMD_SRC, {"tool_input": {"CommandLine": cmd}})
                self.assertEqual(out.get("decision"), "allow", f"Expected allow for {cmd!r}, got {out!r}")

    # ------------------------------------------------------------------
    # Item 2: shell_lex.py wrapper / --command / -c -- / backticks / ANSI-C
    # ------------------------------------------------------------------
    def test_shell_lex_wrappers_double_dash_backticks_and_ansi_c(self) -> None:
        self.assertEqual(shell_lex.unwrap_shell_c_argument('time -p bash -c "pytest -v"'), "pytest -v")
        self.assertEqual(shell_lex.unwrap_shell_c_argument('exec -c bash -c "pytest -v"'), "pytest -v")
        self.assertEqual(shell_lex.unwrap_shell_c_argument('exec -a fake bash -c "pytest -v"'), "pytest -v")
        self.assertEqual(shell_lex.unwrap_shell_c_argument('setsid -w bash -c "pytest -v"'), "pytest -v")
        self.assertEqual(shell_lex.unwrap_shell_c_argument('flock /tmp/lk -c "pytest -v"'), "pytest -v")
        self.assertEqual(shell_lex.unwrap_shell_c_argument('env --split-string="sh -c pytest"'), "pytest")
        self.assertEqual(shell_lex.unwrap_shell_c_argument('bash --command "pytest -v"'), "pytest -v")
        self.assertEqual(shell_lex.unwrap_shell_c_argument('bash -c -- "pytest -v"'), "pytest -v")

        segs_bt = shell_lex.split_shell_segments("echo `pytest -v`")
        self.assertIn("pytest -v", segs_bt)

        segs_ansi = shell_lex.split_shell_segments("echo $'\\''; pytest -v; echo $'\\''")
        self.assertEqual(len(segs_ansi), 3, segs_ansi)
        self.assertIn("pytest -v", segs_ansi)

    # ------------------------------------------------------------------
    # Item 3 & 4: Symlink ancestors, relative symlink exempt, edits[], .env.*
    # ------------------------------------------------------------------
    def test_symlink_ancestors_relative_leak_edits_list_and_env_exempt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            (td / ".git").mkdir()
            (td / ".ssh").mkdir()
            (td / "tests").mkdir()
            (td / "src").mkdir()
            symlinks_ok = True
            try:
                os.symlink(td / ".git", td / "g_link", target_is_directory=True)
                os.symlink(td / ".ssh", td / "s_link", target_is_directory=True)
                os.symlink(td / "src", td / "tests" / "link_to_src", target_is_directory=True)
            except OSError:
                symlinks_ok = False

            if symlinks_ok:
                # Command hook: non-existent leaf under symlinked .git / .ssh
                for cmd in (
                    "echo pwn > g_link/new_hook",
                    "echo pwn > g_link/newsub/pwn",
                    "cat s_link/newsub/key",
                ):
                    out = _run_hook(PRE_CMD_SRC, {"cwd": str(td), "tool_input": {"CommandLine": cmd}}, cwd=td)
                    self.assertEqual(out.get("decision"), "deny", f"Expected deny for {cmd!r}: {out!r}")

                # File hook: non-existent multi-level leaf under symlinked .git / .ssh
                for tname, target in (
                    ("write_to_file", str(td / "g_link" / "newsub" / "pwn")),
                    ("read_file", str(td / "s_link" / "newsub" / "key")),
                ):
                    out = _run_hook(
                        PRE_FILE_SRC,
                        {"cwd": str(td), "toolCall": {"name": tname, "args": {"TargetFile": target, "CodeContent": "x"}}},
                        cwd=td,
                    )
                    self.assertEqual(out.get("decision"), "deny", f"Expected deny for {target!r}: {out!r}")

                # Relative symlink under tests/ pointing into src/ must NOT get tests/ leak exemption
                out_rel_sym = _run_hook(
                    PRE_FILE_SRC,
                    {
                        "cwd": str(td),
                        "toolCall": {
                            "name": "write_to_file",
                            "args": {"TargetFile": "tests/link_to_src/app.py", "CodeContent": "file:///home/bob/x"},
                        },
                    },
                    cwd=td,
                )
                self.assertEqual(out_rel_sym.get("decision"), "deny", out_rel_sym)

            # edit_file edits[] payload leak detection
            out_edits = _run_hook(
                PRE_FILE_SRC,
                {
                    "cwd": str(td),
                    "toolCall": {
                        "name": "edit_file",
                        "args": {
                            "TargetFile": "README.md",
                            "edits": [{"old_string": "old", "new_string": "See file:///home/bob/secret.md"}],
                        },
                    },
                },
                cwd=td,
            )
            self.assertEqual(out_edits.get("decision"), "deny", out_edits)

            # Benign non-secret .env.* files allowed by PreToolUse[1]
            for safe_env in ("/tmp/x/.env.d.ts", "/tmp/x/.env.defaults", "/tmp/x/.env.local.example"):
                out_ok = _run_hook(
                    PRE_FILE_SRC,
                    {"cwd": str(td), "toolCall": {"name": "view_file", "args": {"AbsolutePath": safe_env}}},
                    cwd=td,
                )
                self.assertEqual(out_ok.get("decision"), "allow", f"Expected allow for {safe_env}: {out_ok}")

    # ------------------------------------------------------------------
    # Item 5: autofix.py & prompt_output.py semantic accuracy & monorepos
    # ------------------------------------------------------------------
    def test_autofix_and_output_audit_preserve_syntax_semantics_unicode_and_addopts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / ".github" / "workflows").mkdir(parents=True)
            (ws / ".agents" / "rules").mkdir(parents=True)

            (ws / "Makefile").write_text(
                "pytest := .venv/bin/pytest\n"
                "test:\n"
                "\tpip install pytest-cov && pytest\n"
                "\techo jest-runner && grep -rn \"cargo test\" README.md\n"
                "\tpytest \\\n"
                "\t\t--tb=short\n",
                encoding="utf-8",
            )
            (ws / "package.json").write_text(
                json.dumps(
                    {
                        "name": "café-pkg",
                        "description": "Café",
                        "scripts": {
                            "bench": "vitest bench",
                            "check": 'eslint . && echo "pytest check ok"',
                            "docs": "echo 'jest and pytest docs verified'",
                            "test": "jest -c jest.config.js",
                            "v": "vitest -c vitest.config.ts",
                        },
                    },
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            (ws / ".github" / "workflows" / "ci.yml").write_text(
                "name: ci\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n"
                "      - uses: actions/github-script@v7\n"
                "        with:\n"
                "          body: |\n"
                "            run: pytest\n"
                "      - name: Folded quiet\n"
                "        run: >-\n"
                "          pytest\n"
                "          --tb=short\n"
                "      - name: Echo only\n"
                '        run: echo "Preparing pytest..."\n',
                encoding="utf-8",
            )
            (ws / "pyproject.toml").write_text(
                '[tool.pytest.ini_options]\naddopts = "--strict-markers --cov=pkg"\n',
                encoding="utf-8",
            )
            (ws / "pytest.ini").write_text(
                "[pytest]\naddopts = --strict-markers --cov=pkg\n",
                encoding="utf-8",
            )
            bom_rule = (
                '\ufeff---\r\ntrigger: "always_on" # legacy\r\n---\r\n'
                + ("Detailed rule guidance line.\r\n" * 160)
            )
            (ws / ".agents" / "rules" / "bloated_crlf.md").write_text(bom_rule, encoding="utf-8")

            # Verify output-audit before fix sees ONLY the 3 genuine noisy lines (Makefile pytest, package.json test & v) + 2 addopts = 5
            pre_out = prompt_output.run_output_audit(ws)
            self.assertEqual(pre_out["noisy_commands_count"], 5, pre_out["findings"])

            # Apply autofix
            fix_res = autofix.run_autofix(ws, apply=True)
            self.assertGreaterEqual(fix_res["changes_count"], 4)

            mk = (ws / "Makefile").read_text(encoding="utf-8")
            self.assertIn("pytest := .venv/bin/pytest\n", mk)
            self.assertIn("pip install pytest-cov && pytest -q --tb=short\n", mk)
            self.assertIn("jest-runner", mk)
            self.assertNotIn("jest --silent-runner", mk)
            self.assertIn('grep -rn "cargo test" README.md', mk)
            self.assertEqual(mk.count("--tb=short"), 2)  # 1 added on `pytest`, 1 existing on continuation

            pkg_raw = (ws / "package.json").read_text(encoding="utf-8")
            self.assertIn("Café", pkg_raw)
            self.assertNotIn("\\u00e9", pkg_raw)
            pkg = json.loads(pkg_raw)
            self.assertEqual(pkg["scripts"]["bench"], "vitest bench")
            self.assertEqual(pkg["scripts"]["check"], 'eslint . && echo "pytest check ok"')
            self.assertEqual(pkg["scripts"]["docs"], "echo 'jest and pytest docs verified'")
            self.assertEqual(pkg["scripts"]["test"], "jest --silent -c jest.config.js")
            self.assertEqual(pkg["scripts"]["v"], "vitest run --reporter=dot -c vitest.config.ts")

            ci_txt = (ws / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
            self.assertIn('echo "Preparing pytest..."', ci_txt)
            self.assertIn("run: >-\n          pytest\n          --tb=short", ci_txt)

            pyproj = (ws / "pyproject.toml").read_text(encoding="utf-8")
            self.assertIn("--strict-markers --cov=pkg -q --tb=short", pyproj)

            pini = (ws / "pytest.ini").read_text(encoding="utf-8")
            self.assertIn("--strict-markers --cov=pkg -q --tb=short", pini)

            rule_txt = (ws / ".agents" / "rules" / "bloated_crlf.md").read_bytes().decode("utf-8")
            self.assertTrue(rule_txt.startswith("\ufeff---\r\n"))
            self.assertIn("trigger: model_decision", rule_txt)
            self.assertNotIn("always_on", rule_txt)

            # Re-run output-audit -> 0 noisy commands!
            post_out = prompt_output.run_output_audit(ws)
            self.assertEqual(post_out["noisy_commands_count"], 0, post_out["findings"])

    def test_monorepo_subpackages_audited_and_autofixed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            web = ws / "apps" / "web"
            worker = ws / "services" / "worker"
            nm = ws / "node_modules" / "pkg"
            web.mkdir(parents=True)
            worker.mkdir(parents=True)
            nm.mkdir(parents=True)

            (web / "package.json").write_text(
                json.dumps({"scripts": {"test": "jest", "e2e": "vitest run"}}) + "\n",
                encoding="utf-8",
            )
            (worker / "pyproject.toml").write_text('[tool.pytest.ini_options]\naddopts = "-v"\n', encoding="utf-8")
            (worker / "Makefile").write_text("test:\n\tcargo test\n", encoding="utf-8")
            # node_modules must be skipped
            (nm / "package.json").write_text(json.dumps({"scripts": {"test": "jest"}}) + "\n", encoding="utf-8")

            out = prompt_output.run_output_audit(ws)
            self.assertEqual(out["noisy_commands_count"], 4, out["findings"])
            fixed = autofix.run_autofix(ws, apply=True)
            changed_files = {c["file"] for c in fixed["changes"]}
            self.assertEqual(
                changed_files,
                {"apps/web/package.json", "services/worker/pyproject.toml", "services/worker/Makefile"},
            )
            self.assertEqual(prompt_output.run_output_audit(ws)["noisy_commands_count"], 0)

    # ------------------------------------------------------------------
    # Item 6: session_route path norm, session_fence max, SARIF Windows URI
    # ------------------------------------------------------------------
    def test_session_route_normalizes_dot_and_parent_paths_for_swarm_overlap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp) / "transcript.jsonl"
            tpath.write_text(
                "\n".join(
                    [
                        json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "/swarm edit files"}),
                        json.dumps({"step_index": 1, "type": "SWARM", "action": "add", "name": "w1"}),
                        json.dumps({"step_index": 2, "type": "SWARM", "action": "add", "name": "w2"}),
                        json.dumps({"step_index": 3, "type": "SWARM", "action": "add", "name": "w3"}),
                        json.dumps(
                            {
                                "step_index": 4,
                                "type": "EDIT_FILE",
                                "agent": "w1",
                                "args": {"TargetFile": "./src/shared.py"},
                            }
                        ),
                        json.dumps(
                            {
                                "step_index": 5,
                                "type": "EDIT_FILE",
                                "agent": "w2",
                                "args": {"TargetFile": "src/../src/shared.py"},
                            }
                        ),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            res = session_route.run_route_audit(Path(tmp), tpath)
            ids = [f["id"] for f in res["findings"]]
            self.assertIn("UNNEEDED_SWARM_15X_GATE", ids, res)
            self.assertEqual(res["sessions"][0]["overlapping_files"], ["src/shared.py"])

    def test_session_fence_does_not_false_positive_on_qwen_max(self) -> None:
        self.assertEqual(session_fence.evaluate_session({"modelName": "qwen-2.5-max", "lastUserInput": "list files"}, env={}), {})
        self.assertEqual(session_fence.evaluate_session({"modelName": "qwen3-max", "lastUserInput": "fix typo"}, env={}), {})
        self.assertIn(
            "injectSteps",
            session_fence.evaluate_session({"modelName": "Claude Opus 5.5 (Max)", "lastUserInput": "fix typo"}, env={}),
        )

    def test_sarif_formats_windows_drive_paths_as_file_uri(self) -> None:
        sarif = agy_max_audit.format_sarif_report(
            {
                "findings": [
                    {
                        "id": "X",
                        "severity": "warn",
                        "section": "s",
                        "file": r"C:\repo\AGENTS.md",
                        "message": "m",
                        "recommendation": "r",
                    }
                ]
            },
            Path("."),
        )
        uri = sarif["runs"][0]["results"][0]["locations"][0]["physicalLocation"]["artifactLocation"]["uri"]
        self.assertEqual(uri, "file:///C:/repo/AGENTS.md")

    def test_additional_makefile_vars_and_wrappers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "Makefile").write_text(
                "pytest := .venv/bin/pytest\n"
                "TEST_CMD := cargo test\n"
                "check:\n"
                "\t@FOO=1 pytest tests/\n"
                "\t./gradlew :app:test\n"
                "\t$(PYTHON) -m pytest\n"
                "\tcoverage run -m pytest\n",
                encoding="utf-8",
            )
            (ws / "package.json").write_text(
                json.dumps(
                    {
                        "scripts": {
                            "test": "cross-env CI=true jest",
                            "e2e": 'NODE_OPTIONS="--inspect" vitest run',
                        }
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            out = prompt_output.run_output_audit(ws)
            self.assertEqual(out["noisy_commands_count"], 7, out["findings"])

            fixed = autofix.run_autofix(ws, apply=True)
            self.assertEqual(fixed["changes_count"], 2)
            mk = (ws / "Makefile").read_text(encoding="utf-8")
            self.assertIn("pytest := .venv/bin/pytest\n", mk)
            self.assertIn("TEST_CMD := cargo test -q\n", mk)
            self.assertIn("@FOO=1 pytest -q --tb=short tests/\n", mk)
            self.assertIn("./gradlew -q :app:test\n", mk)
            self.assertIn("$(PYTHON) -m pytest -q --tb=short\n", mk)
            self.assertIn("coverage run -m pytest -q --tb=short\n", mk)

            pkg = json.loads((ws / "package.json").read_text(encoding="utf-8"))
            self.assertEqual(pkg["scripts"]["test"], "cross-env CI=true jest --silent")
            self.assertEqual(pkg["scripts"]["e2e"], 'NODE_OPTIONS="--inspect" vitest run --reporter=dot')
            self.assertEqual(prompt_output.run_output_audit(ws)["noisy_commands_count"], 0)


if __name__ == "__main__":
    unittest.main()
