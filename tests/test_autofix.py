"""Unit and CLI tests for agy_max_audit.py safe autofixer (_audit/autofix.py)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "skills" / "max-agent" / "scripts"
AUDIT_CLI = SCRIPTS_DIR / "agy_max_audit.py"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _audit import autofix, prompt_output  # noqa: E402


class AutofixTests(unittest.TestCase):
    def _create_dirty_workspace(self, root: Path) -> None:
        (root / "package.json").write_text(
            json.dumps(
                {
                    "name": "demo",
                    "scripts": {
                        "test": "vitest",
                        "e2e": "npx playwright test",
                        "unit": "jest",
                        "lint": "eslint .",
                    },
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        (root / "Makefile").write_text(
            ".PHONY: test\ntest:\n\tpytest tests/\n\tgo test -v ./...\n\tcargo test\n",
            encoding="utf-8",
        )
        wf_dir = root / ".github" / "workflows"
        wf_dir.mkdir(parents=True)
        (wf_dir / "ci.yml").write_text(
            "name: ci\non: [push]\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n"
            "      - name: Run unit\n        run: python3 -m unittest discover -v -s tests\n"
            "      - name: Run build\n        run: |\n          mvn test\n          ./gradlew test\n",
            encoding="utf-8",
        )
        (root / "pyproject.toml").write_text(
            '[project]\nname = "demo"\n\n[tool.pytest.ini_options]\ntestpaths = ["tests"]\naddopts = "-vv"\n',
            encoding="utf-8",
        )
        (root / "pytest.ini").write_text("[pytest]\nminversion = 7.0\n", encoding="utf-8")

        rules_dir = root / ".agents" / "rules"
        rules_dir.mkdir(parents=True)
        big_body = ("Detailed migration playbook step for legacy database schemas.\n" * 60)
        (rules_dir / "migrations.md").write_text(
            f"---\ntrigger: always_on\ndescription: Migration rules\n---\n\n{big_body}",
            encoding="utf-8",
        )

        # Two hooks files with parity drift
        canonical_hooks = json.dumps({"max-agent-post-edit": {"PostToolUse": []}}, indent=2) + "\n"
        drifted_hooks = json.dumps({"max-agent-post-edit": {"PostToolUse": [{"matcher": "old"}]}}, indent=2) + "\n"
        (root / "hooks.json").write_text(canonical_hooks, encoding="utf-8", newline="\n")
        (root / ".agents" / "hooks.json").write_text(drifted_hooks, encoding="utf-8", newline="\n")

        # Always-on AGENTS.md must NEVER be modified by autofix
        (root / "AGENTS.md").write_text("# Agents\nRun `pytest` carefully.\n", encoding="utf-8")

    def test_autofix_dry_run_default_previews_diffs_without_mutating_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._create_dirty_workspace(ws)
            before = {p.relative_to(ws).as_posix(): p.read_bytes() for p in ws.rglob("*") if p.is_file()}

            proc = subprocess.run(
                [sys.executable, str(AUDIT_CLI), "fix", "--workspace", str(ws), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertTrue(data["dry_run"])
            self.assertFalse(data["applied"])
            self.assertEqual(data["changes_count"], 7, data)
            files_changed = {c["file"] for c in data["changes"]}
            self.assertEqual(
                files_changed,
                {
                    "package.json",
                    "Makefile",
                    ".github/workflows/ci.yml",
                    "pyproject.toml",
                    "pytest.ini",
                    ".agents/rules/migrations.md",
                    ".agents/hooks.json",
                },
            )
            for item in data["changes"]:
                self.assertIn("--- a/", item["diff"])
                self.assertIn("+++ b/", item["diff"])

            # Verify zero files were mutated during dry-run
            after = {p.relative_to(ws).as_posix(): p.read_bytes() for p in ws.rglob("*") if p.is_file()}
            self.assertEqual(before, after)

            # Root --fix --dry-run alias works identically
            alias_proc = subprocess.run(
                [sys.executable, str(AUDIT_CLI), "--fix", "--dry-run", "--workspace", str(ws), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(alias_proc.returncode, 0, alias_proc.stderr)
            alias_data = json.loads(alias_proc.stdout)
            self.assertEqual(alias_data["changes_count"], 7)

    def test_autofix_apply_fixes_all_categories_and_passes_audit_idempotently(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._create_dirty_workspace(ws)
            agents_before = (ws / "AGENTS.md").read_text(encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(AUDIT_CLI), "fix", "--workspace", str(ws), "--apply", "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertTrue(data["applied"])
            self.assertFalse(data["dry_run"])
            self.assertEqual(data["changes_count"], 7)

            # AGENTS.md must remain untouched
            self.assertEqual((ws / "AGENTS.md").read_text(encoding="utf-8"), agents_before)

            # Idempotent re-run reports 0 changes
            rerun = autofix.run_autofix(ws, apply=False)
            self.assertEqual(rerun["changes_count"], 0, rerun)

            # Verify fixed files pass output-audit (excluding untouched AGENTS.md) and hooks parity
            (ws / "AGENTS.md").write_text("# Agents\nKeep tests quiet.\n", encoding="utf-8")
            out_audit = prompt_output.run_output_audit(ws)
            self.assertEqual(out_audit["noisy_commands_count"], 0, out_audit["findings"])

            # Verify rule trigger updated to model_decision
            rule_txt = (ws / ".agents" / "rules" / "migrations.md").read_text(encoding="utf-8")
            self.assertIn("trigger: model_decision", rule_txt)
            self.assertNotIn("trigger: always_on", rule_txt)

            # Verify hooks.json and .agents/hooks.json are now byte-identical
            self.assertEqual(
                (ws / "hooks.json").read_bytes(),
                (ws / ".agents" / "hooks.json").read_bytes(),
            )

    def test_autofix_only_category_filter_and_invalid_category_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._create_dirty_workspace(ws)

            proc = subprocess.run(
                [sys.executable, str(AUDIT_CLI), "fix", "--workspace", str(ws), "--only", "rules-trigger", "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data["changes_count"], 1)
            self.assertEqual(data["changes"][0]["file"], ".agents/rules/migrations.md")

            bad = subprocess.run(
                [sys.executable, str(AUDIT_CLI), "fix", "--workspace", str(ws), "--only", "nope"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bad.returncode, 2)
            self.assertIn("Unknown --only autofix category", bad.stderr)

    def test_autofix_dry_run_overrides_apply_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._create_dirty_workspace(ws)
            orig_pkg = (ws / "package.json").read_text(encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(AUDIT_CLI), "fix", "--workspace", str(ws), "--apply", "--dry-run", "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertTrue(data["dry_run"])
            self.assertFalse(data["applied"])
            self.assertEqual((ws / "package.json").read_text(encoding="utf-8"), orig_pkg)

    def test_autofix_live_repo_reports_zero_changes(self) -> None:
        res = autofix.run_autofix(REPO_ROOT, apply=False)
        self.assertEqual(res["changes_count"], 0, res)
        rendered = autofix.format_autofix_report(res)
        self.assertIn("NO_CHANGES", rendered)

    def test_rewrite_noisy_command_preserves_paths_and_compound_commands(self) -> None:
        cmd = "npm run lint && pytest tests/unit -v && go test -v ./..."
        rewritten = autofix.rewrite_noisy_command(cmd)
        self.assertEqual(rewritten, "npm run lint && pytest -q --tb=short tests/unit && go test ./...")
        self.assertEqual(prompt_output._check_noisy_command_line(rewritten), [])


if __name__ == "__main__":
    unittest.main()
