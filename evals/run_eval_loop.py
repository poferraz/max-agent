#!/usr/bin/env python3
"""Unified 5-layer evaluation orchestrator with monotonic ratchet checks (Python 3.12 stdlib only)."""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


def _load_mod(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run_py(cmd: list[str], workspace: Path, env_extra: dict[str, str] | None = None) -> tuple[int, str, str]:
    env = {**os.environ, **(env_extra or {})}
    proc = subprocess.run(
        [sys.executable, *cmd],
        cwd=str(workspace),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode, proc.stdout, proc.stderr


def check_monotonic_ratchet(
    floors: dict[str, Any],
    metrics: dict[str, Any],
    *,
    skip_keys: set[str] | None = None,
) -> list[str]:
    failures: list[str] = []
    f = floors.get("floors", {})
    allowed_skip = skip_keys or set()

    def _check_min(metric_key: str, floor_key: str) -> None:
        floor = f.get(floor_key)
        if floor is None or metric_key in allowed_skip:
            return
        val = metrics.get(metric_key)
        if val is None:
            failures.append(f"Ratchet missing required metric: {metric_key} (floor {floor_key}={floor})")
            return
        if float(val) < float(floor):
            failures.append(f"Ratchet regression: {metric_key}={val} < floor {floor_key}={floor}")

    def _check_max(metric_key: str, floor_key: str) -> None:
        floor = f.get(floor_key)
        if floor is None or metric_key in allowed_skip:
            return
        val = metrics.get(metric_key)
        if val is None:
            failures.append(f"Ratchet missing required metric: {metric_key} (cap {floor_key}={floor})")
            return
        if float(val) > float(floor):
            failures.append(f"Ratchet regression: {metric_key}={val} > cap {floor_key}={floor}")

    _check_min("unit_tests_run", "unit_tests_min")
    _check_min("s1_rule_precision", "suite1_rule_precision_min")
    _check_min("s1_rule_recall", "suite1_rule_recall_min")
    _check_min("s3_hook_accuracy", "suite3_hook_accuracy_min")
    _check_min("s3_hook_cases", "suite3_hook_cases_min")
    _check_min("s6_fuzz_recall", "suite6_fuzz_recall_min")
    _check_max("s6_fuzz_fp", "suite6_fuzz_fp_max")
    _check_min("s7_throughput_turns_per_sec", "suite7_throughput_min_turns_per_sec")
    _check_max("always_on_tokens", "always_on_tokens_max")
    _check_max("icm_broken_links", "icm_broken_links_max")
    _check_min("corpus_dev_pass_rate", "corpus_dev_pass_rate_min")
    _check_min("corpus_holdout_pass_rate", "corpus_holdout_pass_rate_min")
    if metrics.get("paper_present"):
        _check_min("paper_citation_f1", "paper_citation_f1_min")

    return failures


def run_eval_loop(
    workspace: Path,
    mode: str = "ci",
    prose_strict: bool = False,
    metrics_strict: bool = False,
    headlines_strict: bool = False,
    check_urls: bool = False,
    skip_tests: bool = False,
    output_path: Path | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    layers: dict[str, Any] = {}

    # Layer 0: Hook sync + unittest suite
    rc_hs, out_hs, err_hs = _run_py(["evals/checks/hooks_sync.py", "--verify"], workspace)
    if rc_hs != 0:
        errors.append(f"hooks_sync failed: {(out_hs + err_hs).strip()}")

    unit_tests_run = None
    if not skip_tests and os.environ.get("MAX_AGENT_EVAL_SKIP_UNITTEST") != "1":
        rc_ut, out_ut, err_ut = _run_py(["-m", "unittest", "discover", "-s", "tests"], workspace)
        ut_combined = out_ut + "\n" + err_ut
        m_ut = re.search(r"Ran\s+(\d+)\s+tests?", ut_combined)
        if m_ut:
            unit_tests_run = int(m_ut.group(1))
        if rc_ut != 0:
            errors.append(f"unittest suite failed (rc={rc_ut}): {ut_combined.strip()[-600:]}")
    layers["layer0"] = {"hooks_sync_ok": rc_hs == 0, "unit_tests_run": unit_tests_run}

    # Layer 1: Provenance, Prose, Metrics Sync, Hygiene
    prov_mod = _load_mod("provenance_audit", workspace / "evals" / "checks" / "provenance_audit.py")
    prose_mod = _load_mod("prose_audit", workspace / "evals" / "checks" / "prose_audit.py")
    metrics_mod = _load_mod("metrics_sync", workspace / "evals" / "checks" / "metrics_sync.py")
    hygiene_mod = _load_mod("hygiene_audit", workspace / "evals" / "checks" / "hygiene_audit.py")
    release_mod = _load_mod("release_hygiene", workspace / "evals" / "checks" / "release_hygiene.py")

    prov_res = prov_mod.verify_provenance(
        workspace,
        strict_headlines=headlines_strict,
        check_urls=check_urls,
    )
    prose_res = prose_mod.audit_prose(workspace, strict=prose_strict)
    metrics_res = metrics_mod.audit_metrics_sync(workspace, strict=metrics_strict)
    hygiene_res = hygiene_mod.audit_hygiene(workspace, quick=False, strict=metrics_strict)
    release_res = release_mod.audit_release_hygiene(workspace, strict=metrics_strict)

    for label, sub in (
        ("provenance", prov_res),
        ("prose", prose_res),
        ("metrics_sync", metrics_res),
        ("hygiene", hygiene_res),
        ("release_hygiene", release_res),
    ):
        for e in sub.get("errors", []):
            errors.append(f"[{label}] {e}")
        for w in sub.get("warnings", []):
            warnings.append(f"[{label}] {w}")

    rc_fig, out_fig, err_fig = _run_py(["evals/render_figures.py", "--verify"], workspace)
    if rc_fig != 0:
        errors.append(f"[figures] render_figures --verify failed: {(out_fig + err_fig).strip()[:400]}")

    layers["layer1"] = {
        "provenance_ok": prov_res["ok"],
        "source_count": prov_res.get("source_count", 0),
        "prose_ok": prose_res["ok"],
        "metrics_sync_ok": metrics_res["ok"],
        "hygiene_ok": hygiene_res["ok"],
        "release_hygiene_ok": release_res["ok"],
        "figures_ok": rc_fig == 0,
        "always_on_tokens": metrics_res.get("facts", {}).get("always_on_tokens"),
    }

    # Layer 2: Immutable Dev & Holdout Corpus
    corp_mod = _load_mod("corpus_integrity", workspace / "evals" / "checks" / "corpus_integrity.py")
    corp_res = corp_mod.verify_corpus(workspace)
    for e in corp_res.get("errors", []):
        errors.append(f"[corpus] {e}")
    layers["layer2_corpus"] = {
        "ok": corp_res["ok"],
        "dev_pass_rate": corp_res.get("dev_pass_rate", 0.0),
        "holdout_pass_rate": corp_res.get("holdout_pass_rate", 0.0),
        "dev_cases": corp_res.get("dev_cases", 0),
        "holdout_cases": corp_res.get("holdout_cases", 0),
    }

    # Layer 3: Executable Audit CLI + ICM Links + 7-Suite Benchmark
    rc_aud, out_aud, err_aud = _run_py(
        [
            "skills/max-agent/scripts/agy_max_audit.py",
            "all",
            "--workspace",
            ".",
            "--isolated",
            "--verify-hooks-behavior",
            "--fail-on-warn",
            "--json",
        ],
        workspace,
    )
    if rc_aud != 0:
        errors.append(f"agy_max_audit failed (rc={rc_aud}): {(out_aud + err_aud).strip()[-500:]}")

    rc_lnk, out_lnk, err_lnk = _run_py(["-I", "_tools/links.py"], workspace)
    broken_links = 0
    m_brk = re.search(r"(\d+)\s+broken", out_lnk + err_lnk)
    if m_brk:
        broken_links = int(m_brk.group(1))
    if rc_lnk != 0:
        errors.append(f"_tools/links.py failed: {(out_lnk + err_lnk).strip()}")

    rc_bm, out_bm, err_bm = _run_py(
        ["benchmarks/run_max_agent_benchmark.py", "--verify"],
        workspace,
    )
    bm_line = (out_bm + "\n" + err_bm).strip()
    if rc_bm != 0:
        errors.append(f"benchmark --verify failed (rc={rc_bm}): {bm_line[-600:]}")

    # Parse benchmark line metrics deterministically
    def _fmatch(rx: str) -> float | None:
        m = re.search(rx, bm_line)
        return float(m.group(1)) if m else None

    s1_p = _fmatch(r"s1_rule_p=([0-9.]+)")
    s1_r = _fmatch(r"s1_rule_r=([0-9.]+)")
    m_hk = re.search(r"hooks=(\d+)/(\d+)\s+\(([0-9.]+)%\)", bm_line)
    s3_cases = int(m_hk.group(2)) if m_hk else None
    s3_acc = (int(m_hk.group(1)) / int(m_hk.group(2))) if m_hk and int(m_hk.group(2)) else None
    m_fz = re.search(r"fuzz=\d+r\(recall=([0-9.]+),fp=(\d+)\)", bm_line)
    s6_rec = float(m_fz.group(1)) if m_fz else None
    s6_fp = int(m_fz.group(2)) if m_fz else None
    s7_tps = _fmatch(r"\(([0-9.]+)\s+turns/s\)")

    layers["layer3_behavioral"] = {
        "audit_ok": rc_aud == 0,
        "links_ok": rc_lnk == 0,
        "benchmark_ok": rc_bm == 0,
        "s1_rule_precision": s1_p,
        "s1_rule_recall": s1_r,
        "s3_hook_cases": s3_cases,
        "s3_hook_accuracy": s3_acc,
        "s6_fuzz_recall": s6_rec,
        "s6_fuzz_fp": s6_fp,
        "s7_throughput_turns_per_sec": s7_tps,
        "icm_broken_links": broken_links,
    }

    # Layer 4: Monotonic Ratchet Check
    paper_metrics = prov_res.get("paper_metrics", {})
    observed_metrics = {
        "unit_tests_run": unit_tests_run,
        "s1_rule_precision": s1_p,
        "s1_rule_recall": s1_r,
        "s3_hook_accuracy": s3_acc,
        "s3_hook_cases": s3_cases,
        "s6_fuzz_recall": s6_rec,
        "s6_fuzz_fp": s6_fp,
        "s7_throughput_turns_per_sec": s7_tps,
        "always_on_tokens": metrics_res.get("facts", {}).get("always_on_tokens"),
        "icm_broken_links": broken_links,
        "corpus_dev_pass_rate": corp_res.get("dev_pass_rate"),
        "corpus_holdout_pass_rate": corp_res.get("holdout_pass_rate"),
        "paper_present": paper_metrics.get("paper_present", False),
        "paper_citation_f1": paper_metrics.get("f1"),
    }

    floors_path = workspace / "evals" / "baseline_floors.json"
    ratchet_failures: list[str] = []
    if floors_path.is_file():
        floors = json.loads(floors_path.read_text(encoding="utf-8"))
        skip_keys: set[str] = set()
        if skip_tests or os.environ.get("MAX_AGENT_EVAL_SKIP_UNITTEST") == "1":
            skip_keys.add("unit_tests_run")
        ratchet_failures = check_monotonic_ratchet(floors, observed_metrics, skip_keys=skip_keys)
        errors.extend(ratchet_failures)
    layers["layer4_ratchet"] = {"ok": not ratchet_failures, "failures": ratchet_failures}

    # Layer 5: Deep Mode (PaperOrchestra autoraters when PDF & credentials exist)
    deep_info: dict[str, Any] = {"executed": False}
    if mode == "deep":
        pdf_path = workspace / "docs" / "paper" / "max_agent_report.pdf"
        po_bridge = _load_mod(
            "paper_orchestra_bridge",
            workspace / "evals" / "adapters" / "paper_orchestra_bridge.py",
        )
        po_bin = po_bridge.find_paper_orchestra_bin()
        if pdf_path.is_file() and po_bin and bool(os.environ.get("GEMINI_API_KEY")):
            deep_out_dir = workspace / "docs" / "paper" / "build" / "eval_deep"
            deep_out_dir.mkdir(parents=True, exist_ok=True)
            rev_json = deep_out_dir / "review.json"
            lit_json = deep_out_dir / "lit_quality.json"
            rc_r, _, err_r = po_bridge._run_po_cli(
                ["review", "--paper", str(pdf_path), "--out", str(rev_json)],
                workspace,
            )
            rc_l, _, err_l = po_bridge._run_po_cli(
                ["lit-quality", "--paper", str(pdf_path), "--out", str(lit_json)],
                workspace,
            )
            deep_info = {
                "executed": True,
                "review_rc": rc_r,
                "lit_quality_rc": rc_l,
                "citation_f1_local": paper_metrics,
            }
            if rc_r != 0:
                warnings.append(f"deep review rc={rc_r}: {err_r.strip()[:200]}")
            if rc_l != 0:
                warnings.append(f"deep lit-quality rc={rc_l}: {err_l.strip()[:200]}")
        else:
            deep_info = {
                "executed": False,
                "reason": "Skipped LLM autoraters (requires PDF build, paper-orchestra CLI, and GEMINI_API_KEY)",
            }
    layers["layer5_deep"] = deep_info

    report = {
        "schema_version": "1.0.0",
        "mode": mode,
        "workspace": ".",
        "generated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "ok": not errors,
        "strict_flags": {
            "prose_strict": prose_strict,
            "metrics_strict": metrics_strict,
            "headlines_strict": headlines_strict,
        },
        "observed_metrics": observed_metrics,
        "layers": layers,
        "errors": errors,
        "warnings": warnings,
    }

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    return report


def update_ratchet_floors(workspace: Path, eval_report_path: Path) -> dict[str, Any]:
    floors_path = workspace / "evals" / "baseline_floors.json"
    floors_data = json.loads(floors_path.read_text(encoding="utf-8"))
    report = json.loads(eval_report_path.read_text(encoding="utf-8"))
    if not report.get("ok"):
        raise RuntimeError("Refusing to update ratchet floors from failing eval report")

    f = floors_data["floors"]
    m = report["observed_metrics"]
    if m.get("unit_tests_run") is not None:
        f["unit_tests_min"] = max(int(f.get("unit_tests_min", 0)), int(m["unit_tests_run"]))
    if m.get("s3_hook_cases") is not None:
        f["suite3_hook_cases_min"] = max(int(f.get("suite3_hook_cases_min", 0)), int(m["s3_hook_cases"]))
    floors_path.write_text(json.dumps(floors_data, indent=2) + "\n", encoding="utf-8")
    return floors_data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run max-agent 5-layer evaluation and ratchet loop.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser("run", help="Run evaluation layers")
    p_run.add_argument("--workspace", default=".")
    p_run.add_argument("--mode", choices=("ci", "deep"), default="ci")
    p_run.add_argument("--verify", action="store_true", help="Read-only verification mode (does not mutate eval_latest.json unless --write-report is also passed)")
    p_run.add_argument("--write-report", action="store_true", help="Write evaluation report JSON to --output even when --verify is set")
    p_run.add_argument("--prose-strict", action=argparse.BooleanOptionalAction, default=True)
    p_run.add_argument("--metrics-strict", action=argparse.BooleanOptionalAction, default=True)
    p_run.add_argument("--headlines-strict", action=argparse.BooleanOptionalAction, default=True)
    p_run.add_argument("--check-urls", action="store_true")
    p_run.add_argument("--fail-on-warn", action="store_true")
    p_run.add_argument("--skip-tests", action="store_true")
    p_run.add_argument("--output", default=None, help="Output report JSON path (default: evals/results/eval_latest.json when not in --verify mode)")
    p_run.add_argument("--json", action="store_true")

    p_grad = sub.add_parser("graduate", help="Record or resolve an entry in evals/ledger.jsonl")
    p_grad.add_argument("--workspace", default=".")
    p_grad.add_argument("--category", required=True)
    p_grad.add_argument("--symptom", required=True)
    p_grad.add_argument("--root-cause", required=True)
    p_grad.add_argument("--fix", required=True)
    p_grad.add_argument("--target", required=True)

    p_rat = sub.add_parser("ratchet", help="Inspect or monotonically update evals/baseline_floors.json")
    p_rat.add_argument("--workspace", default=".")
    p_rat.add_argument("--update", action="store_true")
    p_rat.add_argument("--report", default="evals/results/eval_latest.json")

    args = parser.parse_args(argv)
    workspace = Path(args.workspace).resolve()

    if args.cmd == "run":
        out_path: Path | None
        if args.output is not None:
            out_path = (workspace / args.output) if not Path(args.output).is_absolute() else Path(args.output)
        elif args.verify and not args.write_report:
            out_path = None
        else:
            out_path = workspace / "evals" / "results" / "eval_latest.json"
        res = run_eval_loop(
            workspace,
            mode=args.mode,
            prose_strict=args.prose_strict,
            metrics_strict=args.metrics_strict,
            headlines_strict=args.headlines_strict,
            check_urls=args.check_urls,
            skip_tests=args.skip_tests,
            output_path=out_path,
        )
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            status = "EVAL_LOOP_OK" if res["ok"] else "EVAL_LOOP_FAIL"
            m = res["observed_metrics"]
            print(
                f"{status} ({res['mode']}): tests={m.get('unit_tests_run')} "
                f"dev={m.get('corpus_dev_pass_rate')} holdout={m.get('corpus_holdout_pass_rate')} "
                f"hooks={m.get('s3_hook_accuracy')} links_broken={m.get('icm_broken_links')} "
                f"errors={len(res['errors'])} warnings={len(res['warnings'])}"
            )
            for e in res["errors"]:
                print(f"ERROR: {e}", file=sys.stderr)
            for w in res["warnings"]:
                print(f"WARN: {w}", file=sys.stderr)
        if not res["ok"]:
            return 1
        if args.fail_on_warn and res["warnings"]:
            return 1
        return 0

    if args.cmd == "graduate":
        ledger = workspace / "evals" / "ledger.jsonl"
        lessons = workspace / "evals" / "lessons.md"
        max_num = 0
        if ledger.is_file():
            for line in ledger.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                m = re.match(r"EV-(\d+)", str(json.loads(line).get("id", "")))
                if m:
                    max_num = max(max_num, int(m.group(1)))
        new_id = f"EV-{max_num + 1:03d}"
        row = {
            "id": new_id,
            "date": dt.date.today().isoformat(),
            "source": "manual_graduation",
            "category": args.category,
            "symptom": args.symptom,
            "root_cause": args.root_cause,
            "fix": args.fix,
            "graduated_to": args.target,
            "status": "graduated",
        }
        with ledger.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")
        if lessons.is_file():
            txt = lessons.read_text(encoding="utf-8").rstrip()
            txt += f"\n- `{new_id}` ({args.category}): {args.fix} (`{args.target}`)\n"
            lessons.write_text(txt, encoding="utf-8")
        print(json.dumps(row, indent=2))
        return 0

    if args.cmd == "ratchet":
        rep = (workspace / args.report) if not Path(args.report).is_absolute() else Path(args.report)
        if args.update:
            updated = update_ratchet_floors(workspace, rep)
            print(json.dumps(updated, indent=2))
            return 0
        print((workspace / "evals" / "baseline_floors.json").read_text(encoding="utf-8"))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
