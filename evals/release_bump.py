#!/usr/bin/env python3
"""Deterministic SemVer bump helper (dry-run by default; Python 3.12 stdlib only)."""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _load_provenance(workspace: Path):
    path = workspace / "evals" / "checks" / "provenance_audit.py"
    spec = importlib.util.spec_from_file_location("provenance_audit", str(path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _parse_semver(ver: str) -> tuple[int, int, int]:
    parts = ver.split(".")
    return int(parts[0]), int(parts[1]), int(parts[2])


def _update_changelog(text: str, old_ver: str, new_ver: str, release_date: str) -> str:
    if f"## [{new_ver}]" in text:
        return text

    target_heading = "## [Unreleased]"
    if target_heading not in text:
        return (
            f"# Changelog\n\n## [Unreleased]\n\n"
            f"## [{new_ver}] - {release_date}\n\n"
            + text.lstrip()
        )

    cleaned = re.sub(
        r"## \[Unreleased\]\s*\n\s*_No unreleased changes yet\._\s*\n+",
        "## [Unreleased]\n\n",
        text,
        count=1,
    )
    out = cleaned.replace(
        target_heading,
        f"## [Unreleased]\n\n_No unreleased changes yet._\n\n## [{new_ver}] - {release_date}",
        1,
    )
    out = re.sub(
        r"^\[Unreleased\]:.*$",
        f"[Unreleased]: https://github.com/poferraz/max-agent/compare/v{new_ver}...HEAD",
        out,
        flags=re.MULTILINE,
    )
    if f"[{new_ver}]:" not in out:
        old_link_re = re.compile(rf"^(\[{re.escape(old_ver)}\]:.*)$", flags=re.MULTILINE)
        new_link = f"[{new_ver}]: https://github.com/poferraz/max-agent/compare/v{old_ver}...v{new_ver}"
        if old_link_re.search(out):
            out = old_link_re.sub(new_link + r"\n\1", out, count=1)
        else:
            out = out.rstrip() + "\n" + new_link + "\n"
    return out


def _replace_version_tokens(text: str, old_ver: str, new_ver: str) -> str:
    updated = re.sub(rf"\b([vV]){re.escape(old_ver)}\b", rf"\g<1>{new_ver}", text)
    updated = re.sub(
        rf'(softwareVersion"\s*:\s*")({re.escape(old_ver)})(")',
        rf"\g<1>{new_ver}\g<3>",
        updated,
    )
    updated = re.sub(
        rf"(version\s*=\s*\{{)({re.escape(old_ver)})(\}})",
        rf"\g<1>{new_ver}\g<3>",
        updated,
    )
    updated = re.sub(
        rf"(Declares version\s+`){re.escape(old_ver)}(`)",
        rf"\g<1>{new_ver}\g<2>",
        updated,
    )
    updated = re.sub(
        rf"(`plugin\.json`\s+\(?`?){re.escape(old_ver)}(`?\)?)",
        rf"\g<1>{new_ver}\g<2>",
        updated,
    )
    updated = re.sub(
        rf'(^version\s*=\s*")({re.escape(old_ver)})(")',
        rf"\g<1>{new_ver}\g<3>",
        updated,
        flags=re.MULTILINE,
    )
    updated = updated.replace(f"release-v{old_ver}", f"release-v{new_ver}")
    return updated


def plan_bump(
    workspace: Path,
    new_version: str,
    release_date: str,
    *,
    apply: bool = False,
    allow_downgrade: bool = False,
) -> dict[str, Any]:
    if not SEMVER_RE.match(new_version):
        raise ValueError(f"Invalid --version (expected X.Y.Z): {new_version!r}")
    if not DATE_RE.match(release_date):
        raise ValueError(f"Invalid --date (expected YYYY-MM-DD): {release_date!r}")

    plugin_path = workspace / "plugin.json"
    if not plugin_path.is_file():
        raise FileNotFoundError(f"Missing plugin.json in {workspace}")
    plugin_data = json.loads(plugin_path.read_text(encoding="utf-8"))
    old_version = str(plugin_data.get("version", "")).strip()
    if not SEMVER_RE.match(old_version):
        raise ValueError(f"Current plugin.json version is not valid SemVer: {old_version!r}")
    if not allow_downgrade and _parse_semver(new_version) <= _parse_semver(old_version):
        raise ValueError(
            f"Target version {new_version} must be strictly greater than current version {old_version}"
        )

    planned: dict[Path, str] = {}

    # 1. plugin.json
    plugin_new = dict(plugin_data)
    plugin_new["version"] = new_version
    planned[plugin_path] = json.dumps(plugin_new, indent=2) + "\n"

    # 2. sources/registry.json + rendered SOURCES.md / docs/references.bib / CITATION.cff
    reg_path = workspace / "sources" / "registry.json"
    if reg_path.is_file():
        reg_raw = reg_path.read_text(encoding="utf-8")
        reg_obj = json.loads(reg_raw)
        reg_obj["version"] = new_version
        reg_obj["updated_date"] = release_date
        planned[reg_path] = re.sub(
            rf'(^  "version"\s*:\s*")({re.escape(old_version)})(")',
            rf"\g<1>{new_version}\g<3>",
            re.sub(
                r'(^  "updated_date"\s*:\s*")\d{4}-\d{2}-\d{2}(")',
                rf"\g<1>{release_date}\g<2>",
                reg_raw,
                count=1,
                flags=re.MULTILINE,
            ),
            count=1,
            flags=re.MULTILINE,
        )
        prov_mod = _load_provenance(workspace)
        rendered = prov_mod.render_all(workspace, reg_obj)
        for target_path, content in rendered.items():
            planned[target_path] = content

    # 3. CHANGELOG.md
    chg_path = workspace / "CHANGELOG.md"
    if chg_path.is_file():
        planned[chg_path] = _update_changelog(
            chg_path.read_text(encoding="utf-8"),
            old_version,
            new_version,
            release_date,
        )

    # 4. Version references in docs, README, SVGs, packaging, issue templates, map cards, and site
    text_targets = (
        "README.md",
        "AGENTS.md",
        "PRODUCT.md",
        "DESIGN.md",
        "pyproject.toml",
        "docs/benchmark-report.md",
        "docs/assets/hero-banner-light.svg",
        "docs/assets/hero-banner-dark.svg",
        "site/index.html",
        "site/404.html",
        "site/js/app.js",
        "site/llms.txt",
        "site/CONTEXT.md",
        ".github/ISSUE_TEMPLATE/bug_report.yml",
        "map/AGENTS.md",
        "map/objects/docs/evidence-vault.md",
        "map/objects/docs/public-readme.md",
        "map/objects/plugin/plugin-manifest.md",
        "map/objects/docs/_index.md",
        "map/objects/plugin/_index.md",
    )
    for rel in text_targets:
        p = workspace / rel
        if p.is_file():
            orig = p.read_text(encoding="utf-8")
            updated = _replace_version_tokens(orig, old_version, new_version)
            if updated != orig:
                planned[p] = updated

    sitemap_path = workspace / "site" / "sitemap.xml"
    if sitemap_path.is_file():
        sm_orig = sitemap_path.read_text(encoding="utf-8")
        sm_new = re.sub(r"<lastmod>\d{4}-\d{2}-\d{2}</lastmod>", f"<lastmod>{release_date}</lastmod>", sm_orig)
        if sm_new != sm_orig:
            planned[sitemap_path] = sm_new

    changed_rel: list[str] = []
    for path, new_content in planned.items():
        current = path.read_text(encoding="utf-8") if path.is_file() else None
        if current != new_content:
            changed_rel.append(path.relative_to(workspace).as_posix())
            if apply:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(new_content, encoding="utf-8")

    return {
        "ok": True,
        "applied": apply,
        "old_version": old_version,
        "new_version": new_version,
        "release_date": release_date,
        "files_changed": sorted(changed_rel),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Bump SemVer across plugin, provenance, changelog, README, banners, and site/ (dry-run by default)."
    )
    parser.add_argument("--version", required=True, help="Target SemVer release version (X.Y.Z)")
    parser.add_argument(
        "--date",
        default=dt.date.today().isoformat(),
        help="ISO release date YYYY-MM-DD (default: today)",
    )
    parser.add_argument("--workspace", default=".", help="Repository workspace root")
    parser.add_argument("--apply", action="store_true", help="Write changes to disk (default: dry-run)")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    res = plan_bump(
        Path(args.workspace).resolve(),
        args.version.strip(),
        args.date.strip(),
        apply=args.apply,
    )
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        mode = "APPLIED" if res["applied"] else "DRY_RUN"
        print(f"RELEASE_BUMP_{mode}: {res['old_version']} -> {res['new_version']} ({res['release_date']})")
        for rel in res["files_changed"]:
            print(f"  {'UPDATED' if res['applied'] else 'WOULD_UPDATE'}: {rel}")
        if not res["applied"]:
            print("Re-run with --apply to write changes, then refresh social-preview.png / figures and run release_hygiene.py --strict.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
