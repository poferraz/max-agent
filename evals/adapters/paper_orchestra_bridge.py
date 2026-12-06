#!/usr/bin/env python3
"""Python 3.12 stdlib adapter bridging max-agent artifacts with the PaperOrchestra CLI."""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def _load_provenance(workspace: Path) -> Any:
    path = workspace / "evals" / "checks" / "provenance_audit.py"
    spec = importlib.util.spec_from_file_location("provenance_audit", str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def find_paper_orchestra_bin() -> str | None:
    candidate = Path.home() / ".local" / "bin" / "paper-orchestra"
    if candidate.is_file() and os.access(candidate, os.X_OK):
        return str(candidate)
    return shutil.which("paper-orchestra")


def export_raw_materials(workspace: Path, out_dir: Path) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    exported: list[str] = []

    copies = [
        (workspace / "evals" / "model_constants.json", out_dir / "model_constants.json"),
        (workspace / "sources" / "registry.json", out_dir / "sources_registry.json"),
        (workspace / "docs" / "references.bib", out_dir / "references.bib"),
    ]
    eval_latest = workspace / "evals" / "results" / "eval_latest.json"
    if eval_latest.is_file():
        copies.append((eval_latest, out_dir / "eval_latest.json"))

    for src, dst in copies:
        if src.is_file():
            shutil.copy2(src, dst)
            exported.append(dst.relative_to(workspace).as_posix() if dst.is_relative_to(workspace) else str(dst))

    bench_path = workspace / "benchmarks" / "results" / "latest.json"
    if bench_path.is_file():
        bench = json.loads(bench_path.read_text(encoding="utf-8"))
        summary = {
            "schema_version": bench.get("schema_version"),
            "meta": {"workspace": ".", "baseline": bench.get("meta", {}).get("baseline")},
            "suite1_detection": {
                k: v for k, v in bench.get("suite1_detection", {}).items() if k != "cases"
            },
            "suite2_cacheonomics": bench.get("suite2_cacheonomics", {}),
            "suite3_hooks": {
                k: v for k, v in bench.get("suite3_hooks", {}).items() if k != "cases"
            },
            "suite4_contracts": bench.get("suite4_contracts", {}),
            "suite5_icm": {
                k: v for k, v in bench.get("suite5_icm", {}).items() if k != "routes"
            },
            "suite6_polyglot_fuzz": {
                k: v for k, v in bench.get("suite6_polyglot_fuzz", {}).items() if k != "runs"
            },
            "suite7_dogfood_scale": bench.get("suite7_dogfood_scale", {}),
            "verification": bench.get("verification", {}),
        }
        # Strip detailed case sublists inside v3/v1 dicts cleanly
        for arm in ("v3", "v1", "baseline"):
            if isinstance(summary["suite1_detection"].get(arm), dict):
                summary["suite1_detection"][arm] = {
                    k: v for k, v in summary["suite1_detection"][arm].items() if k != "cases"
                }
        out_bench = out_dir / "benchmarks_summary.json"
        out_bench.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        exported.append(out_bench.relative_to(workspace).as_posix() if out_bench.is_relative_to(workspace) else str(out_bench))

    plugin = json.loads((workspace / "plugin.json").read_text(encoding="utf-8"))
    hooks_bytes = len((workspace / "hooks.json").read_bytes())
    agents = sorted(p.stem for p in (workspace / "agents").glob("*.md") if p.name != "CONTEXT.md")
    rules = sorted(p.stem for p in (workspace / "rules").glob("*.md") if p.name != "CONTEXT.md")
    skills = sorted(p.name for p in (workspace / "skills").iterdir() if p.is_dir() and (p / "SKILL.md").is_file())
    agents_tok = max(
        len((workspace / "AGENTS.md").read_text(encoding="utf-8")) // 4,
        int(len((workspace / "AGENTS.md").read_text(encoding="utf-8").split()) * 1.3),
    ) + max(
        len((workspace / "GEMINI.md").read_text(encoding="utf-8")) // 4,
        int(len((workspace / "GEMINI.md").read_text(encoding="utf-8").split()) * 1.3),
    )

    arch_md = out_dir / "architecture_facts.md"
    arch_md.write_text(
        "\n".join(
            [
                "# Verified Architecture Facts (`poferraz/max-agent`)",
                "",
                f"- **Plugin Version:** `{plugin.get('version')}`",
                f"- **Always-On Instruction Tokens (`AGENTS.md` + `GEMINI.md`):** `{agents_tok}`t (ceiling `480`t)",
                f"- **Skills ({len(skills)}):** {', '.join(skills)}",
                f"- **Flash Subagents ({len(agents)}):** {', '.join(agents)}",
                f"- **Scoped `model_decision` Rules ({len(rules)}):** {', '.join(rules)}",
                f"- **Compiled 3-Way `hooks.json` Size:** `{hooks_bytes}` bytes (`SessionStart`, `PreToolUse[0..1]`, `PostToolUse`, `Stop`)",
                f"- **Sources Registered:** `{len(json.loads((workspace / 'sources' / 'registry.json').read_text(encoding='utf-8'))['sources'])}`",
                "",
            ]
        ),
        encoding="utf-8",
    )
    exported.append(arch_md.relative_to(workspace).as_posix() if arch_md.is_relative_to(workspace) else str(arch_md))

    return {"ok": True, "exported": exported, "out_dir": str(out_dir)}


def _run_po_cli(args_list: list[str], cwd: Path) -> tuple[int, str, str]:
    po_bin = find_paper_orchestra_bin()
    if not po_bin:
        return 127, "", "paper-orchestra binary not found in PATH or ~/.local/bin/paper-orchestra"
    proc = subprocess.run(
        [po_bin, *args_list],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode, proc.stdout, proc.stderr


def run_citation_f1_local(workspace: Path) -> dict[str, Any]:
    prov = _load_provenance(workspace)
    data = json.loads((workspace / "sources" / "registry.json").read_text(encoding="utf-8"))
    return prov.compute_paper_citation_metrics(workspace, data)


def ingest_review_report(
    workspace: Path,
    report_path: Path,
    ledger_path: Path,
    lessons_path: Path,
) -> dict[str, Any]:
    data = json.loads(report_path.read_text(encoding="utf-8"))
    candidates: list[tuple[str, str, str]] = []

    def _collect(obj: Any, prefix: str = "paper_review") -> None:
        if isinstance(obj, dict):
            for k in ("weaknesses", "critiques", "issues", "missing_citations", "recommendations"):
                val = obj.get(k)
                if isinstance(val, list):
                    for item in val:
                        text = item if isinstance(item, str) else json.dumps(item, ensure_ascii=True)
                        text = " ".join(text.split()).strip()
                        if len(text) >= 12:
                            candidates.append((prefix, k, text[:280]))
            for subk, subv in obj.items():
                if isinstance(subv, (dict, list)) and subk not in ("weaknesses", "critiques", "issues", "missing_citations", "recommendations"):
                    _collect(subv, prefix=str(subk))
        elif isinstance(obj, list):
            for elem in obj:
                _collect(elem, prefix=prefix)

    _collect(data)

    existing_rows: list[dict[str, Any]] = []
    seen_symptoms: set[str] = set()
    max_num = 0
    if ledger_path.is_file():
        for line in ledger_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            existing_rows.append(row)
            seen_symptoms.add(str(row.get("symptom", "")).lower())
            m = re.match(r"EV-(\d+)", str(row.get("id", "")))
            if m:
                max_num = max(max_num, int(m.group(1)))

    added: list[dict[str, Any]] = []
    today = dt.date.today().isoformat()
    for src_tag, cat, sym in candidates:
        norm = sym.lower()
        if norm in seen_symptoms:
            continue
        seen_symptoms.add(norm)
        max_num += 1
        entry = {
            "id": f"EV-{max_num:03d}",
            "date": today,
            "source": f"paper_orchestra:{src_tag}",
            "category": cat,
            "symptom": sym,
            "root_cause": "Reported by PaperOrchestra autorater",
            "fix": "Pending triage/graduation",
            "graduated_to": "",
            "status": "open",
        }
        added.append(entry)

    if added:
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        with ledger_path.open("a", encoding="utf-8") as fh:
            for entry in added:
                fh.write(json.dumps(entry, ensure_ascii=True) + "\n")

        if lessons_path.is_file():
            content = lessons_path.read_text(encoding="utf-8").rstrip()
        else:
            content = "# Distilled Engineering & Evaluation Lessons"
        if "## Open Review Items" not in content:
            content += "\n\n## Open Review Items\n"
        for entry in added:
            content += f"\n- `{entry['id']}` ({entry['source']}): {entry['symptom']}"
        lessons_path.write_text(content.rstrip() + "\n", encoding="utf-8")

    return {"ok": True, "extracted": len(candidates), "added": len(added), "entries": added}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Adapter for PaperOrchestra CLI and feedback ingestion.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_exp = sub.add_parser("export", help="Export grounded raw materials bundle for PaperOrchestra")
    p_exp.add_argument("--workspace", default=".")
    p_exp.add_argument("--out", default="docs/paper/build/raw_materials")

    p_rev = sub.add_parser("review", help="Run PaperOrchestra 3-reviewer AgentReview")
    p_rev.add_argument("--workspace", default=".")
    p_rev.add_argument("--paper", required=True)
    p_rev.add_argument("--model", default=None)
    p_rev.add_argument("--ensemble", type=int, default=3)
    p_rev.add_argument("--out", default=None)

    p_lit = sub.add_parser("lit-quality", help="Run PaperOrchestra 6-axis LitReviewQuality")
    p_lit.add_argument("--workspace", default=".")
    p_lit.add_argument("--paper", required=True)
    p_lit.add_argument("--model", default=None)
    p_lit.add_argument("--avg-citations", type=int, default=30)
    p_lit.add_argument("--out", default=None)

    p_cit = sub.add_parser("citation-f1", help="Compute deterministic + optional LLM Citation F1")
    p_cit.add_argument("--workspace", default=".")
    p_cit.add_argument("--ground-truth", default=None)
    p_cit.add_argument("--generated", default=None)
    p_cit.add_argument("--llm", action="store_true")
    p_cit.add_argument("--model", default=None)
    p_cit.add_argument("--out", default=None)

    p_sxs = sub.add_parser("sxs", help="Run dual-order position-debiased SxS comparison")
    p_sxs.add_argument("--workspace", default=".")
    p_sxs.add_argument("--mode", choices=("paper", "lit"), default="paper")
    p_sxs.add_argument("--paper1", required=True)
    p_sxs.add_argument("--paper2", required=True)
    p_sxs.add_argument("--model", default=None)
    p_sxs.add_argument("--out", default=None)

    p_ing = sub.add_parser("ingest", help="Ingest autorater report critiques into ledger.jsonl & lessons.md")
    p_ing.add_argument("--workspace", default=".")
    p_ing.add_argument("--report", required=True)
    p_ing.add_argument("--ledger", default="evals/ledger.jsonl")
    p_ing.add_argument("--lessons", default="evals/lessons.md")

    args = parser.parse_args(argv)
    workspace = Path(args.workspace).resolve()

    if args.cmd == "export":
        res = export_raw_materials(workspace, (workspace / args.out) if not Path(args.out).is_absolute() else Path(args.out))
        print(json.dumps(res, indent=2))
        return 0

    if getattr(args, "out", None):
        out_p = (workspace / args.out) if not Path(args.out).is_absolute() else Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        args.out = str(out_p)

    if args.cmd == "citation-f1":
        local_metrics = run_citation_f1_local(workspace)
        combined: dict[str, Any] = {"deterministic": local_metrics}
        if args.llm and args.ground_truth and args.generated:
            cli_args = ["citation-f1", "--ground-truth", args.ground_truth, "--generated", args.generated]
            if args.model:
                cli_args.extend(["--model", args.model])
            if args.out:
                cli_args.extend(["--out", args.out])
            rc, out, err = _run_po_cli(cli_args, workspace)
            combined["llm_rc"] = rc
            combined["llm_stdout"] = out
            combined["llm_stderr"] = err
        elif args.out:
            Path(args.out).write_text(json.dumps(combined, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(combined, indent=2))
        return 0 if not local_metrics.get("unknown_keys") and not local_metrics.get("banned_outside_limitations") else 1

    if args.cmd == "ingest":
        rep = (workspace / args.report) if not Path(args.report).is_absolute() else Path(args.report)
        led = (workspace / args.ledger) if not Path(args.ledger).is_absolute() else Path(args.ledger)
        les = (workspace / args.lessons) if not Path(args.lessons).is_absolute() else Path(args.lessons)
        res = ingest_review_report(workspace, rep, led, les)
        print(json.dumps(res, indent=2))
        return 0

    cli_args = [args.cmd]
    if args.cmd == "review":
        cli_args.extend(["--paper", args.paper, "--ensemble", str(args.ensemble)])
    elif args.cmd == "lit-quality":
        cli_args.extend(["--paper", args.paper, "--avg-citations", str(args.avg_citations)])
    elif args.cmd == "sxs":
        cli_args.extend(["--mode", args.mode, "--paper1", args.paper1, "--paper2", args.paper2])
    if getattr(args, "model", None):
        cli_args.extend(["--model", args.model])
    if getattr(args, "out", None):
        cli_args.extend(["--out", args.out])

    rc, out, err = _run_po_cli(cli_args, workspace)
    if out:
        print(out)
    if err:
        print(err, file=sys.stderr)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
