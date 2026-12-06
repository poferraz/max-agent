"""Prompt-audit and output-audit logic for agy_max_audit."""

from __future__ import annotations

import json
import re
import shlex
import tomllib
from dataclasses import asdict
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
    estimate_tokens,
    parse_frontmatter,
    safe_read_text,
)


def run_prompt_audit(workspace: Path, gemini_home: Path) -> dict[str, Any]:
    findings: list[Finding] = []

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

    skill_globs = [
        (workspace / ".agents" / "skills", True),
        (workspace / "skills", True),
        (gemini_home / "skills", False),
        (gemini_home / "config" / "skills", False),
    ]
    scanned_skill_paths: set[Path] = set()
    skills_report: list[dict[str, Any]] = []
    active_skills_by_name: dict[str, dict[str, Any]] = {}

    for root, is_workspace in skill_globs:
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
        "skills": {
            "count": len(skills_report),
            "unique_count": unique_skill_count,
            "shadowed_count": shadowed_skill_count,
            "total_description_est_tokens": total_description_tokens,
            "items": skills_report,
        },
        "mcp": {
            "configs": mcp_configs_scanned,
            "active_servers_count": total_active_mcps,
            "cli_replaceable": cli_replaceable_hits,
            "eager_non_cli": eager_non_cli_hits,
        },
        "findings": [asdict(f) for f in findings],
    }


def _check_single_command_segment(text: str, raw_command: str | None = None) -> list[dict[str, str]]:
    """Return noisy test-command matches with quiet replacements for a single command segment."""
    issues: list[dict[str, str]] = []
    cmd_label = (raw_command or text).strip()

    if re.search(r"\bvitest\b", text):
        if not re.search(r"--reporter(?:=|\s+)(?:dot|basic)\b|--silent\b", text):
            issues.append(
                {
                    "tool": "vitest",
                    "command": cmd_label,
                    "replacement": "vitest run --reporter=dot",
                    "reason": (
                        "`vitest` without `--reporter=dot` prints verbose per-file/per-test output "
                        "under the spill-to-disk threshold into every subsequent turn's prefix."
                    ),
                }
            )

    if re.search(r"\bjest\b", text):
        if not re.search(r"--silent\b|--reporters(?:=|\s+)", text):
            issues.append(
                {
                    "tool": "jest",
                    "command": cmd_label,
                    "replacement": "jest --silent",
                    "reason": (
                        "`jest` without `--silent` or quiet `--reporters` injects verbose passing "
                        "suites and console logs into the cached prefix."
                    ),
                }
            )

    if re.search(r"(?:\bpytest\b|python3?\s+-m\s+pytest\b)", text):
        has_quiet = bool(re.search(r"(?:^|[\s`\"'(=|;&,])(?:-q+|--quiet)(?=$|\s|[`\"'),.;&|])", text))
        has_tb_short = bool(re.search(r"--tb=(?:short|line|no)\b", text))
        has_verbose = bool(re.search(r"(?:^|[\s`\"'(=|;&,])(?:-v{1,3}|--verbose)(?=$|\s|[`\"'),.;&|])", text))
        if has_verbose or not (has_quiet or has_tb_short):
            issues.append(
                {
                    "tool": "pytest",
                    "command": cmd_label,
                    "replacement": "pytest -q --tb=short",
                    "reason": (
                        "Unquiet `pytest` dumps passing progress/headers and full tracebacks under "
                        "the spill-to-disk threshold; pass `-q --tb=short`."
                    ),
                }
            )

    if re.search(r"\bgo\s+test\b", text) and re.search(r"(?:^|[\s`\"'(=|;&])(?:-v)(?=$|\s|[`\"'),.;&|])", text):
        issues.append(
            {
                "tool": "go test",
                "command": cmd_label,
                "replacement": re.sub(r"\s+-v(?=$|\s|[`\"'),.;&|])", "", cmd_label),
                "reason": (
                    "`go test -v` streams every passing subtest line into context; omit `-v` so "
                    "`go test` prints only package summary lines unless a test fails."
                ),
            }
        )

    if re.search(r"\bcargo\s+test\b", text):
        if not re.search(r"(?:^|[\s`\"'(=|;&])(?:-q|--quiet)(?=$|\s|[`\"'),.;&|])", text):
            issues.append(
                {
                    "tool": "cargo test",
                    "command": cmd_label,
                    "replacement": "cargo test -q",
                    "reason": (
                        "`cargo test` without `-q` prints `test ... ok` lines for every passing test; "
                        "use `cargo test -q`."
                    ),
                }
            )

    if re.search(r"\bplaywright\s+test\b", text):
        if not re.search(r"--reporter(?:=|\s+)(?:dot|line|null|json)\b|--quiet\b", text):
            issues.append(
                {
                    "tool": "playwright test",
                    "command": cmd_label,
                    "replacement": "npx playwright test --reporter=dot",
                    "reason": (
                        "`playwright test` without `--reporter=dot` or `--quiet` prints verbose list/step "
                        "lines under the spill-to-disk threshold into every subsequent turn's prefix."
                    ),
                }
            )

    if re.search(r"\bmvn\b[^\n]*\btest\b", text):
        if not re.search(r"(?:^|[\s`\"'(=|;&])(?:-q|--quiet)(?=$|\s|[`\"'),.;&|])", text):
            issues.append(
                {
                    "tool": "mvn test",
                    "command": cmd_label,
                    "replacement": "mvn test -q",
                    "reason": (
                        "`mvn test` without `-q` emits verbose Maven reactor and progress logs into "
                        "the cached prompt prefix."
                    ),
                }
            )

    if re.search(r"(?:\./)?\bgradlew?\b[^\n]*\btest\b", text):
        if not re.search(r"(?:^|[\s`\"'(=|;&])(?:-q|--quiet|--console=plain)(?=$|\s|[`\"'),.;&|])", text):
            issues.append(
                {
                    "tool": "gradle test",
                    "command": cmd_label,
                    "replacement": "./gradlew test -q",
                    "reason": (
                        "`gradle`/`gradlew test` without `-q`, `--quiet`, or `--console=plain` streams "
                        "dynamic progress/task output into the cached prompt prefix."
                    ),
                }
            )

    if re.search(r"\bunittest\b", text) and re.search(
        r"(?:^|[\s`\"'(=|;&])(?:-v{1,3}|--verbose)(?=$|\s|[`\"'),.;&|])", text
    ):
        issues.append(
            {
                "tool": "unittest",
                "command": cmd_label,
                "replacement": re.sub(
                    r"\s+(?:-v{1,3}|--verbose)(?=$|\s|[`\"'),.;&|])", "", cmd_label
                ),
                "reason": (
                    "`unittest -v`/`--verbose` prints every passing test method into context; "
                    "omit `-v` so `unittest` uses the compact dot reporter."
                ),
            }
        )

    return issues


def _split_shell_segments(text: str, depth: int = 0) -> list[str]:
    """Split a shell command line on unquoted &&, ||, ;, |, &, and newlines (plus sh -c args)."""
    segments: list[str] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    escaped = False
    i = 0
    n = len(text)

    while i < n:
        ch = text[i]
        if escaped:
            buf.append(ch)
            escaped = False
            i += 1
            continue
        if ch == "\\" and not in_single:
            buf.append(ch)
            escaped = True
            i += 1
            continue
        if ch == "'" and not in_double:
            if in_single or i == 0 or not text[i - 1].isalnum():
                in_single = not in_single
            buf.append(ch)
            i += 1
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            buf.append(ch)
            i += 1
            continue

        if not in_single and not in_double:
            if text[i : i + 2] in ("&&", "||"):
                seg = "".join(buf).strip()
                if seg:
                    segments.append(seg)
                buf = []
                i += 2
                continue
            if ch in (";", "\n", "|"):
                seg = "".join(buf).strip()
                if seg:
                    segments.append(seg)
                buf = []
                i += 1
                continue
            if ch == "&":
                prev_ch = text[i - 1] if i > 0 else ""
                next_ch = text[i + 1] if i + 1 < n else ""
                if prev_ch not in (">", "<") and next_ch != ">":
                    seg = "".join(buf).strip()
                    if seg:
                        segments.append(seg)
                    buf = []
                    i += 1
                    continue

        buf.append(ch)
        i += 1

    tail = "".join(buf).strip()
    if tail:
        segments.append(tail)

    if depth < 4:
        expanded: list[str] = []
        for seg in segments:
            try:
                toks = shlex.split(seg)
            except ValueError:
                toks = []
            unwrapped = False
            if toks:
                j = 0
                while j < len(toks) and (toks[j].rsplit("/", 1)[-1] in ("env", "command", "nohup", "time", "sudo", "exec") or ("=" in toks[j] and not toks[j].startswith("-"))):
                    j += 1
                if j < len(toks) and toks[j].rsplit("/", 1)[-1] in ("sh", "bash", "zsh", "dash", "ksh"):
                    k = j + 1
                    while k < len(toks):
                        tok = toks[k]
                        if tok == "--":
                            break
                        if tok in ("-o", "+o") and k + 1 < len(toks):
                            k += 2
                            continue
                        if tok.startswith("-") and not tok.startswith("--") and "c" in tok[1:] and k + 1 < len(toks):
                            expanded.extend(_split_shell_segments(toks[k + 1], depth + 1))
                            unwrapped = True
                            break
                        if not tok.startswith("-"):
                            break
                        k += 1
            if not unwrapped:
                expanded.append(seg)
        return expanded
    return segments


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


def _iter_makefile_logical_lines(raw: str) -> list[tuple[int, str]]:
    """Join Makefile backslash line continuations into (start_lineno, logical_line) pairs."""
    logical: list[tuple[int, str]] = []
    buf: list[str] = []
    start_lineno = 1

    for lineno, ln in enumerate(raw.splitlines(), start=1):
        if not buf:
            stripped = ln.strip()
            if not stripped or stripped.startswith("#"):
                continue
            start_lineno = lineno
        if _has_trailing_line_continuation(ln):
            chunk = ln.rstrip("\r\n")[:-1].strip()
            if chunk:
                buf.append(chunk)
            continue
        chunk = ln.strip()
        if chunk:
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
    while i < len(lines):
        ln = lines[i]
        stripped = ln.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        m = re.match(r"^(\s*)(?:-\s*)?run\s*:\s*(.*)$", ln)
        if not m:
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
                folded = " ".join(
                    _strip_yaml_inline_comment(part.rstrip("\\")).strip()
                    for _ln_no, part in block_lines
                    if part.strip() and not part.lstrip().startswith("#")
                ).strip()
                if folded:
                    commands.append((i + 1, folded))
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
                        has_q = bool(re.search(r"(?:^|\s)(?:-q+|--quiet)(?:\s|$)", addopts_str))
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
                    has_q = bool(re.search(r"(?:^|\s)(?:-q+|--quiet)(?:\s|$)", val))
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

        if rel_name == "Makefile":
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
        "findings": [asdict(f) for f in findings],
    }
