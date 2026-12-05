#!/usr/bin/env python3
"""Antigravity (`agy`) context-hygiene, noisy-output, routing, safety, and transcript auditor.

Zero-dependency Python 3.12 CLI adapting Lydia Hallie's token & KV-cache
optimization framework plus Burnrate routing fences and Reversibility safety
gates to Google Antigravity (`AGENTS.md`, `GEMINI.md`, `.agents/rules/*.md`,
`rules/*.md`, `agents/*.md`, `hooks.json`, `plugin.json`, Skills, `/mcp`, and
`transcript.jsonl`).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shlex
import sys
import tomllib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

ALWAYS_ON_SINGLE_LIMIT = 500
ALWAYS_ON_COMBINED_LIMIT = 1000
RULES_COMBINED_TOKEN_LIMIT = 20000
SKILL_BODY_LIMIT = 5000
SKILL_DESC_COMBINED_LIMIT = 4000
ANTIGRAVITY_FILE_BYTE_CAP = 24000
MCP_HIGH_SERVER_COUNT = 5
ENDLESS_SESSION_TURN_LIMIT = 30
LARGE_TOOL_OUTPUT_CHAR_LIMIT = 4000
LARGE_TOOL_OUTPUT_TOKEN_LIMIT = 1000
HIGH_DEPTH_SWAP_CONTEXT_LIMIT = 120000
ORCHESTRATOR_MIN_BURST_TURNS = 10
PING_PONG_MAX_TURNS_BETWEEN_SWAPS = 3
ROUTE_MIN_EDIT_CMD_STEPS = 8
ROUTE_TELEPHONE_CHAR_LIMIT = 3000
ROUTE_TELEPHONE_MIN_COUNT = 3
ROUTE_SWARM_MIN_WORKERS = 3

ALWAYS_ON_EDIT_TOOLS = {
    "write_file",
    "write_to_file",
    "edit_file",
    "replace_file_content",
    "multi_replace_file_content",
    "WRITE_FILE",
    "WRITE_TO_FILE",
    "EDIT_FILE",
}

EDIT_ONLY_TOOLS = {
    "write_file",
    "edit_file",
    "replace_file_content",
    "multi_replace_file_content",
    "write_to_file",
}

EDIT_ONLY_STEP_TYPES = {
    "EDIT_FILE",
    "WRITE_FILE",
    "WRITE_TO_FILE",
    "REPLACE_FILE_CONTENT",
    "MULTI_REPLACE_FILE_CONTENT",
}

EDIT_OR_CMD_TOOLS = EDIT_ONLY_TOOLS | {"run_command"}
EDIT_OR_CMD_STEP_TYPES = EDIT_ONLY_STEP_TYPES | {"RUN_COMMAND"}

UNSAFE_AGENT_WRITE_TOOLS = EDIT_ONLY_TOOLS | {"write", "edit", "multiedit"}

BROAD_READ_TOOL_TYPES = {
    "GREP_SEARCH",
    "FIND_BY_NAME",
    "LIST_DIRECTORY",
    "VIEW_FILE",
    "READ_FILE",
    "SEARCH_WEB",
}

BROAD_READ_TOOL_NAMES = {
    "grep_search",
    "find_by_name",
    "list_dir",
    "list_directory",
    "view_file",
    "read_file",
    "search_web",
    "read_url_content",
    "glob",
    "grep",
    "read",
    "ripgrep",
}

HOOK_EVENT_NAMES = (
    "SessionStart",
    "PreToolUse",
    "PostToolUse",
    "Stop",
    "PreInvocation",
    "Notification",
    "UserPromptSubmit",
)

EXIT_CODE_2_RE = re.compile(
    r"(?:\bsys\.exit\(\s*2\s*\)|\bos\._exit\(\s*2\s*\)|process\.exit\(\s*2\s*\)|"
    r"\braise\s+SystemExit\(\s*2\s*\)|\bSystemExit\(\s*2\s*\)|\bquit\(\s*2\s*\)|\bexit\s+2\b|\bexit\(\s*2\s*\))"
)

FALLBACK_HEAVY_REASONING_RE = re.compile(
    r"\b(architect(?:ure|ural|s)?|rfc(?:s)?|design doc(?:s)?|formal proof(?:s)?|theorem(?:s)?|"
    r"benchmark(?:s)?|eval(?:s|uation)?|race condition(?:s)?|deadlock(?:s)?|memory leak(?:s)?|"
    r"root cause|security audit(?:s)?|threat model(?:s|ing)?|cryptograph[a-z]*|"
    r"algorithm(?:ic|s)?|science|scientific|physics|math(?:ematics|ematical)?|"
    r"migration plan(?:s)?|postmortem(?:s)?)\b",
    re.IGNORECASE,
)
FALLBACK_TRIVIAL_OVERRIDE_RE = re.compile(
    r"(?:^\s*(?:rename|format\s+(?:the\s+|this\s+)?(?:code|file|files|doc|docs|markdown)\b|"
    r"update\s+(?:button|padding|alignment|label|copy|whitespace)\b)"
    r"|\b(?:fix\s+(?:a\s+|the\s+)?typos?|typos?|rename\s+(?:var|variable|helper|function|method|symbol|file|foo|bar)|"
    r"commit\s+message|pr\s+description|changelog|gitignore|quick\s+question|one-liner|"
    r"lint\s+fix|prettier|eslint|what\s+does|how\s+do\s+i|explain\s+this\s+line|"
    r"syntax\s+check|check\s+syntax|spelling|whitespace)\b)",
    re.IGNORECASE,
)
FALLBACK_LIGHT_OR_ORCHESTRATED_MODEL_RE = re.compile(
    r"(?:^|[-_/\s.()])(orchestrator|hydrogen|flash|lite|haiku|mini|nano|low|medium)(?:$|[-_/\s.()])",
    re.IGNORECASE,
)
FALLBACK_XHIGH_OR_MAX_RE = re.compile(
    r"(?:^|[-_/\s.()])(xhigh|extra[-_ ]?high|max)(?:$|[-_/\s.()])",
    re.IGNORECASE,
)
FALLBACK_HEAVY_STANDALONE_RE = re.compile(
    r"(?:^|[-_/\s.()])(neon|carbon|argon|opus|fable|mythos|pro|gpt-5|gpt-6)(?:$|[-_/\s.()])",
    re.IGNORECASE,
)

POINTER_TARGET_RE = re.compile(r"\.agents/(?:rules|skills)/")
NEGATIVE_PROSE_LINE_RE = re.compile(
    r"(?:\b(?:never|don['’]?t|do\s+not|avoid|without|instead\s+of|anti-?patterns?)\b|\b(?:bad|noisy)\s*:)",
    re.IGNORECASE,
)
NEGATIVE_PROSE_HEADING_RE = re.compile(
    r"(?:\b(?:never|don['’]?t|do\s+not|not\s+to\s+(?:run|use|do|call|invoke)|avoid|"
    r"prohibited|forbidden|disallowed|banned|anti-?patterns?)\b|\b(?:bad|noisy)\s*:)",
    re.IGNORECASE,
)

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


def _strip_yaml_inline_comment(text: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(text):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_double:
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if idx == 0 or text[idx - 1].isspace():
                return text[:idx].rstrip()
    return text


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
        val_raw = rest.strip()
        val = _strip_yaml_inline_comment(val_raw).strip()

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

        # Empty value (or comment-only value) followed by indented `- item` list or nested keys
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
                    item_val = _strip_yaml_quotes(_strip_yaml_inline_comment(nxt_stripped[2:]))
                    if item_val:
                        items_list.append(item_val)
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
                    cont_clean = _strip_yaml_inline_comment(nxt_stripped).strip()
                    if not cont_clean:
                        break
                    cont_parts.append(cont_clean)
                    j += 1
                else:
                    break
            data[key] = " ".join(p for p in cont_parts if p)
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


def _is_short_pointer_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped or len(stripped) > 180:
        return False
    return bool(POINTER_TARGET_RE.search(stripped))


def _filter_section_for_situational_check(heading: str, block: str) -> str:
    lines = block.splitlines()
    if not lines:
        return ""
    if heading != "(top)":
        heading_line = lines[0]
        body_lines = lines[1:]
    else:
        heading_line = ""
        body_lines = lines

    non_empty_body = [ln for ln in body_lines if ln.strip()]
    non_pointer_body = [ln for ln in non_empty_body if not _is_short_pointer_line(ln)]
    pointer_body = [ln for ln in non_empty_body if _is_short_pointer_line(ln)]

    if pointer_body and not non_pointer_body:
        return ""

    kept: list[str] = []
    if heading_line:
        kept.append(heading_line)
    kept.extend(non_pointer_body)
    return "\n".join(kept)


def _normalize_str_list(val: Any) -> list[str]:
    """Normalize YAML frontmatter list or comma-separated string into clean strings."""
    if isinstance(val, list):
        return [str(item).strip() for item in val if str(item).strip()]
    if isinstance(val, str):
        return [part.strip() for part in val.split(",") if part.strip()]
    return []


def _load_session_fence_module() -> Any | None:
    """Safely load sibling session_fence.py without hard import coupling."""
    fence_path = Path(__file__).resolve().parent / "session_fence.py"
    if not fence_path.is_file():
        return None
    try:
        spec = importlib.util.spec_from_file_location("_agy_session_fence", str(fence_path))
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


def _get_session_fence_patterns() -> tuple[re.Pattern[str], re.Pattern[str], re.Pattern[str], re.Pattern[str]]:
    mod = _load_session_fence_module()
    if mod is not None:
        heavy_r = getattr(mod, "HEAVY_REASONING_RE", FALLBACK_HEAVY_REASONING_RE)
        light_m = getattr(mod, "LIGHT_OR_ORCHESTRATED_MODEL_RE", FALLBACK_LIGHT_OR_ORCHESTRATED_MODEL_RE)
        xhigh_m = getattr(mod, "XHIGH_OR_MAX_RE", FALLBACK_XHIGH_OR_MAX_RE)
        heavy_s = getattr(mod, "HEAVY_STANDALONE_RE", FALLBACK_HEAVY_STANDALONE_RE)
        return heavy_r, light_m, xhigh_m, heavy_s
    return (
        FALLBACK_HEAVY_REASONING_RE,
        FALLBACK_LIGHT_OR_ORCHESTRATED_MODEL_RE,
        FALLBACK_XHIGH_OR_MAX_RE,
        FALLBACK_HEAVY_STANDALONE_RE,
    )


def _is_heavy_reasoning_prompt(prompt: str) -> bool:
    mod = _load_session_fence_module()
    if mod is not None and hasattr(mod, "is_heavy_reasoning_prompt"):
        try:
            return bool(mod.is_heavy_reasoning_prompt(prompt))
        except Exception:
            pass
    if not prompt or not FALLBACK_HEAVY_REASONING_RE.search(prompt):
        return False
    if FALLBACK_TRIVIAL_OVERRIDE_RE.search(prompt):
        return False
    return True


def _resolve_workspace_relpath(workspace: Path, rel: str) -> Path | None:
    try:
        ws_root = workspace.resolve()
        candidate = (workspace / rel).resolve()
        candidate.relative_to(ws_root)
        return candidate
    except (OSError, ValueError):
        return None


def _discover_agents(workspace: Path) -> list[dict[str, Any]]:
    """Safely inspect agents/*.md and .agents/agents/*.md frontmatter (skipping CONTEXT.md / _index.md)."""
    agent_dirs: list[Path] = [workspace / "agents", workspace / ".agents" / "agents"]
    explicit_agent_files: list[Path] = []

    plugin_path = workspace / "plugin.json"
    if plugin_path.is_file():
        try:
            pdata = json.loads(safe_read_text(plugin_path))
        except json.JSONDecodeError:
            pdata = None
        if isinstance(pdata, dict):
            agents_cfg = pdata.get("agents")
            if isinstance(agents_cfg, str) and agents_cfg.strip():
                cand = _resolve_workspace_relpath(workspace, agents_cfg.strip())
                if cand is not None:
                    if cand.is_dir():
                        agent_dirs.append(cand)
                    elif cand.is_file() and cand.suffix == ".md":
                        explicit_agent_files.append(cand)
            elif isinstance(agents_cfg, list):
                for item in agents_cfg:
                    if isinstance(item, str) and item.strip():
                        cand = _resolve_workspace_relpath(workspace, item.strip())
                        if cand is not None:
                            if cand.is_dir():
                                agent_dirs.append(cand)
                            elif cand.is_file() and cand.suffix == ".md":
                                explicit_agent_files.append(cand)

    candidate_files: list[Path] = list(explicit_agent_files)
    for adir in agent_dirs:
        if adir.is_dir():
            candidate_files.extend(sorted(adir.glob("*.md")))

    seen: set[Path] = set()
    items: list[dict[str, Any]] = []
    for agent_md in candidate_files:
        if not agent_md.is_file():
            continue
        if agent_md.name in ("CONTEXT.md", "_index.md"):
            continue
        resolved = agent_md.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)

        raw = safe_read_text(agent_md)
        fm, _body, has_fm = parse_frontmatter(raw)
        tools = _normalize_str_list(fm.get("tools"))
        disallowed_tools = _normalize_str_list(fm.get("disallowedTools"))
        model_val = str(fm.get("model") or "").strip()
        agent_name = str(fm.get("name") or agent_md.stem).strip()
        description = str(fm.get("description") or "").strip()
        cmd_policy = str(fm.get("commandExecutionPolicy") or "").strip()

        items.append(
            {
                "name": agent_name,
                "stem": agent_md.stem,
                "path": str(agent_md),
                "has_frontmatter": has_fm,
                "model": model_val,
                "description": description,
                "tools": tools,
                "disallowed_tools": disallowed_tools,
                "command_execution_policy": cmd_policy,
                "bytes": len(raw.encode("utf-8")),
                "est_tokens": estimate_tokens(raw),
            }
        )
    return items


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

    # 2. Duplicate Global GEMINI.md (and AGENTS.md) Cold-Start Trap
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

    # Check .agents/rules/*.md, ~/.gemini/config/rules/*.md, and workspace/rules/*.md (when plugin.json exists)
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

    # 4. Skills Health (check all SKILL.md on disk; deduplicate catalog description tokens by skill_name)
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

    # 1. vitest without --reporter=dot (or --reporter dot / --reporter=basic / --silent)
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

    # 2. jest without --silent / --reporters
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

    # 3. pytest without -q/--quiet/--tb=short/--tb=line (or explicitly with -v/-vv)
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

    # 4. go test with -v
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

    # 5. cargo test without -q / --quiet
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

    # 6. playwright test without --reporter=dot|line|null|json or --quiet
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

    # 7. mvn test without -q / --quiet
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

    # 8. gradle / gradlew test without -q / --quiet / --console=plain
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

    # 9. unittest with -v / --verbose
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
    # Odd number of trailing backslashes means the final backslash escapes the newline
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

        # Single-line or wrapped plain scalar `run: ...`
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


def _extract_always_on_edit_targets(record: dict[str, Any]) -> list[tuple[str, str]]:
    """Return list of (tool_name, target_path) for any edit tool call/step targeting AGENTS.md or GEMINI.md."""
    path_keys = (
        "TargetFile",
        "target_file",
        "path",
        "Path",
        "file",
        "file_path",
        "filePath",
        "AbsolutePath",
        "absolute_path",
    )

    def _find_path(mapping: Any) -> str | None:
        if not isinstance(mapping, dict):
            return None
        for key in path_keys:
            val = mapping.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
        return None

    def _is_always_on_md(target: str) -> bool:
        basename = target.replace("\\", "/").rstrip("/").split("/")[-1]
        return basename in ("AGENTS.md", "GEMINI.md")

    def _parse_args(raw_args: Any) -> dict[str, Any] | None:
        if isinstance(raw_args, dict):
            return raw_args
        if isinstance(raw_args, str):
            try:
                parsed = json.loads(raw_args)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                return None
        return None

    hits: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def _check_call(tname: str, container: dict[str, Any]) -> None:
        if tname not in ALWAYS_ON_EDIT_TOOLS:
            return
        for candidate in (
            _parse_args(container.get("args")),
            _parse_args(container.get("arguments")),
            _parse_args(container.get("input")),
            container,
        ):
            target = _find_path(candidate)
            if target and _is_always_on_md(target):
                pair = (tname, target)
                if pair not in seen:
                    seen.add(pair)
                    hits.append(pair)
                break

    for list_key in ("tool_calls", "toolCalls"):
        tcalls = record.get(list_key)
        if isinstance(tcalls, list):
            for tc in tcalls:
                if isinstance(tc, dict):
                    tname = str(tc.get("name") or tc.get("tool") or "")
                    _check_call(tname, tc)

    tc_single = record.get("toolCall")
    if isinstance(tc_single, dict):
        tname = str(tc_single.get("name") or tc_single.get("tool") or "")
        _check_call(tname, tc_single)

    rec_type = str(record.get("type", "")).upper()
    step_tool = str(record.get("tool_name") or record.get("tool") or rec_type)
    if step_tool in ALWAYS_ON_EDIT_TOOLS or rec_type in ALWAYS_ON_EDIT_TOOLS:
        effective_name = step_tool if step_tool in ALWAYS_ON_EDIT_TOOLS else rec_type
        for candidate in (
            record,
            _parse_args(record.get("args")),
            _parse_args(record.get("arguments")),
            _parse_args(record.get("input")),
            record.get("metadata"),
        ):
            target = _find_path(candidate)
            if target and _is_always_on_md(target):
                pair = (effective_name, target)
                if pair not in seen:
                    seen.add(pair)
                    hits.append(pair)
                break

    return hits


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
        effort_swaps = 0
        last_effort: str | None = None
        logged_input_tokens = 0
        logged_output_tokens = 0
        logged_cache_read_tokens = 0
        last_logged_context: int | None = None

        current_segment: dict[str, Any] | None = None
        model_swaps: list[dict[str, Any]] = []
        pending_swap_turn = False
        pending_swap_for_tokens: dict[str, Any] | None = None
        swap_turn_input_tokens: list[int] = []
        steady_turn_input_tokens: list[int] = []

        pending_always_on_edit: dict[str, Any] | None = None
        mid_session_always_on_edits: list[dict[str, Any]] = []

        for idx, (line_bytes, rec) in enumerate(parsed_records):
            step_idx = rec.get("step_index", idx)
            rec_type = str(rec.get("type", "")).upper()
            role = str(rec.get("role", "")).lower()
            source = str(rec.get("source", "")).upper()

            is_user = rec_type == "USER_INPUT" or role == "user" or source == "USER_EXPLICIT"
            is_model = rec_type == "PLANNER_RESPONSE" or role == "assistant" or source == "MODEL"
            is_compaction = rec_type in COMPACTION_RESET_TYPES or str(rec.get("event", "")).lower() in ("compact", "clear")

            if is_user:
                user_turns += 1
            if is_model:
                model_turns += 1
            if "turn" in rec:
                try:
                    explicit_turns.add(int(rec["turn"]))
                except (TypeError, ValueError):
                    pass
            current_turn = max(1, len(explicit_turns), user_turns, model_turns)

            in_tok_raw = rec.get("input_tokens")
            out_tok_raw = rec.get("output_tokens")
            cache_tok_raw = rec.get("cache_read_tokens")
            has_in_tok = isinstance(in_tok_raw, int) and in_tok_raw >= 0
            has_cache_tok = isinstance(cache_tok_raw, int) and cache_tok_raw >= 0
            if has_in_tok:
                logged_input_tokens += in_tok_raw
            if isinstance(out_tok_raw, int) and out_tok_raw >= 0:
                logged_output_tokens += out_tok_raw
            if has_cache_tok:
                logged_cache_read_tokens += cache_tok_raw

            logged_turn_context: int | None = None
            if has_in_tok or has_cache_tok:
                logged_turn_context = (in_tok_raw if has_in_tok else 0) + (cache_tok_raw if has_cache_tok else 0)
                last_logged_context = logged_turn_context

            if is_compaction:
                compaction_resets += 1
                pending_always_on_edit = None
            elif is_model and pending_always_on_edit is not None:
                mid_session_always_on_edits.append(
                    {
                        **pending_always_on_edit,
                        "subsequent_model_turn": current_turn,
                        "subsequent_step_index": step_idx,
                    }
                )
                pending_always_on_edit = None

            if current_turn > 1:
                edit_targets = _extract_always_on_edit_targets(rec)
                if edit_targets and pending_always_on_edit is None:
                    tname, target_path = edit_targets[0]
                    pending_always_on_edit = {
                        "step_index": step_idx,
                        "turn": current_turn,
                        "tool": tname,
                        "path": target_path,
                    }

            subagent_calls += _count_subagent_calls(rec)

            # Compute step size & trajectory before evaluating cumulative context depth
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

            # Check model/effort transitions
            model, effort = _extract_model_and_effort(rec)
            model_swapped_here = False
            effort_swapped_here = False

            if model:
                if model not in models_observed:
                    models_observed.append(model)
                if current_segment is None:
                    current_segment = {
                        "model": model,
                        "start_turn": current_turn,
                        "end_turn": current_turn,
                        "turns_set": {current_turn},
                        "entry_swap": None,
                    }
                elif model != current_segment["model"]:
                    model_swapped_here = True
                    model_or_effort_swaps += 1
                    prev_segment = current_segment
                    if logged_turn_context is not None:
                        swap_ctx = logged_turn_context
                    elif last_logged_context is not None and rec_type == "USER_SETTINGS_CHANGE":
                        swap_ctx = last_logged_context
                    else:
                        swap_ctx = cumulative_est_tokens

                    turns_since_prev = (
                        max(1, prev_segment["turn_count"])
                        if prev_segment["entry_swap"] is not None
                        else None
                    )
                    swap_event = {
                        "from_model": prev_segment["model"],
                        "to_model": model,
                        "turn": current_turn,
                        "step_index": step_idx,
                        "context_tokens": swap_ctx,
                        "has_logged_context": logged_turn_context is not None,
                        "turns_since_prev_swap": turns_since_prev,
                        "into_segment_turns": 1,
                    }
                    if prev_segment["entry_swap"] is not None:
                        prev_segment["entry_swap"]["into_segment_turns"] = prev_segment["turn_count"]
                    model_swaps.append(swap_event)
                    current_segment = {
                        "model": model,
                        "start_turn": current_turn,
                        "end_turn": current_turn,
                        "turns_set": {current_turn},
                        "entry_swap": swap_event,
                    }
                else:
                    current_segment["end_turn"] = current_turn
                    current_segment["turns_set"].add(current_turn)
                current_segment["turn_count"] = len(current_segment["turns_set"])

            if effort:
                if effort not in efforts_observed:
                    efforts_observed.append(effort)
                if last_effort is not None and effort != last_effort:
                    effort_swapped_here = True
                    effort_swaps += 1
                    model_or_effort_swaps += 1
                last_effort = effort

            if model_swapped_here or effort_swapped_here:
                pending_swap_turn = True
                if model_swapped_here:
                    pending_swap_for_tokens = model_swaps[-1]

            if has_in_tok and (is_model or model_swapped_here or effort_swapped_here):
                if pending_swap_turn:
                    swap_turn_input_tokens.append(in_tok_raw)
                    if pending_swap_for_tokens is not None and not pending_swap_for_tokens["has_logged_context"]:
                        pending_swap_for_tokens["context_tokens"] = logged_turn_context
                        pending_swap_for_tokens["has_logged_context"] = True
                    pending_swap_turn = False
                    pending_swap_for_tokens = None
                else:
                    steady_turn_input_tokens.append(in_tok_raw)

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

        if current_segment is not None and current_segment["entry_swap"] is not None:
            current_segment["entry_swap"]["into_segment_turns"] = current_segment["turn_count"]

        ping_pong_events = [
            s
            for s in model_swaps
            if s["context_tokens"] >= HIGH_DEPTH_SWAP_CONTEXT_LIMIT
            and s["turns_since_prev_swap"] is not None
            and s["turns_since_prev_swap"] <= PING_PONG_MAX_TURNS_BETWEEN_SWAPS
        ]
        ping_pong_swaps = len(ping_pong_events)
        healthy_orchestrator_bursts = sum(
            1
            for s in model_swaps
            if s["context_tokens"] < HIGH_DEPTH_SWAP_CONTEXT_LIMIT
            and s["into_segment_turns"] >= ORCHESTRATOR_MIN_BURST_TURNS
        )
        peak_swap_context_tokens = max((int(s["context_tokens"]) for s in model_swaps), default=0)

        uncached_spike_ratio: float | None = None
        swap_excess_uncached_tokens = 0
        if swap_turn_input_tokens and steady_turn_input_tokens:
            steady_mean = sum(steady_turn_input_tokens) / len(steady_turn_input_tokens)
            swap_mean = sum(swap_turn_input_tokens) / len(swap_turn_input_tokens)
            if steady_mean > 0:
                uncached_spike_ratio = round(swap_mean / steady_mean, 2)
                swap_excess_uncached_tokens = int(sum(max(0.0, t - steady_mean) for t in swap_turn_input_tokens))

        only_healthy_orchestrator_swaps = (
            len(efforts_observed) <= 1
            and effort_swaps == 0
            and len(model_swaps) > 0
            and healthy_orchestrator_bursts >= 1
            and ping_pong_swaps == 0
            and all(
                s["context_tokens"] < HIGH_DEPTH_SWAP_CONTEXT_LIMIT
                and s["into_segment_turns"] >= ORCHESTRATOR_MIN_BURST_TURNS
                for s in model_swaps
            )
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
            "ping_pong_swaps": ping_pong_swaps,
            "healthy_orchestrator_bursts": healthy_orchestrator_bursts,
            "peak_swap_context_tokens": peak_swap_context_tokens,
            "uncached_spike_ratio": uncached_spike_ratio,
            "swap_excess_uncached_tokens": swap_excess_uncached_tokens,
            "mid_session_always_on_edits": len(mid_session_always_on_edits),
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

        if model_or_effort_swaps > 0 and not only_healthy_orchestrator_swaps:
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
                        "peak_swap_context_tokens": peak_swap_context_tokens,
                        "uncached_spike_ratio": uncached_spike_ratio,
                    },
                )
            )

        if ping_pong_swaps > 0:
            findings.append(
                Finding(
                    id="HIGH_DEPTH_PING_PONG_SWAP",
                    section="session-autopsy",
                    severity="warn",
                    file=str(t_path),
                    message=(
                        f"Session `{session_id}` hit {ping_pong_swaps} high-depth (`>=120K` context, `<=3`-turn) "
                        f"ping-pong model swap(s) (peak swap context: {peak_swap_context_tokens:,} tokens; "
                        f"uncached spike ratio: {uncached_spike_ratio}x)."
                    ),
                    recommendation=(
                        "Run warm `/compact <next-step>` before frontier hand-backs above `120K-150K`, "
                        "or lock standalone `Gemini 4 Neon` for deep multi-file debugging."
                    ),
                    metrics={
                        "session_id": session_id,
                        "ping_pong_swaps": ping_pong_swaps,
                        "peak_swap_context_tokens": peak_swap_context_tokens,
                        "uncached_spike_ratio": uncached_spike_ratio,
                    },
                )
            )

        if mid_session_always_on_edits:
            edited_paths = sorted({e["path"] for e in mid_session_always_on_edits})
            findings.append(
                Finding(
                    id="MID_SESSION_ALWAYS_ON_EDIT",
                    section="session-autopsy",
                    severity="warn",
                    file=str(t_path),
                    message=(
                        f"Session `{session_id}` edited always-on instruction file(s) mid-session "
                        f"({', '.join(edited_paths)}) across {len(mid_session_always_on_edits)} uncompacted "
                        "continuation(s), wiping the downstream Turn N+1 KV-cache prefix."
                    ),
                    recommendation=(
                        "Run warm `/compact <next-step>` immediately after editing `AGENTS.md` or `GEMINI.md` "
                        "mid-session, or stage rule updates inside `.agents/rules/*.md` / `SKILL.md` bodies."
                    ),
                    metrics={
                        "session_id": session_id,
                        "edits": len(mid_session_always_on_edits),
                        "paths": edited_paths,
                        "events": mid_session_always_on_edits[:10],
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


def _extract_tool_calls_from_record(rec: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """Extract normalized (tool_name_lower, args_dict) pairs from a transcript record."""
    calls: list[tuple[str, dict[str, Any]]] = []

    def _parse_args(raw_args: Any) -> dict[str, Any]:
        if isinstance(raw_args, dict):
            return raw_args
        if isinstance(raw_args, str):
            try:
                parsed = json.loads(raw_args)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                return {}
        return {}

    def _add_call(obj: Any) -> None:
        if not isinstance(obj, dict):
            return
        name = str(obj.get("name") or obj.get("tool") or obj.get("tool_name") or "").strip().lower()
        if not name:
            return
        args = _parse_args(obj.get("args") or obj.get("arguments") or obj.get("input"))
        calls.append((name, args))

    for list_key in ("tool_calls", "toolCalls"):
        raw_list = rec.get(list_key)
        if isinstance(raw_list, list):
            for tc in raw_list:
                _add_call(tc)

    if isinstance(rec.get("toolCall"), dict):
        _add_call(rec["toolCall"])

    return calls


def _extract_target_path_from_mapping(mapping: Any) -> str | None:
    if not isinstance(mapping, dict):
        return None
    for key in (
        "TargetFile",
        "target_file",
        "AbsolutePath",
        "absolute_path",
        "FilePath",
        "file_path",
        "Path",
        "path",
        "file",
    ):
        val = mapping.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


def _norm_edit_target(path: str) -> str:
    norm = path.replace("\\", "/").strip()
    if norm.startswith("./"):
        norm = norm[2:]
    return norm


def _evaluate_preflight_route(
    prompt_text: str | None,
    model_name: str | None,
) -> dict[str, Any] | None:
    if prompt_text is None and model_name is None:
        return None

    prompt = (prompt_text or "").strip()
    model = (model_name or "").strip()
    heavy_reasoning_re, light_model_re, xhigh_re, heavy_standalone_re = _get_session_fence_patterns()

    fence_result: dict[str, Any] = {}
    fence_mod = _load_session_fence_module()
    if fence_mod is not None and hasattr(fence_mod, "evaluate_session"):
        try:
            res = fence_mod.evaluate_session({"modelName": model, "lastUserInput": prompt}, env={})
            if isinstance(res, dict):
                fence_result = res
        except Exception:
            fence_result = {}

    ephemeral_msg = ""
    steps = fence_result.get("injectSteps")
    if isinstance(steps, list) and steps and isinstance(steps[0], dict):
        msg = steps[0].get("ephemeralMessage")
        if isinstance(msg, str):
            ephemeral_msg = msg

    is_heavy_reasoning = _is_heavy_reasoning_prompt(prompt)
    has_xhigh_model = bool(model and xhigh_re.search(model))
    has_xhigh_prompt = bool(re.search(r"(?:^|\s)(?:/effort\s+xhigh|--effort(?:=|\s+)xhigh)\b", prompt, re.IGNORECASE))
    is_light_or_orch = bool(model and light_model_re.search(model) and not has_xhigh_model)
    is_frontier = bool(model and heavy_standalone_re.search(model) and not is_light_or_orch)

    return {
        "model": model,
        "prompt_provided": bool(prompt),
        "is_heavy_reasoning": is_heavy_reasoning,
        "is_light_or_orchestrated": is_light_or_orch,
        "is_frontier_standalone": is_frontier,
        "xhigh_overprovisioning": bool((has_xhigh_model or has_xhigh_prompt) and not is_heavy_reasoning),
        "fence_triggered": bool(ephemeral_msg),
        "ephemeral_message": ephemeral_msg,
    }


def run_route_audit(
    workspace: Path,
    transcripts_dir: Path | None = None,
    extra_transcript_dirs: list[Path] | None = None,
    prompt_text: str | None = None,
    model_name: str | None = None,
) -> dict[str, Any]:
    findings: list[Finding] = []
    heavy_reasoning_re, light_model_re, xhigh_re, heavy_standalone_re = _get_session_fence_patterns()

    # 1. Pre-flight routing diagnosis via --model / --prompt
    preflight_info = _evaluate_preflight_route(prompt_text, model_name)
    if preflight_info and preflight_info["xhigh_overprovisioning"]:
        findings.append(
            Finding(
                id="XHIGH_OVERPROVISIONING",
                section="route-audit",
                severity="warn",
                file=str(workspace),
                message=(
                    f"Pre-flight model/effort `{preflight_info['model'] or 'xhigh'}` uses `xhigh`/`max` "
                    "on a routine or non-architecture prompt (+72% quota burn vs `high`)."
                ),
                recommendation=(
                    "Switch to `/effort high` (`~42%` savings) for coding/debugging or `Hydrogen`/`--effort low` "
                    "for trivial edits; offload broad reads to `@repo-scout` (`flash`)."
                ),
                metrics={
                    "source": "preflight",
                    "model": preflight_info["model"],
                    "quota_burn_delta": "+72%",
                },
            )
        )

    # 2. Agent definitions (`agents/*.md` / `.agents/agents/*.md`) model & tool tier check
    agents_report = _discover_agents(workspace)
    for agent in agents_report:
        role_blob = f"{agent['stem']} {agent['name']} {agent['description']}"
        is_read_only_role = bool(
            re.search(r"\b(?:scout|reviewer|review|auditor|audit|read[- ]?only|readonly)\b", role_blob, re.IGNORECASE)
            or agent["command_execution_policy"].lower() == "off"
        )
        if not is_read_only_role:
            continue

        model_val = agent["model"]
        has_frontier_model = bool(
            model_val
            and (heavy_standalone_re.search(model_val) or xhigh_re.search(model_val))
            and not light_model_re.search(model_val)
        )
        unsafe_write_tools = [t for t in agent["tools"] if t.lower() in UNSAFE_AGENT_WRITE_TOOLS]

        if has_frontier_model or unsafe_write_tools:
            reasons: list[str] = []
            if has_frontier_model:
                reasons.append(f"uses frontier model `{model_val}` instead of `flash`")
            if unsafe_write_tools:
                reasons.append(f"grants file-write tool(s): {', '.join(unsafe_write_tools)}")
            findings.append(
                Finding(
                    id="AGENT_SUBAGENT_MODEL_BLOAT",
                    section="route-audit",
                    severity="warn",
                    file=agent["path"],
                    message=(
                        f"Read-only scout/reviewer/auditor agent `{agent['name']}` "
                        f"{' and '.join(reasons)}."
                    ),
                    recommendation=(
                        "Pin scout/reviewer/auditor agents to `model: flash` with `inheritMcp: false` "
                        "and remove file-write tools (`write_file`, `edit_file`, `replace_file_content`)."
                    ),
                    metrics={
                        "agent": agent["name"],
                        "model": model_val,
                        "frontier_model": has_frontier_model,
                        "unsafe_write_tools": unsafe_write_tools,
                    },
                )
            )

    # 3. Transcript routing & delegation inspection
    candidate_dirs = [d for d in [transcripts_dir, *(extra_transcript_dirs or [])] if d is not None]
    existing_dirs = [d for d in candidate_dirs if d.exists() and d.is_dir()]
    seen_transcripts: set[Path] = set()
    transcript_files: list[Path] = []
    for root_dir in existing_dirs:
        for t_path in sorted(root_dir.rglob("transcript.jsonl")):
            resolved = t_path.resolve()
            if resolved not in seen_transcripts:
                seen_transcripts.add(resolved)
                transcript_files.append(t_path)

    sessions_route: list[dict[str, Any]] = []
    for t_path in transcript_files:
        raw_lines = safe_read_text(t_path).splitlines()
        parsed_records: list[tuple[int, dict[str, Any]]] = []
        for raw_ln in raw_lines:
            stripped = raw_ln.strip()
            if not stripped:
                continue
            try:
                rec = json.loads(stripped)
            except json.JSONDecodeError:
                continue
            if isinstance(rec, dict):
                parsed_records.append((len(stripped.encode("utf-8")), rec))

        if not parsed_records:
            continue

        full_map = _load_full_content_map(t_path)
        session_id = _infer_session_id(t_path, [r for _, r in parsed_records])

        models_observed: list[str] = []
        efforts_observed: list[str] = []
        user_texts: list[str] = []
        subagent_calls = 0
        orchestrator_detected = False
        sub120k_edit_cmd_steps = 0
        pending_edit_cmd_calls: dict[str, int] = {}
        large_read_outputs: list[dict[str, Any]] = []
        is_swarm_session = False
        swarm_workers_added: list[str] = []
        swarm_worker_set: set[str] = set()
        file_editors: dict[str, set[str]] = {}
        cumulative_est_tokens = 0
        last_logged_context: int | None = None

        for idx, (line_bytes, rec) in enumerate(parsed_records):
            step_idx = rec.get("step_index", idx)
            rec_type = str(rec.get("type", "")).upper()
            role = str(rec.get("role", "")).lower()
            source = str(rec.get("source", "")).upper()

            in_tok_raw = rec.get("input_tokens")
            cache_tok_raw = rec.get("cache_read_tokens")
            has_in_tok = isinstance(in_tok_raw, int) and in_tok_raw >= 0
            has_cache_tok = isinstance(cache_tok_raw, int) and cache_tok_raw >= 0
            if has_in_tok or has_cache_tok:
                last_logged_context = (in_tok_raw if has_in_tok else 0) + (cache_tok_raw if has_cache_tok else 0)
            current_ctx = last_logged_context if last_logged_context is not None else cumulative_est_tokens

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
            cumulative_est_tokens += step_est_tokens

            is_user = rec_type == "USER_INPUT" or role == "user" or source == "USER_EXPLICIT"
            if is_user:
                raw_u = rec.get("content") or rec.get("text") or ""
                if isinstance(raw_u, str) and raw_u.strip():
                    cleaned_u = re.sub(r"</?USER_REQUEST>", "", raw_u).strip()
                    if cleaned_u:
                        user_texts.append(cleaned_u)
                        if re.match(r"^/swarm\b", cleaned_u, re.IGNORECASE):
                            is_swarm_session = True

            model, effort = _extract_model_and_effort(rec)
            if model:
                if model not in models_observed:
                    models_observed.append(model)
                if re.search(r"orchestrator|hydrogen", model, re.IGNORECASE):
                    orchestrator_detected = True
            if effort and effort not in efforts_observed:
                efforts_observed.append(effort)
            if str(rec.get("mode", "")).strip().lower() == "orchestrator":
                orchestrator_detected = True
            if str(rec.get("mode", "")).strip().lower() == "swarm":
                is_swarm_session = True
            if isinstance(rec.get("swarm_workers"), list):
                is_swarm_session = True
                for w in rec["swarm_workers"]:
                    w_str = str(w).strip()
                    if w_str and w_str not in swarm_worker_set:
                        swarm_worker_set.add(w_str)
                        swarm_workers_added.append(w_str)

            subagent_calls += _count_subagent_calls(rec)

            actor = str(
                rec.get("agent")
                or rec.get("worker")
                or rec.get("sender")
                or rec.get("subagent")
                or rec.get("author")
                or ""
            ).strip()

            def _register_swarm_add(mapping: dict[str, Any]) -> None:
                action = str(mapping.get("action") or "").strip().lower()
                if action != "add":
                    return
                w_base = str(mapping.get("name") or "").strip() or f"worker-{len(swarm_workers_added) + 1}"
                tasks_arg = mapping.get("tasks")
                n_arg = mapping.get("n")
                if isinstance(tasks_arg, list) and tasks_arg:
                    for k in range(len(tasks_arg)):
                        w_id = f"{w_base}-{k + 1}"
                        if w_id not in swarm_worker_set:
                            swarm_worker_set.add(w_id)
                            swarm_workers_added.append(w_id)
                elif isinstance(n_arg, int) and not isinstance(n_arg, bool) and n_arg > 1:
                    for k in range(n_arg):
                        w_id = f"{w_base}-{k + 1}"
                        if w_id not in swarm_worker_set:
                            swarm_worker_set.add(w_id)
                            swarm_workers_added.append(w_id)
                else:
                    if w_base not in swarm_worker_set:
                        swarm_worker_set.add(w_base)
                        swarm_workers_added.append(w_base)

            tcalls = _extract_tool_calls_from_record(rec)
            for tname, targs in tcalls:
                call_actor = str(targs.get("agent") or targs.get("worker") or actor or "").strip()
                if tname == "swarm":
                    is_swarm_session = True
                    _register_swarm_add(targs)
                if tname in EDIT_OR_CMD_TOOLS:
                    pending_edit_cmd_calls[tname] = pending_edit_cmd_calls.get(tname, 0) + 1
                    if current_ctx < HIGH_DEPTH_SWAP_CONTEXT_LIMIT:
                        sub120k_edit_cmd_steps += 1
                if tname in EDIT_ONLY_TOOLS and call_actor:
                    target = _extract_target_path_from_mapping(targs)
                    if target:
                        file_editors.setdefault(_norm_edit_target(target), set()).add(call_actor)

            step_tool_lower = str(rec.get("tool_name") or rec.get("tool") or "").strip().lower()
            is_direct_swarm = rec_type == "SWARM" or (step_tool_lower == "swarm" and rec_type != "PLANNER_RESPONSE")
            if is_direct_swarm:
                is_swarm_session = True
                step_args: dict[str, Any] = {}
                for akey in ("args", "arguments", "input"):
                    raw_a = rec.get(akey)
                    if isinstance(raw_a, dict):
                        step_args = raw_a
                        break
                    if isinstance(raw_a, str):
                        try:
                            parsed_a = json.loads(raw_a)
                            if isinstance(parsed_a, dict):
                                step_args = parsed_a
                                break
                        except json.JSONDecodeError:
                            pass
                merged_swarm = {**rec, **step_args} if step_args else rec
                _register_swarm_add(merged_swarm)

            if rec_type != "PLANNER_RESPONSE" and (rec_type in EDIT_OR_CMD_STEP_TYPES or step_tool_lower in EDIT_OR_CMD_TOOLS):
                norm_step_tool = step_tool_lower if step_tool_lower in EDIT_OR_CMD_TOOLS else rec_type.lower()
                consumed = False
                if pending_edit_cmd_calls.get(norm_step_tool, 0) > 0:
                    pending_edit_cmd_calls[norm_step_tool] -= 1
                    consumed = True
                elif rec_type in EDIT_ONLY_STEP_TYPES:
                    for edit_key in EDIT_ONLY_TOOLS:
                        if pending_edit_cmd_calls.get(edit_key, 0) > 0:
                            pending_edit_cmd_calls[edit_key] -= 1
                            consumed = True
                            break
                if not consumed and current_ctx < HIGH_DEPTH_SWAP_CONTEXT_LIMIT:
                    sub120k_edit_cmd_steps += 1

                if (rec_type in EDIT_ONLY_STEP_TYPES or step_tool_lower in EDIT_ONLY_TOOLS) and actor:
                    raw_step_args = rec.get("args") or rec.get("arguments") or rec.get("input")
                    if isinstance(raw_step_args, str):
                        try:
                            raw_step_args = json.loads(raw_step_args)
                        except json.JSONDecodeError:
                            raw_step_args = None
                    target = (
                        _extract_target_path_from_mapping(rec)
                        or _extract_target_path_from_mapping(rec.get("metadata"))
                        or _extract_target_path_from_mapping(raw_step_args)
                    )
                    if target:
                        file_editors.setdefault(_norm_edit_target(target), set()).add(actor)

            is_tool_out, tool_name, out_text = _extract_tool_output_info(rec)
            if is_tool_out and (
                rec_type in BROAD_READ_TOOL_TYPES or tool_name.strip().lower() in BROAD_READ_TOOL_NAMES
            ):
                if isinstance(step_idx, int) and step_idx in full_map and len(full_map[step_idx]) > len(out_text):
                    out_text = full_map[step_idx]
                out_chars = len(out_text)
                clipped = bool(rec.get("truncated_fields"))
                if out_chars > ROUTE_TELEPHONE_CHAR_LIMIT or clipped:
                    large_read_outputs.append(
                        {
                            "step_index": step_idx,
                            "tool": tool_name,
                            "chars": out_chars,
                            "est_tokens": estimate_tokens(out_text),
                        }
                    )

        has_xhigh = any(xhigh_re.search(e) for e in efforts_observed) or any(xhigh_re.search(m) for m in models_observed)
        is_heavy_reasoning = any(_is_heavy_reasoning_prompt(u) for u in user_texts)
        has_frontier_standalone = any(
            heavy_standalone_re.search(m) and not light_model_re.search(m) for m in models_observed
        )
        has_frontier_any = any(heavy_standalone_re.search(m) for m in models_observed)
        overlapping_files = sorted(path for path, editors in file_editors.items() if len(editors) >= 2)
        swarm_workers_count = max(len(swarm_worker_set), subagent_calls) if (is_swarm_session and not swarm_worker_set) else len(swarm_worker_set)

        sessions_route.append(
            {
                "session_id": session_id,
                "path": str(t_path),
                "models_observed": models_observed,
                "efforts_observed": efforts_observed,
                "orchestrator_detected": orchestrator_detected,
                "subagent_calls": subagent_calls,
                "sub120k_edit_cmd_steps": sub120k_edit_cmd_steps,
                "large_read_outputs_count": len(large_read_outputs),
                "is_swarm_session": is_swarm_session,
                "swarm_workers_count": swarm_workers_count,
                "overlapping_files": overlapping_files,
                "total_est_tokens": cumulative_est_tokens,
            }
        )

        if has_xhigh and not is_heavy_reasoning:
            findings.append(
                Finding(
                    id="XHIGH_OVERPROVISIONING",
                    section="route-audit",
                    severity="warn",
                    file=str(t_path),
                    message=(
                        f"Session `{session_id}` used `xhigh`/`max` effort on routine/non-architecture work "
                        f"(+72% quota burn vs `high`; models={models_observed or ['unknown']}, efforts={efforts_observed or ['xhigh']})."
                    ),
                    recommendation=(
                        "Switch default effort to `/effort high` (`~42%` savings) and reserve `xhigh` for "
                        "architecture, formal proofs, or hard root-cause evals."
                    ),
                    metrics={
                        "session_id": session_id,
                        "models_observed": models_observed,
                        "efforts_observed": efforts_observed,
                        "total_est_tokens": cumulative_est_tokens,
                        "quota_burn_delta": "+72%",
                    },
                )
            )

        if (
            has_frontier_standalone
            and not orchestrator_detected
            and subagent_calls == 0
            and sub120k_edit_cmd_steps >= ROUTE_MIN_EDIT_CMD_STEPS
        ):
            findings.append(
                Finding(
                    id="STANDALONE_NEON_MULTI_FILE_LOOP",
                    section="route-audit",
                    severity="warn",
                    file=str(t_path),
                    message=(
                        f"Session `{session_id}` ran standalone frontier model ({', '.join(models_observed)}) across "
                        f"{sub120k_edit_cmd_steps} edit/command steps <120K context without `Orchestrator` or `invoke_subagent`."
                    ),
                    recommendation=(
                        "Use `Orchestrator (Neon)` for `<120K` multi-file edit-test loops (`~24%` quota savings) "
                        "and delegate discovery/reviews to `@repo-scout` / `@diff-reviewer` (`flash`)."
                    ),
                    metrics={
                        "session_id": session_id,
                        "sub120k_edit_cmd_steps": sub120k_edit_cmd_steps,
                        "models_observed": models_observed,
                        "total_est_tokens": cumulative_est_tokens,
                    },
                )
            )

        if (is_swarm_session and swarm_workers_count < ROUTE_SWARM_MIN_WORKERS) or overlapping_files:
            detail = (
                f"spawned only {swarm_workers_count} worker(s) (<{ROUTE_SWARM_MIN_WORKERS})"
                if (is_swarm_session and swarm_workers_count < ROUTE_SWARM_MIN_WORKERS)
                else f"hit overlapping worker edits on {', '.join(overlapping_files)}"
            )
            findings.append(
                Finding(
                    id="UNNEEDED_SWARM_15X_GATE",
                    section="route-audit",
                    severity="warn",
                    file=str(t_path),
                    message=(
                        f"Session `{session_id}` triggered `/swarm` (`~15x` multi-agent burn) but {detail}."
                    ),
                    recommendation=(
                        "Apply the 15x Gate: reserve `/swarm` for `3+` genuinely independent non-overlapping slices; "
                        "use `/run-workflow` (`flash`) for read sweeps or `Orchestrator (Neon)` for coupled edits."
                    ),
                    metrics={
                        "session_id": session_id,
                        "swarm_workers_count": swarm_workers_count,
                        "overlapping_files": overlapping_files,
                        "total_est_tokens": cumulative_est_tokens,
                    },
                )
            )

        if has_frontier_any and subagent_calls == 0 and len(large_read_outputs) >= ROUTE_TELEPHONE_MIN_COUNT:
            findings.append(
                Finding(
                    id="TELEPHONE_BLOAT_UNDELEGATED",
                    section="route-audit",
                    severity="warn",
                    file=str(t_path),
                    message=(
                        f"Session `{session_id}` ingested {len(large_read_outputs)} large broad search/list/read "
                        f"outputs (>{ROUTE_TELEPHONE_CHAR_LIMIT} chars each) directly in frontier parent context with 0 `invoke_subagent` calls."
                    ),
                    recommendation=(
                        "Offload broad codebase scans to `@repo-scout` (`flash`) or `/run-workflow` and enforce "
                        "`Files, not telephone` (write dumps to disk, return file path + compact summary)."
                    ),
                    metrics={
                        "session_id": session_id,
                        "count": len(large_read_outputs),
                        "large_read_outputs": large_read_outputs[:10],
                        "total_est_tokens": cumulative_est_tokens,
                    },
                )
            )

    return {
        "workspace": str(workspace),
        "transcripts_dir": str(transcripts_dir) if transcripts_dir is not None else None,
        "agents_scanned": len(agents_report),
        "agents": agents_report,
        "sessions_scanned": len(sessions_route),
        "sessions": sessions_route,
        "preflight": preflight_info,
        "findings": [asdict(f) for f in findings],
    }


def _collect_hook_entries_by_event(obj: Any) -> dict[str, list[dict[str, str]]]:
    """Extract {event_name: [{matcher, command}]} across Antigravity/Claude hook JSON layouts."""
    collected: dict[str, list[dict[str, str]]] = {ev: [] for ev in HOOK_EVENT_NAMES}

    def _cmd_to_str(cmd: Any) -> str:
        if isinstance(cmd, str):
            return cmd
        if isinstance(cmd, list):
            return " ".join(str(x) for x in cmd)
        return ""

    def _walk_event_list(ev_name: str, items: list[Any]) -> None:
        for entry in items:
            if not isinstance(entry, dict):
                continue
            matcher = str(entry.get("matcher") or "")
            nested = entry.get("hooks")
            if isinstance(nested, list):
                for sub in nested:
                    if isinstance(sub, dict) and "command" in sub:
                        cmd_str = _cmd_to_str(sub.get("command"))
                        if cmd_str:
                            collected[ev_name].append({"matcher": matcher, "command": cmd_str})
            if "command" in entry:
                cmd_str = _cmd_to_str(entry.get("command"))
                if cmd_str:
                    collected[ev_name].append({"matcher": matcher, "command": cmd_str})

    def _walk(node: Any) -> None:
        if isinstance(node, dict):
            ev_direct = str(node.get("event") or node.get("hookEventName") or "")
            if ev_direct in collected and "command" in node:
                cmd_str = _cmd_to_str(node.get("command"))
                if cmd_str:
                    collected[ev_direct].append({"matcher": str(node.get("matcher") or ""), "command": cmd_str})
            for k, v in node.items():
                if k in collected and isinstance(v, list):
                    _walk_event_list(k, v)
                else:
                    _walk(v)
        elif isinstance(node, list):
            for item in node:
                _walk(item)

    _walk(obj)
    return collected


def _json_contains_key_or_text(node: Any, needle: str) -> bool:
    if isinstance(node, dict):
        for k, v in node.items():
            if needle in str(k) or _json_contains_key_or_text(v, needle):
                return True
    elif isinstance(node, list):
        return any(_json_contains_key_or_text(item, needle) for item in node)
    elif isinstance(node, str):
        return needle in node
    return False


def _stop_hook_is_uncapped(cmd: str) -> bool:
    norm = cmd.replace('\\"', '"').replace("\\'", "'")
    if not re.search(r"""["']continue["']""", norm):
        return False
    if not re.search(r"""["']stop["']""", norm):
        return True
    if not re.search(r"\bexecutionNum\b|\bexecution_num\b", norm):
        return True

    targets: set[str] = {"executionNum", "execution_num"}
    assign_re = re.compile(r"\b([A-Za-z_]\w*)\s*=\s*([^\n;#]+)")
    for _ in range(3):
        added = False
        for var_name, rhs in assign_re.findall(norm):
            if var_name not in targets and any(re.search(rf"\b{re.escape(t)}\b", rhs) for t in targets):
                targets.add(var_name)
                added = True
        if not added:
            break

    target_alts = "|".join(re.escape(t) for t in sorted(targets, key=len, reverse=True))
    direct_expr = (
        r"(?:(?:int|float|Number)\s*\([^;\n]{0,80}?(?:executionNum|execution_num)[^;\n]{0,40}?\)"
        r"|[A-Za-z_]\w*\s*\.\s*get\s*\([^;\n]{0,60}?(?:executionNum|execution_num)[^;\n]{0,30}?\)"
        r"|[A-Za-z_]\w*\s*\[\s*['\"](?:executionNum|execution_num)['\"]\s*\]"
        r"|[A-Za-z_]\w*\s*\.\s*(?:executionNum|execution_num)\b)"
    )
    lhs_pat = rf"(?:{direct_expr}|['\"]?\$\{{?(?:{target_alts})\}}?['\"]?|\b(?:{target_alts})\b)"

    def _is_valid_cap(op: str, val_str: str, reversed_order: bool) -> bool:
        try:
            num = int(val_str)
        except ValueError:
            return False
        eff_op = op
        if reversed_order:
            flip = {
                ">=": "<=",
                ">": "<",
                "<=": ">=",
                "<": ">",
                "-ge": "-le",
                "-gt": "-lt",
                "-le": "-ge",
                "-lt": "-gt",
            }
            eff_op = flip.get(op, op)
        if eff_op in (">", "-gt", "<=", "-le"):
            return 0 <= num <= 25
        if eff_op in (">=", "-ge", "<", "-lt"):
            return 1 <= num <= 25
        return False

    fwd_re = re.compile(rf"{lhs_pat}\s*(>=|>|<=|<|-ge|-gt|-le|-lt)\s*(\d+)\b")
    rev_re = re.compile(rf"\b(\d+)\s*(>=|>|<=|<|-ge|-gt|-le|-lt)\s*{lhs_pat}")

    for m in fwd_re.finditer(norm):
        if _is_valid_cap(m.group(1), m.group(2), reversed_order=False):
            return False
    for m in rev_re.finditer(norm):
        if _is_valid_cap(m.group(2), m.group(1), reversed_order=True):
            return False

    return True


def _strip_hook_comments(cmd: str) -> str:
    sources: list[str] = [cmd]
    try:
        toks = shlex.split(cmd)
    except ValueError:
        toks = []
    for idx, tok in enumerate(toks[:-1]):
        if tok in ("-c", "-e", "-lc", "-ec") or (tok.startswith("-") and not tok.startswith("--") and "c" in tok[1:]):
            nxt = toks[idx + 1]
            if nxt == "--" and idx + 2 < len(toks):
                nxt = toks[idx + 2]
            sources = [nxt]
            break
    cleaned_lines: list[str] = []
    for src in sources:
        for ln in src.splitlines():
            stripped = _strip_yaml_inline_comment(ln).strip()
            if stripped:
                cleaned_lines.append(stripped)
    return "\n".join(cleaned_lines)


def _missing_reversibility_gates(entries_by_event: dict[str, list[dict[str, str]]]) -> list[str]:
    pre_entries = entries_by_event.get("PreToolUse") or []
    if not pre_entries:
        return ["destructive_rm", "force_push_and_plus_refspec", "git_reset_hard", "git_and_env_protection"]

    cmd_blobs: list[str] = []
    all_blobs: list[str] = []
    for item in pre_entries:
        matcher = item["matcher"].strip().lower()
        cmd_clean = _strip_hook_comments(item["command"])
        all_blobs.append(cmd_clean)
        if not matcher or matcher == "*" or "run_command" in matcher or "bash" in matcher:
            cmd_blobs.append(cmd_clean)

    cmd_text = "\n".join(cmd_blobs)
    all_text = "\n".join(all_blobs)
    missing: list[str] = []

    if not re.search(r"""\brm\b|['"]rm['"]""", cmd_text):
        missing.append("destructive_rm")

    has_force_push = (
        "push" in cmd_text
        and ("--force" in cmd_text or "force" in cmd_text.lower())
        and bool(re.search(r"""startswith\(\\?["']\+\\?["']\)|\\\+|refspec|\[\+\]|\\?["']\+\\?["']""", cmd_text))
    )
    if not has_force_push:
        missing.append("force_push_and_plus_refspec")

    if not ("reset" in cmd_text and "--hard" in cmd_text):
        missing.append("git_reset_hard")

    has_git_guard = ".git" in all_text or "\\.git" in all_text
    has_env_guard = ".env" in all_text or "\\.env" in all_text
    if not (has_git_guard and has_env_guard):
        missing.append("git_and_env_protection")

    if not missing and not re.search(r"""\\?["']deny\\?["']""", all_text):
        missing.append("deny_decision_missing")

    return missing


def run_safety_audit(workspace: Path) -> dict[str, Any]:
    findings: list[Finding] = []
    files_checked: list[str] = []

    hooks_candidates = [
        ("root", workspace / "hooks.json"),
        ("agents", workspace / ".agents" / "hooks.json"),
        ("asset", workspace / "skills" / "max-agent" / "assets" / "hooks.json"),
    ]
    existing_hooks: list[tuple[str, Path, bytes]] = []
    hooks_files_summary: list[dict[str, Any]] = []

    for scope, hpath in hooks_candidates:
        if not hpath.is_file():
            continue
        files_checked.append(str(hpath))
        raw_bytes = hpath.read_bytes()
        existing_hooks.append((scope, hpath, raw_bytes))
        raw_text = raw_bytes.decode("utf-8", errors="replace")

        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            findings.append(
                Finding(
                    id="HOOKS_INVALID_JSON",
                    section="safety-audit",
                    severity="error",
                    file=str(hpath),
                    message=f"Hooks file `{hpath.name}` contains invalid JSON: {exc}.",
                    recommendation="Fix JSON syntax so Antigravity loads deterministic hooks cleanly.",
                    metrics={"error": str(exc)},
                )
            )
            hooks_files_summary.append({"scope": scope, "path": str(hpath), "valid_json": False})
            continue

        if not isinstance(parsed, dict):
            findings.append(
                Finding(
                    id="HOOKS_INVALID_JSON",
                    section="safety-audit",
                    severity="error",
                    file=str(hpath),
                    message=f"Hooks file `{hpath.name}` must be a JSON object.",
                    recommendation="Wrap hooks configuration in a valid JSON object keyed by hook name or event.",
                    metrics={},
                )
            )
            hooks_files_summary.append({"scope": scope, "path": str(hpath), "valid_json": False})
            continue

        entries_by_event = _collect_hook_entries_by_event(parsed)
        events_present = [ev for ev, lst in entries_by_event.items() if lst]
        hooks_files_summary.append(
            {
                "scope": scope,
                "path": str(hpath),
                "valid_json": True,
                "bytes": len(raw_bytes),
                "events": events_present,
            }
        )

        # 1. user_markdown PreInvocation Go protobuf panic trap
        if _json_contains_key_or_text(parsed, "user_markdown") or "user_markdown" in raw_text:
            findings.append(
                Finding(
                    id="HOOKS_PREINVOCATION_USER_MARKDOWN_PANIC",
                    section="safety-audit",
                    severity="error",
                    file=str(hpath),
                    message=(
                        f"Hooks file `{hpath}` references `user_markdown`, triggering Antigravity's "
                        "`PreInvocation` `ScrubInternalFields` Go protobuf panic and dropping `injectSteps`."
                    ),
                    recommendation=(
                        "Remove `metadata.user_markdown` and emit plain-string `{\"injectSteps\": "
                        "[{\"ephemeralMessage\": \"...\"}]}` via `SessionStart` instead."
                    ),
                    metrics={"scope": scope},
                )
            )

        # 2. Claude Code exit code 2 antipattern
        exit2_hits: list[str] = []
        for ev_name, ev_entries in entries_by_event.items():
            for entry in ev_entries:
                if EXIT_CODE_2_RE.search(entry["command"]):
                    exit2_hits.append(ev_name)
        if exit2_hits:
            findings.append(
                Finding(
                    id="HOOKS_EXIT_CODE_2_ANTIPATTERN",
                    section="safety-audit",
                    severity="error",
                    file=str(hpath),
                    message=(
                        f"Hook command in `{hpath.name}` ({', '.join(sorted(set(exit2_hits)))}) uses "
                        "Claude Code `exit 2` / `sys.exit(2)`; Antigravity ignores exit code 2."
                    ),
                    recommendation=(
                        "Exit 0 and print Antigravity JSON stdout: `PreToolUse` `allow`/`deny`, "
                        "`PostToolUse` `{}`, and `Stop` `continue`/`stop`."
                    ),
                    metrics={"events": sorted(set(exit2_hits))},
                )
            )

        # 3. Uncapped Stop continue loop
        uncapped_stop = any(_stop_hook_is_uncapped(entry["command"]) for entry in entries_by_event.get("Stop") or [])
        if uncapped_stop:
            findings.append(
                Finding(
                    id="HOOKS_UNCAPPED_STOP_LOOP",
                    section="safety-audit",
                    severity="warn",
                    file=str(hpath),
                    message=(
                        f"`Stop` hook in `{hpath.name}` can return `\"continue\"` without an `executionNum` retry cap."
                    ),
                    recommendation=(
                        "Cap `Stop` verification retries at `executionNum >= 5` (plus `AGY_STOP_HOOK_ACTIVE == \"1\"`) "
                        "returning `{\"decision\": \"stop\"}` to prevent infinite quota burn."
                    ),
                    metrics={"scope": scope},
                )
            )

        # 4. Missing Reversibility PreToolUse gates on active hooks.json / .agents/hooks.json
        if scope in ("root", "agents"):
            missing_gates = _missing_reversibility_gates(entries_by_event)
            if missing_gates:
                findings.append(
                    Finding(
                        id="HOOKS_MISSING_REVERSIBILITY_GATE",
                        section="safety-audit",
                        severity="warn",
                        file=str(hpath),
                        message=(
                            f"Active hooks file `{hpath.name}` lacks `PreToolUse` reversibility gates covering: "
                            f"{', '.join(missing_gates)}."
                        ),
                        recommendation=(
                            "Deploy unified 4-event `skills/max-agent/assets/hooks.json` covering destructive `rm`, "
                            "`--force`/`+refspec`, `git reset --hard`, and `.git/`/`.env` protection."
                        ),
                        metrics={"scope": scope, "missing_gates": missing_gates},
                    )
                )

    # 5. Byte-identical parity across existing hooks copies
    if len(existing_hooks) >= 2 and len({b for _, _, b in existing_hooks}) > 1:
        findings.append(
            Finding(
                id="HOOKS_PARITY_DRIFT",
                section="safety-audit",
                severity="warn",
                file=str(existing_hooks[0][1]),
                message=(
                    "Hook template parity drift detected across "
                    f"{', '.join(str(p.relative_to(workspace)) for _, p, _ in existing_hooks)}; "
                    "files are not byte-identical."
                ),
                recommendation=(
                    "Sync `hooks.json`, `.agents/hooks.json`, and `skills/max-agent/assets/hooks.json` "
                    "byte-identically via `cp`."
                ),
                metrics={
                    "files": [
                        {"path": str(p), "bytes": len(b)} for _, p, b in existing_hooks
                    ]
                },
            )
        )

    # 6. plugin.json schema & path validation
    plugin_summary: dict[str, Any] = {"exists": False, "valid": True}
    plugin_path = workspace / "plugin.json"
    if plugin_path.is_file():
        files_checked.append(str(plugin_path))
        plugin_summary["exists"] = True
        try:
            pdata = json.loads(safe_read_text(plugin_path))
        except json.JSONDecodeError as exc:
            plugin_summary["valid"] = False
            findings.append(
                Finding(
                    id="PLUGIN_SCHEMA_INVALID",
                    section="safety-audit",
                    severity="error",
                    file=str(plugin_path),
                    message=f"`plugin.json` contains invalid JSON: {exc}.",
                    recommendation="Fix `plugin.json` JSON syntax and verify required manifest fields.",
                    metrics={"error": str(exc)},
                )
            )
        else:
            if not isinstance(pdata, dict):
                plugin_summary["valid"] = False
                findings.append(
                    Finding(
                        id="PLUGIN_SCHEMA_INVALID",
                        section="safety-audit",
                        severity="error",
                        file=str(plugin_path),
                        message="`plugin.json` root must be a JSON object.",
                        recommendation="Define `plugin.json` as a JSON object with `name`, `version`, and `description`.",
                        metrics={},
                    )
                )
            else:
                missing_fields = [
                    k
                    for k in ("name", "version", "description")
                    if not isinstance(pdata.get(k), str) or not str(pdata.get(k)).strip()
                ]
                broken_paths: list[str] = []
                for path_key in ("agents", "rules", "skills", "hooks"):
                    val = pdata.get(path_key)
                    if val is None:
                        continue
                    rel_items = [val] if isinstance(val, str) else (val if isinstance(val, list) else None)
                    if rel_items is None:
                        broken_paths.append(f"{path_key}:<invalid-type>")
                        continue
                    for rel in rel_items:
                        if not isinstance(rel, str) or not rel.strip():
                            broken_paths.append(f"{path_key}:<empty>")
                            continue
                        rel_clean = rel.strip()
                        resolved_target = _resolve_workspace_relpath(workspace, rel_clean)
                        if resolved_target is None or not resolved_target.exists():
                            broken_paths.append(f"{path_key}:{rel_clean}")
                        elif path_key == "hooks" and not resolved_target.is_file():
                            broken_paths.append(f"{path_key}:{rel_clean} (expected file)")
                        elif path_key == "skills" and not (
                            resolved_target.is_dir() or (isinstance(val, list) and resolved_target.name == "SKILL.md")
                        ):
                            broken_paths.append(f"{path_key}:{rel_clean} (expected directory)")
                        elif path_key in ("agents", "rules") and not (
                            resolved_target.is_dir() or (resolved_target.is_file() and resolved_target.suffix == ".md")
                        ):
                            broken_paths.append(f"{path_key}:{rel_clean} (expected directory or .md)")

                plugin_summary.update(
                    {
                        "name": pdata.get("name"),
                        "version": pdata.get("version"),
                        "missing_fields": missing_fields,
                        "broken_paths": broken_paths,
                    }
                )
                if missing_fields or broken_paths:
                    plugin_summary["valid"] = False
                    parts: list[str] = []
                    if missing_fields:
                        parts.append(f"missing required field(s): {', '.join(missing_fields)}")
                    if broken_paths:
                        parts.append(f"broken path(s): {', '.join(broken_paths)}")
                    findings.append(
                        Finding(
                            id="PLUGIN_SCHEMA_INVALID",
                            section="safety-audit",
                            severity="error",
                            file=str(plugin_path),
                            message=f"`plugin.json` schema/path validation failed ({'; '.join(parts)}).",
                            recommendation=(
                                "Ensure `plugin.json` defines non-empty `name`, `version`, `description`, "
                                "and existing relative `agents`/`rules`/`skills`/`hooks` paths."
                            ),
                            metrics={"missing_fields": missing_fields, "broken_paths": broken_paths},
                        )
                    )

    # 7. Inspect .agents/settings.json (if present, including any inline hooks)
    settings_summary: dict[str, Any] = {"exists": False}
    settings_path = workspace / ".agents" / "settings.json"
    if settings_path.is_file():
        files_checked.append(str(settings_path))
        settings_summary["exists"] = True
        try:
            sdata = json.loads(safe_read_text(settings_path))
        except json.JSONDecodeError:
            sdata = None
        if isinstance(sdata, dict):
            settings_summary["terminal_sandbox"] = bool(sdata.get("enableTerminalSandbox", False))
            if "hooks" in sdata:
                s_entries = _collect_hook_entries_by_event(sdata["hooks"])
                if _json_contains_key_or_text(sdata["hooks"], "user_markdown"):
                    findings.append(
                        Finding(
                            id="HOOKS_PREINVOCATION_USER_MARKDOWN_PANIC",
                            section="safety-audit",
                            severity="error",
                            file=str(settings_path),
                            message="Inline hooks in `.agents/settings.json` contain `user_markdown` panic trap.",
                            recommendation="Move hooks to `.agents/hooks.json` and remove `metadata.user_markdown`.",
                            metrics={},
                        )
                    )
                s_exit2 = [ev for ev, lst in s_entries.items() if any(EXIT_CODE_2_RE.search(e["command"]) for e in lst)]
                if s_exit2:
                    findings.append(
                        Finding(
                            id="HOOKS_EXIT_CODE_2_ANTIPATTERN",
                            section="safety-audit",
                            severity="error",
                            file=str(settings_path),
                            message=f"Inline hook in `.agents/settings.json` uses `exit 2` ({', '.join(sorted(set(s_exit2)))}).",
                            recommendation="Move hooks to `.agents/hooks.json` using Antigravity JSON stdout contracts.",
                            metrics={"events": sorted(set(s_exit2))},
                        )
                    )
                if any(_stop_hook_is_uncapped(e["command"]) for e in s_entries.get("Stop") or []):
                    findings.append(
                        Finding(
                            id="HOOKS_UNCAPPED_STOP_LOOP",
                            section="safety-audit",
                            severity="warn",
                            file=str(settings_path),
                            message="`Stop` hook in `.agents/settings.json` returns `\"continue\"` without `executionNum` cap.",
                            recommendation="Cap `Stop` retries at `executionNum >= 5` inside `.agents/hooks.json`.",
                            metrics={},
                        )
                    )

    # 8. Inspect .github/workflows/*.yml|*.yaml
    workflows_summary: list[dict[str, Any]] = []
    wf_dir = workspace / ".github" / "workflows"
    if wf_dir.is_dir():
        for wf_file in sorted({*wf_dir.glob("*.yml"), *wf_dir.glob("*.yaml")}):
            files_checked.append(str(wf_file))
            wf_raw = safe_read_text(wf_file)
            run_blocks = _extract_workflow_run_blocks(wf_raw)
            workflows_summary.append({"path": str(wf_file), "run_steps": len(run_blocks)})

    return {
        "workspace": str(workspace),
        "files_checked": files_checked,
        "hooks_files": hooks_files_summary,
        "plugin": plugin_summary,
        "settings": settings_summary,
        "workflows": workflows_summary,
        "findings": [asdict(f) for f in findings],
    }


def compute_impact_estimate(
    prompt_res: dict[str, Any] | None,
    output_res: dict[str, Any] | None,
    autopsy_res: dict[str, Any] | None,
    route_res: dict[str, Any] | None = None,
    safety_res: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Deterministically estimate reclaimable token waste across prompt, output, route, safety, and transcript audits."""
    cold_start_excess = 0
    if prompt_res is not None:
        always_on = prompt_res.get("always_on") or {}
        combined = int(always_on.get("combined_est_tokens", 0) or 0)
        cold_start_excess += max(0, combined - ALWAYS_ON_COMBINED_LIMIT)

        skills = prompt_res.get("skills") or {}
        unique_desc_tokens = int(skills.get("total_description_est_tokens", 0) or 0)
        cold_start_excess += max(0, unique_desc_tokens - SKILL_DESC_COMBINED_LIMIT)

        rules = prompt_res.get("rules") or {}
        rules_tokens = int(rules.get("total_est_tokens", 0) or 0)
        cold_start_excess += max(0, rules_tokens - RULES_COMBINED_TOKEN_LIMIT)

        for f in prompt_res.get("findings") or []:
            fid = f.get("id")
            fmetrics = f.get("metrics") or {}
            if fid in ("DUPLICATE_GLOBAL_GEMINI_MD", "DUPLICATE_GLOBAL_AGENTS_MD"):
                cold_start_excess += int(fmetrics.get("duplicate_est_tokens", 0) or 0)
            elif fid == "MCP_CLI_REPLACEABLE":
                cat = str(fmetrics.get("category", "")).lower()
                if cat in ("github", "aws", "gcloud"):
                    cold_start_excess += 4500
                elif cat in ("git", "filesystem"):
                    cold_start_excess += 1800
            elif fid == "MCP_EAGER_LOADING_ENABLED":
                cold_start_excess += 1800

    noisy_runner_excess = 0
    if output_res is not None:
        noisy_count = int(output_res.get("noisy_commands_count", 0) or 0)
        noisy_runner_excess = noisy_count * 18000

    autopsy_excess = 0
    if autopsy_res is not None:
        sessions_by_id = {
            str(s.get("session_id")): s
            for s in (autopsy_res.get("sessions") or [])
            if s.get("session_id")
        }
        handled_swap_sessions: set[str] = set()
        for f in autopsy_res.get("findings") or []:
            fid = f.get("id")
            fmetrics = f.get("metrics") or {}
            sid = str(fmetrics.get("session_id", ""))
            sess = sessions_by_id.get(sid) or {}

            if fid in ("MID_SESSION_MODEL_OR_EFFORT_SWAP", "HIGH_DEPTH_PING_PONG_SWAP"):
                if sid in handled_swap_sessions:
                    continue
                handled_swap_sessions.add(sid)
                logged_excess = int(sess.get("swap_excess_uncached_tokens", 0) or 0)
                if logged_excess > 0:
                    autopsy_excess += logged_excess
                else:
                    swaps = int(
                        fmetrics.get("swaps")
                        or sess.get("model_or_effort_swaps")
                        or fmetrics.get("ping_pong_swaps")
                        or 1
                    )
                    ctx = int(
                        fmetrics.get("peak_swap_context_tokens")
                        or sess.get("peak_swap_context_tokens")
                        or sess.get("total_est_tokens")
                        or 15000
                    )
                    autopsy_excess += swaps * max(15000, ctx)
            elif fid == "MID_SESSION_ALWAYS_ON_EDIT":
                edits = int(fmetrics.get("edits") or sess.get("mid_session_always_on_edits") or 1)
                ctx = int(sess.get("total_est_tokens") or 10000)
                autopsy_excess += edits * max(10000, ctx)
            elif fid == "LARGE_UNDELEGATED_TOOL_OUTPUT":
                large_items = sess.get("large_tool_outputs") or []
                total_count = int(fmetrics.get("count") or sess.get("large_tool_outputs_count") or len(large_items) or 1)
                if large_items:
                    sample_sum = sum(max(1000, int(item.get("est_tokens", 0) or 0)) for item in large_items)
                    if total_count > len(large_items):
                        sample_sum = int(sample_sum * (total_count / len(large_items)))
                    autopsy_excess += sample_sum * 5
                else:
                    max_tok = max(1000, int(fmetrics.get("max_est_tokens", 1000) or 1000))
                    autopsy_excess += total_count * max_tok * 5
            elif fid == "ENDLESS_UNCOMPACTED_SESSION":
                turn_count = int(fmetrics.get("turn_count") or sess.get("turn_count") or ENDLESS_SESSION_TURN_LIMIT + 1)
                total_est = int(fmetrics.get("total_est_tokens") or sess.get("total_est_tokens") or 0)
                excess_turns = max(1, turn_count - ENDLESS_SESSION_TURN_LIMIT)
                autopsy_excess += max(excess_turns * 1000, int(total_est * (excess_turns / max(1, turn_count))))

    route_reclaimable = 0
    if route_res is not None:
        for f in route_res.get("findings") or []:
            fid = f.get("id")
            fmetrics = f.get("metrics") or {}
            total_est = int(fmetrics.get("total_est_tokens", 0) or 0)
            if fid == "XHIGH_OVERPROVISIONING":
                route_reclaimable += max(6000, int(total_est * 0.42))
            elif fid == "STANDALONE_NEON_MULTI_FILE_LOOP":
                route_reclaimable += max(5000, int(total_est * 0.24))
            elif fid == "UNNEEDED_SWARM_15X_GATE":
                route_reclaimable += max(15000, int(total_est * 0.65))
            elif fid == "TELEPHONE_BLOAT_UNDELEGATED":
                read_items = fmetrics.get("large_read_outputs") or []
                cnt = int(fmetrics.get("count") or len(read_items) or 3)
                if read_items:
                    item_sum = sum(max(1000, int(item.get("est_tokens", 0) or 0)) for item in read_items)
                    if cnt > len(read_items):
                        item_sum = int(item_sum * (cnt / len(read_items)))
                    route_reclaimable += item_sum * 3
                else:
                    route_reclaimable += cnt * 3000
            elif fid == "AGENT_SUBAGENT_MODEL_BLOAT":
                route_reclaimable += 4000

    _ = safety_res  # safety findings govern correctness/reversibility rather than direct token deltas
    total_reclaimable = cold_start_excess + noisy_runner_excess + autopsy_excess + route_reclaimable
    return {
        "cold_start_excess_tokens_per_reset": cold_start_excess,
        "noisy_runner_rebilled_tokens_per_25_turns": noisy_runner_excess,
        "autopsy_excess_uncached_tokens": autopsy_excess,
        "route_reclaimable_tokens": route_reclaimable,
        "est_reclaimable_tokens_per_25_turn_session": total_reclaimable,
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
        "--prompt",
        default=_d(None),
        help="Optional prompt text for pre-flight route-audit diagnosis",
    )
    parser.add_argument(
        "--model",
        default=_d(None),
        help="Optional active model name for pre-flight route-audit diagnosis",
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
        description="Audit Google Antigravity (`agy`) cold-start context, noisy test output, routing, safety, and transcripts.",
    )
    _add_common_flags(parser, use_suppress=False)
    subparsers = parser.add_subparsers(dest="command", required=False)

    for name, help_text in [
        ("prompt-audit", "Audit always-on GEMINI.md/AGENTS.md, duplicate global files, rules, agents, skills, and MCP weight."),
        ("output-audit", "Audit test/hook/manifest configs for sub-threshold noisy test commands."),
        ("session-autopsy", "Inspect transcript.jsonl sessions for >30-turn bloat, large outputs, and swaps."),
        ("route-audit", "Audit pre-flight model/effort, agents/*.md tiers, and transcript routing/delegation leaks."),
        ("safety-audit", "Audit hooks.json parity, JSON-stdout contracts, Stop caps, reversibility gates, and plugin.json."),
        ("all", "Run prompt-audit, output-audit, session-autopsy, route-audit, and safety-audit (default)."),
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
        sk = pa["skills"]
        lines.append(
            f"[prompt-audit] always-on={pa['always_on']['combined_est_tokens']} est. tokens | "
            f"skills={sk.get('unique_count', sk['count'])}/{sk['count']} (desc={sk['total_description_est_tokens']} tokens) | "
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

    if "route_audit" in report and report["route_audit"] is not None:
        ra = report["route_audit"]
        lines.append(
            f"[route-audit] agents={ra.get('agents_scanned', 0)} | "
            f"sessions={ra.get('sessions_scanned', 0)} | "
            f"findings={len(ra.get('findings', []))}"
        )
        preflight = ra.get("preflight")
        if isinstance(preflight, dict) and preflight.get("ephemeral_message"):
            lines.append(f"  preflight fence: {preflight['ephemeral_message']}")

    if "safety_audit" in report and report["safety_audit"] is not None:
        sfa = report["safety_audit"]
        lines.append(
            f"[safety-audit] checked={len(sfa.get('files_checked', []))} files | "
            f"findings={len(sfa.get('findings', []))}"
        )

    imp = report.get("impact_estimate")
    if imp and (summary["errors"] + summary["warnings"]) > 0:
        lines.append(
            f"Est. Reclaimable Tokens (25-turn session): {imp['est_reclaimable_tokens_per_25_turn_session']:,} "
            f"(cold_start={imp['cold_start_excess_tokens_per_reset']:,}, "
            f"noisy_runner={imp['noisy_runner_rebilled_tokens_per_25_turns']:,}, "
            f"autopsy={imp['autopsy_excess_uncached_tokens']:,}, "
            f"route={imp.get('route_reclaimable_tokens', 0):,})"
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
    route_res: dict[str, Any] | None = None
    safety_res: dict[str, Any] | None = None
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
    if command in ("route-audit", "all"):
        route_res = run_route_audit(
            workspace,
            transcripts_dir,
            extra_transcript_dirs=extra_transcript_dirs,
            prompt_text=args.prompt,
            model_name=args.model,
        )
        all_findings.extend(route_res["findings"])
    if command in ("safety-audit", "all"):
        safety_res = run_safety_audit(workspace)
        all_findings.extend(safety_res["findings"])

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
        "impact_estimate": compute_impact_estimate(prompt_res, output_res, autopsy_res, route_res, safety_res),
    }
    if prompt_res is not None:
        report["prompt_audit"] = prompt_res
    if output_res is not None:
        report["output_audit"] = output_res
    if autopsy_res is not None:
        report["session_autopsy"] = autopsy_res
    if route_res is not None:
        report["route_audit"] = route_res
    if safety_res is not None:
        report["safety_audit"] = safety_res

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_human_report(report))

    if args.fail_on_warn and (errors + warnings) > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
