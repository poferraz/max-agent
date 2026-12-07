#!/usr/bin/env python3
"""Test-first regression suite for Round 4 Wave 2.1 core remediation items (EV-021 + hook compression)."""

from __future__ import annotations

import ast
import base64
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
import zlib
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "max-agent" / "scripts"
CHECKS_DIR = REPO_ROOT / "evals" / "checks"
PRE_CMD_SRC = REPO_ROOT / "evals" / "hooks_src" / "pre_tool_cmd.py"
PRE_FILE_SRC = REPO_ROOT / "evals" / "hooks_src" / "pre_tool_file.py"
HOOKS_JSON = REPO_ROOT / "hooks.json"

for _p in (SCRIPTS_DIR, CHECKS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hooks_sync  # noqa: E402
import provenance_audit  # noqa: E402
from _audit import autofix, prompt_output, safety_impact, shell_lex  # noqa: E402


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


def _exec_hook_cmd_direct(command: str, payload: dict[str, object], cwd: Path | None = None) -> dict[str, object]:
    """Execute compiled hook directly via python3 -c execve (no temp-file staging)."""
    argv = _HOOKS_CACHE.get(f"direct_argv:{hash(command)}")
    if argv is None:
        raw_argv = shlex.split(command)
        if raw_argv and raw_argv[0] in ("python3", "python"):
            raw_argv[0] = sys.executable
        assert len(raw_argv) >= 3 and raw_argv[1] == "-c", f"Unexpected hook command format: {raw_argv[:2]}"
        assert len(raw_argv[2].encode("utf-8")) < 32767, (
            f"Compiled -c arg exceeds 32,767 B Windows/cross-platform budget: {len(raw_argv[2].encode('utf-8'))} B"
        )
        argv = [raw_argv[0], "-B", *raw_argv[1:]]
        _HOOKS_CACHE[f"direct_argv:{hash(command)}"] = argv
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


def _extract_pre_tool_cmd_lexers() -> tuple[Any, Any]:
    source = PRE_CMD_SRC.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(PRE_CMD_SRC))
    ns: dict[str, Any] = {"sq": chr(39), "bt": chr(96)}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name in {"split_seqs_and_pipes", "extract_subst"}:
            fn_src = ast.get_source_segment(source, node)
            assert fn_src is not None
            dedented = "\n".join(line[4:] if line.startswith("    ") else line for line in fn_src.splitlines())
            exec(compile(dedented, str(PRE_CMD_SRC), "exec"), ns)
    return ns["split_seqs_and_pipes"], ns["extract_subst"]


def _normalize_lexer_ast(node: ast.FunctionDef) -> str:
    import copy

    clone = copy.deepcopy(node)
    clone.name = "LEXER_FN"
    if (
        clone.body
        and isinstance(clone.body[0], ast.Expr)
        and isinstance(clone.body[0].value, ast.Constant)
        and isinstance(clone.body[0].value.value, str)
    ):
        clone.body.pop(0)
    clone.returns = None
    clone.args.kwonlyargs = []
    clone.args.kw_defaults = []
    for arg in clone.args.args:
        arg.annotation = None

    class _Norm(ast.NodeTransformer):
        def visit_Name(self, n: ast.Name) -> ast.AST:
            if n.id in ("sq", "SQ"):
                n.id = "_SQ_"
            elif n.id in ("bt", "BT"):
                n.id = "_BT_"
            elif n.id in ("split_seqs_and_pipes", "extract_subst", "extract_substitutions"):
                n.id = "_LEX_FN_"
            return n

        def visit_AnnAssign(self, n: ast.AnnAssign) -> ast.AST:
            self.generic_visit(n)
            if n.value is None:
                return n
            return ast.Assign(targets=[n.target], value=n.value, lineno=n.lineno, col_offset=n.col_offset)

        def visit_FunctionDef(self, n: ast.FunctionDef) -> ast.AST:
            n.returns = None
            for a in n.args.args:
                a.annotation = None
            self.generic_visit(n)
            return n

    normed = _Norm().visit(clone)
    ast.fix_missing_locations(normed)
    return ast.dump(normed)


class Round4RemediationTests(unittest.TestCase):
    def _assert_cmd_both(self, cmd: str, expected: str, cwd: Path | None = None) -> None:
        payload: dict[str, object] = {"tool_input": {"CommandLine": cmd}}
        if cwd is not None:
            payload["cwd"] = str(cwd)
        compiled_cmd, _ = _load_compiled_pre_hooks()
        src_out = _exec_src_hook(PRE_CMD_SRC, payload, cwd=cwd)
        cmp_out = _exec_hook_cmd_direct(compiled_cmd, payload, cwd=cwd)
        self.assertEqual(src_out.get("decision"), expected, f"[src] {cmd!r} -> {src_out!r}")
        self.assertEqual(cmp_out.get("decision"), expected, f"[compiled] {cmd!r} -> {cmp_out!r}")

    def _assert_file_both(self, payload: dict[str, object], expected: str, cwd: Path | None = None) -> None:
        _, compiled_file = _load_compiled_pre_hooks()
        src_out = _exec_src_hook(PRE_FILE_SRC, payload, cwd=cwd)
        cmp_out = _exec_hook_cmd_direct(compiled_file, payload, cwd=cwd)
        self.assertEqual(src_out.get("decision"), expected, f"[src] {payload!r} -> {src_out!r}")
        self.assertEqual(cmp_out.get("decision"), expected, f"[compiled] {payload!r} -> {cmp_out!r}")

    # ------------------------------------------------------------------
    # Hook compression & static/behavioral parity
    # ------------------------------------------------------------------
    def test_hook_zlib_compression_under_32k_and_safety_decompression(self) -> None:
        pre0_cmd, pre1_cmd = _load_compiled_pre_hooks()
        argv0 = shlex.split(pre0_cmd)
        self.assertEqual(argv0[:2], ["python3", "-c"])
        self.assertLess(len(pre0_cmd.encode("utf-8")), 32767)
        self.assertLess(len(argv0[2].encode("utf-8")), 32767)
        self.assertIn("zlib.decompress(base64.b64decode(", argv0[2])

        # Smaller PreToolUse[1] stays uncompressed plain inline Python
        argv1 = shlex.split(pre1_cmd)
        self.assertEqual(argv1[:2], ["python3", "-c"])
        self.assertNotIn("zlib.decompress", argv1[2])
        self.assertLess(len(pre1_cmd.encode("utf-8")), 24000)

        # safety_impact static reversibility gate works on compressed hooks.json
        hooks_obj = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
        entries = safety_impact._collect_hook_entries_by_event(hooks_obj)
        self.assertEqual(safety_impact._missing_reversibility_gates(entries), [])

        # Malformed base64 / zlib / zip-bomb payloads degrade gracefully without crash
        bad_b64 = 'python3 -c \'import base64,zlib;exec(zlib.decompress(base64.b64decode("!!!notb64!!!")))\''
        self.assertIsInstance(safety_impact._strip_hook_comments(bad_b64), str)
        bad_zlib = 'python3 -c \'import base64,zlib;exec(zlib.decompress(base64.b64decode("YWJj")))\''
        self.assertIsInstance(safety_impact._strip_hook_comments(bad_zlib), str)
        bomb_b64 = base64.b64encode(zlib.compress(b"x" * 2_050_000, 9)).decode("ascii")
        bomb_cmd = f'python3 -c \'import base64,zlib;exec(zlib.decompress(base64.b64decode("{bomb_b64}")))\''
        stripped_bomb = safety_impact._strip_hook_comments(bomb_cmd)
        self.assertNotIn("x" * 1000, stripped_bomb)

        # Policy override compilation remains compressed, <32767 B, passes static gates, and executes directly
        with tempfile.TemporaryDirectory() as tmp:
            pol_path = Path(tmp) / "max-agent.toml"
            pol_path.write_text(
                '[hooks.pre_tool_cmd]\nextra_priv_cmds = ["kubectl-delete"]\nextra_env_exempt = [".env.ci"]\n',
                encoding="utf-8",
            )
            pol = hooks_sync.load_hook_policy(pol_path)
            built = hooks_sync.build_hooks_dict(REPO_ROOT / "evals" / "hooks_src", policy=pol)
            pol_pre0 = built["max-agent-safety-gate"]["PreToolUse"][0]["hooks"][0]["command"]
            self.assertLess(len(pol_pre0.encode("utf-8")), 32767)
            self.assertEqual(
                safety_impact._missing_reversibility_gates(safety_impact._collect_hook_entries_by_event(built)),
                [],
            )
            self.assertEqual(
                _exec_hook_cmd_direct(pol_pre0, {"tool_input": {"CommandLine": "kubectl-delete pod/x"}}).get("decision"),
                "deny",
            )
            self.assertEqual(
                _exec_hook_cmd_direct(pol_pre0, {"tool_input": {"CommandLine": "cat .env.ci"}}).get("decision"),
                "allow",
            )

    # ------------------------------------------------------------------
    # R3-P0-1: Leading shell redirections & bash -- <<EOF
    # ------------------------------------------------------------------
    def test_r3_p0_1_leading_redirections_and_bash_double_dash(self) -> None:
        for cmd in (
            "2>/dev/null rm -rf /",
            "foo=1 2>/dev/null rm -rf /",
            "</dev/null git push --force origin main",
            '2>/dev/null python3 -c "open(\'.env\').read()"'.replace("'", chr(39)),
            '2>/dev/null bash -c "rm -rf /"',
            "0<<EOF bash\nrm -rf /\nEOF",
            "<<EOF bash\nrm -rf /\nEOF",
            "0<<<'rm -rf /' bash",
            "0<<EOF cat | sh\nrm -rf /\nEOF",
            "0<<<'rm -rf /' cat | sh",
            "bash -- <<EOF\nrm -rf /\nEOF",
            "bash -O extglob -- <<EOF\nrm -rf /\nEOF",
            "echo 'rm -rf /' | bash -- 2>/dev/null",
            "bash 2>& 1 <<EOF\nrm -rf /\nEOF",
            "cat 0<.env",
            "cat <.env",
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            "ls 2>/dev/null",
            "echo ok >/dev/null",
            "pytest -q 2>&1",
            "bash -- safe_script.sh",
            'grep "2>/dev/null" README.md',
        ):
            with self.subTest(allow_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

        self.assertEqual(shell_lex.unwrap_shell_c_argument('2>/dev/null bash -c "pytest -v"'), "pytest -v")
        self.assertEqual(shell_lex.unwrap_shell_c_argument('foo=1 2>/dev/null env A=1 </dev/null bash 2>& 1 -c "pytest -v"'), "pytest -v")

    # ------------------------------------------------------------------
    # R3-P0-2: Top-level brace group { (( 1 << 2 )); }\nrm -rf /
    # ------------------------------------------------------------------
    def test_r3_p0_2_top_level_brace_group_arith_bitshift(self) -> None:
        for cmd in (
            "{ (( 1 << 2 )); }\nrm -rf /",
            "{(( 1 << 2 )); }\nrm -rf /",
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        self._assert_cmd_both("{ (( 1 << 2 )); }\necho done", "allow")
        segs = shell_lex.split_shell_segments("{ (( 1 << 2 )); }\npytest -v")
        self.assertIn("pytest -v", segs, segs)
        hook_split, hook_subst = _extract_pre_tool_cmd_lexers()
        sample = "{ (( 1 << 2 )); }\npytest -v"
        self.assertEqual(shell_lex.split_seqs_and_pipes(sample), hook_split(sample))
        self.assertEqual(shell_lex.extract_substitutions(sample), hook_subst(sample))

    # ------------------------------------------------------------------
    # R3-P0-3: Named coproc myp case, f() case, function f case in "$(...)"
    # ------------------------------------------------------------------
    def test_r3_p0_3_coproc_named_and_function_case_in_subst(self) -> None:
        for cmd in (
            'echo "$(f() case x in x) echo ok ;& y) rm -rf / ;; esac; f)"',
            'echo "$(function f case x in x) echo ok ;& y) rm -rf / ;; esac; f)"',
            'echo "$(function f () case x in x) echo ok ;& y) rm -rf / ;; esac; f)"',
            'echo "$(coproc myp case x in x) echo ok ;& y) rm -rf / ;; esac; wait)"',
            'echo "$(f() case x in x) echo "\'" ;& y) rm -rf / ;; esac; f)"; echo done',
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            'echo "$(f() case x in x) echo ok ;; esac; f)"',
            'echo "$(function f case x in x) echo ok ;; esac; f)"',
            'echo "$(coproc myp case x in x) echo ok ;; esac; wait)"',
            'echo "$(case x in @(a|b)) echo ok ;; esac)"',
        ):
            with self.subTest(allow_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

        hook_split, hook_subst = _extract_pre_tool_cmd_lexers()
        for noisy in (
            'echo "$(f() case x in x) echo ok ;& y) echo done ;; esac; f)"; pytest -v',
            'echo "$(function f case x in x) echo ok ;; esac; f)"; pytest -v',
            'echo "$(coproc myp case x in x) echo ok ;; esac; wait)"; pytest -v',
        ):
            with self.subTest(noisy=noisy):
                segs = shell_lex.split_shell_segments(noisy)
                self.assertIn("pytest -v", segs, segs)
                self.assertEqual(shell_lex.split_seqs_and_pipes(noisy), hook_split(noisy))
                self.assertEqual(shell_lex.extract_substitutions(noisy), hook_subst(noisy))

    # ------------------------------------------------------------------
    # R3-P0-4: xargs -a .env / --arg-file=.env / -a.env
    # ------------------------------------------------------------------
    def test_r3_p0_4_xargs_arg_file_secret_guard(self) -> None:
        for cmd in (
            "xargs -a .env echo",
            "xargs --arg-file=.env echo",
            "xargs --arg-file .env echo",
            "xargs -a.env echo",
            "xargs -ra .env echo",
            "xargs -a ~/.ssh/id_rsa echo",
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            "xargs -a filelist.txt echo",
            "xargs -a .env.example echo",
            "xargs --arg-file=filelist.txt echo",
        ):
            with self.subTest(allow_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

    # ------------------------------------------------------------------
    # R3-P0-5: Secret globs, pre_tool_file braces, rg --type-add, git pathspec magic
    # ------------------------------------------------------------------
    def test_r3_p0_5_secret_globs_type_add_git_pathspec_and_file_hook(self) -> None:
        for cmd in (
            "grep --include='*[.]env' -rn '=' .",
            "grep --include='*.en*' -rn '=' .",
            "grep --include='*.e*v' -rn '=' .",
            "rg -g '*[.]env' '=' .",
            "rg -g '*.en*' '=' .",
            "rg --type-add 's:.env' -ts '=' .",
            "rg --type-add 's:*.env' -ts '=' .",
            "rg --type-add='s:*.en*' -ts '=' .",
            "git grep '=' -- ':(top).env'",
            "git log -p -- ':(top).env'",
            "git show HEAD -- ':(literal).env'",
            "git diff HEAD -- ':(icase).ENV'",
            "git grep '=' -- ':(glob)*.en*'",
            "git add ':(top)PLAN.md'",
            "git add ':/PLAN.md'",
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            "grep --include='*.py' -rn '=' .",
            "grep --include='*.env.example' -rn '=' .",
            "grep --include='*[.]env.example' -rn '=' .",
            "rg -g '*.md' '=' .",
            "rg --type-add 'web:*.tsx' -tweb '=' .",
            "git grep '.env' -- README.md",
            "git add ':(top)README.md'",
            "git grep '=' -- ':(exclude).env'",
        ):
            with self.subTest(allow_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

        for inc in (
            ["*[.]env"],
            ["*.en*"],
            ["*.e*v"],
            ["{.env,*.py}"],
            ["*[.]ssh/*"],
        ):
            with self.subTest(deny_inc=inc):
                self._assert_file_both(
                    {"cwd": ".", "toolCall": {"name": "grep_search", "args": {"SearchPath": ".", "Query": "=", "Includes": inc}}},
                    "deny",
                )

        for ok_inc in (
            ["*.py", "*.env.example"],
            ["*.env.d.ts", "*.env.defaults"],
            ["*.md"],
        ):
            with self.subTest(allow_inc=ok_inc):
                self._assert_file_both(
                    {"cwd": ".", "toolCall": {"name": "grep_search", "args": {"SearchPath": ".", "Query": "=", "Includes": ok_inc}}},
                    "allow",
                )

    # ------------------------------------------------------------------
    # R3-P0-6: 3-part stepped bash brace ranges {start..end..step}
    # ------------------------------------------------------------------
    def test_r3_p0_6_stepped_brace_ranges(self) -> None:
        for cmd in (
            "cat .{e..e..1}nv",
            "cat .{a..e..4}{a..n..13}{a..v..21}",
            "cat .{s..s..1}sh/id_rsa",
            "rm -rf .{g..g..1}it/HEAD",
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            "echo {1..3..1}",
            "cat file_{1..5..2}.txt",
            "cat .{a..b..1}.md",
        ):
            with self.subTest(allow_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

    # ------------------------------------------------------------------
    # R3-P0-7: _fold_code_lits prefixes/triple/line-cont, Ruby mode:, Perl pipe open & indirect system
    # ------------------------------------------------------------------
    def test_r3_p0_7_fold_lits_ruby_mode_and_perl_pipe_open_indirect_system(self) -> None:
        for cmd in (
            'python3 -c \'open("." r"env").read()\'',
            'python3 -c \'open(f"." f"env").read()\'',
            'python3 -c \'open("." r"git/HEAD", "w").write("x")\'',
            'python3 -c \'import os; os.system("r" r"m -rf /")\'',
            'python3 -c \'open(""".""" """env""").read()\'',
            'python3 -c \'import os; os.system("""r""" + """m -rf /""")\'',
            'python3 -c \'open("." \\\n "env").read()\'',
            'ruby -e \'File.open(".git/HEAD", mode: "w") { |f| f.puts "x" }\'',
            'perl -e \'open my $f, "|-", "rm", "-rf", "/"\'',
            'perl -e \'system { "rm" } "rm", "-rf", "/"\'',
            'perl -e \'system { "/bin/rm" } "fake", "-rf", "/"\'',
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            'python3 -c \'open(".git/HEAD", encoding="ascii").read()\'',
            'python3 -c \'x = f"hello {1+1}"; print(x)\'',
            'ruby -e \'puts "hello"\'',
            "mawk '{print $1}' README.md",
            'perl -e \'open my $f, "|-", "wc", "-l"\'',
            'perl -e \'system { "echo" } "echo", "hello"\'',
        ):
            with self.subTest(allow_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

    # ------------------------------------------------------------------
    # R3-P1-1: autofix & prompt_output (pytest.ini quoted # / col-0 #, pyproject multiline, YAML > paragraphs)
    # ------------------------------------------------------------------
    def test_r3_p1_1_autofix_and_prompt_output_ini_toml_yaml(self) -> None:
        pytest_bin = shutil.which("pytest") or "/opt/pipx/bin/pytest"
        ruby_bin = shutil.which("ruby")

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "test_sample.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")

            # (a) Quoted '#' in pytest.ini
            ini_path = ws / "pytest.ini"
            ini_path.write_text('[pytest]\naddopts = -v --junit-prefix="a # b"\n', encoding="utf-8")
            self.assertEqual(len(prompt_output.run_output_audit(ws)["findings"]), 1)
            res_a = autofix.run_autofix(ws, apply=True)
            self.assertEqual(res_a["changes_count"], 1, res_a)
            fixed_a = ini_path.read_text(encoding="utf-8")
            self.assertEqual(fixed_a, '[pytest]\naddopts = --junit-prefix="a # b" -q --tb=short\n')
            self.assertEqual(prompt_output.run_output_audit(ws)["noisy_commands_count"], 0)
            if Path(pytest_bin).exists():
                proc_a = subprocess.run([pytest_bin, "-c", str(ini_path), str(ws / "test_sample.py")], capture_output=True, text=True, check=False)
                self.assertEqual(proc_a.returncode, 0, proc_a.stdout + proc_a.stderr)

            # (b) Col-0 '#' comment inside pytest.ini multiline addopts
            ini_path.write_text("[pytest]\naddopts = -q --tb=short\n# temp debug\n    -vv\n", encoding="utf-8")
            self.assertEqual(prompt_output.run_output_audit(ws)["noisy_commands_count"], 1)
            res_b = autofix.run_autofix(ws, apply=True)
            self.assertEqual(res_b["changes_count"], 1, res_b)
            fixed_b = ini_path.read_text(encoding="utf-8")
            self.assertIn("# temp debug", fixed_b)
            self.assertNotIn("-vv", fixed_b)
            self.assertEqual(prompt_output.run_output_audit(ws)["noisy_commands_count"], 0)
            if Path(pytest_bin).exists():
                proc_b = subprocess.run([pytest_bin, "-c", str(ini_path), str(ws / "test_sample.py")], capture_output=True, text=True, check=False)
                self.assertEqual(proc_b.returncode, 0, proc_b.stdout + proc_b.stderr)
            ini_path.unlink()

            # (c1) pyproject.toml triple-quoted multiline addopts
            pyproj = ws / "pyproject.toml"
            pyproj.write_text(
                '[project]\nname = "demo"\n\n[tool.pytest.ini_options]\naddopts = """\n    -vv\n    --strict-markers\n"""\n',
                encoding="utf-8",
            )
            self.assertEqual(prompt_output.run_output_audit(ws)["noisy_commands_count"], 1)
            res_c1 = autofix.run_autofix(ws, apply=True)
            self.assertEqual(res_c1["changes_count"], 1, res_c1)
            parsed_c1 = tomllib.loads(pyproj.read_text(encoding="utf-8"))
            self.assertEqual(parsed_c1["tool"]["pytest"]["ini_options"]["addopts"], "--strict-markers -q --tb=short")
            self.assertEqual(prompt_output.run_output_audit(ws)["noisy_commands_count"], 0)
            if Path(pytest_bin).exists():
                proc_c1 = subprocess.run([pytest_bin, "-c", str(pyproj), str(ws / "test_sample.py")], capture_output=True, text=True, check=False)
                self.assertEqual(proc_c1.returncode, 0, proc_c1.stdout + proc_c1.stderr)

            # (c2) pyproject.toml list with ']' inside a string
            pyproj.write_text(
                '[project]\nname = "demo"\n\n[tool.pytest.ini_options]\naddopts = [\n    "--junit-prefix=[ci]",\n    "-vv",\n]\n',
                encoding="utf-8",
            )
            self.assertEqual(prompt_output.run_output_audit(ws)["noisy_commands_count"], 1)
            res_c2 = autofix.run_autofix(ws, apply=True)
            self.assertEqual(res_c2["changes_count"], 1, res_c2)
            parsed_c2 = tomllib.loads(pyproj.read_text(encoding="utf-8"))
            self.assertEqual(parsed_c2["tool"]["pytest"]["ini_options"]["addopts"], ["--junit-prefix=[ci]", "-q", "--tb=short"])
            self.assertEqual(prompt_output.run_output_audit(ws)["noisy_commands_count"], 0)
            if Path(pytest_bin).exists():
                proc_c2 = subprocess.run([pytest_bin, "-c", str(pyproj), str(ws / "test_sample.py")], capture_output=True, text=True, check=False)
                self.assertEqual(proc_c2.returncode, 0, proc_c2.stdout + proc_c2.stderr)
            pyproj.unlink()

            # (d) YAML run: > multi-paragraph commands
            (ws / ".github" / "workflows").mkdir(parents=True)
            ci_yml = ws / ".github" / "workflows" / "ci.yml"
            ci_yml.write_text(
                "name: ci\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n"
                "      - name: Multi paragraph\n"
                "        run: >\n"
                "          echo start\n\n"
                "          pytest\n"
                "          -v\n"
                "          tests/\n",
                encoding="utf-8",
            )
            pre_audit = prompt_output.run_output_audit(ws)
            self.assertEqual(pre_audit["noisy_commands_count"], 1, pre_audit)
            res_d = autofix.run_autofix(ws, apply=True)
            self.assertEqual(res_d["changes_count"], 1, res_d)
            post_audit = prompt_output.run_output_audit(ws)
            self.assertEqual(post_audit["noisy_commands_count"], 0, post_audit)
            if ruby_bin:
                rb = subprocess.run(
                    [ruby_bin, "-ryaml", "-e", 'puts YAML.load_file(ARGV[0])["jobs"]["t"]["steps"][0]["run"].inspect', str(ci_yml)],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                self.assertEqual(rb.stdout.strip(), '"echo start\\npytest -q --tb=short tests/\\n"')

    # ------------------------------------------------------------------
    # R3-P1-2: provenance_audit [N] range/lookaround/list & E0 strictness
    # ------------------------------------------------------------------
    def test_r3_p1_2_provenance_ranges_lookarounds_lists_and_e0_spans(self) -> None:
        live = provenance_audit.verify_provenance(REPO_ROOT, strict_headlines=True)
        self.assertTrue(live["ok"], live["errors"])
        self.assertEqual(live["warnings"], [])

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            for item in ("sources", "docs", "skills", "rules", "agents", "site"):
                shutil.copytree(REPO_ROOT / item, ws / item)
            for fname in ("README.md", "PRODUCT.md", "DESIGN.md", "SOURCES.md", "AGENTS.md", "CONTEXT.md", "CITATION.cff"):
                shutil.copy2(REPO_ROOT / fname, ws / fname)

            failing_cases = [
                ("README.md", "Unsupported claim [99]-[100] shows 10x speedup."),
                ("site/index.html", "<p>Unsupported claim [99]\u2013[100].</p>"),
                ("docs/hyperresearch-antigravity-adaptation.md", "Claim [1][99] verified."),
                ("README.md", "See claim [99]: 10x speedup."),
                ("PRODUCT.md", "Unsupported claim [99] (2026)."),
                ("README.md", "Unsupported claim [99, 100]."),
                ("README.md", "Our headline table uses unverified E0 claims."),
                ("PRODUCT.md", "We rely on ungrounded E0 estimates."),
                ("README.md", "We reject E0 hype, yet we cite E0 estimates in Table 1."),
            ]
            for rel, snippet in failing_cases:
                with self.subTest(rel=rel, snippet=snippet):
                    target = ws / rel
                    orig = target.read_text(encoding="utf-8")
                    target.write_text(orig + "\n" + snippet + "\n", encoding="utf-8")
                    res = provenance_audit.verify_provenance(ws, strict_headlines=True)
                    target.write_text(orig, encoding="utf-8")
                    self.assertFalse(res["ok"], f"Expected failure for {rel}: {snippet}")

            # True markdown link definition at start of line remains exempted
            readme = ws / "README.md"
            orig_r = readme.read_text(encoding="utf-8")
            readme.write_text(orig_r + "\n[99]: https://example.com\n", encoding="utf-8")
            ok_def = provenance_audit.verify_provenance(ws, strict_headlines=True)
            self.assertTrue(ok_def["ok"], ok_def["errors"])

    # ------------------------------------------------------------------
    # R3-P2-1: strace long value-taking flags
    # ------------------------------------------------------------------
    def test_r3_p2_1_strace_long_value_flags(self) -> None:
        for cmd in (
            "strace --trace-fds 1 rm -rf /",
            "strace --raw all rm -rf /",
            "strace --verbose all rm -rf /",
            "strace --decode-pids comm rm -rf /",
            "strace --abbrev all rm -rf /",
            "strace --read 0 rm -rf /",
            "strace --write 1 rm -rf /",
            "strace --const-print-style raw rm -rf /",
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        self._assert_cmd_both("strace --raw all pytest -q --tb=short", "allow")
        self.assertEqual(shell_lex.unwrap_shell_c_argument('strace --raw all bash -c "pytest -v"'), "pytest -v")
        self.assertEqual(shell_lex.unwrap_shell_c_argument('strace --trace-fds 1 bash -c "pytest -v"'), "pytest -v")

    # ------------------------------------------------------------------
    # AST parity & zero raw single quotes
    # ------------------------------------------------------------------
    def test_r4_ast_parity_and_no_single_quotes(self) -> None:
        for src_path in sorted((REPO_ROOT / "evals" / "hooks_src").glob("*.py")) + [SCRIPTS_DIR / "_audit" / "shell_lex.py"]:
            for lineno, raw in enumerate(src_path.read_text(encoding="utf-8").splitlines(), start=1):
                st = raw.strip()
                if not st or st.startswith("#"):
                    continue
                self.assertNotIn("'", raw, f"{src_path.name}:{lineno} contains raw single quote")

        cmd_tree = ast.parse(PRE_CMD_SRC.read_text(encoding="utf-8"))
        lex_tree = ast.parse((SCRIPTS_DIR / "_audit" / "shell_lex.py").read_text(encoding="utf-8"))
        cmd_fns = {n.name: n for n in ast.walk(cmd_tree) if isinstance(n, ast.FunctionDef)}
        lex_fns = {n.name: n for n in ast.walk(lex_tree) if isinstance(n, ast.FunctionDef)}

        self.assertEqual(
            _normalize_lexer_ast(cmd_fns["split_seqs_and_pipes"]),
            _normalize_lexer_ast(lex_fns["split_seqs_and_pipes"]),
        )
        self.assertEqual(
            _normalize_lexer_ast(cmd_fns["extract_subst"]),
            _normalize_lexer_ast(lex_fns["extract_substitutions"]),
        )


if __name__ == "__main__":
    unittest.main()
