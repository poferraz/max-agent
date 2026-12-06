#!/usr/bin/env python3
"""Release, SemVer parity, SEO metadata, and GitHub community hygiene checker (Python 3.12 stdlib)."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")

REQUIRED_COMMUNITY_FILES = (
    "README.md",
    "LICENSE",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CODE_OF_CONDUCT.md",
    "PRODUCT.md",
    "DESIGN.md",
    "CITATION.cff",
)

REQUIRED_VISUAL_FILES = (
    "docs/assets/logo.svg",
    "docs/assets/logo-dark.svg",
    "docs/assets/hero-banner-light.svg",
    "docs/assets/hero-banner-dark.svg",
    "docs/assets/social-preview.png",
)

REQUIRED_GITHUB_FILES = (
    ".github/CODEOWNERS",
    ".github/dependabot.yml",
    ".github/release.yml",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/ISSUE_TEMPLATE/config.yml",
    ".github/ISSUE_TEMPLATE/bug_report.yml",
    ".github/ISSUE_TEMPLATE/feature_request.yml",
    ".github/ISSUE_TEMPLATE/hook_bypass_report.yml",
    ".github/workflows/ci.yml",
    ".github/workflows/deep-eval.yml",
    ".github/workflows/pages.yml",
    ".github/workflows/release.yml",
)

REQUIRED_SITE_FILES = (
    "site/index.html",
    "site/404.html",
    "site/robots.txt",
    "site/sitemap.xml",
    "site/llms.txt",
    "site/.nojekyll",
    "site/og-card.png",
    "site/favicon.svg",
    "site/assets/logo.svg",
)


class _HeadMetaParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.in_title = False
        self.title_parts: list[str] = []
        self.meta_named: dict[str, str] = {}
        self.meta_props: dict[str, str] = {}
        self.canonical_href: str | None = None
        self.in_ld_json = False
        self._ld_parts: list[str] = []
        self.ld_json_blocks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        amap = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()
        if t == "title":
            self.in_title = True
        elif t == "meta":
            content = amap.get("content", "").strip()
            if "name" in amap:
                self.meta_named[amap["name"].strip().lower()] = content
            if "property" in amap:
                self.meta_props[amap["property"].strip().lower()] = content
        elif t == "link":
            rel = {part.strip().lower() for part in amap.get("rel", "").split()}
            if "canonical" in rel and amap.get("href"):
                self.canonical_href = amap["href"].strip()
        elif t == "script":
            if amap.get("type", "").strip().lower() == "application/ld+json":
                self.in_ld_json = True
                self._ld_parts = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self.in_title = False
        elif t == "script" and self.in_ld_json:
            self.in_ld_json = False
            self.ld_json_blocks.append("".join(self._ld_parts).strip())
            self._ld_parts = []

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.in_ld_json:
            self._ld_parts.append(data)

    @property
    def title(self) -> str:
        return "".join(self.title_parts).strip()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


def audit_release_hygiene(workspace: Path, *, strict: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    checked = 0

    # 1. Canonical SemVer from plugin.json
    plugin_path = workspace / "plugin.json"
    version: str | None = None
    if not plugin_path.is_file():
        errors.append("Missing root plugin.json")
    else:
        checked += 1
        try:
            plugin_data = json.loads(plugin_path.read_text(encoding="utf-8"))
            raw_ver = plugin_data.get("version")
            if not isinstance(raw_ver, str) or not SEMVER_RE.match(raw_ver.strip()):
                errors.append(f"Invalid SemVer version in plugin.json: {raw_ver!r}")
            else:
                version = raw_ver.strip()
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in plugin.json: {exc}")

    # 2. Required files presence & non-empty check (zero-byte files permitted only for site/.nojekyll)
    for rel in (
        *REQUIRED_COMMUNITY_FILES,
        *REQUIRED_VISUAL_FILES,
        *REQUIRED_GITHUB_FILES,
        *REQUIRED_SITE_FILES,
    ):
        checked += 1
        p = workspace / rel
        if not p.is_file():
            errors.append(f"Missing required release/hygiene file: {rel}")
        elif rel != "site/.nojekyll" and p.stat().st_size == 0:
            errors.append(f"Required release/hygiene file is empty: {rel}")

    # 3. Cross-file SemVer parity
    if version:
        # sources/registry.json
        reg_path = workspace / "sources" / "registry.json"
        if reg_path.is_file():
            checked += 1
            try:
                reg = json.loads(reg_path.read_text(encoding="utf-8"))
                reg_ver = str(reg.get("version", "")).strip()
                if reg_ver != version:
                    errors.append(
                        f"Version mismatch in sources/registry.json: {reg_ver!r} != plugin.json {version!r}"
                    )
            except json.JSONDecodeError as exc:
                errors.append(f"Invalid JSON in sources/registry.json: {exc}")

        # CITATION.cff
        cff_path = workspace / "CITATION.cff"
        if cff_path.is_file():
            checked += 1
            cff_text = cff_path.read_text(encoding="utf-8", errors="ignore")
            m = re.search(r'^version:\s*"?([^\s"]+)"?\s*$', cff_text, flags=re.MULTILINE)
            if not m or m.group(1).strip() != version:
                found = m.group(1).strip() if m else "<missing>"
                errors.append(
                    f"Version mismatch in CITATION.cff: {found!r} != plugin.json {version!r}"
                )

        # CHANGELOG.md
        chg_path = workspace / "CHANGELOG.md"
        if chg_path.is_file():
            checked += 1
            chg_text = chg_path.read_text(encoding="utf-8", errors="ignore")
            if "## [Unreleased]" not in chg_text:
                warnings.append("CHANGELOG.md missing standard Keep a Changelog [Unreleased] section")
            if f"## [{version}]" not in chg_text:
                errors.append(f"CHANGELOG.md missing release section heading: ## [{version}]")

        # README.md
        readme_path = workspace / "README.md"
        if readme_path.is_file():
            checked += 1
            readme_text = readme_path.read_text(encoding="utf-8", errors="ignore")
            if f"v{version}" not in readme_text or f"version = {{{version}}}" not in readme_text:
                errors.append(
                    f"README.md missing matching release version v{version} or BibTeX version {{{version}}}"
                )

    # 4. site/index.html SEO, Social Tags & JSON-LD parity
    site_html_path = workspace / "site" / "index.html"
    if site_html_path.is_file():
        checked += 1
        html_text = site_html_path.read_text(encoding="utf-8", errors="ignore")
        parser = _HeadMetaParser()
        parser.feed(html_text)

        if not parser.title:
            errors.append("site/index.html missing non-empty <title>")
        if not parser.meta_named.get("description"):
            errors.append("site/index.html missing <meta name=\"description\">")
        if not parser.canonical_href:
            errors.append("site/index.html missing <link rel=\"canonical\">")

        for prop in ("og:type", "og:title", "og:description", "og:url", "og:image"):
            if not parser.meta_props.get(prop):
                errors.append(f"site/index.html missing Open Graph meta property {prop}")

        for name in ("twitter:card", "twitter:title", "twitter:description", "twitter:image"):
            if not parser.meta_named.get(name):
                errors.append(f"site/index.html missing Twitter card meta name {name}")

        sw_versions: list[str] = []
        for raw_block in parser.ld_json_blocks:
            try:
                obj = json.loads(raw_block)
            except json.JSONDecodeError as exc:
                errors.append(f"Invalid JSON-LD block in site/index.html: {exc}")
                continue
            nodes = obj.get("@graph", [obj]) if isinstance(obj, dict) else []
            for node in nodes:
                if isinstance(node, dict) and node.get("@type") == "SoftwareSourceCode":
                    sv = node.get("softwareVersion")
                    if isinstance(sv, str):
                        sw_versions.append(sv.strip())

        if not sw_versions:
            errors.append("site/index.html missing JSON-LD SoftwareSourceCode node with softwareVersion")
        elif version and version not in sw_versions:
            errors.append(
                f"Version mismatch in site/index.html JSON-LD softwareVersion: {sw_versions!r} != {version!r}"
            )
        elif version and f"v{version}" not in html_text:
            errors.append(f"site/index.html missing visible release tag v{version}")

    # 5. Asset parity between docs/assets|docs/paper and site/
    asset_pairs = (
        ("docs/assets/social-preview.png", "site/og-card.png"),
        ("docs/assets/logo.svg", "site/assets/logo.svg"),
        ("docs/assets/fig-suite1-3-convergence.svg", "site/assets/fig-suite1-3-convergence.svg"),
        ("docs/assets/fig-suite2-cacheonomics.svg", "site/assets/fig-suite2-cacheonomics.svg"),
        ("docs/paper/max_agent_report.pdf", "site/assets/max_agent_report.pdf"),
    )
    for src_rel, dst_rel in asset_pairs:
        src_p = workspace / src_rel
        dst_p = workspace / dst_rel
        if src_p.is_file() and dst_p.is_file():
            checked += 1
            if _sha256_file(src_p) != _sha256_file(dst_p):
                errors.append(f"Synced showcase asset drift: {dst_rel} differs from {src_rel}")

    if strict and warnings:
        errors.extend([f"[strict] {w}" for w in warnings])
        warnings = []

    return {
        "ok": not errors,
        "version": version,
        "checks_run": checked,
        "errors": errors,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify SemVer parity, GitHub community files, visual assets, and site/ SEO metadata."
    )
    parser.add_argument("--workspace", default=".", help="Repository workspace root")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    res = audit_release_hygiene(Path(args.workspace).resolve(), strict=args.strict)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        status = "OK" if res["ok"] else "FAILED"
        print(
            f"RELEASE_HYGIENE_{status}: version={res['version']} "
            f"checks={res['checks_run']} errors={len(res['errors'])} warnings={len(res['warnings'])}"
        )
        for err in res["errors"]:
            print(f"  ERROR: {err}")
        for warn in res["warnings"]:
            print(f"  WARN: {warn}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
