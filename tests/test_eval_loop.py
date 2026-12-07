"""Unit tests for the 5-layer eval loop, provenance checks, corpus integrity, and ratchet logic."""

from __future__ import annotations

import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load(name: str, rel_path: str):
    p = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, str(p))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


provenance_audit = _load("provenance_audit", "evals/checks/provenance_audit.py")
prose_audit = _load("prose_audit", "evals/checks/prose_audit.py")
metrics_sync = _load("metrics_sync", "evals/checks/metrics_sync.py")
hygiene_audit = _load("hygiene_audit", "evals/checks/hygiene_audit.py")
corpus_integrity = _load("corpus_integrity", "evals/checks/corpus_integrity.py")
po_bridge = _load("paper_orchestra_bridge", "evals/adapters/paper_orchestra_bridge.py")
run_eval_loop = _load("run_eval_loop", "evals/run_eval_loop.py")
release_hygiene = _load("release_hygiene", "evals/checks/release_hygiene.py")
release_bump = _load("release_bump", "evals/release_bump.py")


class EvalLoopTests(unittest.TestCase):
    def test_provenance_schema_rejects_e0_and_unbanned_community(self) -> None:
        bad_reg = {
            "schema_version": "1.0.0",
            "project": "x",
            "version": "1.0.0",
            "evidence_tiers": {"E0": "bad"},
            "sources": [
                {
                    "id": "SRC-001",
                    "cite_key": "src_bad",
                    "title": "Bad",
                    "authors": ["Alice"],
                    "year": 2026,
                    "venue": "Web",
                    "url": "https://example.com",
                    "evidence_tier": "E2-community-unreproduced",
                    "priority": "P1",
                    "banned_from_headlines": False,
                    "scoped_claims": ["x"],
                    "limitations": ["y"],
                }
            ],
        }
        errs = provenance_audit.validate_registry_schema(bad_reg)
        self.assertTrue(any("E0" in e for e in errs))
        self.assertTrue(any("banned_from_headlines=true" in e for e in errs))

    def test_bibtex_organizational_authors_braced(self) -> None:
        self.assertEqual(provenance_audit._format_bib_author("Google Antigravity Docs"), "{{Google Antigravity Docs}}".replace("{{", "{").replace("}}", "}"))
        self.assertEqual(provenance_audit._format_bib_author("et al."), "others")
        self.assertEqual(provenance_audit._format_bib_author("Yiwen Song"), "Yiwen Song")

    def test_prose_audit_rules_and_waiver_syntax(self) -> None:
        rules = prose_audit.load_rules(REPO_ROOT / "evals" / "rules" / "slop_patterns.json")
        bad = "This revolutionary harness guarantees 100% cache hit rates."
        hits = prose_audit.scan_text(bad, "doc.md", rules, is_tex=False)
        rule_ids = {h["rule_id"] for h in hits}
        self.assertIn("SLOP_HYPE", rule_ids)
        self.assertIn("SLOP_UNCAV_ABSOLUTE", rule_ids)

        bad_waiver = '<!-- eval:allow SLOP_HYPE reason="" -->\nrevolutionary'
        w_hits = prose_audit.scan_text(bad_waiver, "doc.md", rules, is_tex=False)
        self.assertIn("SLOP_BAD_ALLOW_SYNTAX", {h["rule_id"] for h in w_hits})

        tex_waiver = '% eval:allow SLOP_HYPE reason="quoting rubric example"\nAvoid revolutionary claims.'
        t_hits = prose_audit.scan_text(tex_waiver, "paper.tex", rules, is_tex=True)
        self.assertEqual(t_hits, [])

    def test_metrics_sync_live_facts_match_repo(self) -> None:
        expected_ver = json.loads((REPO_ROOT / "plugin.json").read_text(encoding="utf-8"))["version"]
        facts = metrics_sync.gather_live_facts(REPO_ROOT)
        self.assertEqual(facts["plugin_version"], expected_ver)
        self.assertEqual(facts["registry_version"], expected_ver)
        self.assertEqual(facts["agents_count"], 4)
        self.assertEqual(facts["rules_count"], 3)
        self.assertLessEqual(facts["always_on_tokens"], 480)

    def test_hygiene_audit_quick_handles_non_git_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "foo.txt").write_text("clean text\n", encoding="utf-8")
            res = hygiene_audit.audit_hygiene(ws, quick=True)
            self.assertTrue(res["ok"], res)
            self.assertFalse(res["has_git"])

            leaked = ws / "docs"
            leaked.mkdir()
            (leaked / "leak.md").write_text("See /home/alice/secret/project/log\n", encoding="utf-8")
            bad_res = hygiene_audit.audit_hygiene(ws, quick=True)
            self.assertFalse(bad_res["ok"])
            self.assertTrue(any("HYGIENE_LOCAL_PATH" in e for e in bad_res["errors"]))

    def test_corpus_integrity_passes_and_detects_tamper(self) -> None:
        res = corpus_integrity.verify_corpus(REPO_ROOT)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["dev_pass_rate"], 1.0)
        self.assertEqual(res["holdout_pass_rate"], 1.0)

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            shutil.copytree(REPO_ROOT / "evals", ws / "evals")
            shutil.copytree(REPO_ROOT / "sources", ws / "sources")
            shutil.copy2(REPO_ROOT / "hooks.json", ws / "hooks.json")
            hold_file = ws / "evals" / "corpus" / "holdout" / "holdout_prose_cases.json"
            hold_file.write_text(hold_file.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            tamper_res = corpus_integrity.verify_corpus(ws)
            self.assertFalse(tamper_res["ok"])
            self.assertTrue(any("SHA-256 mismatch" in e for e in tamper_res["errors"]))

    def test_paper_orchestra_bridge_export_and_ingest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out_dir = root / "raw"
            exp = po_bridge.export_raw_materials(REPO_ROOT, out_dir)
            self.assertTrue(exp["ok"])
            self.assertTrue((out_dir / "model_constants.json").is_file())
            self.assertTrue((out_dir / "sources_registry.json").is_file())
            self.assertTrue((out_dir / "benchmarks_summary.json").is_file())

            rep = root / "review.json"
            rep.write_text(
                json.dumps({"weaknesses": ["Missing discussion of latencyvariance under cold starts."]}),
                encoding="utf-8",
            )
            ledger = root / "ledger.jsonl"
            lessons = root / "lessons.md"
            ing1 = po_bridge.ingest_review_report(REPO_ROOT, rep, ledger, lessons)
            self.assertEqual(ing1["added"], 1)
            ing2 = po_bridge.ingest_review_report(REPO_ROOT, rep, ledger, lessons)
            self.assertEqual(ing2["added"], 0)

    def test_monotonic_ratchet_blocks_regressions(self) -> None:
        floors = json.loads((REPO_ROOT / "evals" / "baseline_floors.json").read_text(encoding="utf-8"))
        good = {
            "unit_tests_run": max(113, int(floors["floors"]["unit_tests_min"])),
            "s1_rule_precision": 1.0,
            "s1_rule_recall": 1.0,
            "s3_hook_accuracy": 1.0,
            "s3_hook_cases": 157,
            "s6_fuzz_recall": 1.0,
            "s6_fuzz_fp": 0,
            "s7_throughput_turns_per_sec": 4500.0,
            "always_on_tokens": 460,
            "icm_broken_links": 0,
            "corpus_dev_pass_rate": 1.0,
            "corpus_holdout_pass_rate": 1.0,
        }
        self.assertEqual(run_eval_loop.check_monotonic_ratchet(floors, good), [])

        bad = dict(good)
        bad["s3_hook_accuracy"] = 0.99
        bad["always_on_tokens"] = 510
        errs = run_eval_loop.check_monotonic_ratchet(floors, bad)
        self.assertEqual(len(errs), 2)

    @staticmethod
    def _build_temp_release_workspace(root: Path) -> None:
        required_copy = (
            *release_hygiene.REQUIRED_COMMUNITY_FILES,
            *release_hygiene.REQUIRED_VISUAL_FILES,
            *release_hygiene.REQUIRED_GITHUB_FILES,
            *release_hygiene.REQUIRED_SITE_FILES,
            "plugin.json",
            "sources/registry.json",
            "docs/benchmark-report.md",
            "docs/references.bib",
            "SOURCES.md",
            "evals/checks/provenance_audit.py",
        )
        for rel in required_copy:
            src = REPO_ROOT / rel
            dst = root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.is_file():
                shutil.copy2(src, dst)
            else:
                dst.write_text("placeholder\n", encoding="utf-8")

    def test_release_hygiene_passes_repo_and_detects_version_drift(self) -> None:
        live = release_hygiene.audit_release_hygiene(REPO_ROOT, strict=True)
        self.assertTrue(live["ok"], live)

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._build_temp_release_workspace(ws)
            p_path = ws / "plugin.json"
            pdata = json.loads(p_path.read_text(encoding="utf-8"))
            pdata["version"] = "9.9.9"
            p_path.write_text(json.dumps(pdata, indent=2) + "\n", encoding="utf-8")

            bad = release_hygiene.audit_release_hygiene(ws, strict=True)
            self.assertFalse(bad["ok"])
            joined = "\n".join(bad["errors"])
            for target in (
                "sources/registry.json",
                "CITATION.cff",
                "CHANGELOG.md",
                "README.md",
                "site/index.html",
            ):
                self.assertIn(target, joined, joined)

    def test_release_bump_dry_run_does_not_mutate_workspace(self) -> None:
        cur_ver = json.loads((REPO_ROOT / "plugin.json").read_text(encoding="utf-8"))["version"]
        maj, minor, _patch = (int(x) for x in cur_ver.split("."))
        next_ver = f"{maj}.{minor + 1}.0"
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._build_temp_release_workspace(ws)
            dry = release_bump.plan_bump(ws, next_ver, "2026-12-07", apply=False)
            self.assertTrue(dry["ok"])
            self.assertFalse(dry["applied"])
            self.assertTrue(len(dry["files_changed"]) > 0)
            after_dry = json.loads((ws / "plugin.json").read_text(encoding="utf-8"))["version"]
            self.assertEqual(after_dry, cur_ver)

            applied = release_bump.plan_bump(ws, next_ver, "2026-12-07", apply=True)
            self.assertTrue(applied["applied"])
            recheck = release_hygiene.audit_release_hygiene(ws, strict=True)
            self.assertTrue(recheck["ok"], recheck)

            with self.assertRaises(ValueError):
                release_bump.plan_bump(ws, next_ver, "2026-12-07", apply=False)
            with self.assertRaises(ValueError):
                release_bump.plan_bump(ws, cur_ver, "2026-12-07", apply=False)

    def test_release_bump_rewrites_bare_tokens_and_extended_targets(self) -> None:
        cur_ver = json.loads((REPO_ROOT / "plugin.json").read_text(encoding="utf-8"))["version"]
        maj, minor, _patch = (int(x) for x in cur_ver.split("."))
        next_ver = f"{maj}.{minor + 1}.0"
        sample = (
            f"- Declares version `{cur_ver}`, skills, and rules.\n"
            f"| `plugin.json` `{cur_ver}` | `plugin.json` (`{cur_ver}`) |\n"
        )
        rewritten = release_bump._replace_version_tokens(sample, cur_ver, next_ver)
        self.assertIn(f"Declares version `{next_ver}`", rewritten)
        self.assertIn(f"`plugin.json` `{next_ver}`", rewritten)
        self.assertIn(f"`plugin.json` (`{next_ver}`)", rewritten)
        self.assertNotIn(cur_ver, rewritten)

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            self._build_temp_release_workspace(ws)
            (ws / "site").mkdir(exist_ok=True)
            (ws / "site" / "CONTEXT.md").write_text(f"1. Sync version tags (`v{cur_ver}`).\n", encoding="utf-8")
            (ws / ".github" / "ISSUE_TEMPLATE" / "bug_report.yml").write_text(
                f"placeholder: Python 3.12.x · v{cur_ver}\n",
                encoding="utf-8",
            )
            applied = release_bump.plan_bump(ws, next_ver, "2026-12-07", apply=True)
            self.assertIn("site/CONTEXT.md", applied["files_changed"])
            self.assertIn(".github/ISSUE_TEMPLATE/bug_report.yml", applied["files_changed"])
            self.assertIn(f"v{next_ver}", (ws / "site" / "CONTEXT.md").read_text(encoding="utf-8"))
            self.assertIn(
                f"v{next_ver}",
                (ws / ".github" / "ISSUE_TEMPLATE" / "bug_report.yml").read_text(encoding="utf-8"),
            )

    def test_monotonic_ratchet_fails_closed_on_missing_metrics(self) -> None:
        floors = json.loads((REPO_ROOT / "evals" / "baseline_floors.json").read_text(encoding="utf-8"))
        missing = {
            "unit_tests_run": None,
            "s1_rule_precision": 1.0,
            "s1_rule_recall": 1.0,
            "s3_hook_accuracy": 1.0,
            "s3_hook_cases": 157,
            "s6_fuzz_recall": 1.0,
            "s6_fuzz_fp": 0,
            "s7_throughput_turns_per_sec": 4500.0,
            "always_on_tokens": 460,
            "icm_broken_links": 0,
            "corpus_dev_pass_rate": 1.0,
            "corpus_holdout_pass_rate": 1.0,
        }
        errs = run_eval_loop.check_monotonic_ratchet(floors, missing)
        self.assertTrue(any("unit_tests_run" in e for e in errs), errs)
        self.assertEqual(run_eval_loop.check_monotonic_ratchet(floors, missing, skip_keys={"unit_tests_run"}), [])

    def test_provenance_rejects_unnegated_backticked_e0(self) -> None:
        self.assertIsNone(provenance_audit.E0_SAFE_CONTEXT_RE.search("Claim backed by `E0` intuition."))
        self.assertIsNotNone(provenance_audit.E0_SAFE_CONTEXT_RE.search("Enforces zero `E0` claims."))

    def test_hooks_sync_toml_policy_overrides_compile_and_execute(self) -> None:
        import subprocess

        hooks_sync = _load("hooks_sync", "evals/checks/hooks_sync.py")
        with tempfile.TemporaryDirectory() as tmp:
            pol_path = Path(tmp) / "max-agent.toml"
            pol_path.write_text(
                '[hooks.pre_tool_cmd]\nextra_priv_cmds = ["kubectl-delete"]\nextra_env_exempt = [".env.ci"]\n'
                '[hooks.stop]\nmax_retries = 3\ntimeout_seconds = 60\n',
                encoding="utf-8",
            )
            pol = hooks_sync.load_hook_policy(pol_path)
            built = hooks_sync.build_hooks_dict(REPO_ROOT / "evals" / "hooks_src", policy=pol)
            pre_cmd = built["max-agent-safety-gate"]["PreToolUse"][0]["hooks"][0]["command"]
            stop_cmd = built["max-agent-stop-verify"]["Stop"][0]["command"]

            def _exec_hook(cmd: str, payload: dict[str, object]) -> subprocess.CompletedProcess[str]:
                import os
                import shlex
                import sys

                argv = shlex.split(cmd)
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
                        input=json.dumps(payload),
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

            res_deny = _exec_hook(
                pre_cmd,
                {"toolCall": {"name": "run_command", "args": {"CommandLine": "kubectl-delete pod/a"}}},
            )
            self.assertEqual(res_deny.returncode, 0, res_deny.stderr)
            self.assertEqual(json.loads(res_deny.stdout)["decision"], "deny")

            res_allow = _exec_hook(
                pre_cmd,
                {"toolCall": {"name": "run_command", "args": {"CommandLine": "cat .env.ci"}}},
            )
            self.assertEqual(res_allow.returncode, 0, res_allow.stderr)
            self.assertEqual(json.loads(res_allow.stdout)["decision"], "allow")

            res_stop = _exec_hook(stop_cmd, {"executionNum": 3, "cwd": tmp})
            self.assertEqual(res_stop.returncode, 0, res_stop.stderr)
            self.assertEqual(json.loads(res_stop.stdout), {"decision": "stop"})

    def test_registry_grounds_headline_thresholds_on_non_banned_sources(self) -> None:
        registry = json.loads((REPO_ROOT / "sources" / "registry.json").read_text(encoding="utf-8"))
        claims_blob = "\n".join(
            claim
            for src in registry.get("sources", [])
            if not src.get("banned")
            for claim in src.get("scoped_claims", [])
        )
        for token in ("120K", "150K", "15x", "24%", "19%", "8.6x", "0.05x", "80.8%"):
            self.assertIn(token, claims_blob, f"Headline metric {token!r} missing from non-banned scoped_claims")

        for md in (REPO_ROOT / "skills").rglob("*.md"):
            self.assertNotIn("80.9%", md.read_text(encoding="utf-8"), f"Stale 80.9% typo in {md}")

    def test_clean_bibtex_and_paper_pdf_site_parity(self) -> None:
        bib = (REPO_ROOT / "docs" / "references.bib").read_text(encoding="utf-8")
        self.assertNotIn("Evidence Tier:", bib)
        self.assertNotIn("Priority:", bib)
        self.assertIn("src_greenberg_2020_smoosh", bib)
        self.assertIn("src_holen_shellcheck", bib)

        paper_pdf = REPO_ROOT / "docs" / "paper" / "max_agent_report.pdf"
        site_pdf = REPO_ROOT / "site" / "assets" / "max_agent_report.pdf"
        self.assertTrue(paper_pdf.is_file())
        self.assertTrue(site_pdf.is_file())
        self.assertEqual(paper_pdf.read_bytes(), site_pdf.read_bytes(), "site/assets/max_agent_report.pdf drifted from docs/paper/max_agent_report.pdf")

    def test_provenance_p0_opt_out_includes_uncited_p0_without_paper_tag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "docs" / "paper").mkdir(parents=True)
            (ws / "docs" / "paper" / "max_agent_report.tex").write_text(
                "\\documentclass{article}\n\\begin{document}\n\\cite{src_p0_cited}\n\\end{document}\n",
                encoding="utf-8",
            )
            reg = {
                "sources": [
                    {
                        "id": "SRC-001",
                        "cite_key": "src_p0_cited",
                        "priority": "P0",
                        "evidence_tier": "E2-primary",
                        "banned_from_headlines": False,
                        "used_in": ["paper"],
                    },
                    {
                        "id": "SRC-002",
                        "cite_key": "src_p0_omitted_paper_tag",
                        "priority": "P0",
                        "evidence_tier": "E2-primary",
                        "banned_from_headlines": False,
                        "used_in": ["skills"],
                    },
                    {
                        "id": "SRC-003",
                        "cite_key": "src_p0_e1",
                        "priority": "P0",
                        "evidence_tier": "E1",
                        "banned_from_headlines": False,
                        "used_in": ["evals"],
                    },
                    {
                        "id": "SRC-004",
                        "cite_key": "src_p0_e3",
                        "priority": "P0",
                        "evidence_tier": "E3-model",
                        "banned_from_headlines": False,
                        "used_in": ["evals"],
                    },
                    {
                        "id": "SRC-005",
                        "cite_key": "src_p0_banned",
                        "priority": "P0",
                        "evidence_tier": "E2-secondary",
                        "banned_from_headlines": True,
                        "used_in": ["skills"],
                    },
                ]
            }
            metrics = provenance_audit.compute_paper_citation_metrics(ws, reg)
            self.assertEqual(metrics["missing_p0_keys"], ["src_p0_omitted_paper_tag"])
            self.assertEqual(metrics["recall"], 0.5)

    def test_provenance_flags_unregistered_numeric_brackets_in_hyperresearch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            shutil.copytree(REPO_ROOT / "sources", ws / "sources")
            shutil.copytree(REPO_ROOT / "docs", ws / "docs")
            shutil.copy2(REPO_ROOT / "SOURCES.md", ws / "SOURCES.md")
            shutil.copy2(REPO_ROOT / "CITATION.cff", ws / "CITATION.cff")

            # Live copy must pass cleanly (handles `[1]`-`[27]` range text and valid legacy_refs)
            clean_res = provenance_audit.verify_provenance(ws, strict_headlines=True)
            self.assertTrue(clean_res["ok"], clean_res["errors"])

            hr_path = ws / "docs" / "hyperresearch-antigravity-adaptation.md"
            base_hr = hr_path.read_text(encoding="utf-8")

            # Unregistered [99] inside markdown link, code fence, and [1]-[27] range text must remain allowed
            hr_path.write_text(
                base_hr
                + "\nSee [99](https://example.com) and range [1]\u2013[27] and `PreToolUse[99]`.\n"
                + "```text\n[99]\n```\n",
                encoding="utf-8",
            )
            ok_ign = provenance_audit.verify_provenance(ws, strict_headlines=True)
            self.assertTrue(ok_ign["ok"], ok_ign["errors"])

            # Unregistered [10] / [99] outside links/fences/ranges must fail
            hr_path.write_text(base_hr + "\nUnsupported claim [10] and [99].\n", encoding="utf-8")
            bad_res = provenance_audit.verify_provenance(ws, strict_headlines=True)
            self.assertFalse(bad_res["ok"])
            joined = "\n".join(bad_res["errors"])
            self.assertIn("[10]", joined)
            self.assertIn("[99]", joined)


if __name__ == "__main__":
    unittest.main()
