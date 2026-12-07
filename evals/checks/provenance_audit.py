#!/usr/bin/env python3
"""Canonical provenance registry renderer and verifier (Python 3.12 stdlib only)."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ALLOWED_TIERS = frozenset(
    {
        "E1",
        "E2-primary",
        "E2-secondary",
        "E2-community-unreproduced",
        "E3-model",
    }
)
ALLOWED_PRIORITIES = frozenset({"P0", "P1"})
ID_RE = re.compile(r"^SRC-\d{3}$")
CITE_KEY_RE = re.compile(r"^[a-z][a-z0-9_]+$")
LATEX_CITE_RE = re.compile(r"\\cite[pt]?(?:\[[^\]]*\]){0,2}\{([^}]+)\}")
MD_SRC_REF_RE = re.compile(r"\b(SRC-\d{3})\b")
E0_TOKEN_RE = re.compile(r"\bE0\b")
_E0_TOK = r"(?:`?|<code>|\\texttt\{)E0(?:`?|</code>|\})"
E0_SAFE_CONTEXT_RE = re.compile(
    rf"(?:(?:(?:zero|no|not\s+(?:use|emit)|never|avoid|don['’]?t\b[^.!?\n]{{0,120}}?\b(?:emit|use|cite|make))[-\s]+"
    rf"|(?:zero|no)[-\s]+(?:ungrounded|unverified)[-\s]+"
    rf"|(?:ban(?:s|ned|ning)?|eliminat(?:e|ed|es|ing)|reject(?:s|ed|ing)?|flag(?:s|ged|ging)?|forbid(?:s|ding)?|"
    rf"prohibit(?:s|ed|ing)?|block(?:s|ed|ing)?|prevent(?:s|ed|ing)?)(?:\s+(?:ungrounded|unverified))?[-\s]+)"
    rf"(?:[\w-]+\s+){{0,2}}\(?{_E0_TOK}\)?|"
    rf"(?:ban(?:s|ned|ning)?|eliminat(?:e|ed|es|ing)|reject(?:s|ed|ing)?|flag(?:s|ged|ging)?|forbid(?:s|ding)?|"
    rf"prohibit(?:s|ed|ing)?|block(?:s|ed|ing)?|prevent(?:s|ed|ing)?)(?:\s+\S+){{0,2}}\s+\(?{_E0_TOK}\)?|"
    rf"\(?{_E0_TOK}\)?\s+(?:claims?\s+(?:are\s+)?(?:banned|forbidden|prohibited|rejected)|"
    rf"tier\s+is\s+(?:strictly\s+)?forbidden|(?:is|are)\s+(?:banned|forbidden|prohibited|rejected)))",
    re.IGNORECASE,
)
LIMITATION_SECTION_RE = re.compile(
    r"\\(?:section|subsection)\*?\{[^}]*(?:Limitation|Threat|Validity|Disclaimer)[^}]*\}",
    re.IGNORECASE,
)
DISCLAIMER_LINE_RE = re.compile(
    r"(?:unreproduced|e2-community-unreproduced|banned_from_headlines|limitation|"
    r"threats?\s+to\s+validity|cannot\s+be\s+independently|excluded|demoted|deprecated|"
    r"historically\s+motivated|not\s+headline|eval:allow|previously\s+cited)",
    re.IGNORECASE,
)


def _bib_escape(text: str) -> str:
    return (
        text.replace("\\", "\\textbackslash{}")
        .replace("&", "\\&")
        .replace("%", "\\%")
        .replace("#", "\\#")
        .replace("_", "\\_")
        .replace("$", "\\$")
    )


def _load_registry(registry_path: Path) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []
    if not registry_path.is_file():
        return None, [f"Missing canonical registry: {registry_path}"]
    try:
        data = json.loads(registry_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return None, [f"Invalid JSON in {registry_path}: {exc}"]
    if not isinstance(data, dict):
        return None, ["Registry root must be a JSON object"]
    return data, errors


def validate_registry_schema(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for key in ("schema_version", "project", "version", "evidence_tiers", "sources"):
        if key not in data:
            errors.append(f"Registry missing required top-level key: {key}")

    tiers = data.get("evidence_tiers", {})
    if isinstance(tiers, dict):
        if "E0" in tiers:
            errors.append("Registry evidence_tiers must NOT define banned tier E0")
        for tier in tiers:
            if tier not in ALLOWED_TIERS:
                errors.append(f"Unsupported tier in evidence_tiers: {tier}")
    else:
        errors.append("evidence_tiers must be an object")

    sources = data.get("sources")
    if not isinstance(sources, list) or not sources:
        errors.append("sources must be a non-empty list")
        return errors

    seen_ids: set[str] = set()
    seen_keys: set[str] = set()
    for idx, src in enumerate(sources):
        if not isinstance(src, dict):
            errors.append(f"sources[{idx}] must be an object")
            continue
        sid = str(src.get("id", ""))
        ckey = str(src.get("cite_key", ""))
        if not ID_RE.match(sid):
            errors.append(f"sources[{idx}] invalid id '{sid}' (expected SRC-NNN)")
        elif sid in seen_ids:
            errors.append(f"Duplicate source id: {sid}")
        seen_ids.add(sid)

        if not CITE_KEY_RE.match(ckey):
            errors.append(f"{sid}: invalid cite_key '{ckey}'")
        elif ckey in seen_keys:
            errors.append(f"{sid}: duplicate cite_key '{ckey}'")
        seen_keys.add(ckey)

        for req in ("title", "authors", "year", "venue", "url", "evidence_tier", "priority"):
            val = src.get(req)
            if val is None or val == "" or (isinstance(val, list) and not val):
                errors.append(f"{sid}: missing required field '{req}'")

        tier = src.get("evidence_tier")
        if tier == "E0":
            errors.append(f"{sid}: E0 evidence tier is strictly forbidden")
        elif tier not in ALLOWED_TIERS:
            errors.append(f"{sid}: invalid evidence_tier '{tier}'")

        prio = src.get("priority")
        if prio not in ALLOWED_PRIORITIES:
            errors.append(f"{sid}: invalid priority '{prio}' (expected P0 or P1)")

        if not isinstance(src.get("banned_from_headlines"), bool):
            errors.append(f"{sid}: banned_from_headlines must be boolean")
        elif tier == "E2-community-unreproduced" and not src["banned_from_headlines"]:
            errors.append(f"{sid}: E2-community-unreproduced sources must set banned_from_headlines=true")

        for list_field in ("scoped_claims", "limitations"):
            items = src.get(list_field)
            if not isinstance(items, list) or not items or not all(isinstance(x, str) and x.strip() for x in items):
                errors.append(f"{sid}: '{list_field}' must be a non-empty list of strings")

    return errors


def render_sources_md(data: dict[str, Any]) -> str:
    sources: list[dict[str, Any]] = data["sources"]
    tier_counts: dict[str, int] = {}
    for src in sources:
        t = src["evidence_tier"]
        tier_counts[t] = tier_counts.get(t, 0) + 1

    lines: list[str] = [
        "<!-- AUTO-GENERATED by evals/checks/provenance_audit.py --render from sources/registry.json. DO NOT HAND-EDIT. -->",
        "",
        f"# Sources & Evidence Registry (`{data['project']}` v{data['version']})",
        "",
        f"Canonical machine-readable provenance SSOT: [`sources/registry.json`](sources/registry.json) (`{len(sources)}` verified entries; **zero `E0` claims permitted**).",
        "",
        "## Evidence Tiers",
        "",
        "| Tier | Count | Definition |",
        "|---|---:|---|",
    ]
    for tier_name in ("E1", "E2-primary", "E2-secondary", "E2-community-unreproduced", "E3-model"):
        desc = data["evidence_tiers"].get(tier_name, "")
        lines.append(f"| `{tier_name}` | {tier_counts.get(tier_name, 0)} | {desc} |")

    lines.extend(
        [
            "",
            "## Registered Sources",
            "",
            "| ID | Cite Key | Tier | Priority | Authors & Title | Venue / Artifact |",
            "|---|---|---|---|---|---|",
        ]
    )

    for src in sources:
        sid = src["id"]
        ckey = src["cite_key"]
        tier = src["evidence_tier"]
        prio = src["priority"]
        authors = ", ".join(src["authors"])
        title = src["title"].replace("|", "\\|")
        url = src["url"]
        venue = f"{src['venue']} ({src['year']})".replace("|", "\\|")
        if url.startswith("http://") or url.startswith("https://"):
            target = f"[{title}]({url})"
        else:
            target = f"[{title}]({url})"
        note = " **[BANNED FROM HEADLINES]**" if src.get("banned_from_headlines") else ""
        lines.append(f"| `{sid}` | `{ckey}` | `{tier}` | `{prio}` | {authors} — {target}{note} | {venue} |")

    lines.extend(["", "## Scoped Claims & Limitations", ""])
    for src in sources:
        sid = src["id"]
        ckey = src["cite_key"]
        tier = src["evidence_tier"]
        lines.append(f"### {sid} (`{ckey}`, `{tier}`, `{src['priority']}`)")
        if src.get("banned_from_headlines"):
            lines.append("- **Headline Policy:** `banned_from_headlines: true` — permitted only inside explicit Limitations or methodological caveats.")
        for claim in src["scoped_claims"]:
            lines.append(f"- **Claim:** {claim}")
        for lim in src["limitations"]:
            lines.append(f"- **Limitation:** {lim}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


CORPORATE_OR_ORG_KEYWORDS = (
    "Docs",
    "Blog",
    "Forum",
    "Engineering",
    "Analysis",
    "DeepMind",
    "Research",
    "Team",
    "Foundation",
)


def _format_bib_author(author: str) -> str:
    cleaned = author.strip()
    if cleaned.lower() in ("et al.", "et al", "others"):
        return "others"
    esc = _bib_escape(cleaned)
    if " " not in cleaned or any(tok in cleaned for tok in CORPORATE_OR_ORG_KEYWORDS):
        return "{" + esc + "}"
    return esc


def render_references_bib(data: dict[str, Any]) -> str:
    sources: list[dict[str, Any]] = sorted(data["sources"], key=lambda s: s["id"])
    lines: list[str] = [
        "% AUTO-GENERATED by evals/checks/provenance_audit.py --render from sources/registry.json. DO NOT HAND-EDIT.",
        "",
    ]
    for src in sources:
        btype = src.get("bibtex_type", "misc")
        if btype == "software":
            btype = "misc"
        ckey = src["cite_key"]
        authors = " and ".join(_format_bib_author(a) for a in src["authors"])
        title = "{" + _bib_escape(src["title"]) + "}"
        year = str(src["year"])
        venue = _bib_escape(src["venue"])
        url = src["url"]
        note = ""
        if src.get("banned_from_headlines"):
            note = "Unreproduced practitioner anecdote; excluded from headline results"

        lines.append(f"@{btype}{{{ckey},")
        lines.append(f"  author = {{{authors}}},")
        lines.append(f"  title = {{{title}}},")
        lines.append(f"  year = {{{year}}},")
        if btype in ("article", "techreport"):
            field = "journal" if btype == "article" else "institution"
            lines.append(f"  {field} = {{{venue}}},")
        else:
            lines.append(f"  howpublished = {{{venue}}},")
        url_val = url if (url.startswith("http://") or url.startswith("https://")) else f"https://github.com/poferraz/max-agent/blob/main/{url}"
        if note:
            lines.append(f"  url = {{{url_val}}},")
            lines.append(f"  note = {{{_bib_escape(note)}}}")
        else:
            lines.append(f"  url = {{{url_val}}}")
        lines.append("}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_citation_cff(data: dict[str, Any]) -> str:
    lines: list[str] = [
        "# AUTO-GENERATED by evals/checks/provenance_audit.py --render from sources/registry.json. DO NOT HAND-EDIT.",
        "cff-version: 1.2.0",
        "message: \"If you use this software or benchmark suite, please cite it using these metadata.\"",
        "type: software",
        "title: \"max-agent: Context Budget Control, Execution Guardrails, and Reproducible Evaluation for Agentic Coding\"",
        f"version: \"{data['version']}\"",
        f"date-released: \"{data.get('updated_date', '2026-12-05')}\"",
        "license: MIT",
        "repository-code: \"https://github.com/poferraz/max-agent\"",
        "authors:",
        "  - alias: \"poferraz\"",
        "    website: \"https://github.com/poferraz\"",
        "keywords:",
        "  - antigravity",
        "  - prompt-cache",
        "  - llm-agents",
        "  - benchmarks",
        "  - guardrails",
        "references:",
    ]
    key_priors = {
        "src_song_2026_paper_orchestra",
        "src_kim_2025_scaling_agents",
        "src_hong_2025_context_rot",
        "src_icm_architect_repo",
    }
    for src in data["sources"]:
        if src["cite_key"] not in key_priors:
            continue
        lines.append("  - type: article" if src.get("bibtex_type") in ("article", "techreport") else "  - type: software")
        lines.append(f"    title: \"{src['title'].replace('\"', '\\\"')}\"")
        lines.append("    authors:")
        for author in src["authors"]:
            if author == "et al.":
                continue
            lines.append(f"      - name: \"{author.replace('\"', '\\\"')}\"")
        lines.append(f"    year: {src['year']}")
        lines.append(f"    url: \"{src['url']}\"")
    return "\n".join(lines).rstrip() + "\n"


def render_all(workspace: Path, data: dict[str, Any]) -> dict[Path, str]:
    return {
        workspace / "SOURCES.md": render_sources_md(data),
        workspace / "docs" / "references.bib": render_references_bib(data),
        workspace / "CITATION.cff": render_citation_cff(data),
    }


def _iter_scan_files(workspace: Path) -> list[Path]:
    candidates: list[Path] = []
    for rel in ("README.md", "PRODUCT.md", "DESIGN.md", "SOURCES.md", "AGENTS.md", "CONTEXT.md", "site/index.html", "site/llms.txt"):
        p = workspace / rel
        if p.is_file():
            candidates.append(p)
    for folder in ("docs", "skills", "rules", "agents"):
        root = workspace / folder
        if not root.is_dir():
            continue
        for ext in ("*.md", "*.tex"):
            candidates.extend(sorted(root.rglob(ext)))
    seen: set[Path] = set()
    unique: list[Path] = []
    for p in candidates:
        if "docs/paper/build" in p.as_posix():
            continue
        rp = p.resolve()
        if rp not in seen:
            seen.add(rp)
            unique.append(p)
    return unique


def _iter_headline_files(workspace: Path) -> list[Path]:
    files: list[Path] = []
    for rel in ("README.md", "PRODUCT.md", "site/index.html", "site/llms.txt", "docs/benchmark-report.md", "docs/hyperresearch-antigravity-adaptation.md"):
        p = workspace / rel
        if p.is_file():
            files.append(p)
    for skill_md in sorted((workspace / "skills").rglob("*.md")) if (workspace / "skills").is_dir() else []:
        files.append(skill_md)
    for tex in sorted((workspace / "docs" / "paper").rglob("*.tex")) if (workspace / "docs" / "paper").is_dir() else []:
        files.append(tex)
    return files


def compute_paper_citation_metrics(workspace: Path, data: dict[str, Any]) -> dict[str, Any]:
    tex_path = workspace / "docs" / "paper" / "max_agent_report.tex"
    by_key = {s["cite_key"]: s for s in data["sources"]}
    p0_targets = {
        s["cite_key"]
        for s in data["sources"]
        if s["priority"] == "P0"
        and not s.get("banned_from_headlines")
        and s.get("evidence_tier") not in ("E1", "E3-model")
    }
    if not tex_path.is_file():
        return {
            "paper_present": False,
            "cited_keys": [],
            "unknown_keys": [],
            "banned_outside_limitations": [],
            "missing_p0_keys": sorted(p0_targets),
            "precision": None,
            "recall": None,
            "f1": None,
        }

    text = tex_path.read_text(encoding="utf-8")
    cited_keys: list[str] = []
    banned_outside_lim: list[str] = []
    in_limitations_sec = False
    in_limitations_sub = False
    for raw_line in text.splitlines():
        if re.match(r"^\s*\\section\*?\{", raw_line):
            in_limitations_sec = bool(LIMITATION_SECTION_RE.search(raw_line))
            in_limitations_sub = False
        elif re.match(r"^\s*\\subsection\*?\{", raw_line):
            in_limitations_sub = bool(LIMITATION_SECTION_RE.search(raw_line))
        in_limitations = in_limitations_sec or in_limitations_sub
        for match in LATEX_CITE_RE.finditer(raw_line):
            for part in match.group(1).split(","):
                key = part.strip()
                if not key:
                    continue
                if key not in cited_keys:
                    cited_keys.append(key)
                src = by_key.get(key)
                if src and src.get("banned_from_headlines") and not in_limitations:
                    banned_outside_lim.append(key)

    cited_set = set(cited_keys)
    unknown = sorted(k for k in cited_set if k not in by_key)
    valid_nonbanned = {
        k
        for k in cited_set
        if k in by_key and k not in set(banned_outside_lim)
    }
    precision = len(valid_nonbanned) / len(cited_set) if cited_set else 0.0
    p0_hit = len(cited_set & p0_targets)
    recall = p0_hit / len(p0_targets) if p0_targets else 1.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return {
        "paper_present": True,
        "cited_keys": cited_keys,
        "unknown_keys": unknown,
        "banned_outside_limitations": sorted(set(banned_outside_lim)),
        "missing_p0_keys": sorted(p0_targets - cited_set),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def _check_single_url(url: str, timeout: float = 6.0) -> tuple[str, int | None, str | None]:
    headers = {"User-Agent": "max-agent-provenance-audit/3.1"}
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return url, getattr(resp, "status", 200), None
        except urllib.error.HTTPError as exc:
            if method == "HEAD" and exc.code in (403, 405):
                continue
            return url, exc.code, str(exc)
        except Exception as exc:
            return url, None, str(exc)
    return url, None, "unreachable"


def verify_provenance(
    workspace: Path,
    strict_headlines: bool = False,
    check_urls: bool = False,
) -> dict[str, Any]:
    registry_path = workspace / "sources" / "registry.json"
    data, load_errors = _load_registry(registry_path)
    errors: list[str] = list(load_errors)
    warnings: list[str] = []

    if data is None:
        return {
            "ok": False,
            "errors": errors,
            "warnings": warnings,
            "source_count": 0,
            "paper_metrics": {},
            "url_checks": [],
        }

    errors.extend(validate_registry_schema(data))
    if errors:
        return {
            "ok": False,
            "errors": errors,
            "warnings": warnings,
            "source_count": len(data.get("sources", [])),
            "paper_metrics": {},
            "url_checks": [],
        }

    # 1. Rendered parity check
    expected_renders = render_all(workspace, data)
    for out_path, expected_content in expected_renders.items():
        if not out_path.is_file():
            errors.append(f"Missing rendered provenance file (run --render): {out_path.relative_to(workspace)}")
        else:
            actual = out_path.read_text(encoding="utf-8")
            if actual != expected_content:
                errors.append(f"Rendered file out of sync with sources/registry.json (run --render): {out_path.relative_to(workspace)}")

    by_id = {s["id"]: s for s in data["sources"]}
    by_key = {s["cite_key"]: s for s in data["sources"]}
    valid_legacy_refs: set[int] = set()
    for src in data["sources"]:
        lref = src.get("legacy_ref")
        if isinstance(lref, int):
            valid_legacy_refs.add(lref)
        elif isinstance(lref, str) and lref.strip().isdigit():
            valid_legacy_refs.add(int(lref.strip()))

    max_legacy_ref = max(valid_legacy_refs) if valid_legacy_refs else 0

    # 2. Scan repo docs for E0 claims and dangling SRC-NNN / LaTeX cite keys / unregistered [N]
    for path in _iter_scan_files(workspace):
        rel = path.relative_to(workspace).as_posix()
        lines = path.read_text(encoding="utf-8").splitlines()
        in_code_block = False
        in_html_skip = False
        fence_char = ""
        for lineno, line in enumerate(lines, start=1):
            stripped = line.strip()
            if path.suffix == ".html":
                low_line = stripped.lower()
                if not in_html_skip and re.search(r"<(?:script|style)\b", low_line) and not re.search(r"</(?:script|style)>", low_line):
                    in_html_skip = True
                    continue
                if in_html_skip:
                    if re.search(r"</(?:script|style)>", low_line):
                        in_html_skip = False
                    continue
            if stripped.startswith(("```", "~~~")):
                fch = stripped[:3]
                if not in_code_block:
                    in_code_block = True
                    fence_char = fch
                    continue
                if stripped.startswith(fence_char):
                    in_code_block = False
                    fence_char = ""
                    continue
            if not in_code_block and E0_TOKEN_RE.search(line):
                safe_spans = [(sm.start(), sm.end()) for sm in E0_SAFE_CONTEXT_RE.finditer(line)]
                is_agent_rubric_bullet = (
                    rel.startswith("agents/")
                    and bool(re.match(r"^\s*-\s+\*\*(?:Blocker|High|Critical|Medium):?\*\*:?", line))
                    and any(
                        "flag concrete issues" in lines[prev_i].lower()
                        for prev_i in range(max(0, lineno - 5), lineno - 1)
                    )
                )
                for m_e0 in E0_TOKEN_RE.finditer(line):
                    if any(s0 <= m_e0.start() and m_e0.end() <= s1 for s0, s1 in safe_spans):
                        continue
                    if is_agent_rubric_bullet and re.search(
                        r"\bunverified\s+`?E0`?\s+claim\b",
                        line[max(0, m_e0.start() - 25) : m_e0.end() + 15],
                    ):
                        continue
                    errors.append(f"Unallowed E0 tier reference at {rel}:{lineno}")
                    break
            for m in MD_SRC_REF_RE.finditer(line):
                sid = m.group(1)
                if sid not in by_id:
                    errors.append(f"Dangling source ID {sid} at {rel}:{lineno}")
            if not in_code_block and path.suffix in (".md", ".txt", ".html"):
                cleaned = re.sub(r"`[^`]*`", " ", line)
                if path.suffix == ".html":
                    cleaned = re.sub(r"<(?:code|pre|script|style)\b[^>]*>.*?</(?:code|pre|script|style)>", " ", cleaned, flags=re.IGNORECASE)
                    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
                cleaned = re.sub(r"^\s*\[[^\]]+\]:\s+\S.*$", " ", cleaned)
                cleaned = re.sub(r"!?\[[^\]]*\]\([^)]*\)", " ", cleaned)

                def _strip_valid_range(m_rng: re.Match[str]) -> str:
                    lo, hi = int(m_rng.group(1)), int(m_rng.group(2))
                    if (
                        valid_legacy_refs
                        and 1 <= lo <= hi <= max_legacy_ref
                        and lo in valid_legacy_refs
                        and hi in valid_legacy_refs
                    ):
                        return " "
                    return m_rng.group(0)

                cleaned = re.sub(r"\[(\d+)\]\s*[–—-]\s*\[(\d+)\]", _strip_valid_range, cleaned)
                for m_num in re.finditer(r"(?<![A-Za-z0-9_\\])\[(\d+(?:\s*,\s*\d+)*)\]", cleaned):
                    nums = [int(p.strip()) for p in m_num.group(1).split(",")]
                    if rel == "docs/hyperresearch-antigravity-adaptation.md":
                        bad_nums = [nv for nv in nums if nv not in valid_legacy_refs]
                        if bad_nums:
                            if len(nums) == 1:
                                errors.append(
                                    f"Unregistered numeric bracket citation [{bad_nums[0]}] at {rel}:{lineno} "
                                    "(use registered legacy_ref or SRC-NNN)"
                                )
                            else:
                                errors.append(
                                    f"Unregistered numeric bracket citation [{m_num.group(1)}] "
                                    f"(invalid: {', '.join(f'[{nv}]' for nv in bad_nums)}) at {rel}:{lineno} "
                                    "(use registered legacy_ref or SRC-NNN)"
                                )
                    else:
                        if len(nums) == 1:
                            errors.append(
                                f"Unregistered numeric bracket citation [{nums[0]}] at {rel}:{lineno} "
                                "(use registered SRC-NNN citation)"
                            )
                        else:
                            errors.append(
                                f"Unregistered numeric bracket citation [{m_num.group(1)}] "
                                f"(invalid: {', '.join(f'[{nv}]' for nv in nums)}) at {rel}:{lineno} "
                                "(use registered SRC-NNN citation)"
                            )
            if path.suffix == ".tex":
                for m in LATEX_CITE_RE.finditer(line):
                    for part in m.group(1).split(","):
                        ckey = part.strip()
                        if ckey and ckey not in by_key:
                            errors.append(f"Dangling BibTeX key '{ckey}' at {rel}:{lineno}")

    # 3. Banned headline pattern scan
    banned_sources = [s for s in data["sources"] if s.get("banned_from_headlines")]
    compiled_bans: list[tuple[str, re.Pattern[str]]] = []
    for src in banned_sources:
        for pat in src.get("banned_headline_patterns", []):
            compiled_bans.append((src["id"], re.compile(pat, re.IGNORECASE)))

    for path in _iter_headline_files(workspace):
        rel = path.relative_to(workspace).as_posix()
        lines = path.read_text(encoding="utf-8").splitlines()
        in_limitations_tex = False
        for lineno, line in enumerate(lines, start=1):
            if path.suffix == ".tex" and re.match(r"^\s*\\section\*?\{", line):
                in_limitations_tex = bool(LIMITATION_SECTION_RE.search(line))
            prev_line = lines[lineno - 2] if lineno >= 2 else ""
            if in_limitations_tex or DISCLAIMER_LINE_RE.search(line) or DISCLAIMER_LINE_RE.search(prev_line):
                continue
            for sid, rx in compiled_bans:
                if rx.search(line):
                    msg = f"Headline/unannotated use of banned source {sid} ({rx.pattern}) at {rel}:{lineno}"
                    if strict_headlines:
                        errors.append(msg)
                    else:
                        warnings.append(msg)

    # 4. Paper Citation F1 & P0 coverage
    paper_metrics = compute_paper_citation_metrics(workspace, data)
    if paper_metrics.get("paper_present"):
        for bkey in paper_metrics.get("banned_outside_limitations", []):
            errors.append(f"Banned source key '{bkey}' cited outside Limitations in docs/paper/max_agent_report.tex")
        if paper_metrics.get("missing_p0_keys"):
            msg = f"Paper missing P0 source keys: {', '.join(paper_metrics['missing_p0_keys'])}"
            if strict_headlines:
                errors.append(msg)
            else:
                warnings.append(msg)

    # 5. Optional online URL verification
    url_checks: list[dict[str, Any]] = []
    if check_urls:
        http_urls = sorted({s["url"] for s in data["sources"] if s["url"].startswith(("http://", "https://"))})
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            for url, status, err in pool.map(_check_single_url, http_urls):
                ok_url = status is not None and 200 <= status < 400
                url_checks.append({"url": url, "status": status, "ok": ok_url, "error": err})
                if not ok_url:
                    warnings.append(f"URL check returned status={status} err={err}: {url}")

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "source_count": len(data["sources"]),
        "tier_counts": {
            t: sum(1 for s in data["sources"] if s["evidence_tier"] == t)
            for t in sorted(ALLOWED_TIERS)
        },
        "paper_metrics": paper_metrics,
        "url_checks": url_checks,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render and verify canonical source provenance.")
    parser.add_argument("--workspace", default=".", help="Workspace root directory")
    parser.add_argument("--render", action="store_true", help="Render SOURCES.md, docs/references.bib, CITATION.cff")
    parser.add_argument("--verify", action="store_true", help="Verify registry schema, parity, citations, and headlines")
    parser.add_argument("--strict-headlines", action="store_true", help="Escalate banned headline pattern hits to errors")
    parser.add_argument("--check-urls", action="store_true", help="Verify HTTP reachability of external URLs")
    parser.add_argument("--fail-on-warn", action="store_true", help="Treat warnings as non-zero exit")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    args = parser.parse_args(argv)

    workspace = Path(args.workspace).resolve()
    if not args.render and not args.verify:
        args.verify = True

    if args.render:
        data, load_errors = _load_registry(workspace / "sources" / "registry.json")
        if data is None:
            print("\n".join(load_errors), file=sys.stderr)
            return 1
        schema_errors = validate_registry_schema(data)
        if schema_errors:
            print("\n".join(schema_errors), file=sys.stderr)
            return 1
        rendered = render_all(workspace, data)
        for path, content in rendered.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    result = (
        verify_provenance(
            workspace,
            strict_headlines=args.strict_headlines,
            check_urls=args.check_urls,
        )
        if args.verify
        else {"ok": True, "errors": [], "warnings": []}
    )

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        status = "PROVENANCE_OK" if result["ok"] else "PROVENANCE_FAIL"
        scount = result.get("source_count", 0)
        print(
            f"{status}: sources={scount} errors={len(result.get('errors', []))} "
            f"warnings={len(result.get('warnings', []))}"
        )
        for err in result.get("errors", []):
            print(f"ERROR: {err}", file=sys.stderr)
        for warn in result.get("warnings", []):
            print(f"WARN: {warn}", file=sys.stderr)

    if not result["ok"]:
        return 1
    if args.fail_on_warn and result.get("warnings"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
