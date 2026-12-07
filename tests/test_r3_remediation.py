#!/usr/bin/env python3
"""Test-first regression suite for Round 3 Wave 2.1 core remediation items (R2-P0-1..7, R2-P1-1..2, R2-P2-1)."""

from __future__ import annotations

import ast
import configparser
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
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

import provenance_audit  # noqa: E402
from _audit import autofix, prompt_output, shell_lex  # noqa: E402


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


def _normalize_lexer_ast(node: ast.FunctionDef, *, strip_annotations_and_defaults: bool = False) -> str:
    """Normalize AST for shared lexer structural parity (ignoring sq/SQ naming, docstrings, and optional annotations)."""
    import copy

    clone = copy.deepcopy(node)
    clone.name = "LEXER_FN"
    if clone.body and isinstance(clone.body[0], ast.Expr) and isinstance(clone.body[0].value, ast.Constant) and isinstance(clone.body[0].value.value, str):
        clone.body.pop(0)
    if strip_annotations_and_defaults:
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

        def visit_Call(self, n: ast.Call) -> ast.AST:
            self.generic_visit(n)
            return n

    normed = _Norm().visit(clone)
    ast.fix_missing_locations(normed)
    return ast.dump(normed)


class Round3RemediationTests(unittest.TestCase):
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
    # R2-P0-1: Arithmetic bitshift << inside $((...)) / ((...)) vs subshell
    # ------------------------------------------------------------------
    def test_r2_p0_1_arithmetic_bitshift_heredoc_and_parity(self) -> None:
        for cmd in (
            "echo $(( 1 << 2 ))\nrm -rf /",
            "echo $(( (1 << 2) + 3 ))\nrm -rf /",
            'echo "$(( 1 << 2 ))"\nrm -rf /',
            "echo $(( 1 << 2\n ))\nrm -rf /",
            "echo $(( 1 << 2\n + $(rm -rf /) ))",
            "echo $(( 1 << $(rm -rf /) ))",
            "(( 1 << 2 ))\nrm -rf /",
            "(( 1 << 2 ))\nsh <<EOF\nrm -rf /\nEOF",
            "if (( 1 << 2 )); then rm -rf /; fi",
            "for (( i=0; i < 1 << 2; i++ )); do rm -rf /; done",
            "echo $(( 1 << 2 ) )\nrm -rf /",
            "( cat <<EOF\n'\nEOF\n); rm -rf /",
            "echo $( (cat <<EOF\n'\nEOF\n) ); rm -rf /",
            "((rm -rf /); echo ok)",
            "(( rm -rf / ) && echo ok)",
            "echo $(( 1 + $(( 2 << 3 )) ))\nrm -rf /",
            "cat <<EOF\n$(( 1 << 2\n ))\n$(rm -rf /)\nEOF",
            'echo "$( (( 1 << 2 )); rm -rf / )"',
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            "echo $(( 1 << 2 ))\necho done",
            "(( 1 << 2 ))\necho done",
            "cat <<EOF\nit's $(( 1 << 2 ))\nEOF\necho done",
            "( cat <<EOF\nit's ok\nEOF\n)",
        ):
            with self.subTest(allow_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

        hook_split, hook_subst = _extract_pre_tool_cmd_lexers()
        for noisy in (
            "echo $(( 1 << 2 ))\npytest -v",
            "(( 1 << 2 ))\npytest -v",
            "echo $(( (1 << 2) + 3 ))\npytest -v",
        ):
            with self.subTest(noisy=noisy):
                segs = shell_lex.split_shell_segments(noisy)
                self.assertIn("pytest -v", segs, segs)
                hits = prompt_output._check_noisy_command_line(noisy)
                self.assertTrue(hits and hits[0]["tool"] == "pytest", hits)
                self.assertEqual(shell_lex.split_seqs_and_pipes(noisy), hook_split(noisy))
                self.assertEqual(shell_lex.extract_substitutions(noisy), hook_subst(noisy))

        self.assertEqual(prompt_output._check_noisy_command_line("echo $(( pytest + 1 ))"), [])

        for parity_sample in (
            "echo $(( 1 << 2 ))\necho $(rm -rf /)",
            "echo $(( 1 << $(rm -rf /) ))",
            "echo $(( 1 << 2\n + $(rm -rf /) ))",
            "(( 1 << 2 ))\n$(rm -rf /)",
            "( cat <<EOF\n'\nEOF\n); rm -rf /",
            "cat <<EOF\n$(( 1 << 2\n ))\n$(rm -rf /)\nEOF",
        ):
            with self.subTest(parity_sample=parity_sample):
                self.assertEqual(shell_lex.split_seqs_and_pipes(parity_sample), hook_split(parity_sample))
                self.assertEqual(shell_lex.extract_substitutions(parity_sample), hook_subst(parity_sample))

    # ------------------------------------------------------------------
    # R2-P0-2: cat <<=EOF and FD-prefixed bash 0<<EOF heredocs
    # ------------------------------------------------------------------
    def test_r2_p0_2_eq_heredoc_and_fd_prefixed_heredoc(self) -> None:
        for cmd in (
            "cat <<=EOF\n'\n=EOF\nrm -rf /",
            "cat <<\\=EOF\n'\n=EOF\nrm -rf /",
            "bash 0<<EOF\nrm -rf /\nEOF",
            "sh 0<<-EOF\n\trm -rf /\n\tEOF",
            "bash 0<< EOF\nrm -rf /\nEOF",
            "bash 0<<=EOF\nrm -rf /\n=EOF",
            "bash 0<<< 'rm -rf /'",
            "bash 0<<<'rm -rf /'",
            "bash 2>/dev/null <<EOF\nrm -rf /\nEOF",
            "cat 0<<EOF | sh\nrm -rf /\nEOF",
            "cat 0<<=EOF | sh\nrm -rf /\n=EOF",
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            "cat <<=EOF\nit's safe\n=EOF\necho ok",
            "bash 0<<EOF\necho safe\nEOF",
            "(( x = 1, x <<= 2 ))\necho done",
        ):
            with self.subTest(allow_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

        hook_split, hook_subst = _extract_pre_tool_cmd_lexers()
        for noisy in (
            "cat <<=EOF\n'\n=EOF\npytest -v",
            "bash 0<<EOF\necho ok\nEOF\npytest -v",
        ):
            with self.subTest(noisy=noisy):
                segs = shell_lex.split_shell_segments(noisy)
                self.assertIn("pytest -v", segs, segs)
                self.assertEqual(shell_lex.split_seqs_and_pipes(noisy), hook_split(noisy))
                self.assertEqual(shell_lex.extract_substitutions(noisy), hook_subst(noisy))

    # ------------------------------------------------------------------
    # R2-P0-3: case preceded by time / time -p / ! / coproc in "$(...)"
    # ------------------------------------------------------------------
    def test_r2_p0_3_time_bang_coproc_before_case_in_subst(self) -> None:
        for cmd in (
            'echo "$(time case x in x) echo ok ;& y) rm -rf / ;; esac)"',
            'echo "$(time -p case x in x) echo ok ;& y) rm -rf / ;; esac)"',
            'echo "$(time -- case x in x) echo ok ;& y) rm -rf / ;; esac)"',
            'echo "$(! time -p case x in x) echo ok ;& y) rm -rf / ;; esac)"',
            'echo "$(! case x in x) echo ok ;& y) rm -rf / ;; esac)"',
            'echo "$(coproc case x in x) echo ok ;& y) rm -rf / ;; esac)"',
            'echo "$(time case x in x) echo "\'" ;& y) rm -rf / ;; esac)"; echo done',
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            'echo "$(time case x in x) echo ok ;; esac)"',
            'echo "$(time -p case x in x) echo ok ;; esac)"',
            'echo "$(! case x in x) echo ok ;; esac)"',
        ):
            with self.subTest(allow_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

        hook_split, hook_subst = _extract_pre_tool_cmd_lexers()
        for noisy in (
            'echo "$(time case x in x) echo ok ;& y) echo done ;; esac)"; pytest -v',
            'echo "$(time -p case x in x) echo ok ;; esac)"; pytest -v',
            'echo "$(! case x in x) echo ok ;; esac)"; pytest -v',
            'echo "$(coproc case x in x) echo ok ;; esac)"; pytest -v',
        ):
            with self.subTest(noisy=noisy):
                segs = shell_lex.split_shell_segments(noisy)
                self.assertIn("pytest -v", segs, segs)
                hits = prompt_output._check_noisy_command_line(noisy)
                self.assertTrue(hits and hits[0]["tool"] == "pytest", hits)
                self.assertEqual(shell_lex.split_seqs_and_pipes(noisy), hook_split(noisy))
                self.assertEqual(shell_lex.extract_substitutions(noisy), hook_subst(noisy))

    # ------------------------------------------------------------------
    # R2-P0-4: Wrapper gaps (nohup --, strace -U / --summary-columns)
    # ------------------------------------------------------------------
    def test_r2_p0_4_nohup_double_dash_and_strace_u_summary_columns(self) -> None:
        for cmd in (
            "nohup -- rm -rf /",
            "builtin -- rm -rf /",
            "time -- rm -rf /",
            "command -p -- rm -rf /",
            "strace -U calls rm -rf /",
            "strace -fU calls rm -rf /",
            "strace --summary-columns calls rm -rf /",
            "strace --summary-columns=calls rm -rf /",
            "strace --string-limit 64 rm -rf /",
            "strace --trace-path /etc/hosts rm -rf /",
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            "nohup -- pytest -q --tb=short",
            "strace -U calls pytest -q --tb=short",
        ):
            with self.subTest(allow_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

        for seg in (
            'nohup -- bash -c "pytest -v"',
            'builtin -- bash -c "pytest -v"',
            'strace -U calls bash -c "pytest -v"',
            'strace --summary-columns calls bash -c "pytest -v"',
            'strace --summary-columns=calls bash -c "pytest -v"',
        ):
            with self.subTest(seg=seg):
                self.assertEqual(shell_lex.unwrap_shell_c_argument(seg), "pytest -v")

    # ------------------------------------------------------------------
    # R2-P0-5: Brace expansion depth >= 5 & multi-group truncation
    # ------------------------------------------------------------------
    def test_r2_p0_5_brace_depth_and_cartesian_sampling(self) -> None:
        for cmd in (
            "rm -rf {a,{b,{c,{d,{e,/}}}}}",
            "rm -rf {a,{b,{c,{d,{e,{f,{g,{h,/}}}}}}}}",
            "cat {a,{b,{c,{d,{e,.env}}}}}",
            "cat {{a..z}{a..z},.{a,e}}{{a..z}{a..z},{b,n}}{{a..z}{a..z},{c,v}}",
            "cat {x,y,.,z}{a,e,b}{c,n,d}{f,v,g}",
            "cat {a,b,c,d,e,f,g,h,i,j,k,l,m,n,o,p,.}{a,b,c,d,e,f,g,h,i,j,k,l,m,n,o,p,e}{a,b,c,d,e,f,g,h,i,j,k,l,m,n,o,p,n}{a,b,c,d,e,f,g,h,i,j,k,l,m,n,o,p,v}",
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            "rm -rf build_{1,2,3,4,5}_{1,2,3,4,5}_{1,2,3,4,5}",
            "cat {a,{b,{c,{d,{e,README.md}}}}}",
            "echo {{a..z}{a..z},.{a,e}}{{a..z}{a..z},{b,n}}{{a..z}{a..z},{c,x}}",
        ):
            with self.subTest(allow_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

    # ------------------------------------------------------------------
    # R2-P0-6: *.env / *.env* globs & git <rev>:<path> secret history
    # ------------------------------------------------------------------
    def test_r2_p0_6_secret_globs_and_git_rev_path(self) -> None:
        for cmd in (
            "grep --include='*.env' -rn '=' .",
            "grep --include='*.env*' -rn '=' .",
            "rg -g '*.env' '=' .",
            "rg --glob='*.env*' '=' .",
            "git show HEAD:.env",
            "git show :.env",
            "git show :0:.env",
            "git show HEAD:config/.env.local",
            "git cat-file -p HEAD:.env",
            "git diff HEAD:.env HEAD~1:.env",
            "git show HEAD:.ssh/id_rsa",
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            'git grep ".env"',
            'git grep -- ".env" README.md',
            'git log -S ".env" --oneline',
            'git log --author=".env" --oneline',
            "git show HEAD:README.md",
            "git show HEAD:.env.example",
            "grep --include='*.env.example' -rn '=' .",
            "grep --include='*.py' -rn '=' .",
        ):
            with self.subTest(allow_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

        for bad_args in (
            {"SearchPath": ".", "Query": "=", "Includes": ["*.env*"]},
            {"SearchPath": ".", "Query": "=", "Includes": ["*.env"]},
            {"SearchPath": ".", "Query": "=", "Globs": ["*.ssh*"]},
        ):
            with self.subTest(bad_args=bad_args):
                self._assert_file_both({"cwd": ".", "toolCall": {"name": "grep_search", "args": bad_args}}, "deny")

        for ok_args in (
            {"SearchPath": ".", "Query": "=", "Includes": ["*.env.example"]},
            {"SearchPath": ".", "Query": "=", "Includes": ["*.py"]},
        ):
            with self.subTest(ok_args=ok_args):
                self._assert_file_both({"cwd": ".", "toolCall": {"name": "grep_search", "args": ok_args}}, "allow")

    # ------------------------------------------------------------------
    # R2-P0-7: Adjacent string literals, paren-less Perl open & Perl/Ruby system
    # ------------------------------------------------------------------
    def test_r2_p0_7_adjacent_literals_perl_open_and_bare_system(self) -> None:
        for cmd in (
            'python3 -c \'open("." "git/HEAD", "w").write("x")\'',
            'python3 -c \'open("." "env").read()\'',
            'python3 -c \'import os; os.system("r" "m -rf /")\'',
            'python3 -c \'"""ok"""; open("." "env").read()\'',
            'awk \'BEGIN { f="." "git/HEAD"; print "x" > f }\'',
            'awk \'BEGIN { f="." "env"; while ((getline l < f) > 0) print l }\'',
            'perl -e \'open my $f, ">", ".git/HEAD"; print $f "x"\'',
            'perl -e \'open $f, ">.git/HEAD"\'',
            'perl -e \'open my $f, "<", "." . "env"; print <$f>\'',
            'perl -e \'system "rm", "-rf", "/"\'',
            'perl -e \'system "r" . "m", "-rf", "/"\'',
            'ruby -e \'system "rm", "-rf", "/"\'',
            'ruby -e \'exec "rm", "-rf", "/"\'',
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            'python3 -c \'print(open(".git/HEAD", encoding="ascii").read())\'',
            'python3 -c \'x = ""; print(open(".git/HEAD", "r").read())\'',
            'python3 -c \'x = """hello"""; print(open(".git/HEAD", "r").read())\'',
            "mawk '{print $1}' README.md",
            'perl -e \'open my $f, "<", ".git/HEAD"; print <$f>\'',
            'ruby -e \'puts "hello" "world"\'',
        ):
            with self.subTest(allow_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

    # ------------------------------------------------------------------
    # R2-P1-1: autofix YAML blank-line split, pytest.ini # cfg, -vvvv, pyproject # cfg
    # ------------------------------------------------------------------
    def test_r2_p1_1_autofix_yaml_blank_line_pytest_ini_vvvv_and_pyproject(self) -> None:
        pytest_bin = shutil.which("pytest")
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / ".github" / "workflows").mkdir(parents=True)
            ci_yml = ws / ".github" / "workflows" / "ci.yml"
            ci_yml.write_text(
                "name: ci\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n"
                "      - name: Plain split\n"
                "        run: pytest\n"
                "          -v\n"
                "          tests/\n"
                "      - name: Folded split\n"
                "        run: >\n"
                "          pytest\n"
                "          -v\n"
                "          tests/\n"
                "      - name: Literal cont tail\n"
                "        run: |\n"
                "          pytest \\\n"
                "          -v\n"
                "      - name: Literal cont mid\n"
                "        run: |\n"
                "          pytest \\\n"
                "          -v \\\n"
                "          tests/\n",
                encoding="utf-8",
            )

            makefile = ws / "Makefile"
            makefile.write_text("test:\n\tpytest -vvvv\n", encoding="utf-8")

            ini_path = ws / "pytest.ini"
            ini_path.write_text(
                "[pytest]\n"
                "addopts = # cfg\n"
                "    -v\n"
                "    --strict-markers\n",
                encoding="utf-8",
            )
            pyproj_path = ws / "pyproject.toml"
            pyproj_path.write_text(
                '[project]\nname = "demo"\n\n'
                "[tool.pytest.ini_options] # cfg\n"
                'addopts = "-vvvv"\n',
                encoding="utf-8",
            )
            (ws / "test_sample.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")

            # -vvvv detection
            self.assertTrue(prompt_output._check_noisy_command_line("pytest -vvvv"))
            self.assertTrue(prompt_output._check_noisy_command_line("python3 -m unittest -vvvv"))
            self.assertEqual(autofix.rewrite_noisy_command("pytest -vvvv tests/"), "pytest -q --tb=short tests/")

            fix_res = autofix.run_autofix(ws, apply=True)
            changed = {c["file"] for c in fix_res["changes"]}
            self.assertEqual(changed, {".github/workflows/ci.yml", "Makefile", "pytest.ini", "pyproject.toml"})
            self.assertEqual(makefile.read_text(encoding="utf-8"), "test:\n\tpytest -q --tb=short\n")

            fixed_yml = ci_yml.read_text(encoding="utf-8")
            self.assertNotIn("\n          \n", fixed_yml)
            self.assertNotIn("\n\n", fixed_yml)
            self.assertEqual(
                fixed_yml,
                "name: ci\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n"
                "      - name: Plain split\n"
                "        run: pytest -q --tb=short\n"
                "          tests/\n"
                "      - name: Folded split\n"
                "        run: >\n"
                "          pytest -q --tb=short\n"
                "          tests/\n"
                "      - name: Literal cont tail\n"
                "        run: |\n"
                "          pytest -q --tb=short\n"
                "      - name: Literal cont mid\n"
                "        run: |\n"
                "          pytest -q --tb=short \\\n"
                "          tests/\n",
            )

            # Verify parsed INI and real pytest -c runtime behavior
            fixed_ini = ini_path.read_text(encoding="utf-8")
            cp = configparser.ConfigParser()
            cp.read_string(fixed_ini)
            ini_addopts = cp["pytest"]["addopts"]
            self.assertNotIn("#", ini_addopts)
            self.assertIn("-q", ini_addopts)
            self.assertIn("--tb=short", ini_addopts)
            self.assertIn("--strict-markers", ini_addopts)
            self.assertIn("# cfg", fixed_ini)
            if pytest_bin:
                proc = subprocess.run(
                    [pytest_bin, "-c", str(ini_path), str(ws / "test_sample.py")],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

            # Also verify inline trailing comment `addopts = -v # cfg` works under pytest -c
            ini_path.write_text("[pytest]\naddopts = -vvvv # cfg\n    --strict-markers\n", encoding="utf-8")
            autofix.run_autofix(ws, apply=True)
            fixed_ini2 = ini_path.read_text(encoding="utf-8")
            self.assertIn("# cfg", fixed_ini2)
            if pytest_bin:
                proc2 = subprocess.run(
                    [pytest_bin, "-c", str(ini_path), str(ws / "test_sample.py")],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc2.returncode, 0, proc2.stdout + proc2.stderr)

            # pyproject.toml with header comment and -vvvv
            fixed_toml = tomllib.loads(pyproj_path.read_text(encoding="utf-8"))
            self.assertEqual(fixed_toml["tool"]["pytest"]["ini_options"]["addopts"], "-q --tb=short")

            # Also verify missing addopts under [tool.pytest.ini_options] # cfg gets inserted
            pyproj_path.write_text('[project]\nname = "demo"\n\n[tool.pytest.ini_options] # cfg\ntestpaths = ["tests"]\n', encoding="utf-8")
            autofix.run_autofix(ws, apply=True)
            fixed_toml2 = tomllib.loads(pyproj_path.read_text(encoding="utf-8"))
            self.assertEqual(fixed_toml2["tool"]["pytest"]["ini_options"]["addopts"], "-q --tb=short")

            # Re-audit and autofix idempotency
            out_audit = prompt_output.run_output_audit(ws)
            self.assertEqual(out_audit["noisy_commands_count"], 0, out_audit["findings"])
            self.assertEqual(autofix.run_autofix(ws, apply=False)["changes_count"], 0)

    # ------------------------------------------------------------------
    # R2-P1-2: provenance_audit.py [N] scope, E0 whitelist, _iter_headline_files
    # ------------------------------------------------------------------
    def test_r2_p1_2_provenance_numeric_brackets_e0_and_headline_files(self) -> None:
        self.assertIsNone(provenance_audit.E0_SAFE_CONTEXT_RE.search("Claim with E0 hype."))
        self.assertIsNone(provenance_audit.E0_SAFE_CONTEXT_RE.search("Claim without E0 proof."))
        self.assertIsNone(provenance_audit.E0_SAFE_CONTEXT_RE.search("Pure E0 slop without backing."))
        self.assertIsNone(provenance_audit.E0_SAFE_CONTEXT_RE.search("This E0 claim references banned items."))
        self.assertIsNotNone(provenance_audit.E0_SAFE_CONTEXT_RE.search("Enforces zero `E0` claims."))

        headline_rels = {p.relative_to(REPO_ROOT).as_posix() for p in provenance_audit._iter_headline_files(REPO_ROOT)}
        for expected_rel in ("PRODUCT.md", "site/index.html", "site/llms.txt"):
            self.assertIn(expected_rel, headline_rels)

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            for item in ("sources", "docs", "skills", "rules", "agents", "site"):
                shutil.copytree(REPO_ROOT / item, ws / item)
            for fname in ("README.md", "PRODUCT.md", "DESIGN.md", "SOURCES.md", "AGENTS.md", "CONTEXT.md", "CITATION.cff"):
                shutil.copy2(REPO_ROOT / fname, ws / fname)

            clean = provenance_audit.verify_provenance(ws, strict_headlines=True)
            self.assertTrue(clean["ok"], clean["errors"])

            # Valid markdown & HTML code constructs must NOT trigger numeric citation errors
            readme_base = (ws / "README.md").read_text(encoding="utf-8")
            (ws / "README.md").write_text(
                readme_base
                + "\nSee [99](https://example.com), `PreToolUse[0]`, `[1]`, range [1]\u2013[27], and - [x] done.\n"
                + "```text\n[99]\n```\n",
                encoding="utf-8",
            )
            html_base = (ws / "site/index.html").read_text(encoding="utf-8")
            (ws / "site/index.html").write_text(html_base + "\n<p><code>PreToolUse[0]</code></p>\n", encoding="utf-8")
            ok_ign = provenance_audit.verify_provenance(ws, strict_headlines=True)
            self.assertTrue(ok_ign["ok"], ok_ign["errors"])
            (ws / "site/index.html").write_text(html_base, encoding="utf-8")

            # Standalone prose numeric citations [1], [30], [99] in README/PRODUCT/docs/site must fail
            for target_rel, bad_num in (
                ("README.md", "[99]"),
                ("PRODUCT.md", "[1]"),
                ("docs/benchmark-report.md", "[30]"),
                ("site/index.html", "[99]"),
                ("site/llms.txt", "[99]"),
            ):
                orig = (ws / target_rel).read_text(encoding="utf-8")
                (ws / target_rel).write_text(orig + f"\n<p>Unsupported claim {bad_num}.</p>\n" if target_rel.endswith(".html") else orig + f"\nUnsupported claim {bad_num}.\n", encoding="utf-8")
                bad = provenance_audit.verify_provenance(ws, strict_headlines=True)
                self.assertFalse(bad["ok"], f"Expected failure for {bad_num} in {target_rel}")
                self.assertTrue(any(bad_num in e for e in bad["errors"]), bad["errors"])
                (ws / target_rel).write_text(orig, encoding="utf-8")

            # Ungrounded E0 hype in PRODUCT.md / site/index.html / site/llms.txt must fail
            for target_rel in ("PRODUCT.md", "site/index.html", "site/llms.txt"):
                orig = (ws / target_rel).read_text(encoding="utf-8")
                (ws / target_rel).write_text(orig + "\nClaim with E0 hype.\n", encoding="utf-8")
                bad_e0 = provenance_audit.verify_provenance(ws, strict_headlines=True)
                self.assertFalse(bad_e0["ok"], f"Expected E0 failure in {target_rel}")
                (ws / target_rel).write_text(orig, encoding="utf-8")

            # Banned headline pattern (SRC-007) in PRODUCT.md / site/index.html / site/llms.txt must fail under strict_headlines
            for target_rel in ("PRODUCT.md", "site/index.html", "site/llms.txt"):
                orig = (ws / target_rel).read_text(encoding="utf-8")
                (ws / target_rel).write_text(orig + "\n107 Claude sessions saved 80.8% tokens.\n", encoding="utf-8")
                bad_hl = provenance_audit.verify_provenance(ws, strict_headlines=True)
                self.assertFalse(bad_hl["ok"], f"Expected headline ban failure in {target_rel}")
                self.assertTrue(any("SRC-007" in e and target_rel in e for e in bad_hl["errors"]), bad_hl["errors"])
                (ws / target_rel).write_text(orig, encoding="utf-8")

    # ------------------------------------------------------------------
    # R2-P2-1: grep --exclude-from .env / rg --ignore-file .env
    # ------------------------------------------------------------------
    def test_r2_p2_1_grep_exclude_from_and_rg_ignore_file(self) -> None:
        for cmd in (
            "grep --exclude-from .env foo .",
            "grep --exclude-from=.env foo .",
            "rg --ignore-file .env foo .",
            "rg --ignore-file=.env foo .",
            "rg --ignore-file-case-insensitive .env foo .",
            "rg --ignore-file-case-insensitive=.env foo .",
        ):
            with self.subTest(deny_cmd=cmd):
                self._assert_cmd_both(cmd, "deny")

        for safe_cmd in (
            "grep --exclude-from .gitignore foo .",
            "grep --exclude=.env -rn foo .",
            "rg --ignore-file .gitignore foo .",
            "rg --ignore-file=.env.example foo .",
        ):
            with self.subTest(allow_cmd=safe_cmd):
                self._assert_cmd_both(safe_cmd, "allow")

    # ------------------------------------------------------------------
    # Meta: AST parity, zero single quotes, PreToolUse[0] < 128000 B
    # ------------------------------------------------------------------
    def test_r3_ast_parity_no_single_quotes_and_hook_budget(self) -> None:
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
            _normalize_lexer_ast(cmd_fns["split_seqs_and_pipes"], strip_annotations_and_defaults=True),
            _normalize_lexer_ast(lex_fns["split_seqs_and_pipes"], strip_annotations_and_defaults=True),
        )
        self.assertEqual(
            _normalize_lexer_ast(cmd_fns["extract_subst"], strip_annotations_and_defaults=True),
            _normalize_lexer_ast(lex_fns["extract_substitutions"], strip_annotations_and_defaults=True),
        )

        hooks = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
        c0 = hooks["max-agent-safety-gate"]["PreToolUse"][0]["hooks"][0]["command"]
        argv0 = shlex.split(c0)
        self.assertEqual(argv0[:2], ["python3", "-c"])
        self.assertLess(len(argv0[2].encode("utf-8")), 128000)


if __name__ == "__main__":
    unittest.main()
