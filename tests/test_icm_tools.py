#!/usr/bin/env python3
"""Unit tests for ICM workspace tools under _tools/ (links.py, index.py, viz.py)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LINKS_TOOL = REPO_ROOT / "_tools" / "links.py"
INDEX_TOOL = REPO_ROOT / "_tools" / "index.py"
VIZ_TOOL = REPO_ROOT / "_tools" / "viz.py"


class TestIcmTools(unittest.TestCase):
    def test_links_clean_skips_web_urls_and_writes_graph(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "_tools").mkdir()
            (root / "AGENTS.md").write_text("# Workspace\nRead [Guide](docs/guide.md).\n", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "guide.md").write_text(
                "---\ntitle: Guide\ndescription: Usage guide\n---\n# Guide\nSee [Spec](https://example.com/spec).\n",
                encoding="utf-8",
            )
            graph_path = root / "graph.jsonl"
            proc = subprocess.run(
                [sys.executable, "-I", str(LINKS_TOOL), str(root), "--graph", str(graph_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("0 broken", proc.stdout)
            self.assertTrue(graph_path.is_file())
            items = [json.loads(line) for line in graph_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertTrue(any("node" in item for item in items))
            self.assertTrue(any("edge" in item for item in items))

    def test_links_rejects_broken_relative_and_file_uri(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text(
                "# Workspace\n- [Missing](nope.md)\n- [LocalLeak](file:///home/alice/secret.md)\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, "-I", str(LINKS_TOOL), str(root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("nope.md", proc.stdout)
            self.assertIn("file:///home/alice/secret.md", proc.stdout)

    def test_links_rejects_missing_at_import(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "GEMINI.md").write_text("@MISSING.md\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-I", str(LINKS_TOOL), str(root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("MISSING.md", proc.stdout)

    def test_index_generates_deterministic_sorted_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            notes_dir = root / "map" / "notes"
            sub_dir = notes_dir / "nested"
            sub_dir.mkdir(parents=True)
            (notes_dir / "CONTEXT.md").write_text("# Ignore Context\n", encoding="utf-8")
            (notes_dir / "zeta.md").write_text(
                "---\ntitle: Zeta Card\ndescription: Last item\nstatus: draft\n---\n# Zeta\n",
                encoding="utf-8",
            )
            (notes_dir / "alpha.md").write_text(
                "---\ntitle: Alpha Card\ndescription: First item\n---\n# Alpha\n",
                encoding="utf-8",
            )
            (sub_dir / "CONTEXT.md").write_text(
                "---\ndescription: Nested record\n---\n# Nested Area\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, "-I", str(INDEX_TOOL), str(notes_dir)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            idx_text = (notes_dir / "_index.md").read_text(encoding="utf-8")
            self.assertIn("- [Alpha Card](alpha.md) - First item", idx_text)
            self.assertIn("- [Nested Area](nested/CONTEXT.md) - Nested record", idx_text)
            self.assertIn("- [Zeta Card](zeta.md) - Last item (draft)", idx_text)
            self.assertNotIn("Ignore Context", idx_text)

    def test_viz_renders_html_from_links_graph(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text("# Demo Repo\nRead [Guide](guide.md).\n", encoding="utf-8")
            (root / "guide.md").write_text("---\ntitle: Guide\n---\n# Guide\nHello.\n", encoding="utf-8")
            graph_path = root / "repo.graph.jsonl"
            out_html = root / "viz.html"
            links_proc = subprocess.run(
                [sys.executable, "-I", str(LINKS_TOOL), str(root), "--graph", str(graph_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(links_proc.returncode, 0, links_proc.stdout + links_proc.stderr)
            viz_proc = subprocess.run(
                [sys.executable, "-I", str(VIZ_TOOL), str(graph_path), "-o", str(out_html)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(viz_proc.returncode, 0, viz_proc.stdout + viz_proc.stderr)
            self.assertTrue(out_html.is_file())
            html = out_html.read_text(encoding="utf-8")
            self.assertIn("cytoscape", html)
            self.assertIn("guide.md", html)

    def test_repo_icm_structure_and_map_schema_conformance(self) -> None:
        import re

        # 1. Working folders all expose compliant L2 CONTEXT.md contracts
        working_dirs = ("skills", "agents", "rules", "sources", "evals", "tests", "benchmarks", "docs", "site")
        for folder in working_dirs:
            cpath = REPO_ROOT / folder / "CONTEXT.md"
            self.assertTrue(cpath.is_file(), f"Missing L2 contract: {folder}/CONTEXT.md")
            text = cpath.read_text(encoding="utf-8")
            lines = text.splitlines()
            h1 = next((line for line in lines if line.startswith("# ")), "")
            self.assertTrue(h1.startswith(f"# {folder}"), f"{folder}/CONTEXT.md H1 must start with '# {folder}': {h1}")
            h2s = [line.strip() for line in lines if line.startswith("## ")]
            self.assertEqual(
                h2s,
                ["## Inputs", "## Process", "## Outputs", "## Check"],
                f"Unexpected H2 structure in {folder}/CONTEXT.md: {h2s}",
            )
            self.assertIn("Do NOT load:", text, f"{folder}/CONTEXT.md missing 'Do NOT load:' scope guardrail")

        # 2. All map/object and map/process nodes satisfy map/_meta/schema.md
        obj_req_fm = {"type", "title", "description", "cluster", "universe", "status", "verified_date", "verified_commit", "entity"}
        obj_req_h2 = ["## Why this shape", "## Shape", "## Connected to", "## If you change this", "## Surfaces", "## See"]
        proc_req_fm = {"type", "title", "description", "status", "verified_date", "verified_commit", "consumes", "produces"}
        proc_req_h2 = ["## Input → Movement → Output", "## Why this shape", "## Steps", "## If you change this", "## Surfaces", "## See"]

        for md in sorted((REPO_ROOT / "map").rglob("*.md")):
            if md.name in ("AGENTS.md", "CONTEXT.md", "_index.md", "schema.md") or "_templates" in md.parts:
                continue
            text = md.read_text(encoding="utf-8")
            m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
            self.assertIsNotNone(m, f"Missing YAML frontmatter in {md.relative_to(REPO_ROOT)}")
            fm: dict[str, str] = {}
            for raw in m.group(1).splitlines():
                if ":" in raw:
                    k, v = raw.split(":", 1)
                    fm[k.strip()] = v.strip()
            h2s = [line.strip() for line in text.splitlines() if line.startswith("## ")]

            if "objects" in md.parts:
                self.assertEqual(fm.get("type"), "object", f"{md.name}: expected type=object")
                self.assertEqual(obj_req_fm - set(fm), set(), f"{md.name}: missing frontmatter fields")
                self.assertEqual(fm.get("cluster"), md.parent.name, f"{md.name}: cluster must match parent dir")
                self.assertIn(fm.get("universe"), {"live", "leftover", "ghost"}, f"{md.name}: invalid universe")
                self.assertIn(fm.get("status"), {"stub", "verified", "stale"}, f"{md.name}: invalid status")
                self.assertEqual(h2s, obj_req_h2, f"{md.name}: object H2 sections out of schema order")
            elif "processes" in md.parts:
                self.assertEqual(fm.get("type"), "process", f"{md.name}: expected type=process")
                self.assertEqual(proc_req_fm - set(fm), set(), f"{md.name}: missing frontmatter fields")
                self.assertIn(fm.get("status"), {"stub", "verified", "stale"}, f"{md.name}: invalid status")
                self.assertEqual(h2s, proc_req_h2, f"{md.name}: process H2 sections out of schema order")
            else:
                self.fail(f"Unexpected node location under map/: {md.relative_to(REPO_ROOT)}")

        # 3. _tools/links.py --graph + _tools/viz.py render cleanly on live repo
        with tempfile.TemporaryDirectory() as tmp:
            graph_path = Path(tmp) / "live.graph.jsonl"
            out_html = Path(tmp) / "live.viz.html"
            links_proc = subprocess.run(
                [sys.executable, "-I", str(LINKS_TOOL), str(REPO_ROOT), "--graph", str(graph_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(links_proc.returncode, 0, links_proc.stdout + links_proc.stderr)
            self.assertIn("0 broken", links_proc.stdout)
            viz_proc = subprocess.run(
                [sys.executable, "-I", str(VIZ_TOOL), str(graph_path), "-o", str(out_html)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(viz_proc.returncode, 0, viz_proc.stdout + viz_proc.stderr)
            self.assertTrue(out_html.is_file())

    def test_links_tool_check_staleness_detects_missing_entity_and_stale_commit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "map").mkdir()
            (root / "map" / "card.md").write_text(
                "---\ntype: object\ntitle: Missing\ndescription: x\nverified_commit: deadbeef\nentity: nope.py\n---\n# Missing\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, "-I", str(LINKS_TOOL), str(root), "--check-staleness"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("STALE:", proc.stdout)
            self.assertIn("missing entity `nope.py`", proc.stdout)

    def test_links_tool_check_staleness_passes_fresh_and_handles_shallow_clone(self) -> None:
        import importlib.util
        from unittest import mock

        spec = importlib.util.spec_from_file_location("icm_links", str(LINKS_TOOL))
        assert spec and spec.loader
        links_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(links_mod)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init"], cwd=str(root), capture_output=True, check=True)
            subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=str(root), capture_output=True, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=str(root), capture_output=True, check=True)
            (root / "target.py").write_text("x = 1\n", encoding="utf-8")
            subprocess.run(["git", "add", "target.py"], cwd=str(root), capture_output=True, check=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=str(root), capture_output=True, check=True)
            head_sha = subprocess.run(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=str(root),
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()

            (root / "map").mkdir()
            card = root / "map" / "card.md"
            card.write_text(
                f"---\ntype: object\ntitle: Target\ndescription: x\nverified_commit: {head_sha}\nentity: target.py\n---\n# Target\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, "-I", str(LINKS_TOOL), str(root), "--check-staleness"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

            # Invalid commit in a full clone fails, while a shallow clone skips cleanly
            card.write_text(
                "---\ntype: object\ntitle: Target\ndescription: x\nverified_commit: deadbeef0000\nentity: target.py\n---\n# Target\n",
                encoding="utf-8",
            )
            full_stale = links_mod._check_map_staleness(root, [card])
            self.assertEqual(len(full_stale), 1)
            self.assertIn("invalid verified_commit", full_stale[0])

            orig_run = subprocess.run

            def _fake_run(cmd, *args, **kwargs):
                if cmd[:2] == ["git", "rev-parse"] and "--is-shallow-repository" in cmd:
                    return subprocess.CompletedProcess(cmd, 0, stdout="true\n", stderr="")
                return orig_run(cmd, *args, **kwargs)

            with mock.patch("subprocess.run", side_effect=_fake_run):
                shallow_stale = links_mod._check_map_staleness(root, [card])
            self.assertEqual(shallow_stale, [])


if __name__ == "__main__":
    unittest.main()
