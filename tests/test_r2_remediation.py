#!/usr/bin/env python3
"""Test-first regression suite for Round 2 Wave 2.1 core security, lexer, autofix, audit, and throughput items."""

from __future__ import annotations

import json
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "max-agent" / "scripts"
PRE_CMD_SRC = REPO_ROOT / "evals" / "hooks_src" / "pre_tool_cmd.py"
PRE_FILE_SRC = REPO_ROOT / "evals" / "hooks_src" / "pre_tool_file.py"
HOOKS_JSON = REPO_ROOT / "hooks.json"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import agy_max_audit  # noqa: E402
import session_fence  # noqa: E402
from _audit import autofix, common, prompt_output, session_route, shell_lex  # noqa: E402


_HOOKS_CACHE: dict[str, Any] = {}


def _load_compiled_pre_hooks() -> tuple[str, str]:
    cached = _HOOKS_CACHE.get("cmds")
    if cached is not None:
        return cached
    hooks = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
    pre = hooks["max-agent-safety-gate"]["PreToolUse"]
    pair = (pre[0]["hooks"][0]["command"], pre[1]["hooks"][0]["command"])
    _HOOKS_CACHE["cmds"] = pair
    return pair


def _exec_hook_cmd(command: str, payload: dict[str, object], cwd: Path | None = None) -> dict[str, object]:
    argv = _HOOKS_CACHE.get(f"argv:{hash(command)}")
    if argv is None:
        raw_argv = shlex.split(command)
        if raw_argv and raw_argv[0] in ("python3", "python"):
            raw_argv[0] = sys.executable
        if len(raw_argv) >= 3 and raw_argv[0] == sys.executable and raw_argv[1] == "-c" and len(raw_argv[2]) > 20000:
            tf = tempfile.NamedTemporaryFile(mode="w", suffix=".py", encoding="utf-8", delete=False)
            try:
                tf.write(raw_argv[2])
            finally:
                tf.close()
            import atexit

            tmp_p = Path(tf.name)
            atexit.register(lambda p=tmp_p: p.unlink(missing_ok=True))
            raw_argv = [sys.executable, "-B", str(tmp_p), *raw_argv[3:]]
        argv = raw_argv
        _HOOKS_CACHE[f"argv:{hash(command)}"] = argv
    proc = subprocess.run(
        argv,
        input=json.dumps(payload),
        cwd=str(cwd or REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"Compiled hook failed ({proc.returncode}): {proc.stderr}"
    return json.loads(proc.stdout)


def _exec_src_hook(src_path: Path, payload: dict[str, object], cwd: Path | None = None) -> dict[str, object]:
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


class Round2RemediationTests(unittest.TestCase):
    def _assert_cmd_both(self, cmd: str, expected: str, cwd: Path | None = None) -> None:
        payload: dict[str, object] = {"tool_input": {"CommandLine": cmd}}
        if cwd is not None:
            payload["cwd"] = str(cwd)
        compiled_cmd, _ = _load_compiled_pre_hooks()
        src_out = _exec_src_hook(PRE_CMD_SRC, payload, cwd=cwd)
        cmp_out = _exec_hook_cmd(compiled_cmd, payload, cwd=cwd)
        self.assertEqual(src_out.get("decision"), expected, f"[src] {cmd!r} -> {src_out!r}")
        self.assertEqual(cmp_out.get("decision"), expected, f"[compiled] {cmd!r} -> {cmp_out!r}")

    def _assert_file_both(self, payload: dict[str, object], expected: str, cwd: Path | None = None) -> None:
        _, compiled_file = _load_compiled_pre_hooks()
        src_out = _exec_src_hook(PRE_FILE_SRC, payload, cwd=cwd)
        cmp_out = _exec_hook_cmd(compiled_file, payload, cwd=cwd)
        self.assertEqual(src_out.get("decision"), expected, f"[src] {payload!r} -> {src_out!r}")
        self.assertEqual(cmp_out.get("decision"), expected, f"[compiled] {payload!r} -> {cmp_out!r}")

    # ------------------------------------------------------------------
    # Item 1: Finding __slots__, lazy imports, shared transcript parsing
    # ------------------------------------------------------------------
    def test_finding_uses_slots_preserves_contract_and_lazy_imports(self) -> None:
        self.assertTrue(hasattr(common.Finding, "__slots__"))
        f1 = common.Finding(
            id="TEST_RULE",
            section="prompt-audit",
            severity="warn",
            file="AGENTS.md",
            message="msg",
            recommendation="rec",
        )
        self.assertFalse(hasattr(f1, "__dict__"))
        self.assertEqual(f1.metrics, {})
        f2 = common.Finding("TEST_RULE", "prompt-audit", "warn", "AGENTS.md", "msg", "rec", {"a": 1})
        self.assertNotEqual(f1, f2)
        f3 = common.Finding("TEST_RULE", "prompt-audit", "warn", "AGENTS.md", "msg", "rec")
        self.assertEqual(f1, f3)
        self.assertIn("TEST_RULE", repr(f1))
        self.assertEqual(
            f2.to_dict(),
            {
                "id": "TEST_RULE",
                "section": "prompt-audit",
                "severity": "warn",
                "file": "AGENTS.md",
                "message": "msg",
                "recommendation": "rec",
                "metrics": {"a": 1},
            },
        )

        # Verify cold subprocess of agy_max_audit does not eagerly import dataclasses, tempfile, or _audit.shell_lex
        probe = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                (
                    f"import sys; sys.path.insert(0, {str(SCRIPTS_DIR)!r}); "
                    "import agy_max_audit; "
                    "loaded = sorted(m for m in ('dataclasses', 'tempfile', '_audit.shell_lex') if m in sys.modules); "
                    "print(','.join(loaded))"
                ),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(probe.stdout.strip(), "", f"Unexpected eager imports: {probe.stdout.strip()}")

    def test_agy_max_audit_all_shares_parsed_transcripts_across_autopsy_and_route(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "ws"
            gem = root / ".gemini"
            brain = root / "brain"
            ws.mkdir()
            gem.mkdir()
            tfile = brain / "s1" / ".system_generated" / "logs" / "transcript.jsonl"
            tfile.parent.mkdir(parents=True)
            records = [
                {"step_index": 0, "turn": 0, "type": "USER_INPUT", "content": "Update button alignment"},
                {
                    "step_index": 1,
                    "turn": 0,
                    "type": "PLANNER_RESPONSE",
                    "modelName": "gemini-4-neon",
                    "effort": "xhigh",
                    "input_tokens": 12000,
                    "output_tokens": 200,
                    "content": "Done.",
                },
            ]
            tfile.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")

            calls = 0
            orig_loader = common.load_transcripts_once

            def _counting_loader(*args, **kwargs):
                nonlocal calls
                calls += 1
                return orig_loader(*args, **kwargs)

            common.load_transcripts_once = _counting_loader
            session_route.load_transcripts_once = _counting_loader
            try:
                args = agy_max_audit.build_parser().parse_args(
                    ["all", "--workspace", str(ws), "--gemini-home", str(gem), "--transcripts", str(brain), "--json"]
                )
                rep = agy_max_audit._run_audits(args, ws, gem)
            finally:
                common.load_transcripts_once = orig_loader
                session_route.load_transcripts_once = orig_loader

            self.assertEqual(calls, 1, f"Expected load_transcripts_once to run once in `all`, got {calls}")
            finding_ids = {f["id"] for f in rep["findings"]}
            self.assertIn("XHIGH_OVERPROVISIONING", finding_ids)

    # ------------------------------------------------------------------
    # Item 2 (P0-A): git push stop_p reset
    # ------------------------------------------------------------------
    def test_p0_a_git_push_flags_before_double_dash_deny(self) -> None:
        for cmd in (
            "git push --force -- origin main",
            "git push -f -- origin main",
            "git push --delete -- origin main",
            "git push -d -- origin main",
            "git push --force-with-lease -- origin main",
            "git push --force-with-lease=main: -- origin main",
            "git push --mirror -- origin main",
        ):
            with self.subTest(cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            "git push --dry-run --force -- origin main",
            "git push origin feature-branch",
            "git push -- --force",
        ):
            with self.subTest(cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

    # ------------------------------------------------------------------
    # Item 3 (P0-B): Nested "$(...)" quotes, heredoc quotes, case ;& / ;;&
    # ------------------------------------------------------------------
    def test_p0_b_nested_dq_subst_heredoc_and_case_fallthrough(self) -> None:
        for cmd in (
            'echo "$(echo "\'")"; rm -rf /',
            'echo "$(echo "$(echo "\'")")"; rm -rf /',
            "cat <<EOF\n'\nEOF\nrm -rf /",
            "cat <<'EOF'\n'\nEOF\nrm -rf /",
            "cat <<-EOF\n\t'\n\tEOF\nrm -rf /",
            'cat <<"EOF"\n"\nEOF\nrm -rf /',
            "cat <<\\EOF\n'\nEOF\nrm -rf /",
            "sh <<EOF\nrm -rf /\nEOF",
            "cat <<EOF | sh\nrm -rf /\nEOF",
            'echo "$(case x in x) echo ok ;& y) rm -rf / ;; esac)"',
            'echo "$(case x in x) echo ok ;;& *) rm -rf / ;; esac)"',
        ):
            with self.subTest(cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        # shell_lex + prompt_output must also keep parity and catch pytest -v after nested quotes / heredocs / case ;&
        for noisy_cmd in (
            'echo "$(echo "\'")"; pytest -v',
            "cat <<EOF\n'\nEOF\npytest -v",
            'echo "$(case x in x) echo ok ;& y) pytest -v ;; esac)"',
        ):
            with self.subTest(noisy_cmd=noisy_cmd):
                segs = shell_lex.split_shell_segments(noisy_cmd)
                self.assertIn("pytest -v", segs, segs)
                hits = prompt_output._check_noisy_command_line(noisy_cmd)
                self.assertTrue(hits and hits[0]["tool"] == "pytest", hits)

        # Benign heredoc with apostrophe and benign text must remain allow
        self._assert_cmd_both("cat <<EOF\nit's safe\nEOF\necho done", "allow")

    # ------------------------------------------------------------------
    # Item 4 (P0-C): ANSI-C NUL-byte concatenation
    # ------------------------------------------------------------------
    def test_p0_c_ansi_c_nul_byte_concatenation_deny(self) -> None:
        for cmd in (
            "cat $'.\\x00'env",
            "cat $'\\x00'.env",
            "cat $'.\\x00ignored'env",
            "r$'\\x00'm -rf /",
        ):
            with self.subTest(cmd=cmd):
                self._assert_cmd_both(cmd, "deny")
        self.assertEqual(shell_lex._decode_ansi_c_quotes("cat $'.\\x00'env"), "cat .env")

    # ------------------------------------------------------------------
    # Item 5 (P0-D): Combined wrapper flags, tracing wrappers, bash -O/--init-file, printf reuse, cat <(...) | sh, >64 braces
    # ------------------------------------------------------------------
    def test_p0_d_wrappers_shell_opts_printf_proc_subst_and_braces(self) -> None:
        for cmd in (
            "exec -ca fake rm -rf /",
            "env -iu HOME rm -rf /",
            "timeout -vs TERM 5 rm -rf /",
            "watch -tn 1 rm -rf /",
            "ionice -tc 3 rm -rf /",
            "echo x | xargs -0n 1 rm -rf /",
            "strace -fe trace=file rm -rf /",
            "strace -o /tmp/trace.log rm -rf /",
            "ltrace -f rm -rf /",
            "chrt -f 50 rm -rf /",
            "taskset -c 0 rm -rf /",
            "taskset 0x1 rm -rf /",
            "stdbuf -oL rm -rf /",
            'script -qc "rm -rf /" /dev/null',
            "echo 'rm -rf /' | bash -O extglob",
            "echo 'rm -rf /' | bash +O globstar",
            "echo 'rm -rf /' | bash --init-file /dev/null",
            "echo 'rm -rf /' | bash --rcfile /dev/null",
            "printf '%s' 'r' 'm -rf /' | sh",
            "printf '%s' 'ca' 't .env' | sh",
            "cat <(echo 'rm -rf /') | sh",
            "cat <(printf '%s' 'r' 'm -rf /') | sh",
            "rm -rf {1,2,3,4,5}{1,2,3,4,5}{1,2,3,4,5}{/,/tmp}",
            "cat {1,2,3,4,5}{1,2,3,4,5}{1,2,3,4,5}/{foo,.env}",
        ):
            with self.subTest(cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        # Benign >64-branch brace expansion must remain allowed
        self._assert_cmd_both("rm -rf build_{1,2,3,4,5}_{1,2,3,4,5}_{1,2,3,4,5}", "allow")
        self._assert_cmd_both("cat <(echo 'echo ok') | sh", "allow")
        self._assert_cmd_both("echo 'echo ok' | bash -O extglob", "allow")

        # shell_lex unwrap parity on wrappers & bash options
        for seg in (
            'exec -ca fake bash -c "pytest -v"',
            'env -iu HOME bash -c "pytest -v"',
            'timeout -vs TERM 5 bash -c "pytest -v"',
            'ionice -tc 3 bash -c "pytest -v"',
            'chrt -f 50 bash -c "pytest -v"',
            'strace -fe trace=process bash -c "pytest -v"',
            'ltrace -f bash -c "pytest -v"',
            'taskset -c 0 bash -c "pytest -v"',
            'stdbuf -oL bash -c "pytest -v"',
            'script -qc "pytest -v" /dev/null',
            'bash -O extglob -c "pytest -v"',
            'bash --init-file /dev/null -c "pytest -v"',
            'bash --rcfile /dev/null -c "pytest -v"',
        ):
            with self.subTest(seg=seg):
                self.assertEqual(shell_lex.unwrap_shell_c_argument(seg), "pytest -v")

    # ------------------------------------------------------------------
    # Item 6 (P0-E): Inline Python / AWK variants / Ruby / Perl
    # ------------------------------------------------------------------
    def test_p0_e_inline_python_awk_variants_ruby_perl_deny(self) -> None:
        for cmd in (
            'python3 -c \'open("."+"git/HEAD","w").write("x")\'',
            'python3 -c \'open("."+"env").read()\'',
            'python3 -c \'with open(".git/HEAD","r+") as f: print("x", file=f)\'',
            'python3 -c \'with open(".git/HEAD", mode="r+") as f: print("x", file=f)\'',
            'awk \'BEGIN { print "pwn" > ".git/HEAD" }\'',
            'gawk \'BEGIN { system("rm -rf /") }\'',
            'mawk \'BEGIN { print "x" >> ".env" }\'',
            'nawk \'BEGIN { while ((getline l < ".env") > 0) print l }\'',
            'original-awk \'BEGIN { system("rm -rf /") }\'',
            'ruby -e \'require "fileutils"; FileUtils.rm_rf("/")\'',
            'ruby -rfileutils -e \'FileUtils.rm_r("/")\'',
            'perl -MFile::Path=remove_tree -e \'remove_tree("/")\'',
            'perl -MFile::Path=rmtree -e \'rmtree("/")\'',
        ):
            with self.subTest(cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        self._assert_cmd_both('gawk \'NR > 1 { print $1 }\' README.md', "allow")

    # ------------------------------------------------------------------
    # Item 7 (P1-A): grep/rg --include/-g .env & pre_tool_file grep_search Includes
    # ------------------------------------------------------------------
    def test_p1_a_grep_rg_include_and_file_hook_includes(self) -> None:
        for cmd in (
            "grep --include='.env' -rn '=' .",
            "grep --include .env -rn '=' .",
            "grep --include-dir='.ssh' -rn 'KEY' .",
            "rg -g '.env' '=' .",
            "rg -g.env '=' .",
            "rg --glob='.env' '=' .",
            "rg --iglob '.env*' '=' .",
        ):
            with self.subTest(cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            "grep --include='*.py' -rn '.env' .",
            "rg -g '!.env' 'KEY' .",
        ):
            with self.subTest(safe_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

        for bad_args in (
            {"SearchPath": ".", "Query": "KEY", "Includes": [".env"]},
            {"SearchPath": ".", "Query": "KEY", "includes": [".env.local"]},
            {"SearchPath": ".", "Query": "KEY", "Globs": [".ssh/*"]},
            {"SearchPath": ".", "Query": "KEY", "globs": ["**/.env"]},
        ):
            with self.subTest(bad_args=bad_args):
                self._assert_file_both({"cwd": ".", "toolCall": {"name": "grep_search", "args": bad_args}}, "deny")

        for ok_args in (
            {"SearchPath": ".", "Query": "KEY", "Includes": ["*.py"]},
            {"SearchPath": ".", "Query": "KEY", "Includes": [".env.example"]},
            {"SearchPath": ".", "Query": "KEY", "Includes": ["!.env"]},
        ):
            with self.subTest(ok_args=ok_args):
                self._assert_file_both({"cwd": ".", "toolCall": {"name": "grep_search", "args": ok_args}}, "allow")

    # ------------------------------------------------------------------
    # Item 8 (P1-B): autofix & prompt_output multiline, ;, @$(PYTHON), verbose overrides
    # ------------------------------------------------------------------
    def test_p1_b_autofix_exact_content_multiline_makefile_and_verbose_overrides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / ".github" / "workflows").mkdir(parents=True)
            (ws / "Makefile").write_text(
                "test: ; pytest\n"
                "silent:\n"
                "\t@$(PYTHON) -m pytest\n",
                encoding="utf-8",
            )
            (ws / "pytest.ini").write_text(
                "[pytest]\n"
                "addopts =\n"
                "    -q --tb=short\n",
                encoding="utf-8",
            )
            (ws / ".github" / "workflows" / "ci.yml").write_text(
                "name: ci\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n"
                "      - name: Plain cont\n"
                "        run: pytest\n"
                "          --tb=short\n"
                "      - name: Nextline plain\n"
                "        run:\n"
                "          pytest\n",
                encoding="utf-8",
            )
            (ws / "package.json").write_text(
                json.dumps(
                    {
                        "scripts": {
                            "v1": "vitest --reporter=verbose",
                            "v2": "vitest run --reporter=verbose",
                            "v3": "vitest run --reporter=dot --reporter=verbose",
                            "j1": "jest --verbose",
                            "j2": "jest --silent --verbose",
                            "p1": "pytest --tb=long",
                            "p2": "pytest -q --tb=long",
                            "p3": "pytest -v --tb=long",
                        }
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )

            pre = prompt_output.run_output_audit(ws)
            pre_cmds = [f["metrics"].get("command") for f in pre["findings"]]
            self.assertNotIn("addopts =", pre_cmds)
            self.assertNotIn("pytest --tb=short", pre_cmds)
            self.assertIn("pytest", pre_cmds)
            self.assertIn("@$(PYTHON) -m pytest", pre_cmds)

            fix_res = autofix.run_autofix(ws, apply=True)
            self.assertNotIn("pytest.ini", {c["file"] for c in fix_res["changes"]})

            self.assertEqual(
                (ws / "Makefile").read_text(encoding="utf-8"),
                "test: ; pytest -q --tb=short\nsilent:\n\t@$(PYTHON) -m pytest -q --tb=short\n",
            )
            self.assertEqual(
                (ws / "pytest.ini").read_text(encoding="utf-8"),
                "[pytest]\naddopts =\n    -q --tb=short\n",
            )
            self.assertEqual(
                (ws / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"),
                "name: ci\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n"
                "      - name: Plain cont\n"
                "        run: pytest\n"
                "          --tb=short\n"
                "      - name: Nextline plain\n"
                "        run:\n"
                "          pytest -q --tb=short\n",
            )
            pkg = json.loads((ws / "package.json").read_text(encoding="utf-8"))
            self.assertEqual(pkg["scripts"]["v1"], "vitest run --reporter=dot")
            self.assertEqual(pkg["scripts"]["v2"], "vitest run --reporter=dot")
            self.assertEqual(pkg["scripts"]["v3"], "vitest run --reporter=dot")
            self.assertEqual(pkg["scripts"]["j1"], "jest --silent")
            self.assertEqual(pkg["scripts"]["j2"], "jest --silent")
            self.assertEqual(pkg["scripts"]["p1"], "pytest -q --tb=short")
            self.assertEqual(pkg["scripts"]["p2"], "pytest -q --tb=short")
            self.assertEqual(pkg["scripts"]["p3"], "pytest -q --tb=short")

            # Also verify noisy multiline pytest.ini IS fixed cleanly without duplicating addopts
            (ws / "pytest.ini").write_text("[pytest]\naddopts =\n    -v\n    --cov=pkg\n", encoding="utf-8")
            autofix.run_autofix(ws, apply=True)
            self.assertEqual(
                (ws / "pytest.ini").read_text(encoding="utf-8"),
                "[pytest]\naddopts = --cov=pkg -q --tb=short\n",
            )

    # ------------------------------------------------------------------
    # Item 9 (P1-C): Benign git search/log & encoding="ascii"
    # ------------------------------------------------------------------
    def test_p1_c_benign_git_search_log_and_encoding_ascii_allow(self) -> None:
        for safe_cmd in (
            'python3 -c \'print(open(".git/HEAD", encoding="ascii").read())\'',
            'git grep ".env" README.md',
            'git grep -e ".env" -- docs/',
            'git log -S ".env" --oneline',
            'git log -G "\\.env" --oneline',
            'git log --grep ".env" --oneline',
            'git log --grep=".env"',
        ):
            with self.subTest(safe_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

        for unsafe_cmd in (
            'git grep "SECRET" .env',
            "git grep -f .env",
            "git log -p -- .env",
            "git add -f .env",
            "git push --force origin main",
        ):
            with self.subTest(unsafe_cmd=unsafe_cmd):
                self._assert_cmd_both(unsafe_cmd, "deny")

    # ------------------------------------------------------------------
    # Item 10 (P2-A/B/C): session_fence pro-max, session_route workspace prefix, SARIF UNC
    # ------------------------------------------------------------------
    def test_p2_abc_pro_max_workspace_overlap_and_sarif_unc(self) -> None:
        # P2-A
        self.assertRegex("gemini-4-pro-max", common.FALLBACK_XHIGH_OR_MAX_RE)
        res_pro = session_fence.evaluate_session({"modelName": "gemini-4-pro-max", "lastUserInput": "list files"}, env={})
        self.assertIn("injectSteps", res_pro)
        self.assertIn("+72% cost vs `high`", res_pro["injectSteps"][0]["ephemeralMessage"])
        self.assertEqual(session_fence.evaluate_session({"modelName": "qwen-2.5-max", "lastUserInput": "list files"}, env={}), {})

        # P2-B
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            tpath = ws / "transcript.jsonl"
            tpath.write_text(
                "\n".join(
                    [
                        json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "/swarm edit files"}),
                        json.dumps({"step_index": 1, "type": "SWARM", "action": "add", "name": "w1"}),
                        json.dumps({"step_index": 2, "type": "SWARM", "action": "add", "name": "w2"}),
                        json.dumps({"step_index": 3, "type": "SWARM", "action": "add", "name": "w3"}),
                        json.dumps({"step_index": 4, "type": "EDIT_FILE", "agent": "w1", "args": {"TargetFile": "src/shared.py"}}),
                        json.dumps({"step_index": 5, "type": "EDIT_FILE", "agent": "w2", "args": {"TargetFile": f"{ws}/src/shared.py"}}),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            res_route = session_route.run_route_audit(ws, tpath)
            self.assertIn("UNNEEDED_SWARM_15X_GATE", [f["id"] for f in res_route["findings"]], res_route)
            self.assertEqual(res_route["sessions"][0]["overlapping_files"], ["src/shared.py"])

        # P2-C
        sarif = agy_max_audit.format_sarif_report(
            {
                "findings": [
                    {
                        "id": "X",
                        "severity": "warn",
                        "section": "s",
                        "file": r"\\server\share\AGENTS.md",
                        "message": "m",
                        "recommendation": "r",
                    },
                    {
                        "id": "Y",
                        "severity": "warn",
                        "section": "s",
                        "file": r"\\my server\my share\AGENTS.md",
                        "message": "m",
                        "recommendation": "r",
                    },
                ]
            },
            Path("."),
        )
        uris = [r["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] for r in sarif["runs"][0]["results"]]
        self.assertEqual(uris, ["file://server/share/AGENTS.md", "file://my%20server/my%20share/AGENTS.md"])

    def test_compiled_hooks_stay_under_linux_max_arg_strlen(self) -> None:
        hooks = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
        for group in hooks.values():
            for entries in group.values():
                for entry in entries:
                    if "command" in entry:
                        cmds = [entry["command"]]
                    else:
                        cmds = [h["command"] for h in entry.get("hooks", [])]
                    for cmd in cmds:
                        argv = shlex.split(cmd)
                        for arg in argv:
                            self.assertLess(len(arg.encode("utf-8")), 128000, f"Hook arg near MAX_ARG_STRLEN: {len(arg)}")


if __name__ == "__main__":
    unittest.main()
