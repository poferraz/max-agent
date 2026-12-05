#!/usr/bin/env python3
"""Antigravity (`agy`) context-hygiene, noisy-output, and transcript auditor.

Zero-dependency Python 3.12 CLI adapting Lydia Hallie's token & KV-cache
optimization framework to Google Antigravity (`AGENTS.md`, `GEMINI.md`,
`.agents/rules/*.md`, `.agents/hooks.json`, Skills, `/mcp`, and `transcript.jsonl`).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tomllib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

ALWAYS_ON_SINGLE_LIMIT = 500
ALWAYS_ON_COMBINED_LIMIT = 1000
SKILL_BODY_LIMIT = 5000
SKILL_DESC_COMBINED_LIMIT = 4000
ANTIGRAVITY_FILE_BYTE_CAP = 24000
MCP_HIGH_SERVER_COUNT = 5
ENDLESS_SESSION_TURN_LIMIT = 30
LARGE_TOOL_OUTPUT_CHAR_LIMIT = 4000
LARGE_TOOL_OUTPUT_TOKEN_LIMIT = 1000

SITUATIONAL_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "migrations",
        re.compile(
            r"\b(database\s+migrations?|schema\s+migrations?|migrations?|alembic|prisma\s+migrate|flyway|liquibase)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "release-playbook",
        re.compile(
            r"\b(release\s+(?:playbook|checklist|process|steps|notes)|version\s+bump|cut\s+a\s+release|publishing\s+checklist)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "css-ui-styling",
        re.compile(
            r"\b(css|scss|sass|tailwind|ui\s+styling|styling\s+guide|design\s+tokens|color\s+palette|typography)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "pr-template",
        re.compile(
            r"\b(pr\s+templates?|pull\s+request\s+templates?|pr\s+checklist|pull\s+request\s+checklist)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "database-schema",
        re.compile(
            r"\b(database\s+schemas?|sql\s+schemas?|table\s+schemas?|postgres\s+schemas?|erd)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "deployment",
        re.compile(
            r"\b(deployment|deploy(?:ing)?\s+to\s+(?:prod|production|staging)|kubernetes|k8s|helm\s+chart|terraform)\b",
            re.IGNORECASE,
        ),
    ),
]

SHOUTING_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("IMPORTANT!", re.compile(r"\bIMPORTANT!")),
    ("IMPORTANT:", re.compile(r"\bIMPORTANT:")),
    ("NEVER DO THIS!", re.compile(r"\bNEVER\s+DO\s+THIS!?")),
    ("CRITICAL!", re.compile(r"\bCRITICAL!")),
    ("CRITICAL:", re.compile(r"\bCRITICAL:")),
    ("MUST ALWAYS", re.compile(r"\bMUST\s+ALWAYS\b")),
    ("DO NOT EVER", re.compile(r"\bDO\s+NOT\s+EVER\b")),
    ("STRICTLY FORBIDDEN", re.compile(r"\bSTRICTLY\s+FORBIDDEN\b")),
    ("ALWAYS REMEMBER!", re.compile(r"\bALWAYS\s+REMEMBER!")),
]

CLI_REPLACEABLE_MCPS: dict[str, dict[str, str]] = {
    "github": {
        "cli": "gh",
        "reason": "GitHub MCP injects large multi-tool schemas into every turn; prefer the zero-schema `gh` CLI (or toggle with `/mcp`).",
    },
    "aws": {
        "cli": "aws",
        "reason": "AWS MCPs register wide tool surfaces upfront; prefer the zero-schema `aws` CLI (or toggle with `/mcp`).",
    },
    "gcloud": {
        "cli": "gcloud",
        "reason": "Google Cloud MCPs bloat upfront schema context; prefer the zero-schema `gcloud` CLI (or toggle with `/mcp`).",
    },
    "git": {
        "cli": "git",
        "reason": "Git MCP duplicates standard shell `git` commands with permanent JSON-schema overhead; prefer `git` directly.",
    },
    "filesystem": {
        "cli": "native read_file/edit_file/find_by_name",
        "reason": "Filesystem MCP duplicates Antigravity's built-in file tools and wastes MCP schema tokens; disable via `/mcp`.",
    },
}

TOOL_RESULT_TYPES = {
    "RUN_COMMAND",
    "VIEW_FILE",
    "READ_FILE",
    "WRITE_FILE",
    "EDIT_FILE",
    "LIST_DIRECTORY",
    "GREP_SEARCH",
    "FIND_BY_NAME",
    "SEARCH_WEB",
    "CODE_ACTION",
    "TOOL_RESULT",
    "GENERIC",
}

COMPACTION_RESET_TYPES = {"CHECKPOINT", "COMPACT", "CLEAR", "SESSION_RESET"}


@dataclass
class Finding:
    id: str
    section: str
    severity: str
    file: str
    message: str
    recommendation: str
    metrics: dict[str, Any] = field(default_factory=dict)


def estimate_tokens(text: str) -> int:
    """Estimate token weight using max(chars // 4, int(words * 1.3))."""
    if not text:
        return 0
    words = len(text.split())
    return max(len(text) // 4, int(words * 1.3))


def safe_read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _strip_yaml_quotes(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and (
        (value[0] == '"' and value[-1] == '"') or (value[0] == "'" and value[-1] == "'")
    ):
        return value[1:-1]
    return value


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str, bool]:
    """Parse minimal YAML frontmatter from SKILL.md using Python stdlib only."""
    cleaned = text.lstrip("\ufeff")
    lines = cleaned.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text, False

    end_idx = None
    for idx in range(1, len(lines)):
        stripped = lines[idx].strip()
        if stripped in ("---", "..."):
            end_idx = idx
            break
    if end_idx is None:
        return {}, text, False

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :])
    data: dict[str, Any] = {}

    i = 0
    while i < len(fm_lines):
        raw = fm_lines[i]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        # Skip nested indented blocks belonging to an earlier mapping key
        if raw[0].isspace():
            i += 1
            continue

        if ":" not in raw:
            i += 1
            continue

        key, rest = raw.split(":", 1)
        key = key.strip()
        val = rest.strip()

        # Multiline block scalar (> or |, with optional chomping indicator)
        if val in (">", "|", ">-", "|-", ">+", "|+"):
            block_lines: list[str] = []
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i]
                if nxt.strip() == "":
                    block_lines.append("")
                    i += 1
                    continue
                if nxt[0].isspace():
                    block_lines.append(nxt.strip())
                    i += 1
                else:
                    break
            joiner = " " if val.startswith(">") else "\n"
            data[key] = joiner.join(ln for ln in block_lines if ln != "").strip()
            continue

        # Inline YAML list: [a, b]
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            items = [_strip_yaml_quotes(x) for x in inner.split(",") if x.strip()] if inner else []
            data[key] = items
            i += 1
            continue

        # Empty value followed by indented `- item` list or nested keys
        if val == "":
            items_list: list[str] = []
            j = i + 1
            saw_list = False
            while j < len(fm_lines):
                nxt = fm_lines[j]
                nxt_stripped = nxt.strip()
                if not nxt_stripped or nxt_stripped.startswith("#"):
                    j += 1
                    continue
                if not nxt[0].isspace() and not nxt_stripped.startswith("- "):
                    break
                if nxt_stripped.startswith("- "):
                    saw_list = True
                    items_list.append(_strip_yaml_quotes(nxt_stripped[2:]))
                j += 1
            data[key] = items_list if saw_list else ""
            i = j
            continue

        plain_val = _strip_yaml_quotes(val)
        # Check for indented plain scalar continuation lines
        if val and not (val[0] in ('"', "'") and val[-1] == val[0]):
            cont_parts = [plain_val]
            j = i + 1
            while j < len(fm_lines):
                nxt = fm_lines[j]
                nxt_stripped = nxt.strip()
                if not nxt_stripped or nxt_stripped.startswith("#"):
                    break
                if nxt[0].isspace() and not nxt_stripped.startswith("- "):
                    cont_parts.append(nxt_stripped)
                    j += 1
                else:
                    break
            data[key] = " ".join(cont_parts)
            i = j
        else:
            data[key] = plain_val
            i += 1

    return data, body, True


def _split_sections(text: str) -> list[tuple[int, str, str]]:
    """Split markdown text into (start_line, heading, block_text) chunks."""
    lines = text.splitlines()
    sections: list[tuple[int, str, str]] = []
    current_heading = "(top)"
    current_start = 1
    buf: list[str] = []

    for lineno, line in enumerate(lines, start=1):
        if re.match(r"^\s{0,3}#{1,6}\s+", line):
            if buf:
                sections.append((current_start, current_heading, "\n".join(buf)))
                buf = []
            current_heading = line.strip()
            current_start = lineno
        buf.append(line)

    if buf:
        sections.append((current_start, current_heading, "\n".join(buf)))
    return sections


def run_prompt_audit(workspace: Path, gemini_home: Path) -> dict[str, Any]:
    findings: list[Finding] = []

    # 1. Always-on files
    always_on_specs = [
        ("workspace_agents_md", workspace / "AGENTS.md"),
        ("workspace_gemini_md", workspace / "GEMINI.md"),
        ("global_gemini_md", gemini_home / "GEMINI.md"),
        ("global_config_gemini_md", gemini_home / "config" / "GEMINI.md"),
        ("global_agents_md", gemini_home / "AGENTS.md"),
        ("global_config_agents_md", gemini_home / "config" / "AGENTS.md"),
    ]

    always_on_files: list[dict[str, Any]] = []
    always_on_texts: dict[str, tuple[Path, str]] = {}
    total_always_on_tokens = 0

    for label, path in always_on_specs:
        exists = path.is_file()
        text = safe_read_text(path) if exists else ""
        tokens = estimate_tokens(text) if exists else 0
        byte_len = len(text.encode("utf-8")) if exists else 0
        non_empty = bool(text.strip())
        always_on_files.append(
            {
                "label": label,
                "path": str(path),
                "exists": exists,
                "non_empty": non_empty,
                "chars": len(text),
                "bytes": byte_len,
                "est_tokens": tokens,
            }
        )
        if exists and non_empty:
            total_always_on_tokens += tokens
            always_on_texts[label] = (path, text)
            if tokens > ALWAYS_ON_SINGLE_LIMIT or byte_len > ANTIGRAVITY_FILE_BYTE_CAP:
                findings.append(
                    Finding(
                        id="ALWAYS_ON_FILE_BLOAT",
                        section="prompt-audit",
                        severity="warn",
                        file=str(path),
                        message=(
                            f"Always-on instruction file exceeds {ALWAYS_ON_SINGLE_LIMIT} est. tokens "
                            f"({tokens} est. tokens, {byte_len} bytes; Antigravity truncates files at {ANTIGRAVITY_FILE_BYTE_CAP} bytes)."
                        ),
                        recommendation=(
                            "Prune repo-inferable maps/tech stacks so only invisible facts remain; "
                            "demote task/path rules to `.agents/rules/<topic>.md` (`glob`/`model_decision`) "
                            "or `.agents/skills/`."
                        ),
                        metrics={
                            "est_tokens": tokens,
                            "bytes": byte_len,
                            "threshold": ALWAYS_ON_SINGLE_LIMIT,
                            "byte_cap": ANTIGRAVITY_FILE_BYTE_CAP,
                        },
                    )
                )

    if total_always_on_tokens > ALWAYS_ON_COMBINED_LIMIT:
        findings.append(
            Finding(
                id="ALWAYS_ON_COMBINED_BLOAT",
                section="prompt-audit",
                severity="warn",
                file=str(workspace),
                message=(
                    f"Combined always-on instructions total {total_always_on_tokens} est. tokens "
                    f"(>{ALWAYS_ON_COMBINED_LIMIT} threshold) loaded on Turn 1 and every uncached turn."
                ),
                recommendation=(
                    "Target <500 est. tokens per always-on file and <1,000 combined; shift situational "
                    "instructions into `.agents/rules/*.md` or on-demand `SKILL.md` files."
                ),
                metrics={
                    "total_est_tokens": total_always_on_tokens,
                    "threshold": ALWAYS_ON_COMBINED_LIMIT,
                },
            )
        )

    # 2. Duplicate Global GEMINI.md (and AGENTS.md) Cold-Start Trap
    duplicate_global_info: dict[str, Any] = {"detected": False, "overlap_pct": 0.0}
    if "global_gemini_md" in always_on_texts and "global_config_gemini_md" in always_on_texts:
        g_path, g_text = always_on_texts["global_gemini_md"]
        gc_path, gc_text = always_on_texts["global_config_gemini_md"]
        lines_a = [ln.strip() for ln in g_text.splitlines() if ln.strip()]
        lines_b = [ln.strip() for ln in gc_text.splitlines() if ln.strip()]
        set_a, set_b = set(lines_a), set(lines_b)
        union_count = len(set_a | set_b)
        overlap_pct = round((len(set_a & set_b) / union_count) * 100.0, 1) if union_count else 0.0
        g_tokens = estimate_tokens(g_text)
        gc_tokens = estimate_tokens(gc_text)
        duplicate_global_info = {
            "detected": True,
            "overlap_pct": overlap_pct,
            "global_gemini_path": str(g_path),
            "global_config_gemini_path": str(gc_path),
            "combined_global_tokens": g_tokens + gc_tokens,
        }
        findings.append(
            Finding(
                id="DUPLICATE_GLOBAL_GEMINI_MD",
                section="prompt-audit",
                severity="warn",
                file=str(g_path),
                message=(
                    f"Duplicate global GEMINI.md cold-start trap: both `{g_path}` ({g_tokens} tokens) "
                    f"and `{gc_path}` ({gc_tokens} tokens) exist and are non-empty "
                    f"({overlap_pct}% line overlap). Antigravity can inject both on Turn 1 and on every "
                    f"0%-cache model swap."
                ),
                recommendation=(
                    f"Consolidate global preferences into `{gc_path}` (shared across App, CLI, and IDE) "
                    f"and remove `{g_path}`."
                ),
                metrics=duplicate_global_info,
            )
        )

    if "global_agents_md" in always_on_texts and "global_config_agents_md" in always_on_texts:
        ga_path, ga_text = always_on_texts["global_agents_md"]
        gca_path, gca_text = always_on_texts["global_config_agents_md"]
        lines_a = [ln.strip() for ln in ga_text.splitlines() if ln.strip()]
        lines_b = [ln.strip() for ln in gca_text.splitlines() if ln.strip()]
        set_a, set_b = set(lines_a), set(lines_b)
        union_count = len(set_a | set_b)
        overlap_pct = round((len(set_a & set_b) / union_count) * 100.0, 1) if union_count else 0.0
        findings.append(
            Finding(
                id="DUPLICATE_GLOBAL_AGENTS_MD",
                section="prompt-audit",
                severity="warn",
                file=str(ga_path),
                message=(
                    f"Duplicate global AGENTS.md cold-start trap: both `{ga_path}` and `{gca_path}` "
                    f"exist and are non-empty ({overlap_pct}% line overlap)."
                ),
                recommendation=f"Consolidate global AGENTS.md into `{gca_path}` and remove `{ga_path}`.",
                metrics={"overlap_pct": overlap_pct, "global_agents_path": str(ga_path), "global_config_agents_path": str(gca_path)},
            )
        )

    # Check .agents/rules/*.md for 24 KB cap or bloated always_on rules
    for rules_dir in [workspace / ".agents" / "rules", gemini_home / "config" / "rules"]:
        if not rules_dir.is_dir():
            continue
        for rule_md in sorted(rules_dir.glob("*.md")):
            r_text = safe_read_text(rule_md)
            r_bytes = len(r_text.encode("utf-8"))
            r_tokens = estimate_tokens(r_text)
            fm, _body, _has_fm = parse_frontmatter(r_text)
            trigger = str(fm.get("trigger", "")).strip().lower()
            if r_bytes > ANTIGRAVITY_FILE_BYTE_CAP:
                findings.append(
                    Finding(
                        id="RULE_FILE_BYTE_CAP_EXCEEDED",
                        section="prompt-audit",
                        severity="warn",
                        file=str(rule_md),
                        message=(
                            f"Rule `{rule_md.name}` is {r_bytes} bytes (>{ANTIGRAVITY_FILE_BYTE_CAP}-byte "
                            "Antigravity per-file ceiling); excess content is truncated."
                        ),
                        recommendation="Split large `.agents/rules/*.md` into focused topic files or on-demand Skills.",
                        metrics={"bytes": r_bytes, "est_tokens": r_tokens, "byte_cap": ANTIGRAVITY_FILE_BYTE_CAP},
                    )
                )
            elif trigger == "always_on" and r_tokens > ALWAYS_ON_SINGLE_LIMIT:
                findings.append(
                    Finding(
                        id="ALWAYS_ON_FILE_BLOAT",
                        section="prompt-audit",
                        severity="warn",
                        file=str(rule_md),
                        message=(
                            f"Rule `{rule_md.name}` uses `trigger: always_on` at {r_tokens} est. tokens "
                            f"(>{ALWAYS_ON_SINGLE_LIMIT} threshold)."
                        ),
                        recommendation="Change rule `trigger` to `glob` or `model_decision` or prune below 500 tokens.",
                        metrics={"est_tokens": r_tokens, "trigger": trigger},
                    )
                )

    # 3. Situational Bloat & Aggressive Legacy Directives
    seen_always_on_paths: set[Path] = set()
    for _label, (path, text) in always_on_texts.items():
        resolved = path.resolve()
        if resolved in seen_always_on_paths:
            continue
        seen_always_on_paths.add(resolved)

        situational_hits: list[dict[str, Any]] = []
        shouting_hits: list[dict[str, Any]] = []

        for start_line, heading, block in _split_sections(text):
            matched_topics: list[str] = []
            for topic, pattern in SITUATIONAL_PATTERNS:
                if pattern.search(block):
                    matched_topics.append(topic)
            if matched_topics:
                situational_hits.append(
                    {
                        "line": start_line,
                        "heading": heading,
                        "topics": matched_topics,
                    }
                )

            for offset, ln in enumerate(block.splitlines()):
                for tag, s_pat in SHOUTING_PATTERNS:
                    if s_pat.search(ln):
                        shouting_hits.append(
                            {
                                "line": start_line + offset,
                                "directive": tag,
                                "snippet": ln.strip()[:120],
                            }
                        )

        if situational_hits:
            topics = sorted({t for h in situational_hits for t in h["topics"]})
            findings.append(
                Finding(
                    id="SITUATIONAL_RULE_BLOAT",
                    section="prompt-audit",
                    severity="warn",
                    file=str(path),
                    message=(
                        f"Situational workflow guidance detected in always-on file `{path.name}` "
                        f"(topics: {', '.join(topics)})."
                    ),
                    recommendation=(
                        f"Demote situational sections to `.agents/rules/<topic>.md` with `glob` or "
                        f"`model_decision` frontmatter, or to `.agents/skills/<topic>/SKILL.md`."
                    ),
                    metrics={"topics": topics, "sections": situational_hits},
                )
            )

        if shouting_hits:
            directives = sorted({h["directive"] for h in shouting_hits})
            findings.append(
                Finding(
                    id="AGGRESSIVE_LEGACY_DIRECTIVES",
                    section="prompt-audit",
                    severity="warn",
                    file=str(path),
                    message=(
                        f"Aggressive legacy shouting directives found in `{path.name}` "
                        f"({', '.join(directives)})."
                    ),
                    recommendation=(
                        "Strip shouting legacy emphasis (`IMPORTANT!`, `NEVER DO THIS!`, `CRITICAL!`, "
                        "`MUST ALWAYS`); replace critical invariants with deterministic `.agents/hooks.json` "
                        "gates or scoped `.agents/rules/*.md`."
                    ),
                    metrics={"directives": directives, "occurrences": shouting_hits},
                )
            )

    # 4. Skills Health
    skill_globs = [
        workspace / ".agents" / "skills",
        workspace / "skills",
        gemini_home / "skills",
        gemini_home / "config" / "skills",
    ]
    scanned_skill_paths: set[Path] = set()
    skills_report: list[dict[str, Any]] = []
    total_description_tokens = 0

    for root in skill_globs:
        if not root.is_dir():
            continue
        for skill_md in sorted(root.glob("*/SKILL.md")):
            resolved = skill_md.resolve()
            if resolved in scanned_skill_paths:
                continue
            scanned_skill_paths.add(resolved)

            raw = safe_read_text(skill_md)
            est_tokens = estimate_tokens(raw)
            byte_len = len(raw.encode("utf-8"))
            fm, _body, has_fm = parse_frontmatter(raw)
            skill_name = str(fm.get("name") or skill_md.parent.name)
            description = str(fm.get("description") or "")
            desc_tokens = estimate_tokens(description)
            total_description_tokens += desc_tokens

            raw_file_names = fm.get("file_names")
            file_names: list[str] = []
            if isinstance(raw_file_names, list):
                file_names = [str(x) for x in raw_file_names if str(x).strip()]
            elif isinstance(raw_file_names, str) and raw_file_names.strip():
                file_names = [raw_file_names.strip()]

            missing_files: list[str] = []
            skill_dir_resolved = skill_md.parent.resolve()
            for rel in file_names:
                candidate = (skill_md.parent / rel).resolve()
                try:
                    candidate.relative_to(skill_dir_resolved)
                    in_skill_dir = True
                except ValueError:
                    in_skill_dir = False
                if not in_skill_dir or not candidate.exists():
                    missing_files.append(rel)

            skills_report.append(
                {
                    "name": skill_name,
                    "path": str(skill_md),
                    "has_frontmatter": has_fm,
                    "est_tokens": est_tokens,
                    "bytes": byte_len,
                    "description_tokens": desc_tokens,
                    "file_names_count": len(file_names),
                    "missing_file_names": missing_files,
                }
            )

            if est_tokens > SKILL_BODY_LIMIT or byte_len > ANTIGRAVITY_FILE_BYTE_CAP:
                findings.append(
                    Finding(
                        id="SKILL_TRUNCATION_RISK",
                        section="prompt-audit",
                        severity="warn",
                        file=str(skill_md),
                        message=(
                            f"Skill `{skill_name}` is {est_tokens} est. tokens ({byte_len} bytes; "
                            f">{SKILL_BODY_LIMIT} tokens or >{ANTIGRAVITY_FILE_BYTE_CAP} bytes ceiling); "
                            "risks bottom-truncation when loaded by Antigravity."
                        ),
                        recommendation=(
                            "Keep SKILL.md under ~5,000 est. tokens / 24 KB (ideally <2,800 tokens), front-load "
                            "critical workflows/CLI flags in the first 120 lines, and move deep tables into `references/*.md`."
                        ),
                        metrics={
                            "est_tokens": est_tokens,
                            "bytes": byte_len,
                            "threshold": SKILL_BODY_LIMIT,
                            "byte_cap": ANTIGRAVITY_FILE_BYTE_CAP,
                        },
                    )
                )

            if missing_files:
                findings.append(
                    Finding(
                        id="SKILL_MISSING_RESOURCE",
                        section="prompt-audit",
                        severity="error",
                        file=str(skill_md),
                        message=(
                            f"Skill `{skill_name}` declares missing `file_names` resource(s): "
                            f"{', '.join(missing_files)}."
                        ),
                        recommendation=(
                            "Create the missing files relative to the skill directory or update `file_names` "
                            "in YAML frontmatter so `get_skill_resources` never fails."
                        ),
                        metrics={"missing_file_names": missing_files},
                    )
                )

    if total_description_tokens > SKILL_DESC_COMBINED_LIMIT:
        findings.append(
            Finding(
                id="SKILL_DESCRIPTIONS_BUDGET_EXCEEDED",
                section="prompt-audit",
                severity="warn",
                file=str(workspace),
                message=(
                    f"Combined skill frontmatter descriptions total {total_description_tokens} est. tokens "
                    f"(>{SKILL_DESC_COMBINED_LIMIT} threshold across {len(skills_report)} skills)."
                ),
                recommendation=(
                    "Tighten skill `description` frontmatter to concise trigger phrases (<80 tokens each) "
                    "and remove unused global skills to shrink always-loaded catalog overhead."
                ),
                metrics={
                    "total_description_tokens": total_description_tokens,
                    "threshold": SKILL_DESC_COMBINED_LIMIT,
                    "skills_count": len(skills_report),
                },
            )
        )

    # 5. MCP Schema Weight
    mcp_candidate_files = [
        workspace / ".agents" / "settings.json",
        workspace / ".agents" / "mcp_config.json",
        gemini_home / "settings.json",
        gemini_home / "mcp_config.json",
        gemini_home / "config" / "settings.json",
        gemini_home / "config" / "mcp_config.json",
    ]
    seen_mcp_files: set[Path] = set()
    mcp_configs_scanned: list[dict[str, Any]] = []
    total_active_mcps = 0
    cli_replaceable_hits: list[dict[str, Any]] = []

    for cfg_path in mcp_candidate_files:
        if not cfg_path.is_file():
            continue
        resolved = cfg_path.resolve()
        if resolved in seen_mcp_files:
            continue
        seen_mcp_files.add(resolved)

        try:
            payload = json.loads(safe_read_text(cfg_path))
        except json.JSONDecodeError as exc:
            findings.append(
                Finding(
                    id="MCP_CONFIG_INVALID_JSON",
                    section="prompt-audit",
                    severity="warn",
                    file=str(cfg_path),
                    message=f"Unable to parse `{cfg_path.name}` as JSON: {exc}.",
                    recommendation="Fix invalid JSON syntax so Antigravity loads MCP/settings reliably.",
                    metrics={"error": str(exc)},
                )
            )
            continue

        if not isinstance(payload, dict):
            continue

        servers = payload.get("mcpServers")
        if not isinstance(servers, dict):
            mcp_block = payload.get("mcp")
            if isinstance(mcp_block, dict) and isinstance(mcp_block.get("servers"), dict):
                servers = mcp_block["servers"]
            else:
                servers = {}

        active_in_file: list[str] = []
        eager_in_file: list[str] = []
        for srv_name, srv_cfg in servers.items():
            if isinstance(srv_cfg, dict):
                if srv_cfg.get("disabled") is True or srv_cfg.get("enabled") is False:
                    continue
                if srv_cfg.get("eager") is True:
                    eager_in_file.append(srv_name)
                blob = " ".join(
                    [
                        srv_name,
                        str(srv_cfg.get("command", "")),
                        " ".join(str(a) for a in (srv_cfg.get("args") or []))
                        if isinstance(srv_cfg.get("args"), list)
                        else str(srv_cfg.get("args", "")),
                        str(srv_cfg.get("serverUrl", "")),
                        str(srv_cfg.get("url", "")),
                    ]
                ).lower()
            else:
                blob = srv_name.lower()

            active_in_file.append(srv_name)
            total_active_mcps += 1

            for keyword, meta in CLI_REPLACEABLE_MCPS.items():
                if re.search(rf"(?:^|[^a-z0-9]){re.escape(keyword)}(?:[^a-z0-9]|$)", blob):
                    cli_replaceable_hits.append(
                        {
                            "file": str(cfg_path),
                            "server": srv_name,
                            "category": keyword,
                            "cli_alternative": meta["cli"],
                            "eager": srv_name in eager_in_file,
                        }
                    )
                    findings.append(
                        Finding(
                            id="MCP_CLI_REPLACEABLE",
                            section="prompt-audit",
                            severity="warn",
                            file=str(cfg_path),
                            message=(
                                f"MCP server `{srv_name}` ({keyword}) adds persistent tool-schema context. "
                                f"{meta['reason']}"
                            ),
                            recommendation=(
                                f"Replace `{srv_name}` with `{meta['cli']}` or disable it when idle via `/mcp` "
                                "(avoid `\"eager\": true` unless strictly needed)."
                            ),
                            metrics={
                                "server": srv_name,
                                "category": keyword,
                                "cli_alternative": meta["cli"],
                                "eager": srv_name in eager_in_file,
                            },
                        )
                    )
                    break

        mcp_configs_scanned.append(
            {
                "path": str(cfg_path),
                "active_servers": active_in_file,
                "eager_servers": eager_in_file,
                "total_entries": len(servers),
            }
        )

    if total_active_mcps > MCP_HIGH_SERVER_COUNT:
        findings.append(
            Finding(
                id="MCP_SERVER_COUNT_HIGH",
                section="prompt-audit",
                severity="warn",
                file=str(workspace),
                message=(
                    f"{total_active_mcps} active MCP servers configured (>{MCP_HIGH_SERVER_COUNT}); "
                    "upfront tool schemas and discovery descriptions bloat Turn 1 prefix."
                ),
                recommendation=(
                    "Run `/mcp` in Antigravity CLI/App to inspect live schema footprint and toggle off "
                    "unused MCPs, swapping CLI-capable tools (`gh`, `aws`, `gcloud`, `git`) to shell CLIs."
                ),
                metrics={"active_mcp_servers": total_active_mcps, "threshold": MCP_HIGH_SERVER_COUNT},
            )
        )

    return {
        "always_on": {
            "files": always_on_files,
            "combined_est_tokens": total_always_on_tokens,
            "duplicate_global_gemini": duplicate_global_info,
        },
        "skills": {
            "count": len(skills_report),
            "total_description_est_tokens": total_description_tokens,
            "items": skills_report,
        },
        "mcp": {
            "configs": mcp_configs_scanned,
            "active_servers_count": total_active_mcps,
            "cli_replaceable": cli_replaceable_hits,
        },
        "findings": [asdict(f) for f in findings],
    }


def _check_noisy_command_line(text: str) -> list[dict[str, str]]:
    """Return noisy test-command matches with quiet replacements for a single command line."""
    issues: list[dict[str, str]] = []

    # 1. vitest without --reporter=dot (or --reporter dot / --reporter=basic / --silent)
    if re.search(r"\bvitest\b", text):
        if not re.search(r"--reporter(?:=|\s+)(?:dot|basic)\b|--silent\b", text):
            issues.append(
                {
                    "tool": "vitest",
                    "command": text.strip(),
                    "replacement": "vitest run --reporter=dot",
                    "reason": (
                        "`vitest` without `--reporter=dot` prints verbose per-file/per-test output "
                        "under the spill-to-disk threshold into every subsequent turn's prefix."
                    ),
                }
            )

    # 2. jest without --silent / --reporters
    if re.search(r"\bjest\b", text):
        if not re.search(r"--silent\b|--reporters(?:=|\s+)", text):
            issues.append(
                {
                    "tool": "jest",
                    "command": text.strip(),
                    "replacement": "jest --silent",
                    "reason": (
                        "`jest` without `--silent` or quiet `--reporters` injects verbose passing "
                        "suites and console logs into the cached prefix."
                    ),
                }
            )

    # 3. pytest without -q/--quiet/--tb=short/--tb=line (or explicitly with -v/-vv)
    if re.search(r"(?:\bpytest\b|python3?\s+-m\s+pytest\b)", text):
        has_quiet = bool(re.search(r"(?:^|\s)(?:-q|--quiet)(?:\s|$)", text))
        has_tb_short = bool(re.search(r"--tb=(?:short|line|no)\b", text))
        has_verbose = bool(re.search(r"(?:^|\s)(?:-v{1,3}|--verbose)(?:\s|$)", text))
        if has_verbose or not (has_quiet or has_tb_short):
            issues.append(
                {
                    "tool": "pytest",
                    "command": text.strip(),
                    "replacement": "pytest -q --tb=short",
                    "reason": (
                        "Unquiet `pytest` dumps passing progress/headers and full tracebacks under "
                        "the spill-to-disk threshold; pass `-q --tb=short`."
                    ),
                }
            )

    # 4. go test with -v
    if re.search(r"\bgo\s+test\b", text) and re.search(r"(?:^|\s)-v(?:\s|$)", text):
        issues.append(
            {
                "tool": "go test",
                "command": text.strip(),
                "replacement": re.sub(r"\s+-v(?=\s|$)", "", text.strip()),
                "reason": (
                    "`go test -v` streams every passing subtest line into context; omit `-v` so "
                    "`go test` prints only package summary lines unless a test fails."
                ),
            }
        )

    # 5. cargo test without -q / --quiet
    if re.search(r"\bcargo\s+test\b", text):
        if not re.search(r"(?:^|\s)(?:-q|--quiet)(?:\s|$)", text):
            issues.append(
                {
                    "tool": "cargo test",
                    "command": text.strip(),
                    "replacement": "cargo test -q",
                    "reason": (
                        "`cargo test` without `-q` prints `test ... ok` lines for every passing test; "
                        "use `cargo test -q`."
                    ),
                }
            )

    return issues


def _extract_hook_commands(obj: Any, prefix: str = "") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(obj, dict):
        if isinstance(obj.get("command"), str):
            found.append((prefix or "command", obj["command"]))
        for k, v in obj.items():
            child_prefix = f"{prefix}.{k}" if prefix else str(k)
            found.extend(_extract_hook_commands(v, child_prefix))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            found.extend(_extract_hook_commands(item, f"{prefix}[{idx}]"))
    return found


def run_output_audit(workspace: Path) -> dict[str, Any]:
    findings: list[Finding] = []
    files_checked: list[str] = []

    target_files = [
        workspace / "package.json",
        workspace / "pyproject.toml",
        workspace / "pytest.ini",
        workspace / "Makefile",
        workspace / "Cargo.toml",
        workspace / "AGENTS.md",
        workspace / "GEMINI.md",
        workspace / ".agents" / "hooks.json",
    ]

    for path in target_files:
        if not path.is_file():
            continue
        files_checked.append(str(path))
        rel_name = path.relative_to(workspace).as_posix()
        raw = safe_read_text(path)

        if rel_name == "package.json":
            try:
                pkg = json.loads(raw)
            except json.JSONDecodeError:
                pkg = None
            if isinstance(pkg, dict) and isinstance(pkg.get("scripts"), dict):
                for script_name, script_cmd in pkg["scripts"].items():
                    if not isinstance(script_cmd, str):
                        continue
                    for hit in _check_noisy_command_line(script_cmd):
                        findings.append(
                            Finding(
                                id="NOISY_COMMAND_OUTPUT",
                                section="output-audit",
                                severity="warn",
                                file=str(path),
                                message=(
                                    f"Noisy `{hit['tool']}` command in `package.json` script "
                                    f"`{script_name}`: `{hit['command']}`. {hit['reason']}"
                                ),
                                recommendation=f"Update `scripts.{script_name}` to use `{hit['replacement']}`.",
                                metrics={"location": f"scripts.{script_name}", **hit},
                            )
                        )
                continue

        if rel_name == "pyproject.toml":
            try:
                toml_data = tomllib.loads(raw)
            except tomllib.TOMLDecodeError:
                toml_data = None
            if isinstance(toml_data, dict):
                tool_cfg = toml_data.get("tool")
                if isinstance(tool_cfg, dict):
                    pytest_opts = None
                    if isinstance(tool_cfg.get("pytest"), dict) and isinstance(
                        tool_cfg["pytest"].get("ini_options"), dict
                    ):
                        pytest_opts = tool_cfg["pytest"]["ini_options"]
                    if pytest_opts is not None:
                        addopts_val = pytest_opts.get("addopts", "")
                        if isinstance(addopts_val, list):
                            addopts_str = " ".join(str(x) for x in addopts_val)
                        else:
                            addopts_str = str(addopts_val)
                        has_q = bool(re.search(r"(?:^|\s)(?:-q|--quiet)(?:\s|$)", addopts_str))
                        has_tb = bool(re.search(r"--tb=(?:short|line|no)\b", addopts_str))
                        has_v = bool(re.search(r"(?:^|\s)(?:-v{1,3}|--verbose)(?:\s|$)", addopts_str))
                        if has_v or not (has_q or has_tb):
                            findings.append(
                                Finding(
                                    id="NOISY_COMMAND_OUTPUT",
                                    section="output-audit",
                                    severity="warn",
                                    file=str(path),
                                    message=(
                                        "`[tool.pytest.ini_options]` in `pyproject.toml` lacks quiet "
                                        f"`addopts` (`{addopts_str or '<empty>'}`)."
                                    ),
                                    recommendation='Set `addopts = "-q --tb=short"` under `[tool.pytest.ini_options]`.',
                                    metrics={
                                        "tool": "pytest",
                                        "location": "tool.pytest.ini_options.addopts",
                                        "command": f"addopts = {addopts_str!r}",
                                        "replacement": 'addopts = "-q --tb=short"',
                                    },
                                )
                            )
                    # Check any string command entries inside [tool.*]
                    def _scan_toml_values(node: Any, key_path: str) -> None:
                        if isinstance(node, dict):
                            for k, v in node.items():
                                if key_path == "tool.pytest.ini_options" and k == "addopts":
                                    continue
                                _scan_toml_values(v, f"{key_path}.{k}" if key_path else str(k))
                        elif isinstance(node, list):
                            for idx, item in enumerate(node):
                                _scan_toml_values(item, f"{key_path}[{idx}]")
                        elif isinstance(node, str):
                            for hit in _check_noisy_command_line(node):
                                findings.append(
                                    Finding(
                                        id="NOISY_COMMAND_OUTPUT",
                                        section="output-audit",
                                        severity="warn",
                                        file=str(path),
                                        message=(
                                            f"Noisy `{hit['tool']}` command in `pyproject.toml` ({key_path}): "
                                            f"`{hit['command']}`. {hit['reason']}"
                                        ),
                                        recommendation=f"Replace with `{hit['replacement']}`.",
                                        metrics={"location": key_path, **hit},
                                    )
                                )

                    _scan_toml_values(tool_cfg, "tool")
                continue

        if rel_name == "pytest.ini":
            has_pytest_section = False
            saw_addopts = False
            for lineno, ln in enumerate(raw.splitlines(), start=1):
                stripped = ln.strip()
                if not stripped or stripped.startswith(("#", ";")):
                    continue
                if stripped.lower() == "[pytest]":
                    has_pytest_section = True
                    continue
                if stripped.startswith("["):
                    has_pytest_section = False
                    continue
                if has_pytest_section and re.match(r"^addopts\s*=", stripped, re.IGNORECASE):
                    saw_addopts = True
                    val = stripped.split("=", 1)[1].strip()
                    has_q = bool(re.search(r"(?:^|\s)(?:-q|--quiet)(?:\s|$)", val))
                    has_tb = bool(re.search(r"--tb=(?:short|line|no)\b", val))
                    has_v = bool(re.search(r"(?:^|\s)(?:-v{1,3}|--verbose)(?:\s|$)", val))
                    if has_v or not (has_q or has_tb):
                        findings.append(
                            Finding(
                                id="NOISY_COMMAND_OUTPUT",
                                section="output-audit",
                                severity="warn",
                                file=str(path),
                                message=(
                                    f"Noisy `pytest.ini` `addopts` on line {lineno}: `{val}`. "
                                    "Unquiet pytest output bloats subsequent turns."
                                ),
                                recommendation="Set `addopts = -q --tb=short` in `pytest.ini`.",
                                metrics={
                                    "tool": "pytest",
                                    "line": lineno,
                                    "command": stripped,
                                    "replacement": "addopts = -q --tb=short",
                                },
                            )
                        )
            if "[pytest]" in raw.lower() and not saw_addopts:
                findings.append(
                    Finding(
                        id="NOISY_COMMAND_OUTPUT",
                        section="output-audit",
                        severity="warn",
                        file=str(path),
                        message="`pytest.ini` defines `[pytest]` without quiet `addopts`.",
                        recommendation="Add `addopts = -q --tb=short` under `[pytest]`.",
                        metrics={
                            "tool": "pytest",
                            "command": "[pytest] (no addopts)",
                            "replacement": "addopts = -q --tb=short",
                        },
                    )
                )
            continue

        if rel_name == ".agents/hooks.json":
            try:
                hooks_obj = json.loads(raw)
            except json.JSONDecodeError:
                hooks_obj = None
            if hooks_obj is not None:
                for loc, cmd in _extract_hook_commands(hooks_obj):
                    for hit in _check_noisy_command_line(cmd):
                        findings.append(
                            Finding(
                                id="NOISY_COMMAND_OUTPUT",
                                section="output-audit",
                                severity="warn",
                                file=str(path),
                                message=(
                                    f"Noisy `{hit['tool']}` command in `.agents/hooks.json` ({loc}): "
                                    f"`{hit['command']}`. {hit['reason']}"
                                ),
                                recommendation=f"Replace command in hook `{loc}` with `{hit['replacement']}`.",
                                metrics={"location": loc, **hit},
                            )
                        )
                continue

        # Line-by-line scan for Makefile, Cargo.toml, AGENTS.md, GEMINI.md (and malformed JSON fallbacks)
        for lineno, ln in enumerate(raw.splitlines(), start=1):
            stripped = ln.strip()
            if not stripped or stripped.startswith("#"):
                continue
            for hit in _check_noisy_command_line(stripped):
                findings.append(
                    Finding(
                        id="NOISY_COMMAND_OUTPUT",
                        section="output-audit",
                        severity="warn",
                        file=str(path),
                        message=(
                            f"Noisy `{hit['tool']}` command in `{rel_name}` line {lineno}: "
                            f"`{hit['command']}`. {hit['reason']}"
                        ),
                        recommendation=f"Replace with `{hit['replacement']}`.",
                        metrics={"line": lineno, **hit},
                    )
                )

    return {
        "files_checked": files_checked,
        "noisy_commands_count": len(findings),
        "findings": [asdict(f) for f in findings],
    }


def _extract_model_and_effort(record: dict[str, Any]) -> tuple[str | None, str | None]:
    model = None
    effort = None
    for key in ("model", "modelName", "model_name"):
        val = record.get(key)
        if isinstance(val, str) and val.strip():
            model = val.strip()
            break
    for key in ("effort", "thinking_effort", "thinkingEffort", "thinkingLevel"):
        val = record.get(key)
        if isinstance(val, str) and val.strip():
            effort = val.strip()
            break

    rec_type = str(record.get("type", "")).upper()
    content = record.get("content")
    if isinstance(content, str) and (rec_type == "USER_SETTINGS_CHANGE" or "USER_SETTINGS_CHANGE" in content):
        m_match = re.search(r"Model\s+Selection\s*[:=]\s*([^\n<]+)", content, re.IGNORECASE)
        if m_match:
            model = m_match.group(1).strip()
        e_match = re.search(r"(?:Thinking\s+)?Effort\s*[:=]\s*([^\n<]+)", content, re.IGNORECASE)
        if e_match:
            effort = e_match.group(1).strip()
    return model, effort


def _count_subagent_calls(record: dict[str, Any]) -> int:
    count = 0
    for list_key in ("tool_calls", "toolCalls"):
        tool_calls = record.get(list_key)
        if isinstance(tool_calls, list):
            for tc in tool_calls:
                if isinstance(tc, dict) and (tc.get("name") == "invoke_subagent" or tc.get("tool") == "invoke_subagent"):
                    count += 1
    tc_single = record.get("toolCall")
    if isinstance(tc_single, dict) and tc_single.get("name") == "invoke_subagent":
        count += 1
    if record.get("tool") == "invoke_subagent" or record.get("tool_name") == "invoke_subagent":
        count += 1
    if str(record.get("type", "")).upper() == "INVOKE_SUBAGENT":
        count += 1
    return count


def _extract_tool_output_info(record: dict[str, Any]) -> tuple[bool, str, str]:
    """Return (is_tool_output, tool_name, output_text)."""
    rec_type = str(record.get("type", "")).upper()
    role = str(record.get("role", "")).lower()
    tool_name = str(
        record.get("tool_name")
        or record.get("tool")
        or (record.get("toolCall") or {}).get("name")
        or rec_type
        or "tool"
    )

    if tool_name == "invoke_subagent" or rec_type == "INVOKE_SUBAGENT":
        return False, tool_name, ""

    # Explicit tool output keys take precedence
    for key in ("tool_output", "output", "result"):
        val = record.get(key)
        if isinstance(val, str) and val:
            return True, tool_name, val

    # Real Antigravity step record for tool outputs
    if rec_type in TOOL_RESULT_TYPES or role == "tool":
        content = record.get("content")
        if isinstance(content, str):
            return True, tool_name, content

    # Truncated tool fields logged by Antigravity
    if isinstance(record.get("truncated_fields"), list) and record["truncated_fields"]:
        if rec_type not in ("USER_INPUT", "PLANNER_RESPONSE"):
            content = record.get("content")
            return True, tool_name, content if isinstance(content, str) else ""

    return False, tool_name, ""


def _load_full_content_map(transcript_path: Path) -> dict[int, str]:
    """Read sibling transcript_full.jsonl if available to recover untruncated outputs."""
    full_path = transcript_path.with_name("transcript_full.jsonl")
    if not full_path.is_file():
        return {}
    mapping: dict[int, str] = {}
    for line in safe_read_text(full_path).splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(rec, dict) and "step_index" in rec and isinstance(rec.get("content"), str):
            try:
                mapping[int(rec["step_index"])] = rec["content"]
            except (TypeError, ValueError):
                pass
    return mapping


def _infer_session_id(transcript_path: Path, records: list[dict[str, Any]]) -> str:
    for rec in records:
        cid = rec.get("conversationId") or rec.get("session_id")
        if isinstance(cid, str) and cid.strip():
            return cid.strip()
    parts = transcript_path.parts
    if ".system_generated" in parts:
        idx = parts.index(".system_generated")
        if idx > 0:
            return parts[idx - 1]
    return transcript_path.parent.name


def run_session_autopsy(
    transcripts_dir: Path,
    extra_transcript_dirs: list[Path] | None = None,
) -> dict[str, Any]:
    findings: list[Finding] = []
    candidate_dirs = [transcripts_dir, *(extra_transcript_dirs or [])]
    existing_dirs = [d for d in candidate_dirs if d.exists() and d.is_dir()]
    if not existing_dirs:
        return {
            "transcripts_dir": str(transcripts_dir),
            "scanned_roots": [],
            "dir_exists": False,
            "sessions_scanned": 0,
            "sessions": [],
            "findings": [],
        }

    seen_transcripts: set[Path] = set()
    transcript_files: list[Path] = []
    for root_dir in existing_dirs:
        for t_path in sorted(root_dir.rglob("transcript.jsonl")):
            resolved = t_path.resolve()
            if resolved not in seen_transcripts:
                seen_transcripts.add(resolved)
                transcript_files.append(t_path)
    sessions: list[dict[str, Any]] = []

    for t_path in transcript_files:
        raw_lines = safe_read_text(t_path).splitlines()
        parsed_records: list[tuple[int, dict[str, Any]]] = []
        malformed_lines = 0

        for raw_ln in raw_lines:
            stripped = raw_ln.strip()
            if not stripped:
                continue
            try:
                rec = json.loads(stripped)
            except json.JSONDecodeError:
                malformed_lines += 1
                continue
            if isinstance(rec, dict):
                parsed_records.append((len(stripped.encode("utf-8")), rec))

        if not parsed_records:
            continue

        full_map = _load_full_content_map(t_path)
        session_id = _infer_session_id(t_path, [r for _, r in parsed_records])

        user_turns = 0
        model_turns = 0
        explicit_turns: set[int] = set()
        compaction_resets = 0
        subagent_calls = 0
        cumulative_bytes = 0
        cumulative_est_tokens = 0
        peak_step_tokens = 0
        trajectory_samples: list[dict[str, int]] = []
        large_tool_outputs: list[dict[str, Any]] = []
        models_observed: list[str] = []
        efforts_observed: list[str] = []
        model_or_effort_swaps = 0
        last_model: str | None = None
        last_effort: str | None = None
        logged_input_tokens = 0
        logged_output_tokens = 0
        logged_cache_read_tokens = 0

        for idx, (line_bytes, rec) in enumerate(parsed_records):
            step_idx = rec.get("step_index", idx)
            rec_type = str(rec.get("type", "")).upper()
            role = str(rec.get("role", "")).lower()
            source = str(rec.get("source", "")).upper()

            if rec_type == "USER_INPUT" or role == "user" or source == "USER_EXPLICIT":
                user_turns += 1
            if rec_type == "PLANNER_RESPONSE" or role == "assistant" or source == "MODEL":
                model_turns += 1
            if "turn" in rec:
                try:
                    explicit_turns.add(int(rec["turn"]))
                except (TypeError, ValueError):
                    pass

            for tok_val, target in (
                (rec.get("input_tokens"), "in"),
                (rec.get("output_tokens"), "out"),
                (rec.get("cache_read_tokens"), "cache"),
            ):
                if isinstance(tok_val, int) and tok_val >= 0:
                    if target == "in":
                        logged_input_tokens += tok_val
                    elif target == "out":
                        logged_output_tokens += tok_val
                    else:
                        logged_cache_read_tokens += tok_val

            if rec_type in COMPACTION_RESET_TYPES or str(rec.get("event", "")).lower() in ("compact", "clear"):
                compaction_resets += 1

            subagent_calls += _count_subagent_calls(rec)

            # Check model/effort swaps
            model, effort = _extract_model_and_effort(rec)
            if model:
                if model not in models_observed:
                    models_observed.append(model)
                if last_model is not None and model != last_model:
                    model_or_effort_swaps += 1
                last_model = model
            if effort:
                if effort not in efforts_observed:
                    efforts_observed.append(effort)
                if last_effort is not None and effort != last_effort:
                    model_or_effort_swaps += 1
                last_effort = effort

            # Compute step size & trajectory
            text_parts: list[str] = []
            for key in ("content", "thinking", "output", "tool_output", "result", "text"):
                val = rec.get(key)
                if isinstance(val, str) and val:
                    text_parts.append(val)
            for list_key in ("tool_calls", "toolCalls"):
                if isinstance(rec.get(list_key), list):
                    text_parts.append(json.dumps(rec[list_key]))
            step_text = "\n".join(text_parts)
            step_est_tokens = estimate_tokens(step_text) if step_text else max(1, line_bytes // 4)

            cumulative_bytes += line_bytes
            cumulative_est_tokens += step_est_tokens
            if step_est_tokens > peak_step_tokens:
                peak_step_tokens = step_est_tokens

            if idx == 0 or idx == len(parsed_records) - 1 or (idx + 1) % 10 == 0:
                trajectory_samples.append(
                    {
                        "step_index": int(step_idx) if isinstance(step_idx, int) else idx,
                        "cumulative_bytes": cumulative_bytes,
                        "cumulative_est_tokens": cumulative_est_tokens,
                    }
                )

            # Check large undelegated tool outputs
            is_tool_out, tool_name, out_text = _extract_tool_output_info(rec)
            if is_tool_out:
                if isinstance(step_idx, int) and step_idx in full_map and len(full_map[step_idx]) > len(out_text):
                    out_text = full_map[step_idx]
                out_chars = len(out_text)
                out_tokens = estimate_tokens(out_text)
                clipped = bool(rec.get("truncated_fields"))
                if (
                    out_chars > LARGE_TOOL_OUTPUT_CHAR_LIMIT
                    or out_tokens > LARGE_TOOL_OUTPUT_TOKEN_LIMIT
                    or clipped
                ):
                    large_tool_outputs.append(
                        {
                            "step_index": step_idx,
                            "tool": tool_name,
                            "chars": out_chars,
                            "est_tokens": out_tokens,
                            "truncated": clipped,
                        }
                    )

        turn_count = (
            max(len(explicit_turns), user_turns, model_turns)
            if (explicit_turns or user_turns or model_turns)
            else len(parsed_records)
        )
        monotonic = turn_count > 1 and compaction_resets == 0
        total_logged_input = logged_input_tokens + logged_cache_read_tokens
        cache_hit_pct = (
            round((logged_cache_read_tokens / total_logged_input) * 100.0, 1)
            if total_logged_input > 0
            else None
        )

        session_summary = {
            "session_id": session_id,
            "path": str(t_path),
            "step_count": len(parsed_records),
            "turn_count": turn_count,
            "user_turns": user_turns,
            "model_turns": model_turns,
            "total_bytes": cumulative_bytes,
            "total_est_tokens": cumulative_est_tokens,
            "peak_step_est_tokens": peak_step_tokens,
            "logged_input_tokens": logged_input_tokens,
            "logged_output_tokens": logged_output_tokens,
            "logged_cache_read_tokens": logged_cache_read_tokens,
            "cache_hit_pct": cache_hit_pct,
            "compaction_resets": compaction_resets,
            "monotonic": monotonic,
            "trajectory_samples": trajectory_samples,
            "subagent_calls": subagent_calls,
            "large_tool_outputs_count": len(large_tool_outputs),
            "large_tool_outputs": large_tool_outputs[:10],
            "models_observed": models_observed,
            "efforts_observed": efforts_observed,
            "model_or_effort_swaps": model_or_effort_swaps,
            "malformed_lines": malformed_lines,
        }
        sessions.append(session_summary)

        if turn_count > ENDLESS_SESSION_TURN_LIMIT and compaction_resets == 0:
            findings.append(
                Finding(
                    id="ENDLESS_UNCOMPACTED_SESSION",
                    section="session-autopsy",
                    severity="warn",
                    file=str(t_path),
                    message=(
                        f"Session `{session_id}` ran {turn_count} turns ({cumulative_est_tokens} cumulative "
                        "est. tokens) monotonically with zero `/compact` or `/clear` resets."
                    ),
                    recommendation=(
                        "Run `/clear` (`/new`) between unrelated tasks and `/compact <next-step>` after "
                        "exploration milestones to avoid linear KV-cache prefix bloat."
                    ),
                    metrics={
                        "session_id": session_id,
                        "turn_count": turn_count,
                        "total_est_tokens": cumulative_est_tokens,
                        "total_bytes": cumulative_bytes,
                    },
                )
            )

        if large_tool_outputs:
            max_chars = max(item["chars"] for item in large_tool_outputs)
            max_tok = max(item["est_tokens"] for item in large_tool_outputs)
            findings.append(
                Finding(
                    id="LARGE_UNDELEGATED_TOOL_OUTPUT",
                    section="session-autopsy",
                    severity="warn",
                    file=str(t_path),
                    message=(
                        f"Session `{session_id}` ingested {len(large_tool_outputs)} large tool output(s) "
                        f"(peak {max_chars} chars / {max_tok} est. tokens; `invoke_subagent` calls: "
                        f"{subagent_calls})."
                    ),
                    recommendation=(
                        "Delegate noisy exploratory searches/test runs to isolated subagents (`invoke_subagent`), "
                        "scope reads with `@file`/`StartLine`/`EndLine`, and enforce quiet test flags."
                    ),
                    metrics={
                        "session_id": session_id,
                        "count": len(large_tool_outputs),
                        "max_chars": max_chars,
                        "max_est_tokens": max_tok,
                        "subagent_calls": subagent_calls,
                    },
                )
            )

        if model_or_effort_swaps > 0:
            findings.append(
                Finding(
                    id="MID_SESSION_MODEL_OR_EFFORT_SWAP",
                    section="session-autopsy",
                    severity="warn",
                    file=str(t_path),
                    message=(
                        f"Session `{session_id}` detected {model_or_effort_swaps} mid-session model/effort "
                        f"swap(s) (models: {models_observed or ['unknown']}, efforts: {efforts_observed or ['default']}). "
                        "Changing model or `/effort` mid-session invalidates the KV prompt cache prefix (0% cache hit)."
                    ),
                    recommendation=(
                        "Lock model and `/effort` at Turn 1, or run `/compact <next-step>` before switching "
                        "to a frontier model (`Gemini 4 Neon`), especially above 120K-150K context."
                    ),
                    metrics={
                        "session_id": session_id,
                        "swaps": model_or_effort_swaps,
                        "models_observed": models_observed,
                        "efforts_observed": efforts_observed,
                    },
                )
            )

    return {
        "transcripts_dir": str(transcripts_dir),
        "scanned_roots": [str(d) for d in existing_dirs],
        "dir_exists": True,
        "sessions_scanned": len(sessions),
        "sessions": sessions,
        "findings": [asdict(f) for f in findings],
    }


def _add_common_flags(parser: argparse.ArgumentParser, use_suppress: bool) -> None:
    def _d(val: Any) -> Any:
        return argparse.SUPPRESS if use_suppress else val

    parser.add_argument(
        "--workspace",
        default=_d("."),
        help="Workspace root directory to audit (default: .)",
    )
    parser.add_argument(
        "--gemini-home",
        default=_d("~/.gemini"),
        help="Global Gemini/Antigravity config directory (default: ~/.gemini)",
    )
    parser.add_argument(
        "--transcripts",
        default=_d(None),
        help="Transcripts root directory (default: <gemini-home>/jetski/brain, plus antigravity*/brain if present)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=_d(False),
        help="Emit machine-readable JSON output",
    )
    parser.add_argument(
        "--fail-on-warn",
        action="store_true",
        default=_d(False),
        help="Exit with code 1 if any warnings or errors are found",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agy_max_audit.py",
        description="Audit Google Antigravity (`agy`) cold-start context, noisy test output, and session transcripts.",
    )
    _add_common_flags(parser, use_suppress=False)
    subparsers = parser.add_subparsers(dest="command", required=False)

    for name, help_text in [
        ("prompt-audit", "Audit always-on GEMINI.md/AGENTS.md, duplicate global files, skills, and MCP weight."),
        ("output-audit", "Audit test/hook/manifest configs for sub-threshold noisy test commands."),
        ("session-autopsy", "Inspect transcript.jsonl sessions for >30-turn bloat, large outputs, and swaps."),
        ("all", "Run prompt-audit, output-audit, and session-autopsy (default)."),
    ]:
        sub = subparsers.add_parser(name, help=help_text)
        _add_common_flags(sub, use_suppress=True)

    return parser


def format_human_report(report: dict[str, Any]) -> str:
    lines: list[str] = []
    summary = report["summary"]
    lines.append(
        f"agy_max_audit [{report['command']}] | workspace={report['workspace']} | "
        f"errors={summary['errors']} warnings={summary['warnings']}"
    )
    lines.append("-" * 72)

    if "prompt_audit" in report and report["prompt_audit"] is not None:
        pa = report["prompt_audit"]
        lines.append(
            f"[prompt-audit] always-on={pa['always_on']['combined_est_tokens']} est. tokens | "
            f"skills={pa['skills']['count']} (desc={pa['skills']['total_description_est_tokens']} tokens) | "
            f"active MCPs={pa['mcp']['active_servers_count']}"
        )

    if "output_audit" in report and report["output_audit"] is not None:
        oa = report["output_audit"]
        lines.append(
            f"[output-audit] checked={len(oa['files_checked'])} files | "
            f"noisy_commands={oa['noisy_commands_count']}"
        )

    if "session_autopsy" in report and report["session_autopsy"] is not None:
        sa = report["session_autopsy"]
        lines.append(
            f"[session-autopsy] transcripts_dir={sa['transcripts_dir']} | "
            f"sessions_scanned={sa['sessions_scanned']}"
        )

    findings = report.get("findings", [])
    if not findings:
        lines.append("PASS: No warnings or errors detected.")
    else:
        lines.append("")
        lines.append("Findings:")
        for idx, item in enumerate(findings, start=1):
            lines.append(
                f"  {idx}. [{item['severity'].upper()}] {item['id']} ({item['section']}) - {item['file']}"
            )
            lines.append(f"     {item['message']}")
            lines.append(f"     Fix: {item['recommendation']}")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    command = args.command or "all"
    workspace = Path(args.workspace).expanduser().resolve()
    gemini_home = Path(args.gemini_home).expanduser().resolve()
    if args.transcripts:
        transcripts_dir = Path(args.transcripts).expanduser().resolve()
        extra_transcript_dirs: list[Path] | None = None
    else:
        transcripts_dir = gemini_home / "jetski" / "brain"
        extra_transcript_dirs = [
            gemini_home / "antigravity" / "brain",
            gemini_home / "antigravity-cli" / "brain",
            gemini_home / "antigravity-ide" / "brain",
        ]

    prompt_res: dict[str, Any] | None = None
    output_res: dict[str, Any] | None = None
    autopsy_res: dict[str, Any] | None = None
    all_findings: list[dict[str, Any]] = []

    if command in ("prompt-audit", "all"):
        prompt_res = run_prompt_audit(workspace, gemini_home)
        all_findings.extend(prompt_res["findings"])
    if command in ("output-audit", "all"):
        output_res = run_output_audit(workspace)
        all_findings.extend(output_res["findings"])
    if command in ("session-autopsy", "all"):
        autopsy_res = run_session_autopsy(transcripts_dir, extra_transcript_dirs=extra_transcript_dirs)
        all_findings.extend(autopsy_res["findings"])

    errors = sum(1 for f in all_findings if f["severity"] == "error")
    warnings = sum(1 for f in all_findings if f["severity"] == "warn")
    info = sum(1 for f in all_findings if f["severity"] == "info")

    report: dict[str, Any] = {
        "tool": "agy_max_audit",
        "command": command,
        "workspace": str(workspace),
        "gemini_home": str(gemini_home),
        "transcripts_dir": str(transcripts_dir),
        "summary": {
            "errors": errors,
            "warnings": warnings,
            "info": info,
            "passed": (errors + warnings) == 0,
        },
        "findings": all_findings,
    }
    if prompt_res is not None:
        report["prompt_audit"] = prompt_res
    if output_res is not None:
        report["output_audit"] = output_res
    if autopsy_res is not None:
        report["session_autopsy"] = autopsy_res

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_human_report(report))

    if args.fail_on_warn and (errors + warnings) > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
