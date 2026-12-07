"""Parity and regression tests for shared _audit/shell_lex.py vs pre_tool_cmd.py and decomposed audit helpers."""

from __future__ import annotations

import ast
import sys
import unittest
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "max-agent" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _audit import prompt_output, safety_impact, session_route, shell_lex  # noqa: E402


def _extract_pre_tool_cmd_lexers() -> tuple[Callable[[str], list[list[str]]], Callable[[str], list[str]]]:
    """Extract live split_seqs_and_pipes and extract_subst definitions directly from evals/hooks_src/pre_tool_cmd.py."""
    src_path = REPO_ROOT / "evals" / "hooks_src" / "pre_tool_cmd.py"
    source = src_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(src_path))
    wanted = {"split_seqs_and_pipes", "extract_subst"}
    ns: dict[str, Any] = {"sq": chr(39), "bt": chr(96)}

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name in wanted:
            fn_src = ast.get_source_segment(source, node)
            assert fn_src is not None
            dedented = "\n".join(line[4:] if line.startswith("    ") else line for line in fn_src.splitlines())
            exec(compile(dedented, str(src_path), "exec"), ns)

    assert "split_seqs_and_pipes" in ns and "extract_subst" in ns
    return ns["split_seqs_and_pipes"], ns["extract_subst"]


class ShellLexParityTests(unittest.TestCase):
    def test_shell_lex_has_no_raw_single_quotes_in_executable_lines(self) -> None:
        lex_path = SCRIPTS_DIR / "_audit" / "shell_lex.py"
        for lineno, raw in enumerate(lex_path.read_text(encoding="utf-8").splitlines(), start=1):
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                continue
            self.assertNotIn("'", raw, f"shell_lex.py:{lineno} contains raw single quote: {raw}")

    def test_split_seqs_and_pipes_matches_pre_tool_cmd_identically(self) -> None:
        hook_split, _ = _extract_pre_tool_cmd_lexers()
        corpus = [
            "echo hello",
            "pytest && npm test || cargo test",
            "a | b | c; d & e",
            "cmd 2>&1 | tee log.txt && echo ok >&2",
            "echo ok &> /dev/null && ls",
            "{ rm -rf ~; }",
            "(rm -rf ~) && echo after",
            "echo 'a && b; c | d' && echo \"e || f; g\"",
            "echo $(printf 'a; b' | tr a b) && ls",
            "diff <(cat a | sort) >(cat > out) && echo done",
            "cmd1\ncmd2 && cmd3\n(cmd4 | cmd5)",
            "echo \\; not_split && echo \"escaped \\\" && still inside\"",
            "FOO=$(echo $(date; pwd)) && echo $FOO",
            "if true; then rm -rf ~; fi",
            "! rm -rf /",
            "echo a &&& echo b",
            "echo $'\\''; rm -rf /; echo $'\\''",
            "git status # don't break\nrm -rf /",
            "r\\\nm -rf /",
            "echo \"$(case x in x) rm -rf / ;; esac)\"",
            "echo \"$(case x in x) echo ok ;& y) rm -rf / ;; esac)\"",
            "echo \"$(case x in x) echo ok ;;& *) rm -rf / ;; esac)\"",
            "echo \"$(echo \"'\")\"; rm -rf /",
            "cat <<EOF\n'\nEOF\nrm -rf /",
            "cat <<'EOF'\n'\nEOF\nrm -rf /",
            "cat <<-EOF\n\t'\n\tEOF\nrm -rf /",
            "(echo 'rm -rf /') | sh",
            "ls # .env",
            "",
        ]
        for sample in corpus:
            with self.subTest(sample=sample):
                self.assertEqual(
                    shell_lex.split_seqs_and_pipes(sample),
                    hook_split(sample),
                )

    def test_extract_substitutions_matches_pre_tool_cmd_identically(self) -> None:
        _, hook_subst = _extract_pre_tool_cmd_lexers()
        corpus = [
            "echo plain",
            "echo $(rm -rf ~)",
            "echo \"$(printf rm) -rf ~\"",
            "echo '$(not_executed)'",
            "echo `rm -rf ~`",
            "echo \"`cat .env`\"",
            "echo '`not_executed`'",
            "diff <(cat .env) >(tee out)",
            "echo \"<(literal_in_double_quotes)\"",
            "echo $(echo $(whoami)) && echo $(pwd)",
            "echo $(unterminated cmd",
            "echo `unterminated backtick",
            "echo \\$(escaped_dollar)",
            "echo \"$(case x in x) rm -rf / ;; esac)\"",
            "echo \"$(case x in x) echo ok ;& y) rm -rf / ;; esac)\"",
            "echo \"$(case x in x) echo ok ;;& *) rm -rf / ;; esac)\"",
            "echo \"$(echo \"'\")\" && echo \"$(rm -rf /)\"",
            "cat <<EOF\n'\nEOF\n$(rm -rf /)",
            "cat <<'EOF'\n$(not_executed)\nEOF\n$(rm -rf /)",
            "ls # $(rm -rf /)",
            "echo $'\\'$(rm -rf /)'",
            "echo $\\\n(rm -rf /)",
        ]
        for sample in corpus:
            with self.subTest(sample=sample):
                self.assertEqual(
                    shell_lex.extract_substitutions(sample),
                    hook_subst(sample),
                )

    def test_split_shell_segments_handles_wrappers_alt_shells_grouping_and_substitutions(self) -> None:
        cases = [
            ("fish -c 'pytest'", "pytest"),
            ("ash -c 'vitest'", "vitest"),
            ("env -iS 'bash -lc \"cargo test\"'", "cargo test"),
            ("stdbuf -oL sh -c 'jest'", "jest"),
            ("timeout 30 bash -c 'pytest'", "pytest"),
            ("{ pytest; }", "pytest"),
            ("(pytest && echo done)", "pytest"),
            ("echo $(pytest)", "pytest"),
        ]
        for cmd, expected_tool in cases:
            with self.subTest(cmd=cmd):
                hits = prompt_output._check_noisy_command_line(cmd)
                self.assertTrue(hits, f"Expected noisy test detection for: {cmd}")
                self.assertEqual(hits[0]["tool"], expected_tool)

    def test_split_shell_segments_preserves_prose_apostrophes_and_quiet_commands(self) -> None:
        quiet_cases = [
            "don't run verbose logs; pytest -q --tb=short",
            "fish -c 'vitest run --reporter=dot'",
            "env -iS 'bash -lc \"cargo test -q\"'",
            "echo $(pytest -q --tb=short)",
        ]
        for cmd in quiet_cases:
            with self.subTest(cmd=cmd):
                self.assertEqual(prompt_output._check_noisy_command_line(cmd), [])

    def test_decomposed_audit_helpers_are_present(self) -> None:
        for fn in (
            prompt_output._audit_always_on_files,
            prompt_output._audit_rules_dirs,
            prompt_output._audit_always_on_content,
            prompt_output._audit_skills_catalog,
            prompt_output._audit_mcp_configs,
            session_route._emit_session_autopsy_findings,
            session_route._analyze_single_transcript,
            safety_impact._audit_hooks_files,
            safety_impact._audit_plugin_manifest,
            safety_impact._audit_settings_and_workflows,
        ):
            self.assertTrue(callable(fn))


if __name__ == "__main__":
    unittest.main()
