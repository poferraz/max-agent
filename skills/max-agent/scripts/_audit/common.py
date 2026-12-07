"""Shared constants, YAML frontmatter parser, session_fence loader, and transcript cache."""

from __future__ import annotations

import functools
import importlib.util
import json
import os
import re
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
    r"(?:^|[-_/\s.()])(xhigh|extra[-_ ]?high)(?:$|[-_/\s.()])"
    r"|^\s*max\s*$"
    r"|\(\s*max\s*\)"
    r"|(?:^|[-_/\s.()])(?:neon|carbon|argon|opus|fable|mythos|pro|gpt-5|gpt-6)\b[^()]*[-_\s]max(?:$|[-_/\s.()])",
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


class Finding:
    __slots__ = ("id", "section", "severity", "file", "message", "recommendation", "metrics")

    def __init__(
        self,
        id: str,
        section: str,
        severity: str,
        file: str,
        message: str,
        recommendation: str,
        metrics: dict[str, Any] | None = None,
    ) -> None:
        self.id = id
        self.section = section
        self.severity = severity
        self.file = file
        self.message = message
        self.recommendation = recommendation
        self.metrics: dict[str, Any] = {} if metrics is None else metrics

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "section": self.section,
            "severity": self.severity,
            "file": self.file,
            "message": self.message,
            "recommendation": self.recommendation,
            "metrics": dict(self.metrics) if isinstance(self.metrics, dict) else self.metrics,
        }

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Finding):
            return NotImplemented
        return (
            self.id == other.id
            and self.section == other.section
            and self.severity == other.severity
            and self.file == other.file
            and self.message == other.message
            and self.recommendation == other.recommendation
            and self.metrics == other.metrics
        )

    def __repr__(self) -> str:
        return (
            f"Finding(id={self.id!r}, section={self.section!r}, severity={self.severity!r}, "
            f"file={self.file!r}, message={self.message!r}, recommendation={self.recommendation!r}, "
            f"metrics={self.metrics!r})"
        )


GEMINI_CHARS_PER_TOKEN: dict[str, float] = {
    "json": 3.46,
    "prose": 3.03,
    "code": 2.63,
    "table": 2.14,
}


def estimate_tokens(text: str) -> int:
    """Estimate audit-unit tokens using max(chars // 4, int(words * 1.3)); see estimate_gemini_tokens() for Gemini 4 calibration."""
    if not text:
        return 0
    words = len(text.split())
    return max(len(text) // 4, int(words * 1.3))


def estimate_gemini_tokens(text: str, *, content_kind: str = "prose") -> int:
    """Estimate real Gemini 4 input tokens using M2-calibrated chars/token ratios (2.14-3.46)."""
    if not text:
        return 0
    divisor = GEMINI_CHARS_PER_TOKEN.get(content_kind, 3.03)
    return max(1, round(len(text) / divisor))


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

        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            items = [_strip_yaml_quotes(x) for x in inner.split(",") if x.strip()] if inner else []
            data[key] = items
            i += 1
            continue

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


@functools.lru_cache(maxsize=1)
def _load_session_fence_module() -> Any | None:
    """Safely load sibling session_fence.py once and cache the module."""
    fence_path = Path(__file__).resolve().parent.parent / "session_fence.py"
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


def _infer_session_id(transcript_path: Path, records: list[tuple[int, dict[str, Any]]] | list[dict[str, Any]]) -> str:
    for item in records:
        rec = item[1] if isinstance(item, tuple) else item
        cid = rec.get("conversationId") or rec.get("session_id")
        if isinstance(cid, str) and cid.strip():
            return cid.strip()
    parts = transcript_path.parts
    if ".system_generated" in parts:
        idx = parts.index(".system_generated")
        if idx > 0:
            return parts[idx - 1]
    return transcript_path.parent.name


def load_transcripts_once(
    transcripts_dir: Path | None,
    extra_transcript_dirs: list[Path] | None = None,
    cache: dict[Path, dict[str, Any]] | None = None,
    since_date: str | None = None,
    session_filter: str | None = None,
    limit: int | None = None,
) -> tuple[list[Path], list[dict[str, Any]]]:
    """Discover and parse transcript.jsonl files once (or a single file path), reusing an optional session cache."""
    import datetime as dt

    candidate_paths = [d for d in [transcripts_dir, *(extra_transcript_dirs or [])] if d is not None]
    existing_roots: list[Path] = []
    seen_transcripts: set[str] = set()
    transcript_files: list[tuple[Path, Path]] = []
    for cand in candidate_paths:
        try:
            if not cand.exists():
                continue
            if cand.is_file():
                existing_roots.append(cand)
                resolved_str = os.path.realpath(str(cand))
                if resolved_str not in seen_transcripts:
                    seen_transcripts.add(resolved_str)
                    transcript_files.append((cand, Path(resolved_str)))
            elif cand.is_dir():
                existing_roots.append(cand)
                found_in_dir: list[Path] = []
                for root_str, _dirnames, filenames in os.walk(str(cand), topdown=True, followlinks=False):
                    if "transcript.jsonl" in filenames:
                        found_in_dir.append(Path(root_str) / "transcript.jsonl")
                found_in_dir.sort()
                for t_path in found_in_dir:
                    if not t_path.is_file():
                        continue
                    resolved_str = os.path.realpath(str(t_path))
                    if resolved_str not in seen_transcripts:
                        seen_transcripts.add(resolved_str)
                        transcript_files.append((t_path, Path(resolved_str)))
        except OSError:
            continue

    if not existing_roots:
        return [], []
    if not transcript_files:
        return existing_roots, []

    since_cutoff: dt.date | None = None
    if since_date:
        try:
            since_cutoff = dt.date.fromisoformat(since_date.strip())
        except ValueError:
            since_cutoff = None

    json_loads = json.loads
    loaded: list[dict[str, Any]] = []
    for t_path, resolved in transcript_files:
        if since_cutoff is not None:
            try:
                mtime_date = dt.datetime.fromtimestamp(t_path.stat().st_mtime, tz=dt.timezone.utc).date()
                if mtime_date < since_cutoff:
                    continue
            except OSError:
                continue

        if cache is not None and resolved in cache:
            entry = cache[resolved]
        else:
            parsed_records: list[tuple[int, dict[str, Any]]] = []
            malformed_lines = 0
            try:
                with t_path.open("r", encoding="utf-8", errors="replace") as fh:
                    for raw_ln in fh:
                        stripped = raw_ln.strip()
                        if not stripped:
                            continue
                        try:
                            rec = json_loads(stripped)
                        except json.JSONDecodeError:
                            malformed_lines += 1
                            continue
                        if isinstance(rec, dict):
                            b_len = len(stripped) if stripped.isascii() else len(stripped.encode("utf-8"))
                            parsed_records.append((b_len, rec))
            except OSError:
                pass

            try:
                mtime_val = t_path.stat().st_mtime
            except OSError:
                mtime_val = 0.0

            entry = {
                "path": t_path,
                "resolved": resolved,
                "mtime": mtime_val,
                "parsed_records": parsed_records,
                "malformed_lines": malformed_lines,
                "full_map": _load_full_content_map(t_path) if parsed_records else {},
                "session_id": _infer_session_id(t_path, parsed_records) if parsed_records else "",
            }
            if cache is not None:
                cache[resolved] = entry

        if not entry["parsed_records"]:
            continue
        if session_filter:
            needle = session_filter.strip().lower()
            sid_low = str(entry.get("session_id", "")).lower()
            path_low = str(t_path).lower()
            if needle not in sid_low and needle not in path_low:
                continue
        loaded.append(entry)

    if limit is not None and limit >= 0 and len(loaded) > limit:
        loaded = sorted(loaded, key=lambda e: float(e.get("mtime", 0.0)), reverse=True)[:limit]

    return existing_roots, loaded


def load_audit_ignore(workspace: Path) -> list[tuple[str | None, str | None]]:
    """Parse optional .agyauditignore rules: RULE_ID, RULE_ID:glob, or glob."""
    ignore_path = workspace / ".agyauditignore"
    if not ignore_path.is_file():
        return []
    rules: list[tuple[str | None, str | None]] = []
    for raw_ln in safe_read_text(ignore_path).splitlines():
        line = raw_ln.strip()
        if not line or line.startswith("#"):
            continue
        if ":" in line:
            left, right = line.split(":", 1)
            rule_part = left.strip()
            glob_part = right.strip()
            if re.fullmatch(r"[A-Z][A-Z0-9_]+", rule_part) and glob_part:
                rules.append((rule_part, glob_part))
                continue
        if re.fullmatch(r"[A-Z][A-Z0-9_]+", line):
            rules.append((line, None))
        else:
            rules.append((None, line))
    return rules


def filter_suppressed_findings(
    findings: list[dict[str, Any]],
    ignore_rules: list[tuple[str | None, str | None]],
    workspace: Path,
) -> tuple[list[dict[str, Any]], int]:
    """Return (remaining_findings, suppressed_count) applying .agyauditignore rules."""
    import fnmatch

    if not ignore_rules or not findings:
        return findings, 0

    ws_resolved = workspace.resolve()
    kept: list[dict[str, Any]] = []
    suppressed = 0
    for f in findings:
        fid = str(f.get("id", ""))
        raw_file = str(f.get("file", ""))
        rel_file = raw_file.replace("\\", "/")
        try:
            p_obj = Path(raw_file)
            if p_obj.is_absolute():
                rel_file = p_obj.resolve().relative_to(ws_resolved).as_posix()
        except Exception:
            pass
        base_file = rel_file.rsplit("/", 1)[-1]

        matched = False
        for rule_id, glob_pat in ignore_rules:
            if rule_id is not None and rule_id != fid:
                continue
            if glob_pat is not None:
                gp = glob_pat.replace("\\", "/")
                if not (fnmatch.fnmatch(rel_file, gp) or fnmatch.fnmatch(base_file, gp)):
                    continue
            matched = True
            break
        if matched:
            suppressed += 1
        else:
            kept.append(f)
    return kept, suppressed
