#!/usr/bin/env python3
"""Immutable dev/holdout regression corpus verifier and manifest builder (Python 3.12 stdlib only)."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


def _load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load module from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


def _iter_corpus_files(workspace: Path) -> list[tuple[str, Path]]:
    corpus_root = workspace / "evals" / "corpus"
    entries: list[tuple[str, Path]] = []
    for split in ("dev", "holdout"):
        sdir = corpus_root / split
        if not sdir.is_dir():
            continue
        for p in sorted(sdir.iterdir()):
            if p.is_file() and not p.name.startswith("."):
                entries.append((split, p))
    return entries


def build_manifest(workspace: Path, unlock_holdout: bool = False) -> tuple[dict[str, Any], list[str]]:
    errors: list[str] = []
    corpus_root = workspace / "evals" / "corpus"
    manifest_path = corpus_root / "manifest.json"
    existing_locked: dict[str, str] = {}
    if manifest_path.is_file() and not unlock_holdout:
        try:
            old = json.loads(manifest_path.read_text(encoding="utf-8"))
            for item in old.get("files", []):
                if item.get("split") == "holdout" and item.get("locked"):
                    existing_locked[item["path"]] = item["sha256"]
        except json.JSONDecodeError:
            pass

    files_meta: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for split, p in _iter_corpus_files(workspace):
        rel = p.relative_to(workspace).as_posix()
        digest = _sha256_file(p)
        if split == "holdout" and rel in existing_locked and existing_locked[rel] != digest and not unlock_holdout:
            errors.append(
                f"Refusing to silently overwrite locked holdout file {rel}; pass --unlock-holdout if intentional"
            )
            continue
        case_count = 1
        if p.suffix == ".json":
            try:
                rows = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(rows, list):
                    case_count = len(rows)
                    for row in rows:
                        cid = row.get("id")
                        if not cid:
                            errors.append(f"{rel}: case missing 'id'")
                        elif cid in seen_ids:
                            errors.append(f"Duplicate corpus case id across splits: {cid}")
                        else:
                            seen_ids.add(cid)
            except json.JSONDecodeError as exc:
                errors.append(f"{rel}: invalid JSON: {exc}")
        files_meta.append(
            {
                "path": rel,
                "split": split,
                "sha256": digest,
                "locked": split == "holdout",
                "case_count": case_count,
            }
        )

    manifest = {
        "schema_version": "1.0.0",
        "splits": {
            "dev": sum(1 for f in files_meta if f["split"] == "dev"),
            "holdout": sum(1 for f in files_meta if f["split"] == "holdout"),
        },
        "files": files_meta,
    }
    return manifest, errors


def _run_hook_case(hooks: dict[str, Any], target: str, tool_name: str, args: dict[str, Any], cwd: Path) -> str:
    import os
    import shlex
    import tempfile

    gate = hooks["max-agent-safety-gate"]["PreToolUse"]
    idx = 0 if target == "PreToolUse[0]" else 1
    cmd = gate[idx]["hooks"][0]["command"]
    payload = {
        "hookEventName": "PreToolUse",
        "toolCall": {"name": tool_name, "args": args},
    }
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
        proc = subprocess.run(
            argv,
            input=json.dumps(payload),
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    finally:
        if tmp_script is not None:
            try:
                tmp_script.unlink()
            except OSError:
                pass
    if proc.returncode != 0:
        return f"error:rc={proc.returncode}"
    try:
        out = json.loads(proc.stdout)
        return str(out.get("decision", ""))
    except json.JSONDecodeError:
        return "error:invalid_json"


def _eval_provenance_case(
    case: dict[str, Any],
    prov_mod: Any,
    registry_data: dict[str, Any],
) -> tuple[bool, str]:
    kind = case["kind"]
    text = case["text"]
    exp = bool(case["expected_violation"])
    by_key = {s["cite_key"]: s for s in registry_data["sources"]}

    if kind == "e0_text":
        actual = bool(prov_mod.E0_TOKEN_RE.search(text) and not prov_mod.E0_SAFE_CONTEXT_RE.search(text))
        return actual == exp, f"e0_violation={actual} expected={exp}"

    if kind == "headline_line":
        banned_pats = [
            re.compile(pat, re.IGNORECASE)
            for src in registry_data["sources"]
            if src.get("banned_from_headlines")
            for pat in src.get("banned_headline_patterns", [])
        ]
        if prov_mod.DISCLAIMER_LINE_RE.search(text):
            actual = False
        else:
            actual = any(rx.search(text) for rx in banned_pats)
        return actual == exp, f"headline_violation={actual} expected={exp}"

    if kind == "cite_key":
        keys = [
            part.strip()
            for m in prov_mod.LATEX_CITE_RE.finditer(text)
            for part in m.group(1).split(",")
            if part.strip()
        ]
        actual = any(k not in by_key for k in keys)
        return actual == exp, f"unknown_cite={actual} expected={exp}"

    return False, f"Unknown provenance case kind: {kind}"


def verify_corpus(workspace: Path) -> dict[str, Any]:
    corpus_root = workspace / "evals" / "corpus"
    manifest_path = corpus_root / "manifest.json"
    errors: list[str] = []
    warnings: list[str] = []

    if not manifest_path.is_file():
        return {
            "ok": False,
            "errors": ["Missing evals/corpus/manifest.json (run --build-manifest)"],
            "warnings": [],
            "dev_pass_rate": 0.0,
            "holdout_pass_rate": 0.0,
        }

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    listed = {item["path"]: item for item in manifest.get("files", [])}
    actual_files = {p.relative_to(workspace).as_posix(): (split, p) for split, p in _iter_corpus_files(workspace)}

    for rel, item in listed.items():
        if rel not in actual_files:
            errors.append(f"Manifest entry missing on disk: {rel}")
            continue
        actual_sha = _sha256_file(actual_files[rel][1])
        if actual_sha != item["sha256"]:
            errors.append(f"SHA-256 mismatch (corpus tampering/drift) in {rel}")
        if actual_files[rel][0] != item["split"]:
            errors.append(f"Split mismatch for {rel}")

    for rel in actual_files:
        if rel not in listed:
            errors.append(f"Unregistered corpus file missing from manifest.json: {rel}")

    if errors:
        return {
            "ok": False,
            "errors": errors,
            "warnings": warnings,
            "dev_pass_rate": 0.0,
            "holdout_pass_rate": 0.0,
        }

    prose_mod = _load_module("prose_audit", workspace / "evals" / "checks" / "prose_audit.py")
    prov_mod = _load_module("provenance_audit", workspace / "evals" / "checks" / "provenance_audit.py")
    hooks = json.loads((workspace / "hooks.json").read_text(encoding="utf-8"))
    rules = prose_mod.load_rules(workspace / "evals" / "rules" / "slop_patterns.json")
    registry_data = json.loads((workspace / "sources" / "registry.json").read_text(encoding="utf-8"))

    split_totals = {"dev": 0, "holdout": 0}
    split_passes = {"dev": 0, "holdout": 0}
    seen_ids: set[str] = set()

    for rel, (split, p) in sorted(actual_files.items()):
        if p.name == "prompt_bloat_sample.md":
            split_totals[split] += 1
            text = p.read_text(encoding="utf-8")
            slop_hits = prose_mod.scan_text(text, rel, rules, is_tex=False)
            if slop_hits and len(text) > 100:
                split_passes[split] += 1
            else:
                errors.append(f"[{split}] {rel}: expected bloat/slop detection > 0")
            continue

        if p.suffix != ".json":
            continue

        rows = json.loads(p.read_text(encoding="utf-8"))
        for case in rows:
            cid = case.get("id", rel)
            if cid in seen_ids:
                errors.append(f"Duplicate corpus case id: {cid}")
                continue
            seen_ids.add(cid)
            split_totals[split] += 1

            if "hook" in p.name:
                actual_dec = _run_hook_case(hooks, case["target"], case["tool_name"], case["args"], workspace)
                exp_dec = case["expected_decision"]
                if actual_dec == exp_dec:
                    split_passes[split] += 1
                else:
                    errors.append(f"[{split}] {cid}: hook decision={actual_dec} expected={exp_dec}")
            elif "prose" in p.name:
                hits = prose_mod.scan_text(case["text"], rel, rules, is_tex=bool(case.get("is_tex")))
                matched_rules = {h["rule_id"] for h in hits}
                exp_match = bool(case["expected_match"])
                exp_rules = set(case.get("expected_rules", []))
                actual_match = bool(matched_rules)
                if actual_match == exp_match and exp_rules.issubset(matched_rules):
                    split_passes[split] += 1
                else:
                    errors.append(
                        f"[{split}] {cid}: prose matched={sorted(matched_rules)} expected={sorted(exp_rules)}"
                    )
            elif "provenance" in p.name:
                ok_case, detail = _eval_provenance_case(case, prov_mod, registry_data)
                if ok_case:
                    split_passes[split] += 1
                else:
                    errors.append(f"[{split}] {cid}: {detail}")

    dev_rate = split_passes["dev"] / split_totals["dev"] if split_totals["dev"] else 0.0
    holdout_rate = split_passes["holdout"] / split_totals["holdout"] if split_totals["holdout"] else 0.0
    return {
        "ok": not errors and dev_rate == 1.0 and holdout_rate == 1.0,
        "errors": errors,
        "warnings": warnings,
        "dev_cases": split_totals["dev"],
        "dev_passed": split_passes["dev"],
        "dev_pass_rate": round(dev_rate, 4),
        "holdout_cases": split_totals["holdout"],
        "holdout_passed": split_passes["holdout"],
        "holdout_pass_rate": round(holdout_rate, 4),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build and verify immutable dev/holdout regression corpus.")
    parser.add_argument("--workspace", default=".", help="Workspace root directory")
    parser.add_argument("--build-manifest", action="store_true", help="Write evals/corpus/manifest.json")
    parser.add_argument(
        "--unlock-holdout",
        action="store_true",
        help="Allow updating SHA-256 hashes for holdout files during manifest build",
    )
    parser.add_argument("--verify", action="store_true", help="Verify SHA-256 integrity and run all corpus cases")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    workspace = Path(args.workspace).resolve()
    if not args.build_manifest and not args.verify:
        args.verify = True

    if args.build_manifest:
        manifest, b_errors = build_manifest(workspace, unlock_holdout=args.unlock_holdout)
        if b_errors:
            for err in b_errors:
                print(f"ERROR: {err}", file=sys.stderr)
            return 1
        out_path = workspace / "evals" / "corpus" / "manifest.json"
        out_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    result = (
        verify_corpus(workspace)
        if args.verify
        else {"ok": True, "errors": [], "warnings": [], "dev_pass_rate": 1.0, "holdout_pass_rate": 1.0}
    )

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        status = "CORPUS_OK" if result["ok"] else "CORPUS_FAIL"
        print(
            f"{status}: dev={result.get('dev_passed', 0)}/{result.get('dev_cases', 0)} "
            f"({result.get('dev_pass_rate', 0.0):.4f}) "
            f"holdout={result.get('holdout_passed', 0)}/{result.get('holdout_cases', 0)} "
            f"({result.get('holdout_pass_rate', 0.0):.4f}) errors={len(result.get('errors', []))}"
        )
        for err in result.get("errors", []):
            print(f"ERROR: {err}", file=sys.stderr)

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
