"""Prompt-audit and output-audit logic for agy_max_audit."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from .common import (
    ALWAYS_ON_COMBINED_LIMIT,
    ALWAYS_ON_SINGLE_LIMIT,
    ANTIGRAVITY_FILE_BYTE_CAP,
    CLI_REPLACEABLE_MCPS,
    MCP_HIGH_SERVER_COUNT,
    NEGATIVE_PROSE_HEADING_RE,
    NEGATIVE_PROSE_LINE_RE,
    RULES_COMBINED_TOKEN_LIMIT,
    SHOUTING_PATTERNS,
    SITUATIONAL_PATTERNS,
    SKILL_BODY_LIMIT,
    SKILL_DESC_COMBINED_LIMIT,
    Finding,
    _discover_agents,
    _filter_section_for_situational_check,
    _split_sections,
    _strip_yaml_inline_comment,
    estimate_gemini_tokens,
    estimate_tokens,
    parse_frontmatter,
    safe_read_text,
)


def _audit_always_on_files(
    workspace: Path,
    gemini_home: Path,
    findings: list[Finding],
) -> tuple[list[dict[str, Any]], dict[str, tuple[Path, str]], set[Path], int, dict[str, Any]]:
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
    always_on_sources: set[Path] = set()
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
                "est_gemini_tokens": estimate_gemini_tokens(text, content_kind="prose") if exists else 0,
            }
        )
        if exists and non_empty:
            resolved = path.resolve()
            always_on_texts[label] = (path, text)
            if resolved not in always_on_sources:
                always_on_sources.add(resolved)
                total_always_on_tokens += tokens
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

    duplicate_global_info: dict[str, Any] = {"detected": False, "overlap_pct": 0.0}
    if "global_gemini_md" in always_on_texts and "global_config_gemini_md" in always_on_texts:
        g_path, g_text = always_on_texts["global_gemini_md"]
        gc_path, gc_text = always_on_texts["global_config_gemini_md"]
        if g_path.resolve() != gc_path.resolve():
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
                "duplicate_est_tokens": min(g_tokens, gc_tokens),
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
        if ga_path.resolve() != gca_path.resolve():
            lines_a = [ln.strip() for ln in ga_text.splitlines() if ln.strip()]
            lines_b = [ln.strip() for ln in gca_text.splitlines() if ln.strip()]
            set_a, set_b = set(lines_a), set(lines_b)
            union_count = len(set_a | set_b)
            overlap_pct = round((len(set_a & set_b) / union_count) * 100.0, 1) if union_count else 0.0
            ga_tokens = estimate_tokens(ga_text)
            gca_tokens = estimate_tokens(gca_text)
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
                    metrics={
                        "overlap_pct": overlap_pct,
                        "global_agents_path": str(ga_path),
                        "global_config_agents_path": str(gca_path),
                        "duplicate_est_tokens": min(ga_tokens, gca_tokens),
                    },
                )
            )

    return always_on_files, always_on_texts, always_on_sources, total_always_on_tokens, duplicate_global_info


def _audit_rules_dirs(
    workspace: Path,
    gemini_home: Path,
    always_on_sources: set[Path],
    total_always_on_tokens: int,
    findings: list[Finding],
) -> tuple[list[dict[str, Any]], int, int, int]:
    scanned_rule_paths: set[Path] = set()
    rules_report: list[dict[str, Any]] = []
    total_rules_tokens = 0
    always_on_rules_tokens = 0
    rule_dirs = [workspace / ".agents" / "rules", gemini_home / "config" / "rules"]
    if (workspace / "plugin.json").is_file():
        rule_dirs.append(workspace / "rules")

    for rules_dir in rule_dirs:
        if not rules_dir.is_dir():
            continue
        for rule_md in sorted(rules_dir.glob("*.md")):
            if rule_md.name in ("CONTEXT.md", "_index.md"):
                continue
            resolved_rule = rule_md.resolve()
            if resolved_rule in scanned_rule_paths:
                continue
            scanned_rule_paths.add(resolved_rule)
            r_text = safe_read_text(rule_md)
            r_bytes = len(r_text.encode("utf-8"))
            r_tokens = estimate_tokens(r_text)
            fm, _body, _has_fm = parse_frontmatter(r_text)
            trigger = str(fm.get("trigger", "")).strip().lower()
            total_rules_tokens += r_tokens
            if trigger == "always_on" and r_text.strip():
                total_always_on_tokens += r_tokens
                always_on_rules_tokens += r_tokens
                always_on_sources.add(resolved_rule)
            rules_report.append(
                {
                    "name": rule_md.name,
                    "path": str(rule_md),
                    "trigger": trigger or "unset",
                    "bytes": r_bytes,
                    "est_tokens": r_tokens,
                }
            )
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

    if total_rules_tokens > RULES_COMBINED_TOKEN_LIMIT:
        findings.append(
            Finding(
                id="RULES_BUDGET_EXCEEDED",
                section="prompt-audit",
                severity="warn",
                file=str(workspace),
                message=(
                    f"Combined `.agents/rules` and global rules total {total_rules_tokens} est. tokens "
                    f"(>{RULES_COMBINED_TOKEN_LIMIT} aggregate Antigravity rules budget across {len(rules_report)} files)."
                ),
                recommendation=(
                    "Prune oversized rule files or graduate detailed playbooks into on-demand `SKILL.md` bundles "
                    "to stay below the 20,000-token rules budget."
                ),
                metrics={
                    "total_rules_tokens": total_rules_tokens,
                    "threshold": RULES_COMBINED_TOKEN_LIMIT,
                    "rules_count": len(rules_report),
                },
            )
        )

    if total_always_on_tokens > ALWAYS_ON_COMBINED_LIMIT and len(always_on_sources) >= 2:
        findings.append(
            Finding(
                id="ALWAYS_ON_COMBINED_BLOAT",
                section="prompt-audit",
                severity="warn",
                file=str(workspace),
                message=(
                    f"Combined always-on instructions (including `trigger: always_on` rules) total "
                    f"{total_always_on_tokens} est. tokens (>{ALWAYS_ON_COMBINED_LIMIT} threshold) "
                    "loaded on Turn 1 and every uncached turn."
                ),
                recommendation=(
                    "Target <500 est. tokens per always-on file and <1,000 combined; shift situational "
                    "instructions into `.agents/rules/*.md` (`glob`/`model_decision`) or on-demand `SKILL.md` files."
                ),
                metrics={
                    "total_est_tokens": total_always_on_tokens,
                    "always_on_rules_tokens": always_on_rules_tokens,
                    "always_on_sources_count": len(always_on_sources),
                    "threshold": ALWAYS_ON_COMBINED_LIMIT,
                },
            )
        )

    return rules_report, total_rules_tokens, always_on_rules_tokens, total_always_on_tokens


def _audit_always_on_content(
    always_on_texts: dict[str, tuple[Path, str]],
    findings: list[Finding],
) -> None:
    seen_always_on_paths: set[Path] = set()
    for _label, (path, text) in always_on_texts.items():
        resolved = path.resolve()
        if resolved in seen_always_on_paths:
            continue
        seen_always_on_paths.add(resolved)

        situational_hits: list[dict[str, Any]] = []
        shouting_hits: list[dict[str, Any]] = []

        for start_line, heading, block in _split_sections(text):
            filtered_block = _filter_section_for_situational_check(heading, block)
            matched_topics: list[str] = []
            if filtered_block:
                for topic, pattern in SITUATIONAL_PATTERNS:
                    if pattern.search(filtered_block):
                        matched_topics.append(topic)
            if matched_topics:
                situational_hits.append(
                    {
                        "line": start_line,
                        "heading": heading,
                        "topics": matched_topics,
                    }
                )

            if heading != "(top)" and NEGATIVE_PROSE_HEADING_RE.search(heading):
                continue

            in_fence = False
            fence_char = ""
            fence_len = 0
            skip_fence = False
            prev_neg_intro = False

            for offset, ln in enumerate(block.splitlines()):
                stripped_ln = ln.strip()
                fence_m = re.match(r"^\s*(`{3,}|~{3,})", ln)
                if not in_fence and fence_m:
                    in_fence = True
                    fence_char = fence_m.group(1)[0]
                    fence_len = len(fence_m.group(1))
                    skip_fence = prev_neg_intro
                    prev_neg_intro = False
                    continue
                if in_fence:
                    if (
                        stripped_ln
                        and stripped_ln.startswith(fence_char * fence_len)
                        and set(stripped_ln) == {fence_char}
                    ):
                        in_fence = False
                        skip_fence = False
                    elif skip_fence:
                        continue
                else:
                    if stripped_ln.endswith(":") and (
                        NEGATIVE_PROSE_LINE_RE.search(stripped_ln)
                        or re.search(r"\b(?:strip|remove|delete|ban|omit|replace|bad|avoid)\b", stripped_ln, re.IGNORECASE)
                    ):
                        prev_neg_intro = True
                    elif stripped_ln:
                        prev_neg_intro = False

                bt_spans = [m_bt.span() for m_bt in re.finditer(r"`[^`]+`", ln)]
                has_neg_context = bool(
                    NEGATIVE_PROSE_LINE_RE.search(ln)
                    or re.search(
                        r"\b(?:strip|remove|delete|ban|omit|replace|drop|shouting|legacy|directives?|emphasis|anti-?patterns?|forbidden)\b",
                        ln,
                        re.IGNORECASE,
                    )
                )

                for tag, s_pat in SHOUTING_PATTERNS:
                    matched_active = False
                    for m_sh in s_pat.finditer(ln):
                        prefix = ln[: m_sh.start()]
                        in_backticks = any(s < m_sh.start() and m_sh.end() <= e for s, e in bt_spans)
                        has_neg_prefix = bool(
                            NEGATIVE_PROSE_LINE_RE.search(prefix)
                            or re.search(
                                r"\b(?:strip|remove|delete|ban|omit|replace|drop|example)\b",
                                prefix,
                                re.IGNORECASE,
                            )
                        )
                        if has_neg_prefix or (in_backticks and has_neg_context):
                            continue
                        matched_active = True
                        break
                    if matched_active:
                        shouting_hits.append(
                            {
                                "line": start_line + offset,
                                "directive": tag,
                                "snippet": stripped_ln[:120],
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


def _audit_skills_catalog(
    workspace: Path,
    gemini_home: Path,
    findings: list[Finding],
) -> dict[str, Any]:
    skill_globs = [
        (workspace / ".agents" / "skills", True),
        (workspace / "skills", True),
        (gemini_home / "skills", False),
        (gemini_home / "config" / "skills", False),
    ]
    scanned_skill_paths: set[str] = set()
    skills_report: list[dict[str, Any]] = []
    active_skills_by_name: dict[str, dict[str, Any]] = {}

    for root, is_workspace in skill_globs:
        if not root.is_dir():
            continue
        for skill_md in sorted(root.glob("*/SKILL.md")):
            resolved_str = os.path.realpath(str(skill_md))
            if resolved_str in scanned_skill_paths:
                continue
            scanned_skill_paths.add(resolved_str)

            raw = safe_read_text(skill_md)
            est_tokens = estimate_tokens(raw)
            byte_len = len(raw) if raw.isascii() else len(raw.encode("utf-8"))
            fm, _body, has_fm = parse_frontmatter(raw)
            skill_name = str(fm.get("name") or skill_md.parent.name)
            description = str(fm.get("description") or "")
            desc_tokens = estimate_tokens(description)

            existing_active = active_skills_by_name.get(skill_name)
            if existing_active is None or (is_workspace and not existing_active["is_workspace"]):
                active_skills_by_name[skill_name] = {
                    "path": str(skill_md),
                    "description_tokens": desc_tokens,
                    "is_workspace": is_workspace,
                }

            raw_file_names = fm.get("file_names")
            file_names: list[str] = []
            if isinstance(raw_file_names, list):
                file_names = [str(x) for x in raw_file_names if str(x).strip()]
            elif isinstance(raw_file_names, str) and raw_file_names.strip():
                file_names = [raw_file_names.strip()]

            missing_files: list[str] = []
            if file_names:
                skill_dir_real = os.path.dirname(resolved_str)
                skill_dir_prefix = skill_dir_real + os.sep
                for rel in file_names:
                    cand_real = os.path.realpath(os.path.join(skill_dir_real, rel))
                    in_skill_dir = cand_real == skill_dir_real or cand_real.startswith(skill_dir_prefix)
                    if not in_skill_dir or not os.path.exists(cand_real):
                        missing_files.append(rel)

            skills_report.append(
                {
                    "name": skill_name,
                    "path": str(skill_md),
                    "scope": "workspace" if is_workspace else "global",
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
                            "Keep SKILL.md under ~5,000 est. tokens / 24 KB (ideally <2,500 tokens), front-load "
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

    for item in skills_report:
        item["shadowed"] = item["path"] != active_skills_by_name[item["name"]]["path"]

    unique_skill_count = len(active_skills_by_name)
    shadowed_skill_count = len(skills_report) - unique_skill_count
    total_description_tokens = sum(entry["description_tokens"] for entry in active_skills_by_name.values())

    if total_description_tokens > SKILL_DESC_COMBINED_LIMIT:
        findings.append(
            Finding(
                id="SKILL_DESCRIPTIONS_BUDGET_EXCEEDED",
                section="prompt-audit",
                severity="warn",
                file=str(workspace),
                message=(
                    f"Combined active skill frontmatter descriptions total {total_description_tokens} est. tokens "
                    f"(>{SKILL_DESC_COMBINED_LIMIT} threshold across {unique_skill_count} unique skills, "
                    f"{len(skills_report)} scanned)."
                ),
                recommendation=(
                    "Tighten skill `description` frontmatter to concise trigger phrases (<80 tokens each) "
                    "and remove unused global skills to shrink always-loaded catalog overhead."
                ),
                metrics={
                    "total_description_tokens": total_description_tokens,
                    "threshold": SKILL_DESC_COMBINED_LIMIT,
                    "skills_count": len(skills_report),
                    "unique_skills_count": unique_skill_count,
                    "shadowed_skills_count": shadowed_skill_count,
                },
            )
        )

    return {
        "count": len(skills_report),
        "unique_count": unique_skill_count,
        "shadowed_count": shadowed_skill_count,
        "total_description_est_tokens": total_description_tokens,
        "items": skills_report,
    }


def _audit_mcp_configs(
    workspace: Path,
    gemini_home: Path,
    findings: list[Finding],
) -> dict[str, Any]:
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
    eager_non_cli_hits: list[dict[str, Any]] = []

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

            matched_cli = False
            for keyword, meta in CLI_REPLACEABLE_MCPS.items():
                if re.search(rf"(?:^|[^a-z0-9]){re.escape(keyword)}(?:[^a-z0-9]|$)", blob):
                    matched_cli = True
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

            if not matched_cli and srv_name in eager_in_file:
                eager_non_cli_hits.append({"file": str(cfg_path), "server": srv_name})
                findings.append(
                    Finding(
                        id="MCP_EAGER_LOADING_ENABLED",
                        section="prompt-audit",
                        severity="warn",
                        file=str(cfg_path),
                        message=(
                            f"MCP server `{srv_name}` enables `\"eager\": true`, injecting all of its tool "
                            "JSON schemas upfront on Turn 1 instead of using on-demand discovery."
                        ),
                        recommendation=(
                            f"Remove `\"eager\": true` from `{srv_name}` (or set `\"eager\": false`) so "
                            "Antigravity discovers tools on demand rather than paying Turn-1 upfront schema overhead."
                        ),
                        metrics={"server": srv_name, "eager": True},
                    )
                )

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
        "configs": mcp_configs_scanned,
        "active_servers_count": total_active_mcps,
        "cli_replaceable": cli_replaceable_hits,
        "eager_non_cli": eager_non_cli_hits,
    }


def run_prompt_audit(workspace: Path, gemini_home: Path) -> dict[str, Any]:
    findings: list[Finding] = []
    (
        always_on_files,
        always_on_texts,
        always_on_sources,
        total_always_on_tokens,
        duplicate_global_info,
    ) = _audit_always_on_files(workspace, gemini_home, findings)
    rules_report, total_rules_tokens, always_on_rules_tokens, total_always_on_tokens = _audit_rules_dirs(
        workspace, gemini_home, always_on_sources, total_always_on_tokens, findings
    )
    _audit_always_on_content(always_on_texts, findings)
    skills_summary = _audit_skills_catalog(workspace, gemini_home, findings)
    mcp_summary = _audit_mcp_configs(workspace, gemini_home, findings)
    agents_report = _discover_agents(workspace)

    return {
        "always_on": {
            "files": always_on_files,
            "combined_est_tokens": total_always_on_tokens,
            "duplicate_global_gemini": duplicate_global_info,
        },
        "rules": {
            "count": len(rules_report),
            "total_est_tokens": total_rules_tokens,
            "always_on_est_tokens": always_on_rules_tokens,
            "items": rules_report,
        },
        "agents": {
            "count": len(agents_report),
            "items": agents_report,
        },
        "skills": skills_summary,
        "mcp": mcp_summary,
        "findings": [f.to_dict() for f in findings],
    }


SQ = chr(39)
BT = chr(96)

_WRAPPER_FLAGS_WITH_ARG: dict[str, set[str]] = {
    "env": {"-u", "--unset", "-C", "--chdir", "--argv0", "-S", "--split-string"},
    "exec": {"-a"},
    "timeout": {"-k", "-s", "--kill-after", "--signal"},
    "stdbuf": {"-i", "-o", "-e", "--input", "--output", "--error"},
    "ionice": {"-c", "-n", "-p", "-P", "-u", "--class", "--classdata"},
    "chrt": {"-p", "--pid"},
    "nice": {"-n", "--adjustment"},
    "sudo": {"-u", "-g", "-C", "-D", "-h", "-p", "-r", "-t", "-U"},
    "xargs": {"-I", "-n", "-P", "-L", "-s", "-d", "-E", "-a", "--max-args", "--max-procs", "--max-lines", "--max-chars", "--delimiter", "--eof", "--arg-file"},
    "watch": {"-n", "--interval", "-d", "--differences", "-w", "--equexit"},
    "flock": {"-w", "--timeout", "-E", "--conflict-exit-code", "-c", "--command"},
    "npx": {"-p", "--package", "-c", "--call", "--userconfig"},
    "pnpx": {"-p", "--package"},
    "bunx": {"-p", "--package"},
    "uv": {"--directory", "--project", "--python", "-p", "--with", "--from"},
    "dotenv": {"-e", "-f", "-v", "-c", "-p", "--"},
    "dotenvx": {"-e", "-f", "--env-file", "-k", "--env-keys-file"},
    "xvfb-run": {"-e", "--error-file", "-f", "--auth-file", "-n", "--server-num", "-p", "--xauth-protocol", "-s", "--server-args", "-w", "--wait"},
    "conda": {"-n", "--name", "-p", "--prefix", "--cwd"},
    "mamba": {"-n", "--name", "-p", "--prefix", "--cwd"},
    "micromamba": {"-n", "--name", "-p", "--prefix", "--cwd"},
    "pixi": {"-e", "--environment", "--manifest-path"},
    "mise": {"-C", "--cd", "-e", "--env"},
    "c8": {"-r", "--reporter", "-o", "--reports-dir", "--temp-directory", "-n", "--include", "-x", "--exclude"},
    "nyc": {"-r", "--reporter", "--report-dir", "--temp-dir", "-n", "--include", "-x", "--exclude"},
    "coverage": {"--rcfile", "--source", "--include", "--omit", "--data-file"},
}

_SIMPLE_WRAPPERS = frozenset(
    {
        "env",
        "cross-env",
        "dotenv",
        "dotenvx",
        "xvfb-run",
        "c8",
        "nyc",
        "command",
        "nohup",
        "time",
        "sudo",
        "doas",
        "pkexec",
        "exec",
        "stdbuf",
        "ionice",
        "chrt",
        "nice",
        "timeout",
        "setsid",
        "busybox",
        "xargs",
        "builtin",
        "npx",
        "pnpx",
        "bunx",
        "shell",
    }
)

_SUBCMD_RUN_WRAPPERS = frozenset({"uv", "poetry", "pipenv", "pdm", "hatch", "conda", "mamba", "micromamba", "rye", "pixi", "mise", "direnv", "bundle", "coverage"})
_JS_EXEC_WRAPPERS = frozenset({"npm", "pnpm", "yarn", "bun"})
_SHELL_PREFIX_TOKENS = frozenset({"{", "}", "!", "@", "-", "+", "if", "then", "elif", "else", "fi", "do", "done", "while", "until", "coproc"})
_TEST_TOOL_BASES = frozenset(
    {
        "vitest",
        "vitest.mjs",
        "vitest.js",
        "jest",
        "jest.js",
        "pytest",
        "py.test",
        "go",
        "cargo",
        "playwright",
        "playwright.js",
        "mvn",
        "mvnw",
        "mvnw.cmd",
        "gradle",
        "gradlew",
        "gradlew.bat",
        "unittest",
    }
)
_KNOWN_HEAD_TARGETS = _SIMPLE_WRAPPERS | _SUBCMD_RUN_WRAPPERS | _JS_EXEC_WRAPPERS | _TEST_TOOL_BASES | frozenset({"flock"})

_VITEST_VALUE_FLAGS = frozenset(
    {
        "-c",
        "--config",
        "-r",
        "--root",
        "--dir",
        "--mode",
        "--environment",
        "--reporter",
        "--outputFile",
        "--coverage.reporter",
        "--project",
        "--maxWorkers",
        "--minWorkers",
        "--testTimeout",
        "--hookTimeout",
        "-t",
        "--testNamePattern",
        "--shard",
        "--pool",
    }
)
_VITEST_NON_TEST_SUBCMDS = frozenset({"bench", "typecheck", "list", "inspect", "init"})
_MAKEFILE_ASSIGN_OPS = frozenset({"=", ":=", "::=", "+=", "?=", "!="})
_PY_HEAD_RE = re.compile(
    r"^(?:python(?:\d+(?:\.\d+)?)?|py|\$(?:\([A-Za-z_]*PY(?:THON)?[A-Za-z0-9_]*\)|\{?[A-Za-z_]*PY(?:THON)?[A-Za-z0-9_]*\}?))$",
    re.IGNORECASE,
)


def _tokenize_with_spans(seg: str) -> list[dict[str, Any]]:
    """Tokenize a shell command segment while preserving exact (start, end) character offsets."""
    tokens: list[dict[str, Any]] = []
    i = 0
    n = len(seg)
    while i < n:
        while i < n and seg[i].isspace():
            i += 1
        if i >= n:
            break
        start = i
        buf: list[str] = []
        quoted = False
        in_s = False
        in_d = False
        in_as = False
        in_bt = False
        esc = False
        while i < n:
            ch = seg[i]
            if in_as:
                if esc:
                    buf.append(ch)
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == SQ:
                    in_as = False
                else:
                    buf.append(ch)
                i += 1
                continue
            if esc:
                buf.append(ch)
                esc = False
                i += 1
                continue
            if in_bt:
                if ch == "\\":
                    esc = True
                    i += 1
                    continue
                if ch == BT:
                    in_bt = False
                    i += 1
                    continue
                buf.append(ch)
                i += 1
                continue
            if ch == "\\" and not in_s:
                esc = True
                i += 1
                continue
            if ch == "$" and not in_s and not in_d and i + 1 < n and seg[i + 1] == SQ:
                in_as = True
                quoted = True
                i += 2
                continue
            if ch == SQ and not in_d:
                in_s = not in_s
                quoted = True
                i += 1
                continue
            if ch == "\"" and not in_s:
                in_d = not in_d
                quoted = True
                i += 1
                continue
            if ch == BT and not in_s:
                in_bt = True
                quoted = True
                i += 1
                continue
            if not in_s and not in_d and ch.isspace():
                break
            buf.append(ch)
            i += 1
        tokens.append(
            {
                "raw": seg[start:i],
                "val": "".join(buf),
                "start": start,
                "end": i,
                "quoted": quoted,
            }
        )
    return tokens


_WATCH_SCRIPT_NAME_RE = re.compile(
    r"(?:^|[:_.-])(?:watch|ui|dev|serve|repl|interactive)(?:$|[:_.-])",
    re.IGNORECASE,
)
_WATCH_CMD_RE = re.compile(
    r"(?:^|\s)(?:--watch(?:All)?\b|--ui\b|vitest\s+watch\b)",
    re.IGNORECASE,
)


def _is_watch_or_interactive_script(script_name: str, script_cmd: str) -> bool:
    """Return True when an npm/manifest script is an interactive/watch dev server rather than CI test."""
    return bool(_WATCH_SCRIPT_NAME_RE.search(script_name) or _WATCH_CMD_RE.search(script_cmd))


def split_command_spans(command: str) -> list[tuple[str, int, int]]:
    """Split a shell line into top-level command segments with exact character offsets."""
    spans: list[tuple[str, int, int]] = []
    in_s = False
    in_d = False
    in_as = False
    esc = False
    paren_keep = 0
    ctx_stack: list[tuple[bool, int]] = []
    seg_start = 0
    i = 0
    n = len(command)

    def _emit_span(raw_start: int, raw_end: int) -> None:
        s = raw_start
        e = raw_end
        while s < e and command[s].isspace():
            s += 1
        while e > s and command[e - 1].isspace():
            e -= 1
        while s < e and command[s] == "{":
            if s + 1 < e and command[s + 1].isspace():
                s += 1
                while s < e and command[s].isspace():
                    s += 1
            else:
                break
        while e > s and command[e - 1] == "}":
            if e - 2 >= s and command[e - 2].isspace():
                e -= 1
                while e > s and command[e - 1].isspace():
                    e -= 1
            else:
                break
        if s < e:
            spans.append((command[s:e], s, e))

    while i < n:
        ch = command[i]
        if in_as:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == SQ:
                in_as = False
            i += 1
            continue
        if esc:
            esc = False
            i += 1
            continue
        if ch == "\\" and not in_s:
            esc = True
            i += 1
            continue
        if not in_s and command[i : i + 3] == "${{":
            close_expr = command.find("}}", i + 3)
            if close_expr != -1:
                i = close_expr + 2
                continue
        if ch == "$" and not in_s and not in_d and i + 1 < n and command[i + 1] == SQ:
            in_as = True
            i += 2
            continue
        if ch == SQ and not in_d:
            in_s = not in_s
            i += 1
            continue
        if ch == "\"" and not in_s:
            in_d = not in_d
            i += 1
            continue
        if not in_s:
            if command[i : i + 2] == "$(" or (not in_d and command[i : i + 2] in ("<(", ">(", "=(")):
                ctx_stack.append((in_d, paren_keep))
                in_d = False
                paren_keep = 1
                i += 2
                continue
        if not in_s and not in_d:
            if ch == "#" and (i == 0 or command[i - 1].isspace() or command[i - 1] in ";|&()\n<>"):
                _emit_span(seg_start, i)
                while i < n and command[i] != "\n":
                    i += 1
                seg_start = i + 1
                i += 1
                continue
            if ch == "(" and paren_keep > 0:
                paren_keep += 1
                i += 1
                continue
            if ch == ")" and paren_keep > 0:
                paren_keep -= 1
                if paren_keep == 0 and ctx_stack:
                    in_d, paren_keep = ctx_stack.pop()
                i += 1
                continue
            if paren_keep == 0:
                if command[i : i + 2] in ("&&", "||"):
                    _emit_span(seg_start, i)
                    i += 2
                    seg_start = i
                    continue
                if ch in (";", "\n", "(", ")", "|"):
                    _emit_span(seg_start, i)
                    i += 1
                    seg_start = i
                    continue
                if ch == "&" and (i == 0 or command[i - 1] not in "><") and (i + 1 >= n or command[i + 1] != ">"):
                    _emit_span(seg_start, i)
                    i += 1
                    seg_start = i
                    continue
        i += 1

    _emit_span(seg_start, n)
    return spans


def _advance_command_head(tokens: list[dict[str, Any]]) -> tuple[int, str]:
    """Skip wrappers, Makefile recipe prefixes, and env assignments to return (head_idx, head_base)."""
    idx = 0
    n = len(tokens)
    while idx < n:
        tok = tokens[idx]
        val = tok["val"]
        if not val:
            idx += 1
            continue
        # Strip Makefile recipe prefixes (@, -, +) or $(Q)/${Q} only when prefixing a known head
        if not tok["quoted"] and not val.startswith("--"):
            m_pref = re.match(r"^[@+-]+", val)
            if m_pref:
                pref_ch = m_pref.group(0)
                rem_val = val[len(pref_ch) :]
                rem_base = rem_val.rsplit("/", 1)[-1]
                if rem_val and (
                    rem_base in _KNOWN_HEAD_TARGETS
                    or bool(_PY_HEAD_RE.fullmatch(rem_base))
                    or re.match(r"^(?:\$\([A-Za-z0-9_]+\)|\$\{[A-Za-z0-9_]+\}).+", rem_val)
                ):
                    tok["start"] = tok["start"] + len(pref_ch)
                    tok["val"] = rem_val
                    val = rem_val
            m_macro = re.match(r"^(?:\$\([A-Za-z0-9_]+\)|\$\{[A-Za-z0-9_]+\})+", val)
            if m_macro:
                pref = m_macro.group(0)
                stripped_val = val[len(pref) :]
                stripped_base = stripped_val.rsplit("/", 1)[-1]
                if stripped_val and (
                    stripped_base in _KNOWN_HEAD_TARGETS
                    or bool(_PY_HEAD_RE.fullmatch(stripped_base))
                ):
                    tok["start"] = tok["start"] + len(pref)
                    tok["val"] = stripped_val
                    val = stripped_val

        if not tok["quoted"] and val in _SHELL_PREFIX_TOKENS:
            idx += 1
            continue
        if re.match(r"^[@+-]*[A-Za-z_][A-Za-z0-9_]*=", tok["raw"]):
            idx += 1
            continue

        base = val.rsplit("/", 1)[-1]
        if not tok["quoted"] and base in _SIMPLE_WRAPPERS:
            idx += 1
            if base in ("dotenv", "dotenvx") and idx < n and tokens[idx]["val"] == "run":
                idx += 1
            arg_flags = _WRAPPER_FLAGS_WITH_ARG.get(base, set())
            while idx < n:
                opt = tokens[idx]["val"]
                if opt == "--":
                    idx += 1
                    break
                if base in ("env", "cross-env") and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[idx]["raw"]):
                    idx += 1
                    continue
                if opt in arg_flags and idx + 1 < n:
                    idx += 2
                    continue
                if opt.startswith("-"):
                    idx += 1
                    continue
                if base == "timeout":
                    idx += 1
                break
            continue

        if not tok["quoted"] and base == "flock":
            idx += 1
            arg_flags = _WRAPPER_FLAGS_WITH_ARG["flock"]
            while idx < n:
                opt = tokens[idx]["val"]
                if opt == "--":
                    idx += 1
                    break
                if opt in arg_flags and idx + 1 < n:
                    idx += 2
                    continue
                if opt.startswith("-"):
                    idx += 1
                    continue
                break
            if idx < n:
                idx += 1
            continue

        if not tok["quoted"] and base in _SUBCMD_RUN_WRAPPERS:
            if idx + 1 < n and tokens[idx + 1]["val"] in ("run", "exec"):
                idx += 2
                arg_flags = _WRAPPER_FLAGS_WITH_ARG.get(base, set())
                while idx < n:
                    opt = tokens[idx]["val"]
                    if opt == "--":
                        idx += 1
                        break
                    if base == "coverage" and opt == "-m" and idx + 1 < n:
                        idx += 1
                        break
                    if opt in arg_flags and idx + 1 < n:
                        idx += 2
                        continue
                    if opt.startswith("-"):
                        idx += 1
                        continue
                    if base == "direnv":
                        idx += 1
                    break
                continue

        if not tok["quoted"] and base in _JS_EXEC_WRAPPERS:
            if idx + 1 < n:
                nxt_val = tokens[idx + 1]["val"]
                if nxt_val in ("exec", "x", "dlx"):
                    idx += 2
                    while idx < n and tokens[idx]["val"].startswith("-"):
                        if tokens[idx]["val"] == "--":
                            idx += 1
                            break
                        idx += 1
                    continue
                if base != "npm" and nxt_val.rsplit("/", 1)[-1] in _TEST_TOOL_BASES:
                    idx += 1
                    continue

        if not tok["quoted"] and base in ("node", "nodejs"):
            ni = idx + 1
            unwrapped = False
            while ni < n:
                nv = tokens[ni]["val"]
                if nv == "--":
                    ni += 1
                    break
                if nv in ("-r", "--require", "--loader", "--import", "--env-file", "-e", "--eval") and ni + 1 < n:
                    if nv in ("-e", "--eval"):
                        break
                    ni += 2
                    continue
                if nv.startswith("-"):
                    ni += 1
                    continue
                nbase = nv.rsplit("/", 1)[-1]
                if nbase in _TEST_TOOL_BASES:
                    idx = ni
                    unwrapped = True
                break
            if unwrapped:
                continue
            return idx, base

        return idx, base
    return n, ""


def _delete_token_span(seg: str, tok: dict[str, Any]) -> tuple[int, int, str]:
    s = tok["start"]
    e = tok["end"]
    if s > 0 and seg[s - 1].isspace():
        s -= 1
        while s > 0 and seg[s - 1].isspace():
            s -= 1
        return (s, e, "")
    if e < len(seg) and seg[e].isspace():
        e += 1
        while e < len(seg) and seg[e].isspace():
            e += 1
    return (s, e, "")


def analyze_command_segment(seg: str, raw_command: str | None = None, base_offset: int = 0) -> list[dict[str, Any]]:
    """Analyze a single command segment by command head and return findings with exact edit spans."""
    issues: list[dict[str, Any]] = []
    cmd_label = (raw_command or seg).strip()
    tokens = _tokenize_with_spans(seg)
    if not tokens:
        return issues

    head_idx, head_base = _advance_command_head(tokens)
    if head_idx >= len(tokens):
        return issues

    head_tok = tokens[head_idx]
    args = tokens[head_idx + 1 :]

    # Never treat Makefile variable assignments (e.g. `pytest := .venv/bin/pytest`) as command invocations
    if args and not args[0]["quoted"] and args[0]["val"] in _MAKEFILE_ASSIGN_OPS:
        return issues

    # Also skip non-executable quoted head strings unless they look like an actual tool path
    if head_tok["quoted"] and "/" not in head_tok["val"] and head_base not in _TEST_TOOL_BASES:
        return issues

    arg_vals = [a["val"] for a in args]

    def _abs_edits(local_edits: list[tuple[int, int, str]]) -> list[tuple[int, int, str]]:
        return [(s + base_offset, e + base_offset, r) for s, e, r in local_edits]

    def _apply_local(local_edits: list[tuple[int, int, str]]) -> str:
        res = seg
        for s, e, r in sorted(local_edits, key=lambda item: (item[0], item[1]), reverse=True):
            res = res[:s] + r + res[e:]
        return res.strip()

    if head_base in ("vitest", "vitest.mjs", "vitest.js"):
        if any(v in ("--help", "-h", "--version", "-V") for v in arg_vals):
            return issues
        pos_args: list[dict[str, Any]] = []
        vi = 0
        while vi < len(args):
            av = args[vi]["val"]
            if av == "--":
                pos_args.extend(args[vi + 1 :])
                break
            if av in _VITEST_VALUE_FLAGS and vi + 1 < len(args):
                vi += 2
                continue
            if av.startswith("-"):
                vi += 1
                continue
            pos_args.append(args[vi])
            vi += 1
        if pos_args and pos_args[0]["val"] in _VITEST_NON_TEST_SUBCMDS:
            return issues
        has_quiet = False
        verbose_reps: list[tuple[str, dict[str, Any]]] = []
        for vi2, a in enumerate(args):
            av = a["val"]
            if av in ("--silent", "--reporter=dot", "--reporter=basic"):
                has_quiet = True
            elif av == "--reporter" and vi2 + 1 < len(args) and args[vi2 + 1]["val"] in ("dot", "basic"):
                has_quiet = True
            elif not a["quoted"] and av in ("--reporter=verbose", "--reporter=default"):
                verbose_reps.append(("eq", a))
            elif not a["quoted"] and av == "--reporter" and vi2 + 1 < len(args) and args[vi2 + 1]["val"] in ("verbose", "default"):
                verbose_reps.append(("val", args[vi2 + 1]))
        if verbose_reps or not has_quiet:
            edits: list[tuple[int, int, str]] = []
            if pos_args and pos_args[0]["val"] == "run":
                if verbose_reps:
                    if has_quiet:
                        for kind, tok_v in verbose_reps:
                            if kind == "val":
                                tidx = args.index(tok_v)
                                edits.append(_delete_token_span(seg, args[tidx - 1]))
                            edits.append(_delete_token_span(seg, tok_v))
                    else:
                        kind0, tok0 = verbose_reps[0]
                        edits.append((tok0["start"], tok0["end"], "dot" if kind0 == "val" else "--reporter=dot"))
                        for kind, tok_v in verbose_reps[1:]:
                            if kind == "val":
                                tidx = args.index(tok_v)
                                edits.append(_delete_token_span(seg, args[tidx - 1]))
                            edits.append(_delete_token_span(seg, tok_v))
                else:
                    edits = [(pos_args[0]["end"], pos_args[0]["end"], " --reporter=dot")]
            else:
                if verbose_reps:
                    edits.append((head_tok["end"], head_tok["end"], " run"))
                    if has_quiet:
                        for kind, tok_v in verbose_reps:
                            if kind == "val":
                                tidx = args.index(tok_v)
                                edits.append(_delete_token_span(seg, args[tidx - 1]))
                            edits.append(_delete_token_span(seg, tok_v))
                    else:
                        kind0, tok0 = verbose_reps[0]
                        edits.append((tok0["start"], tok0["end"], "dot" if kind0 == "val" else "--reporter=dot"))
                        for kind, tok_v in verbose_reps[1:]:
                            if kind == "val":
                                tidx = args.index(tok_v)
                                edits.append(_delete_token_span(seg, args[tidx - 1]))
                            edits.append(_delete_token_span(seg, tok_v))
                else:
                    edits = [(head_tok["end"], head_tok["end"], " run --reporter=dot")]
            issues.append(
                {
                    "tool": "vitest",
                    "command": cmd_label,
                    "replacement": _apply_local(edits) or "vitest run --reporter=dot",
                    "reason": (
                        "`vitest` without `--reporter=dot` prints verbose per-file/per-test output "
                        "under the spill-to-disk threshold into every subsequent turn's prefix."
                    ),
                    "edits": _abs_edits(edits),
                }
            )
        return issues

    if head_base in ("jest", "jest.js"):
        if any(v in ("--help", "-h", "--version", "-v") for v in arg_vals):
            return issues
        verbose_toks = [a for a in args if not a["quoted"] and a["val"] in ("--verbose", "--verbose=true")]
        has_quiet = any(
            v == "--silent" or v == "--reporters" or v.startswith("--reporters=")
            for v in arg_vals
        )
        if verbose_toks or not has_quiet:
            edits = [_delete_token_span(seg, vt) for vt in verbose_toks]
            if not has_quiet:
                edits.append((head_tok["end"], head_tok["end"], " --silent"))
            issues.append(
                {
                    "tool": "jest",
                    "command": cmd_label,
                    "replacement": _apply_local(edits) or "jest --silent",
                    "reason": (
                        "`jest` without `--silent` or quiet `--reporters` injects verbose passing "
                        "suites and console logs into the cached prefix."
                    ),
                    "edits": _abs_edits(edits),
                }
            )
        return issues

    is_py_head = bool(_PY_HEAD_RE.fullmatch(head_base))
    py_mod_name = ""
    py_mod_tok: dict[str, Any] | None = None
    py_mod_args: list[dict[str, Any]] = []
    if is_py_head:
        pi = 0
        while pi < len(args):
            av = args[pi]["val"]
            if av == "-m" and pi + 1 < len(args):
                py_mod_name = args[pi + 1]["val"]
                py_mod_tok = args[pi + 1]
                py_mod_args = args[pi + 2 :]
                break
            if av.startswith("-") and av != "-m":
                if av in ("-W", "-X", "-Q") and pi + 1 < len(args):
                    pi += 2
                else:
                    pi += 1
                continue
            break

    if head_base in ("pytest", "py.test") or (is_py_head and py_mod_name in ("pytest", "py.test")):
        p_args = py_mod_args if is_py_head else args
        p_end_tok = py_mod_tok if (is_py_head and py_mod_tok is not None) else head_tok
        p_vals = [a["val"] for a in p_args]
        if any(v in ("--version", "-V", "--help", "-h", "--markers", "--fixtures") for v in p_vals):
            return issues
        verbose_toks = [a for a in p_args if not a["quoted"] and re.fullmatch(r"-(?:v{1,}|-verbose)", a["val"])]
        has_quiet = any(not a["quoted"] and re.fullmatch(r"-(?:q+|-quiet)", a["val"]) for a in p_args)
        has_tb_short = False
        bad_tb_toks: list[tuple[str, dict[str, Any]]] = []
        for ti, a in enumerate(p_args):
            av = a["val"]
            if re.fullmatch(r"--tb=(?:short|line|no)", av):
                has_tb_short = True
            elif av == "--tb" and ti + 1 < len(p_args) and p_args[ti + 1]["val"] in ("short", "line", "no"):
                has_tb_short = True
            elif not a["quoted"] and re.fullmatch(r"--tb=(?:long|native)", av):
                bad_tb_toks.append(("eq", a))
            elif not a["quoted"] and av == "--tb" and ti + 1 < len(p_args) and p_args[ti + 1]["val"] in ("long", "native"):
                bad_tb_toks.append(("val", p_args[ti + 1]))
        if verbose_toks or bad_tb_toks or not (has_quiet or has_tb_short):
            edits = [_delete_token_span(seg, vt) for vt in verbose_toks]
            if bad_tb_toks:
                if has_tb_short:
                    for kind, bt_tok in bad_tb_toks:
                        if kind == "val":
                            t_idx = p_args.index(bt_tok)
                            edits.append(_delete_token_span(seg, p_args[t_idx - 1]))
                        edits.append(_delete_token_span(seg, bt_tok))
                else:
                    kind0, bt0 = bad_tb_toks[0]
                    edits.append((bt0["start"], bt0["end"], "short" if kind0 == "val" else "--tb=short"))
                    for kind, bt_tok in bad_tb_toks[1:]:
                        if kind == "val":
                            t_idx = p_args.index(bt_tok)
                            edits.append(_delete_token_span(seg, p_args[t_idx - 1]))
                        edits.append(_delete_token_span(seg, bt_tok))
                if not has_quiet:
                    edits.append((p_end_tok["end"], p_end_tok["end"], " -q"))
            elif not (has_quiet or has_tb_short):
                edits.append((p_end_tok["end"], p_end_tok["end"], " -q --tb=short"))
            issues.append(
                {
                    "tool": "pytest",
                    "command": cmd_label,
                    "replacement": _apply_local(edits) or "pytest -q --tb=short",
                    "reason": (
                        "Unquiet `pytest` dumps passing progress/headers and full tracebacks under "
                        "the spill-to-disk threshold; pass `-q --tb=short`."
                    ),
                    "edits": _abs_edits(edits),
                }
            )
        return issues

    if head_base == "go":
        gi = 0
        while gi < len(args):
            if args[gi]["val"] == "-C" and gi + 1 < len(args):
                gi += 2
                continue
            break
        if gi < len(args) and args[gi]["val"] == "test":
            go_args = args[gi + 1 :]
            verbose_toks: list[dict[str, Any]] = []
            for a in go_args:
                if a["val"] == "-args":
                    break
                if not a["quoted"] and a["val"] in ("-v", "-v=true"):
                    verbose_toks.append(a)
            if verbose_toks:
                edits = [_delete_token_span(seg, vt) for vt in verbose_toks]
                issues.append(
                    {
                        "tool": "go test",
                        "command": cmd_label,
                        "replacement": _apply_local(edits),
                        "reason": (
                            "`go test -v` streams every passing subtest line into context; omit `-v` so "
                            "`go test` prints only package summary lines unless a test fails."
                        ),
                        "edits": _abs_edits(edits),
                    }
                )
        return issues

    if head_base == "cargo":
        ci = 0
        test_tok: dict[str, Any] | None = None
        cargo_val_flags = {"-C", "--manifest-path", "--config", "--target-dir", "--color", "-Z"}
        while ci < len(args):
            av = args[ci]["val"]
            if av == "--":
                break
            if av in cargo_val_flags and ci + 1 < len(args):
                ci += 2
                continue
            if av.startswith("+") or av.startswith("-"):
                ci += 1
                continue
            if av == "test":
                test_tok = args[ci]
            break
        if test_tok is not None:
            cargo_flags = []
            for a in args:
                if a["val"] == "--":
                    break
                cargo_flags.append(a)
            if any(not a["quoted"] and a["val"] in ("--no-run", "--list") for a in cargo_flags):
                return issues
            has_quiet = any(not a["quoted"] and a["val"] in ("-q", "--quiet") for a in cargo_flags)
            if not has_quiet:
                edits = [(test_tok["end"], test_tok["end"], " -q")]
                issues.append(
                    {
                        "tool": "cargo test",
                        "command": cmd_label,
                        "replacement": "cargo test -q",
                        "reason": (
                            "`cargo test` without `-q` prints `test ... ok` lines for every passing test; "
                            "use `cargo test -q`."
                        ),
                        "edits": _abs_edits(edits),
                    }
                )
        return issues

    if head_base in ("playwright", "playwright.js") and args and args[0]["val"] == "test":
        pw_args = args[1:]
        has_quiet = False
        pw_bad_reps: list[tuple[str, dict[str, Any]]] = []
        for pi2, a in enumerate(pw_args):
            av = a["val"]
            if av == "--quiet" or re.fullmatch(r"--reporter=(?:dot|line|null|json)", av):
                has_quiet = True
            elif av == "--reporter" and pi2 + 1 < len(pw_args) and pw_args[pi2 + 1]["val"] in ("dot", "line", "null", "json"):
                has_quiet = True
            elif not a["quoted"] and av in ("--reporter=list", "--reporter=verbose"):
                pw_bad_reps.append(("eq", a))
            elif not a["quoted"] and av == "--reporter" and pi2 + 1 < len(pw_args) and pw_args[pi2 + 1]["val"] in ("list", "verbose"):
                pw_bad_reps.append(("val", pw_args[pi2 + 1]))
        if pw_bad_reps or not has_quiet:
            if pw_bad_reps:
                edits = []
                if has_quiet:
                    for kind, bt_tok in pw_bad_reps:
                        if kind == "val":
                            tidx = pw_args.index(bt_tok)
                            edits.append(_delete_token_span(seg, pw_args[tidx - 1]))
                        edits.append(_delete_token_span(seg, bt_tok))
                else:
                    kind0, bt0 = pw_bad_reps[0]
                    edits.append((bt0["start"], bt0["end"], "dot" if kind0 == "val" else "--reporter=dot"))
                    for kind, bt_tok in pw_bad_reps[1:]:
                        if kind == "val":
                            tidx = pw_args.index(bt_tok)
                            edits.append(_delete_token_span(seg, pw_args[tidx - 1]))
                        edits.append(_delete_token_span(seg, bt_tok))
            else:
                edits = [(args[0]["end"], args[0]["end"], " --reporter=dot")]
            issues.append(
                {
                    "tool": "playwright test",
                    "command": cmd_label,
                    "replacement": _apply_local(edits) or "npx playwright test --reporter=dot",
                    "reason": (
                        "`playwright test` without `--reporter=dot` or `--quiet` prints verbose list/step "
                        "lines under the spill-to-disk threshold into every subsequent turn's prefix."
                    ),
                    "edits": _abs_edits(edits),
                }
            )
        return issues

    if head_base in ("mvn", "mvnw", "mvnw.cmd") and any(
        (a["val"] == "test" or a["val"].endswith(":test")) and not a["quoted"] for a in args
    ):
        has_quiet = any(
            not a["quoted"]
            and (a["val"] in ("-q", "--quiet") or (a["val"].startswith("-") and not a["val"].startswith("--") and "q" in a["val"][1:]))
            for a in args
        )
        if not has_quiet:
            edits = [(head_tok["end"], head_tok["end"], " -q")]
            issues.append(
                {
                    "tool": "mvn test",
                    "command": cmd_label,
                    "replacement": "mvn test -q",
                    "reason": (
                        "`mvn test` without `-q` emits verbose Maven reactor and progress logs into "
                        "the cached prompt prefix."
                    ),
                    "edits": _abs_edits(edits),
                }
            )
        return issues

    if head_base in ("gradle", "gradlew", "gradlew.bat") and any(
        (a["val"] == "test" or a["val"].endswith(":test")) and not a["quoted"] for a in args
    ):
        has_quiet = False
        for gi, a in enumerate(args):
            av = a["val"]
            if av in ("-q", "--quiet", "--console=plain") or (av.startswith("-") and not av.startswith("--") and "q" in av[1:]):
                has_quiet = True
                break
            if av == "--console" and gi + 1 < len(args) and args[gi + 1]["val"] == "plain":
                has_quiet = True
                break
        if not has_quiet:
            edits = [(head_tok["end"], head_tok["end"], " -q")]
            issues.append(
                {
                    "tool": "gradle test",
                    "command": cmd_label,
                    "replacement": "./gradlew test -q",
                    "reason": (
                        "`gradle`/`gradlew test` without `-q`, `--quiet`, or `--console=plain` streams "
                        "dynamic progress/task output into the cached prompt prefix."
                    ),
                    "edits": _abs_edits(edits),
                }
            )
        return issues

    if head_base == "unittest" or (is_py_head and py_mod_name == "unittest"):
        u_args = py_mod_args if is_py_head else args
        verbose_toks = [a for a in u_args if not a["quoted"] and re.fullmatch(r"-(?:v{1,}|-verbose)", a["val"])]
        if verbose_toks:
            edits = [_delete_token_span(seg, vt) for vt in verbose_toks]
            issues.append(
                {
                    "tool": "unittest",
                    "command": cmd_label,
                    "replacement": _apply_local(edits),
                    "reason": (
                        "`unittest -v`/`--verbose` prints every passing test method into context; "
                        "omit `-v` so `unittest` uses the compact dot reporter."
                    ),
                    "edits": _abs_edits(edits),
                }
            )
        return issues

    return issues


def _check_single_command_segment(text: str, raw_command: str | None = None) -> list[dict[str, str]]:
    """Return noisy test-command matches with quiet replacements for a single command segment."""
    hits = analyze_command_segment(text, raw_command=raw_command)
    return [
        {
            "tool": h["tool"],
            "command": h["command"],
            "replacement": h["replacement"],
            "reason": h["reason"],
        }
        for h in hits
    ]


def _split_shell_segments(text: str, depth: int = 0) -> list[str]:
    """Split a shell command line on unquoted &&, ||, ;, |, &, parens, newlines, substitutions, and sh -c args."""
    from .shell_lex import split_shell_segments

    return split_shell_segments(text, depth=depth)


def _check_noisy_command_line(text: str) -> list[dict[str, str]]:
    """Return noisy test-command matches with quiet replacements for a command line."""
    segments = _split_shell_segments(text)
    if not segments:
        return []
    if len(segments) == 1 and segments[0] == text.strip():
        return _check_single_command_segment(text)
    issues: list[dict[str, str]] = []
    for seg in segments:
        issues.extend(_check_single_command_segment(seg, raw_command=seg))
    return issues


def _extract_hook_commands(obj: Any, prefix: str = "") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(obj, dict):
        event_name = str(obj.get("event") or obj.get("hookEventName") or "")
        if event_name == "PreToolUse":
            return found
        if isinstance(obj.get("command"), str):
            found.append((prefix or "command", obj["command"]))
        for k, v in obj.items():
            if k == "PreToolUse":
                continue
            child_prefix = f"{prefix}.{k}" if prefix else str(k)
            found.extend(_extract_hook_commands(v, child_prefix))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            found.extend(_extract_hook_commands(item, f"{prefix}[{idx}]"))
    return found


def _has_trailing_line_continuation(line: str) -> bool:
    stripped_right = line.rstrip("\r\n")
    if not stripped_right.endswith("\\"):
        return False
    count = 0
    for ch in reversed(stripped_right):
        if ch == "\\":
            count += 1
        else:
            break
    return (count % 2) == 1


_MAKEFILE_VAR_RE = re.compile(r"^([A-Za-z0-9_.-]+)\s*(::=|[:+?!=]?=)\s*(.*)$")
_MAKEFILE_TOOL_NAMES = frozenset(
    {"pytest", "py.test", "jest", "vitest", "go", "cargo", "mvn", "mvnw", "gradle", "gradlew", "playwright", "unittest", "python", "python3"}
)


def _is_makefile_path_or_tool_var(lhs: str, rhs: str) -> bool:
    if lhs.strip().lower() in _MAKEFILE_TOOL_NAMES:
        return True
    rhs_clean = rhs.strip().strip("\"'")
    if not rhs_clean:
        return True
    parts = rhs_clean.split()
    if len(parts) == 1 and ("/" in parts[0] or "\\" in parts[0] or parts[0].startswith("$")):
        return True
    return False


def _iter_makefile_logical_lines(raw: str) -> list[tuple[int, str]]:
    """Join Makefile recipe backslash line continuations into (start_lineno, logical_line) pairs."""
    logical: list[tuple[int, str]] = []
    buf: list[str] = []
    start_lineno = 1
    skip_cont = False

    for lineno, ln in enumerate(raw.splitlines(), start=1):
        if skip_cont:
            if not _has_trailing_line_continuation(ln):
                skip_cont = False
            continue
        if not buf:
            stripped = ln.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if not ln.startswith("\t"):
                m_var = _MAKEFILE_VAR_RE.match(stripped)
                if m_var:
                    lhs, _op, rhs = m_var.group(1), m_var.group(2), m_var.group(3)
                    if _is_makefile_path_or_tool_var(lhs, rhs):
                        if _has_trailing_line_continuation(ln):
                            skip_cont = True
                        continue
                    ln = "\t" + rhs
                elif ":" in stripped and not stripped.startswith(";"):
                    if ";" in stripped:
                        after_semi = stripped.split(";", 1)[1].strip()
                        if not after_semi:
                            if _has_trailing_line_continuation(ln):
                                skip_cont = True
                            continue
                        ln = "\t" + after_semi
                    else:
                        if _has_trailing_line_continuation(ln):
                            skip_cont = True
                        continue
            start_lineno = lineno
        if _has_trailing_line_continuation(ln):
            chunk = ln.rstrip("\r\n")[:-1].strip()
            if chunk and not chunk.startswith("#"):
                buf.append(chunk)
            continue
        chunk = ln.strip()
        if chunk and not chunk.startswith("#"):
            buf.append(chunk)
        combined = " ".join(buf).strip()
        buf = []
        if combined and not combined.startswith("#"):
            logical.append((start_lineno, combined))

    if buf:
        combined = " ".join(buf).strip()
        if combined and not combined.startswith("#"):
            logical.append((start_lineno, combined))
    return logical


def _iter_scannable_markdown_lines(raw: str) -> list[tuple[int, str]]:
    """Return affirmative command-bearing lines from AGENTS.md/GEMINI.md, skipping negative-framed lines/blocks."""
    results: list[tuple[int, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    skip_fence = False
    fence_negative_comment = False
    in_negative_section = False
    negative_list_indent: int | None = None
    prev_negative_intro = False

    for lineno, ln in enumerate(raw.splitlines(), start=1):
        stripped = ln.strip()
        fence_match = re.match(r"^\s*(`{3,}|~{3,})", ln)

        if not in_fence and fence_match:
            in_fence = True
            fence_char = fence_match.group(1)[0]
            fence_len = len(fence_match.group(1))
            skip_fence = in_negative_section or prev_negative_intro
            fence_negative_comment = False
            prev_negative_intro = False
            continue

        if in_fence:
            if (
                stripped
                and stripped.startswith(fence_char * fence_len)
                and set(stripped) == {fence_char}
            ):
                in_fence = False
                skip_fence = False
                fence_negative_comment = False
                continue
            if skip_fence:
                continue
            if not stripped:
                fence_negative_comment = False
                continue
            if stripped.startswith("#"):
                fence_negative_comment = bool(NEGATIVE_PROSE_LINE_RE.search(stripped))
                continue
            if fence_negative_comment or NEGATIVE_PROSE_LINE_RE.search(stripped):
                continue
            results.append((lineno, stripped))
            continue

        heading_match = re.match(r"^\s{0,3}#{1,6}\s+(.*)$", ln)
        if heading_match:
            in_negative_section = bool(NEGATIVE_PROSE_HEADING_RE.search(heading_match.group(1)))
            negative_list_indent = None
            prev_negative_intro = False
            continue

        if in_negative_section:
            continue

        if not stripped:
            continue

        indent = len(ln) - len(ln.lstrip(" "))
        if negative_list_indent is not None:
            if indent > negative_list_indent:
                continue
            negative_list_indent = None

        if NEGATIVE_PROSE_LINE_RE.search(stripped):
            if stripped.endswith(":"):
                prev_negative_intro = True
                negative_list_indent = indent
            else:
                prev_negative_intro = False
            continue

        prev_negative_intro = False
        results.append((lineno, stripped))

    return results


def _extract_workflow_run_blocks(raw: str) -> list[tuple[int, str]]:
    """Extract single-line and multiline `run:` shell commands from GitHub Actions YAML."""
    commands: list[tuple[int, str]] = []
    lines = raw.splitlines()
    i = 0
    with_indent: int | None = None
    while i < len(lines):
        ln = lines[i]
        stripped = ln.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        cur_indent = len(ln) - len(ln.lstrip(" "))
        if with_indent is not None:
            if cur_indent <= with_indent:
                with_indent = None
            else:
                i += 1
                continue

        if re.match(r"^\s*(?:-\s*)?with\s*:\s*(?:#.*)?$", ln):
            with_indent = cur_indent
            i += 1
            continue

        m = re.match(r"^(\s*)(?:-\s*)?run\s*:\s*(.*)$", ln)
        if not m:
            m_other_blk = re.match(r"^(\s*)(?:-\s*)?[\w.-]+\s*:\s*[|>][+-]?\d*(?:\s+#.*)?$", ln)
            if m_other_blk:
                blk_base = len(m_other_blk.group(1))
                j = i + 1
                blk_ind: int | None = None
                while j < len(lines):
                    nxt = lines[j]
                    if not nxt.strip():
                        j += 1
                        continue
                    nxt_ind = len(nxt) - len(nxt.lstrip(" "))
                    if blk_ind is None:
                        if nxt_ind <= blk_base:
                            break
                        blk_ind = nxt_ind
                    elif nxt_ind < blk_ind:
                        break
                    j += 1
                i = j
                continue
            i += 1
            continue

        base_indent = len(m.group(1))
        rhs = m.group(2).strip()
        scalar_m = re.match(r"^([|>])([+-])?(\d+)?(?:\s+#.*)?$", rhs)
        if scalar_m:
            style = scalar_m.group(1)
            block_indent: int | None = None
            block_lines: list[tuple[int, str]] = []
            j = i + 1
            while j < len(lines):
                nxt = lines[j]
                if not nxt.strip():
                    if block_indent is not None:
                        block_lines.append((j + 1, ""))
                    j += 1
                    continue
                nxt_indent = len(nxt) - len(nxt.lstrip(" "))
                if block_indent is None:
                    if nxt_indent <= base_indent:
                        break
                    block_indent = nxt_indent
                if nxt_indent < block_indent:
                    break
                block_lines.append((j + 1, nxt[block_indent:]))
                j += 1

            if style == ">":
                para: list[tuple[int, str]] = []

                def _flush_folded_para() -> None:
                    if not para:
                        return
                    folded = " ".join(
                        _strip_yaml_inline_comment(p_txt.rstrip("\\")).strip()
                        for _p_ln, p_txt in para
                        if p_txt.strip() and not p_txt.lstrip().startswith("#")
                    ).strip()
                    if folded:
                        commands.append((para[0][0], folded))
                    para.clear()

                for ln_no, part in block_lines:
                    if not part.strip():
                        _flush_folded_para()
                        continue
                    if part[0].isspace():
                        _flush_folded_para()
                        ind_clean = _strip_yaml_inline_comment(part.rstrip("\\")).strip()
                        if ind_clean and not ind_clean.startswith("#"):
                            commands.append((ln_no, ind_clean))
                        continue
                    if part.lstrip().startswith("#"):
                        continue
                    para.append((ln_no, part))
                _flush_folded_para()
            else:
                buf: list[str] = []
                start_ln = i + 1
                for blk_lineno, blk_text in block_lines:
                    if not buf:
                        blk_stripped = blk_text.strip()
                        if not blk_stripped or blk_stripped.startswith("#"):
                            continue
                        start_ln = blk_lineno
                    if _has_trailing_line_continuation(blk_text):
                        chunk = blk_text.rstrip("\r\n")[:-1].strip()
                        if chunk:
                            buf.append(chunk)
                        continue
                    chunk = _strip_yaml_inline_comment(blk_text).strip()
                    if chunk:
                        buf.append(chunk)
                    combined = " ".join(buf).strip()
                    buf = []
                    if combined and not combined.startswith("#"):
                        commands.append((start_ln, combined))
                if buf:
                    combined = " ".join(buf).strip()
                    if combined and not combined.startswith("#"):
                        commands.append((start_ln, combined))
            i = j
            continue

        cmd_parts: list[str] = []
        cleaned_rhs = _strip_yaml_inline_comment(rhs).strip()
        if len(cleaned_rhs) >= 2 and (
            (cleaned_rhs[0] == '"' and cleaned_rhs[-1] == '"')
            or (cleaned_rhs[0] == "'" and cleaned_rhs[-1] == "'")
        ):
            cleaned_rhs = cleaned_rhs[1:-1].strip()
        if _has_trailing_line_continuation(cleaned_rhs):
            cleaned_rhs = cleaned_rhs[:-1].strip()
        if cleaned_rhs:
            cmd_parts.append(cleaned_rhs)
        j = i + 1
        while j < len(lines):
            nxt = lines[j]
            nxt_stripped = nxt.strip()
            if not nxt_stripped or nxt_stripped.startswith("#"):
                break
            nxt_indent = len(nxt) - len(nxt.lstrip(" "))
            if nxt_indent <= base_indent:
                break
            if re.match(r"^(?:-\s+|\w[\w-]*\s*:)", nxt_stripped):
                break
            part = _strip_yaml_inline_comment(nxt_stripped).strip()
            if _has_trailing_line_continuation(part):
                part = part[:-1].strip()
            if part:
                cmd_parts.append(part)
            j += 1
        combined_single = " ".join(cmd_parts).strip()
        if combined_single and not combined_single.startswith("#"):
            commands.append((i + 1, combined_single))
        i = j

    return commands


_SUBPKG_SKIP_DIRS = frozenset(
    {
        "node_modules",
        "__pycache__",
        "dist",
        "build",
        "target",
        "coverage",
        "out",
        "tmp",
        "vendor",
        "venv",
        "env",
    }
)
_SUBPKG_MANIFEST_NAMES = ("package.json", "pyproject.toml", "pytest.ini", "Makefile")


def _discover_subpackage_manifests(workspace: Path, max_depth: int = 4, max_dirs: int = 2000) -> list[Path]:
    """Bounded walk for nested subpackage manifest files (skipping dot-dirs, node_modules, venv, build, etc.)."""
    found: list[Path] = []
    if not workspace.is_dir():
        return found
    ws_str = os.path.normpath(str(workspace))
    prefix_len = len(ws_str) if ws_str == os.sep else len(ws_str) + 1
    dirs_seen = 0
    for root_str, dirnames, filenames in os.walk(ws_str, topdown=True, followlinks=False):
        dirs_seen += 1
        if dirs_seen > max_dirs:
            dirnames[:] = []
            break
        if root_str == ws_str:
            depth = 0
        else:
            rel_str = root_str[prefix_len:]
            depth = rel_str.count(os.sep) + 1
        fname_set = set(filenames)
        if depth > 0:
            for mname in _SUBPKG_MANIFEST_NAMES:
                if mname in fname_set:
                    found.append(Path(root_str) / mname)
        if depth >= max_depth or (depth > 0 and "SKILL.md" in fname_set):
            dirnames[:] = []
        else:
            dirnames[:] = sorted(
                d for d in dirnames if not d.startswith(".") and d not in _SUBPKG_SKIP_DIRS
            )
    return sorted(found, key=lambda p: p.as_posix())


def _split_ini_inline_comment(text: str) -> tuple[str, str]:
    in_s = False
    in_d = False
    esc = False
    for idx, ch in enumerate(text):
        if esc:
            esc = False
            continue
        if ch == "\\" and (in_s or in_d):
            esc = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch in ("#", ";") and not in_s and not in_d:
            if idx == 0 or text[idx - 1].isspace():
                return text[:idx].rstrip(), text[idx:].strip()
    return text.rstrip(), ""


def run_output_audit(workspace: Path) -> dict[str, Any]:
    findings: list[Finding] = []
    files_checked: list[str] = []

    hooks_agents_path = workspace / ".agents" / "hooks.json"
    hooks_root_path = workspace / "hooks.json"

    target_files = [
        workspace / "package.json",
        workspace / "pyproject.toml",
        workspace / "pytest.ini",
        workspace / "Makefile",
        workspace / "Cargo.toml",
        workspace / "AGENTS.md",
        workspace / "GEMINI.md",
        hooks_agents_path,
    ]
    if hooks_root_path.is_file():
        include_root_hooks = True
        if hooks_agents_path.is_file():
            try:
                if hooks_root_path.read_bytes() == hooks_agents_path.read_bytes():
                    include_root_hooks = False
            except OSError:
                pass
        if include_root_hooks:
            target_files.append(hooks_root_path)

    workflows_dir = workspace / ".github" / "workflows"
    if workflows_dir.is_dir():
        workflow_files = sorted(
            {
                *workflows_dir.glob("*.yml"),
                *workflows_dir.glob("*.yaml"),
            }
        )
        target_files.extend(workflow_files)

    target_files.extend(_discover_subpackage_manifests(workspace))

    seen_paths: set[Path] = set()
    for path in target_files:
        if not path.is_file():
            continue
        resolved_p = path.resolve()
        if resolved_p in seen_paths:
            continue
        seen_paths.add(resolved_p)
        files_checked.append(str(path))
        rel_name = path.relative_to(workspace).as_posix()
        base_name = path.name
        raw = safe_read_text(path)

        if base_name == "package.json":
            try:
                pkg = json.loads(raw)
            except json.JSONDecodeError:
                pkg = None
            if isinstance(pkg, dict) and isinstance(pkg.get("scripts"), dict):
                for script_name, script_cmd in pkg["scripts"].items():
                    if not isinstance(script_cmd, str) or _is_watch_or_interactive_script(str(script_name), script_cmd):
                        continue
                    for hit in _check_noisy_command_line(script_cmd):
                        findings.append(
                            Finding(
                                id="NOISY_COMMAND_OUTPUT",
                                section="output-audit",
                                severity="warn",
                                file=str(path),
                                message=(
                                    f"Noisy `{hit['tool']}` command in `{rel_name}` script "
                                    f"`{script_name}`: `{hit['command']}`. {hit['reason']}"
                                ),
                                recommendation=f"Update `scripts.{script_name}` to use `{hit['replacement']}`.",
                                metrics={"location": f"scripts.{script_name}", **hit},
                            )
                        )
            continue

        if base_name == "pyproject.toml":
            import tomllib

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
                        has_q = bool(re.search(r"(?:^|\s)(?:-q+|--quiet)(?:\s|$)", addopts_str))
                        has_tb = bool(re.search(r"--tb=(?:short|line|no)\b", addopts_str))
                        has_bad_tb = bool(re.search(r"--tb(?:=|\s+)(?:long|native)\b", addopts_str))
                        has_v = bool(re.search(r"(?:^|\s)(?:-v{1,}|--verbose)(?:\s|$)", addopts_str))
                        if has_v or has_bad_tb or not (has_q or has_tb):
                            findings.append(
                                Finding(
                                    id="NOISY_COMMAND_OUTPUT",
                                    section="output-audit",
                                    severity="warn",
                                    file=str(path),
                                    message=(
                                        f"`[tool.pytest.ini_options]` in `{rel_name}` lacks quiet "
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

                    _TOML_META_KEYS = frozenset(
                        {
                            "description",
                            "help",
                            "summary",
                            "doc",
                            "docs",
                            "readme",
                            "comment",
                            "comments",
                            "title",
                            "label",
                            "note",
                            "notes",
                            "authors",
                            "keywords",
                            "classifiers",
                            "urls",
                            "homepage",
                            "repository",
                            "documentation",
                            "changelog",
                        }
                    )

                    def _scan_toml_values(node: Any, key_path: str) -> None:
                        if isinstance(node, dict):
                            for k, v in node.items():
                                if str(k).strip().lower() in _TOML_META_KEYS:
                                    continue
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
                                            f"Noisy `{hit['tool']}` command in `{rel_name}` ({key_path}): "
                                            f"`{hit['command']}`. {hit['reason']}"
                                        ),
                                        recommendation=f"Replace with `{hit['replacement']}`.",
                                        metrics={"location": key_path, **hit},
                                    )
                                )

                    _scan_toml_values(tool_cfg, "tool")
            continue

        if base_name == "pytest.ini":
            has_pytest_section = False
            saw_pytest_section = False
            saw_addopts = False
            ini_lines = raw.splitlines()
            idx_ini = 0
            while idx_ini < len(ini_lines):
                ln = ini_lines[idx_ini]
                stripped = ln.strip()
                if not stripped or stripped.startswith(("#", ";")):
                    idx_ini += 1
                    continue
                sec_hdr = re.sub(r"(\])\s*[#;].*$", r"\1", stripped)
                if sec_hdr.lower() == "[pytest]":
                    has_pytest_section = True
                    saw_pytest_section = True
                    idx_ini += 1
                    continue
                if sec_hdr.startswith("["):
                    has_pytest_section = False
                    idx_ini += 1
                    continue
                if has_pytest_section and re.match(r"^addopts\s*=", stripped, re.IGNORECASE):
                    saw_addopts = True
                    lineno = idx_ini + 1
                    base_ind = len(ln) - len(ln.lstrip(" \t"))
                    val_parts = [_split_ini_inline_comment(stripped.split("=", 1)[1].strip())[0].strip()]
                    j_ini = idx_ini + 1
                    while j_ini < len(ini_lines):
                        nxt_ln = ini_lines[j_ini]
                        nxt_stripped = nxt_ln.strip()
                        if not nxt_stripped or nxt_stripped.startswith(("#", ";")):
                            j_ini += 1
                            continue
                        if nxt_stripped.startswith("["):
                            break
                        nxt_ind = len(nxt_ln) - len(nxt_ln.lstrip(" \t"))
                        if nxt_ind > base_ind:
                            val_parts.append(_split_ini_inline_comment(nxt_stripped)[0].strip())
                            idx_ini = j_ini
                            j_ini += 1
                        else:
                            break
                    val = " ".join(p for p in val_parts if p).strip()
                    has_q = bool(re.search(r"(?:^|\s)(?:-q+|--quiet)(?:\s|$)", val))
                    has_tb = bool(re.search(r"--tb=(?:short|line|no)\b", val))
                    has_bad_tb = bool(re.search(r"--tb(?:=|\s+)(?:long|native)\b", val))
                    has_v = bool(re.search(r"(?:^|\s)(?:-v{1,}|--verbose)(?:\s|$)", val))
                    if has_v or has_bad_tb or not (has_q or has_tb):
                        findings.append(
                            Finding(
                                id="NOISY_COMMAND_OUTPUT",
                                section="output-audit",
                                severity="warn",
                                file=str(path),
                                message=(
                                    f"Noisy `{rel_name}` `addopts` on line {lineno}: `{val}`. "
                                    "Unquiet pytest output bloats subsequent turns."
                                ),
                                recommendation=f"Set `addopts = -q --tb=short` in `{rel_name}`.",
                                metrics={
                                    "tool": "pytest",
                                    "line": lineno,
                                    "command": f"addopts = {val}".strip(),
                                    "replacement": "addopts = -q --tb=short",
                                },
                            )
                        )
                idx_ini += 1
            if saw_pytest_section and not saw_addopts:
                findings.append(
                    Finding(
                        id="NOISY_COMMAND_OUTPUT",
                        section="output-audit",
                        severity="warn",
                        file=str(path),
                        message=f"`{rel_name}` defines `[pytest]` without quiet `addopts`.",
                        recommendation="Add `addopts = -q --tb=short` under `[pytest]`.",
                        metrics={
                            "tool": "pytest",
                            "command": "[pytest] (no addopts)",
                            "replacement": "addopts = -q --tb=short",
                        },
                    )
                )
            continue

        if rel_name in (".agents/hooks.json", "hooks.json"):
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
                                    f"Noisy `{hit['tool']}` command in `{rel_name}` ({loc}): "
                                    f"`{hit['command']}`. {hit['reason']}"
                                ),
                                recommendation=f"Replace command in hook `{loc}` with `{hit['replacement']}`.",
                                metrics={"location": loc, **hit},
                            )
                        )
            continue

        if base_name == "Makefile":
            line_pairs = _iter_makefile_logical_lines(raw)
        elif rel_name in ("AGENTS.md", "GEMINI.md"):
            line_pairs = _iter_scannable_markdown_lines(raw)
        elif rel_name.startswith(".github/workflows/"):
            line_pairs = _extract_workflow_run_blocks(raw)
        else:
            line_pairs = [
                (lineno, ln.strip())
                for lineno, ln in enumerate(raw.splitlines(), start=1)
                if ln.strip() and not ln.strip().startswith("#")
            ]

        for lineno, cmd_text in line_pairs:
            for hit in _check_noisy_command_line(cmd_text):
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
        "findings": [f.to_dict() for f in findings],
    }
