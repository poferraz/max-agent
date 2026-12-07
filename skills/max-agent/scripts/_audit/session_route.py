"""Session-autopsy and route-audit logic for agy_max_audit (single-pass transcript cache)."""

from __future__ import annotations

import datetime as dt
import json
import os
import posixpath
import re
from pathlib import Path
from typing import Any

from .common import (
    ALWAYS_ON_EDIT_TOOLS,
    BROAD_READ_TOOL_NAMES,
    BROAD_READ_TOOL_TYPES,
    COMPACTION_RESET_TYPES,
    EDIT_ONLY_STEP_TYPES,
    EDIT_ONLY_TOOLS,
    EDIT_OR_CMD_STEP_TYPES,
    EDIT_OR_CMD_TOOLS,
    ENDLESS_SESSION_TURN_LIMIT,
    HIGH_DEPTH_SWAP_CONTEXT_LIMIT,
    LARGE_TOOL_OUTPUT_CHAR_LIMIT,
    LARGE_TOOL_OUTPUT_TOKEN_LIMIT,
    ORCHESTRATOR_MIN_BURST_TURNS,
    PING_PONG_MAX_TURNS_BETWEEN_SWAPS,
    ROUTE_MIN_EDIT_CMD_STEPS,
    ROUTE_SWARM_MIN_WORKERS,
    ROUTE_TELEPHONE_CHAR_LIMIT,
    ROUTE_TELEPHONE_MIN_COUNT,
    TOOL_RESULT_TYPES,
    UNSAFE_AGENT_WRITE_TOOLS,
    Finding,
    _discover_agents,
    _get_session_fence_patterns,
    _is_heavy_reasoning_prompt,
    _load_session_fence_module,
    estimate_tokens,
    load_transcripts_once,
)

_USER_MODEL_SEL_RE = re.compile(r"Model\s+Selection\s*[:=]\s*([^\n<]+)", re.IGNORECASE)
_USER_EFFORT_SEL_RE = re.compile(r"(?:Thinking\s+)?Effort\s*[:=]\s*([^\n<]+)", re.IGNORECASE)
_VALID_EFFORT_RE = re.compile(
    r"^(?:low|medium|high|xhigh|max|extra[-_ ]?high|default|minimal|none)$",
    re.IGNORECASE,
)
_SETTINGS_CONTENT_TYPES = frozenset({"", "SYSTEM", "SETTINGS"})
_USER_REQ_TAG_RE = re.compile(r"</?USER_REQUEST>")
_SWARM_SLASH_RE = re.compile(r"^/swarm\b", re.IGNORECASE)
_ORCH_HYDRO_RE = re.compile(r"orchestrator|hydrogen", re.IGNORECASE)
_RO_ROLE_RE = re.compile(r"\b(?:scout|reviewer|review|auditor|audit|read[- ]?only|readonly)\b", re.IGNORECASE)
_XHIGH_PROMPT_RE = re.compile(r"(?:^|\s)(?:/effort\s+xhigh|--effort(?:=|\s+)xhigh)\b", re.IGNORECASE)
_PATH_KEYS = (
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


def _extract_model_and_effort(record: dict[str, Any], rec_type: str | None = None) -> tuple[str | None, str | None]:
    rget = record.get
    model = None
    for key in ("model", "modelName", "model_name"):
        val = rget(key)
        if isinstance(val, str) and val.strip():
            model = val.strip()
            break
    effort = None
    for key in ("effort", "thinking_effort", "thinkingEffort", "thinkingLevel"):
        val = rget(key)
        if isinstance(val, str) and val.strip():
            effort = val.strip()
            break

    rt = rec_type if rec_type is not None else str(rget("type", "")).upper()
    content = rget("content")
    if isinstance(content, str) and (
        rt == "USER_SETTINGS_CHANGE" or (rt in _SETTINGS_CONTENT_TYPES and "USER_SETTINGS_CHANGE" in content)
    ):
        m_match = _USER_MODEL_SEL_RE.search(content)
        if m_match:
            m_cand = m_match.group(1).strip()
            if m_cand and not any(ch in m_cand for ch in '();="\''):
                model = m_cand
        e_match = _USER_EFFORT_SEL_RE.search(content)
        if e_match:
            e_cand = e_match.group(1).strip()
            if _VALID_EFFORT_RE.match(e_cand):
                effort = e_cand
    return model, effort


def _count_subagent_calls(record: dict[str, Any], rec_type: str | None = None) -> int:
    count = 0
    rget = record.get
    if "tool_calls" in record or "toolCalls" in record:
        for list_key in ("tool_calls", "toolCalls"):
            tool_calls = rget(list_key)
            if isinstance(tool_calls, list):
                for tc in tool_calls:
                    if isinstance(tc, dict) and (tc.get("name") == "invoke_subagent" or tc.get("tool") == "invoke_subagent"):
                        count += 1
    if "toolCall" in record:
        tc_single = rget("toolCall")
        if isinstance(tc_single, dict) and tc_single.get("name") == "invoke_subagent":
            count += 1
    if rget("tool") == "invoke_subagent" or rget("tool_name") == "invoke_subagent":
        count += 1
    rt = rec_type if rec_type is not None else str(rget("type", "")).upper()
    if rt == "INVOKE_SUBAGENT":
        count += 1
    return count


def _extract_tool_output_info(
    record: dict[str, Any],
    rec_type: str | None = None,
    role_lower: str | None = None,
) -> tuple[bool, str, str]:
    """Return (is_tool_output, tool_name, output_text)."""
    rget = record.get
    rt = rec_type if rec_type is not None else str(rget("type", "")).upper()
    role = role_lower if role_lower is not None else str(rget("role", "")).lower()
    tc_val = rget("toolCall") if "toolCall" in record else None
    tool_name = str(
        rget("tool_name")
        or rget("tool")
        or (tc_val.get("name") if isinstance(tc_val, dict) else None)
        or rt
        or "tool"
    )

    if tool_name == "invoke_subagent" or rt == "INVOKE_SUBAGENT":
        return False, tool_name, ""

    for key in ("tool_output", "output", "result"):
        if key in record:
            val = record[key]
            if isinstance(val, str) and val:
                return True, tool_name, val

    if rt in TOOL_RESULT_TYPES or role == "tool":
        content = rget("content")
        if isinstance(content, str):
            return True, tool_name, content

    if "truncated_fields" in record:
        tf = record["truncated_fields"]
        if isinstance(tf, list) and tf and rt not in ("USER_INPUT", "PLANNER_RESPONSE"):
            content = rget("content")
            return True, tool_name, content if isinstance(content, str) else ""

    return False, tool_name, ""


def _extract_always_on_edit_targets(record: dict[str, Any], rec_type: str | None = None) -> list[tuple[str, str]]:
    """Return list of (tool_name, target_path) for any edit tool call/step targeting AGENTS.md or GEMINI.md."""
    rget = record.get
    rt = rec_type if rec_type is not None else str(rget("type", "")).upper()
    has_tc = "tool_calls" in record or "toolCalls" in record or "toolCall" in record
    step_tool = str(rget("tool_name") or rget("tool") or rt)
    if not has_tc and step_tool not in ALWAYS_ON_EDIT_TOOLS and rt not in ALWAYS_ON_EDIT_TOOLS:
        return []

    def _find_path(mapping: Any) -> str | None:
        if not isinstance(mapping, dict):
            return None
        for key in _PATH_KEYS:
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

    if has_tc:
        for list_key in ("tool_calls", "toolCalls"):
            tcalls = rget(list_key)
            if isinstance(tcalls, list):
                for tc in tcalls:
                    if isinstance(tc, dict):
                        tname = str(tc.get("name") or tc.get("tool") or "")
                        _check_call(tname, tc)

        tc_single = rget("toolCall")
        if isinstance(tc_single, dict):
            tname = str(tc_single.get("name") or tc_single.get("tool") or "")
            _check_call(tname, tc_single)

    if step_tool in ALWAYS_ON_EDIT_TOOLS or rt in ALWAYS_ON_EDIT_TOOLS:
        effective_name = step_tool if step_tool in ALWAYS_ON_EDIT_TOOLS else rt
        for candidate in (
            record,
            _parse_args(rget("args")),
            _parse_args(rget("arguments")),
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


def _emit_session_autopsy_findings(
    session_id: str,
    t_path: Path,
    turn_count: int,
    compaction_resets: int,
    cumulative_est_tokens: int,
    cumulative_bytes: int,
    large_tool_outputs: list[dict[str, Any]],
    subagent_calls: int,
    model_or_effort_swaps: int,
    only_healthy_orchestrator_swaps: bool,
    models_observed: list[str],
    efforts_observed: list[str],
    peak_swap_context_tokens: int,
    uncached_spike_ratio: float | None,
    ping_pong_swaps: int,
    mid_session_always_on_edits: list[dict[str, Any]],
) -> list[Finding]:
    findings: list[Finding] = []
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
                    f"ping-pong model swap(s) (including Plan-Execute or Orchestrator hand-backs; "
                    f"peak swap context: {peak_swap_context_tokens:,} tokens; "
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
    return findings


def _extract_tool_calls_from_record(rec: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """Extract normalized (tool_name_lower, args_dict) pairs from a transcript record."""
    if "tool_calls" not in rec and "toolCalls" not in rec and "toolCall" not in rec:
        return []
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


def _build_workspace_prefixes(
    workspace: Path | str | None,
    extra_roots: list[str] | tuple[str, ...] = (),
) -> tuple[str, ...]:
    prefixes: list[str] = []
    seen: set[str] = set()
    cands: list[str] = []
    if workspace is not None:
        ws_str = str(workspace).strip()
        if ws_str:
            cands.append(ws_str)
            try:
                cands.append(os.path.abspath(ws_str))
            except OSError:
                pass
            try:
                cands.append(os.path.realpath(ws_str))
            except OSError:
                pass
    cands.extend(extra_roots)
    for raw in cands:
        p = raw.replace("\\", "/").strip().rstrip("/")
        if not p or p == ".":
            continue
        p = posixpath.normpath(p).rstrip("/")
        if p and p not in ("/", ".") and p not in seen:
            seen.add(p)
            prefixes.append(p)
    prefixes.sort(key=len, reverse=True)
    return tuple(prefixes)


def _norm_edit_target(path: str, workspace_prefixes: tuple[str, ...] = ()) -> str:
    norm = path.replace("\\", "/").strip()
    if not norm:
        return norm
    norm = posixpath.normpath(norm)
    for pref in workspace_prefixes:
        if norm == pref:
            norm = "."
            break
        if norm.startswith(pref + "/"):
            norm = norm[len(pref) + 1 :]
            break
    while norm.startswith("./"):
        norm = norm[2:]
    return norm


def _scan_transcript_combined(
    t_entry: dict[str, Any],
    *,
    do_autopsy: bool = True,
    do_route: bool = False,
    base_workspace_prefixes: tuple[str, ...] = (),
    route_patterns: tuple[Any, Any, Any, Any] | None = None,
) -> tuple[tuple[dict[str, Any], list[Finding]] | None, tuple[dict[str, Any], list[Finding]] | None]:
    t_path: Path = t_entry["path"]
    parsed_records: list[tuple[int, dict[str, Any]]] = t_entry["parsed_records"]
    malformed_lines: int = t_entry["malformed_lines"]
    full_map: dict[int, str] = t_entry["full_map"]
    session_id: str = t_entry["session_id"]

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

    # Route state
    user_texts: list[str] = []
    orchestrator_detected = False
    sub120k_edit_cmd_steps = 0
    pending_edit_cmd_calls: dict[str, int] = {}
    large_read_outputs: list[dict[str, Any]] = []
    is_swarm_session = False
    swarm_workers_added: list[str] = []
    swarm_worker_set: set[str] = set()
    file_editors_raw: list[tuple[str, str]] = []
    rec_cwds: list[str] = []
    seen_cwds: set[str] = set()

    n_records = len(parsed_records)

    for idx, (line_bytes, rec) in enumerate(parsed_records):
        rget = rec.get
        step_idx = rget("step_index", idx)
        rec_type = str(rget("type", "")).upper()
        role = str(rget("role", "")).lower()
        source = str(rget("source", "")).upper()

        is_user = rec_type == "USER_INPUT" or role == "user" or source == "USER_EXPLICIT"
        is_model = rec_type == "PLANNER_RESPONSE" or role == "assistant" or source == "MODEL"

        in_tok_raw = rget("input_tokens")
        cache_tok_raw = rget("cache_read_tokens")
        has_in_tok = isinstance(in_tok_raw, int) and in_tok_raw >= 0
        has_cache_tok = isinstance(cache_tok_raw, int) and cache_tok_raw >= 0
        logged_turn_context: int | None = None
        if has_in_tok or has_cache_tok:
            logged_turn_context = (in_tok_raw if has_in_tok else 0) + (cache_tok_raw if has_cache_tok else 0)
            last_logged_context = logged_turn_context

        if do_autopsy:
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

            out_tok_raw = rget("output_tokens")
            if has_in_tok:
                logged_input_tokens += in_tok_raw
            if isinstance(out_tok_raw, int) and out_tok_raw >= 0:
                logged_output_tokens += out_tok_raw
            if has_cache_tok:
                logged_cache_read_tokens += cache_tok_raw

            is_compaction = rec_type in COMPACTION_RESET_TYPES or str(rget("event", "")).lower() in ("compact", "clear")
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
                edit_targets = _extract_always_on_edit_targets(rec, rec_type=rec_type)
                if edit_targets and pending_always_on_edit is None:
                    tname, target_path = edit_targets[0]
                    pending_always_on_edit = {
                        "step_index": step_idx,
                        "turn": current_turn,
                        "tool": tname,
                        "path": target_path,
                    }

        subagent_calls += _count_subagent_calls(rec, rec_type=rec_type)

        # Fast-path step text extraction
        if (
            "thinking" not in rec
            and "output" not in rec
            and "tool_output" not in rec
            and "result" not in rec
            and "text" not in rec
            and "tool_calls" not in rec
            and "toolCalls" not in rec
        ):
            c_only = rget("content")
            step_text = c_only if isinstance(c_only, str) and c_only else ""
        else:
            text_parts: list[str] = []
            for key in ("content", "thinking", "output", "tool_output", "result", "text"):
                if key in rec:
                    val = rec[key]
                    if isinstance(val, str) and val:
                        text_parts.append(val)
            for list_key in ("tool_calls", "toolCalls"):
                if list_key in rec and isinstance(rec[list_key], list):
                    text_parts.append(json.dumps(rec[list_key]))
            step_text = text_parts[0] if len(text_parts) == 1 else ("\n".join(text_parts) if text_parts else "")

        step_est_tokens = estimate_tokens(step_text) if step_text else max(1, line_bytes // 4)

        current_ctx = last_logged_context if last_logged_context is not None else cumulative_est_tokens
        cumulative_bytes += line_bytes
        cumulative_est_tokens += step_est_tokens
        if do_autopsy and step_est_tokens > peak_step_tokens:
            peak_step_tokens = step_est_tokens

        model, effort = _extract_model_and_effort(rec, rec_type=rec_type)
        model_swapped_here = False
        effort_swapped_here = False

        if model:
            if model not in models_observed:
                models_observed.append(model)
            if do_route and _ORCH_HYDRO_RE.search(model):
                orchestrator_detected = True
            if do_autopsy:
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
            if do_autopsy:
                if last_effort is not None and effort != last_effort:
                    effort_swapped_here = True
                    effort_swaps += 1
                    model_or_effort_swaps += 1
                last_effort = effort

        if do_autopsy:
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

            if idx == 0 or idx == n_records - 1 or (idx + 1) % 10 == 0:
                trajectory_samples.append(
                    {
                        "step_index": int(step_idx) if isinstance(step_idx, int) else idx,
                        "cumulative_bytes": cumulative_bytes,
                        "cumulative_est_tokens": cumulative_est_tokens,
                    }
                )

        if do_route:
            for ckey in ("cwd", "workspace", "workspaceRoot", "repo_root"):
                if ckey in rec:
                    cval = rec[ckey]
                    if isinstance(cval, str) and cval.strip() and cval not in seen_cwds:
                        seen_cwds.add(cval)
                        rec_cwds.append(cval)

            if is_user:
                raw_u = rget("content") or rget("text") or ""
                if isinstance(raw_u, str) and raw_u.strip():
                    cleaned_u = _USER_REQ_TAG_RE.sub("", raw_u).strip()
                    if cleaned_u:
                        user_texts.append(cleaned_u)
                        if _SWARM_SLASH_RE.match(cleaned_u):
                            is_swarm_session = True

            if "mode" in rec:
                mode_low = str(rec["mode"]).strip().lower()
                if mode_low == "orchestrator":
                    orchestrator_detected = True
                elif mode_low == "swarm":
                    is_swarm_session = True
            if "swarm_workers" in rec and isinstance(rec["swarm_workers"], list):
                is_swarm_session = True
                for w in rec["swarm_workers"]:
                    w_str = str(w).strip()
                    if w_str and w_str not in swarm_worker_set:
                        swarm_worker_set.add(w_str)
                        swarm_workers_added.append(w_str)

            actor = str(
                rget("agent")
                or rget("worker")
                or rget("sender")
                or rget("subagent")
                or rget("author")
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
                        file_editors_raw.append((target, call_actor))

            step_tool_lower = str(rget("tool_name") or rget("tool") or "").strip().lower()
            is_direct_swarm = rec_type == "SWARM" or (step_tool_lower == "swarm" and rec_type != "PLANNER_RESPONSE")
            if is_direct_swarm:
                is_swarm_session = True
                step_args: dict[str, Any] = {}
                for akey in ("args", "arguments", "input"):
                    raw_a = rget(akey)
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
                    raw_step_args = rget("args") or rget("arguments") or rget("input")
                    if isinstance(raw_step_args, str):
                        try:
                            raw_step_args = json.loads(raw_step_args)
                        except json.JSONDecodeError:
                            raw_step_args = None
                    target = (
                        _extract_target_path_from_mapping(rec)
                        or _extract_target_path_from_mapping(rget("metadata"))
                        or _extract_target_path_from_mapping(raw_step_args)
                    )
                    if target:
                        file_editors_raw.append((target, actor))

        is_tool_out, tool_name, out_text = _extract_tool_output_info(rec, rec_type=rec_type, role_lower=role)
        if is_tool_out:
            if isinstance(step_idx, int) and step_idx in full_map and len(full_map[step_idx]) > len(out_text):
                out_text = full_map[step_idx]
            out_chars = len(out_text)
            clipped = bool(rget("truncated_fields"))
            clipped_large = clipped and (out_chars == 0 or out_chars >= LARGE_TOOL_OUTPUT_CHAR_LIMIT)
            clipped_route = clipped and (out_chars == 0 or out_chars >= ROUTE_TELEPHONE_CHAR_LIMIT)
            need_autopsy_large = do_autopsy and (
                out_chars > LARGE_TOOL_OUTPUT_CHAR_LIMIT or clipped_large or out_chars >= LARGE_TOOL_OUTPUT_TOKEN_LIMIT * 2
            )
            need_route_large = do_route and (
                rec_type in BROAD_READ_TOOL_TYPES or tool_name.strip().lower() in BROAD_READ_TOOL_NAMES
            ) and (out_chars > ROUTE_TELEPHONE_CHAR_LIMIT or clipped_route)
            if need_autopsy_large or need_route_large:
                out_tokens = estimate_tokens(out_text)
                if do_autopsy and (
                    out_chars > LARGE_TOOL_OUTPUT_CHAR_LIMIT
                    or out_tokens > LARGE_TOOL_OUTPUT_TOKEN_LIMIT
                    or clipped_large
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
                if need_route_large:
                    large_read_outputs.append(
                        {
                            "step_index": step_idx,
                            "tool": tool_name,
                            "chars": out_chars,
                            "est_tokens": out_tokens,
                        }
                    )

    autopsy_res: tuple[dict[str, Any], list[Finding]] | None = None
    if do_autopsy:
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
            else n_records
        )
        monotonic = turn_count > 1 and compaction_resets == 0
        total_logged_input = logged_input_tokens + logged_cache_read_tokens
        cache_hit_pct = (
            round((logged_cache_read_tokens / total_logged_input) * 100.0, 1)
            if total_logged_input > 0
            else None
        )

        mtime_val = float(t_entry.get("mtime", 0.0) or 0.0)
        utc_date = (
            dt.datetime.fromtimestamp(mtime_val, tz=dt.timezone.utc).date().isoformat()
            if mtime_val > 0.0
            else "unknown"
        )

        session_summary = {
            "session_id": session_id,
            "path": str(t_path),
            "utc_date": utc_date,
            "step_count": n_records,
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
        session_findings = _emit_session_autopsy_findings(
            session_id=session_id,
            t_path=t_path,
            turn_count=turn_count,
            compaction_resets=compaction_resets,
            cumulative_est_tokens=cumulative_est_tokens,
            cumulative_bytes=cumulative_bytes,
            large_tool_outputs=large_tool_outputs,
            subagent_calls=subagent_calls,
            model_or_effort_swaps=model_or_effort_swaps,
            only_healthy_orchestrator_swaps=only_healthy_orchestrator_swaps,
            models_observed=models_observed,
            efforts_observed=efforts_observed,
            peak_swap_context_tokens=peak_swap_context_tokens,
            uncached_spike_ratio=uncached_spike_ratio,
            ping_pong_swaps=ping_pong_swaps,
            mid_session_always_on_edits=mid_session_always_on_edits,
        )
        autopsy_res = (session_summary, session_findings)

    route_res: tuple[dict[str, Any], list[Finding]] | None = None
    if do_route:
        if route_patterns is None:
            _heavy_reasoning_re, light_model_re, xhigh_re, heavy_standalone_re = _get_session_fence_patterns()
        else:
            _heavy_reasoning_re, light_model_re, xhigh_re, heavy_standalone_re = route_patterns

        session_prefixes = (
            _build_workspace_prefixes(None, [*base_workspace_prefixes, *rec_cwds])
            if rec_cwds
            else base_workspace_prefixes
        )
        file_editors: dict[str, set[str]] = {}
        for raw_target, ed_actor in file_editors_raw:
            file_editors.setdefault(_norm_edit_target(raw_target, session_prefixes), set()).add(ed_actor)

        has_xhigh = any(xhigh_re.search(e) for e in efforts_observed) or any(xhigh_re.search(m) for m in models_observed)
        is_heavy_reasoning = any(_is_heavy_reasoning_prompt(u) for u in user_texts)
        has_frontier_standalone = any(
            heavy_standalone_re.search(m) and not light_model_re.search(m) for m in models_observed
        )
        has_frontier_any = any(heavy_standalone_re.search(m) for m in models_observed)
        overlapping_files = sorted(path for path, editors in file_editors.items() if len(editors) >= 2)
        swarm_workers_count = max(len(swarm_worker_set), subagent_calls) if (is_swarm_session and not swarm_worker_set) else len(swarm_worker_set)

        route_summary = {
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
        route_findings: list[Finding] = []
        if has_xhigh and not is_heavy_reasoning:
            route_findings.append(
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
            route_findings.append(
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
        if is_swarm_session and (swarm_workers_count < ROUTE_SWARM_MIN_WORKERS or overlapping_files):
            detail = (
                f"spawned only {swarm_workers_count} worker(s) (<{ROUTE_SWARM_MIN_WORKERS})"
                if (is_swarm_session and swarm_workers_count < ROUTE_SWARM_MIN_WORKERS)
                else f"hit overlapping worker edits on {', '.join(overlapping_files)}"
            )
            route_findings.append(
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
            route_findings.append(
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
        route_res = (route_summary, route_findings)

    return autopsy_res, route_res


def _analyze_single_transcript(t_entry: dict[str, Any]) -> tuple[dict[str, Any], list[Finding]]:
    autopsy_res, _ = _scan_transcript_combined(t_entry, do_autopsy=True, do_route=False)
    assert autopsy_res is not None
    return autopsy_res


def _session_e3_units(session: dict[str, Any]) -> tuple[float, bool]:
    """Return (E3-model normalized units, used_logged_tokens) for a single session (SRC-038 weights)."""
    in_tok = int(session.get("logged_input_tokens", 0) or 0)
    cache_tok = int(session.get("logged_cache_read_tokens", 0) or 0)
    out_tok = int(session.get("logged_output_tokens", 0) or 0)
    if (in_tok + cache_tok + out_tok) > 0:
        units = (in_tok * 1.0 + cache_tok * 0.05 + out_tok * 5.0) / 1_000_000.0
        return units, True
    est_tok = int(session.get("total_est_tokens", 0) or 0)
    return (est_tok * 1.0) / 1_000_000.0, False


def compute_cost_trend(sessions: list[dict[str, Any]]) -> dict[str, Any]:
    """Group session-autopsy records chronologically by UTC date with E3-model proxy units."""
    by_date: dict[str, list[dict[str, Any]]] = {}
    for sess in sessions:
        day = str(sess.get("utc_date") or "unknown")
        by_date.setdefault(day, []).append(sess)

    days_out: list[dict[str, Any]] = []
    tot_sessions = 0
    tot_turns = 0
    tot_est_tokens = 0
    tot_in = 0
    tot_cache = 0
    tot_out = 0
    tot_pp_swaps = 0
    tot_pp_sessions = 0
    tot_units = 0.0

    for day in sorted(by_date.keys()):
        bucket = by_date[day]
        n_sess = len(bucket)
        turns = sum(int(s.get("turn_count", 0) or 0) for s in bucket)
        est_tok = sum(int(s.get("total_est_tokens", 0) or 0) for s in bucket)
        in_tok = sum(int(s.get("logged_input_tokens", 0) or 0) for s in bucket)
        cache_tok = sum(int(s.get("logged_cache_read_tokens", 0) or 0) for s in bucket)
        out_tok = sum(int(s.get("logged_output_tokens", 0) or 0) for s in bucket)
        pp_swaps = sum(int(s.get("ping_pong_swaps", 0) or 0) for s in bucket)
        pp_sessions = sum(1 for s in bucket if int(s.get("ping_pong_swaps", 0) or 0) > 0)

        day_units = 0.0
        logged_count = 0
        for s in bucket:
            u, used_logged = _session_e3_units(s)
            day_units += u
            if used_logged:
                logged_count += 1

        if logged_count == n_sess and n_sess > 0:
            basis = "logged_tokens"
        elif logged_count == 0:
            basis = "estimated_tokens"
        else:
            basis = "mixed"

        denom = in_tok + cache_tok
        cache_hit_pct = round((cache_tok / denom) * 100.0, 1) if denom > 0 else None
        pp_rate_pct = round((pp_sessions / n_sess) * 100.0, 1) if n_sess > 0 else 0.0

        days_out.append(
            {
                "date": day,
                "sessions": n_sess,
                "total_turns": turns,
                "total_est_tokens": est_tok,
                "logged_input_tokens": in_tok,
                "logged_cache_read_tokens": cache_tok,
                "logged_output_tokens": out_tok,
                "cache_hit_pct": cache_hit_pct,
                "ping_pong_swaps": pp_swaps,
                "ping_pong_swap_rate_pct": pp_rate_pct,
                "e3_normalized_units": round(day_units, 4),
                "e3_basis": basis,
            }
        )

        tot_sessions += n_sess
        tot_turns += turns
        tot_est_tokens += est_tok
        tot_in += in_tok
        tot_cache += cache_tok
        tot_out += out_tok
        tot_pp_swaps += pp_swaps
        tot_pp_sessions += pp_sessions
        tot_units += day_units

    tot_denom = tot_in + tot_cache
    tot_cache_pct = round((tot_cache / tot_denom) * 100.0, 1) if tot_denom > 0 else None
    tot_pp_rate = round((tot_pp_sessions / tot_sessions) * 100.0, 1) if tot_sessions > 0 else 0.0

    return {
        "model_tier": "E3-model",
        "source_ref": "SRC-038",
        "disclaimer": (
            "Normalized E3-model proxy units (1.0x uncached input, 0.05x cache-read, 5.0x output per 1M tokens; "
            "falls back to 1.0x estimated tokens when logged token counts are absent). Not a provider billing invoice."
        ),
        "days": days_out,
        "totals": {
            "days_count": len(days_out),
            "sessions": tot_sessions,
            "total_turns": tot_turns,
            "total_est_tokens": tot_est_tokens,
            "cache_hit_pct": tot_cache_pct,
            "ping_pong_swaps": tot_pp_swaps,
            "ping_pong_swap_rate_pct": tot_pp_rate,
            "e3_normalized_units": round(tot_units, 4),
        },
    }


def format_cost_trend_report(trend: dict[str, Any]) -> str:
    """Format a chronological UTC-date cost-trend table with explicit E3-model non-billing notice."""
    lines: list[str] = []
    totals = trend.get("totals", {})
    lines.append(
        f"[cost-trend] days={totals.get('days_count', 0)} | sessions={totals.get('sessions', 0)} | "
        f"turns={totals.get('total_turns', 0)} | e3_units={totals.get('e3_normalized_units', 0.0):.4f} [{trend.get('model_tier', 'E3-model')}]"
    )
    days = trend.get("days") or []
    if days:
        lines.append("  UTC Date   | Sessions | Turns | Cache Hit | Ping-Pong Rate | E3 Units | Basis")
        lines.append("  -----------+----------+-------+-----------+----------------+----------+-----------------")
        for row in days:
            ch = f"{row['cache_hit_pct']:5.1f}%" if row.get("cache_hit_pct") is not None else "   n/a"
            pp = f"{row['ping_pong_swap_rate_pct']:5.1f}% ({row['ping_pong_swaps']})"
            lines.append(
                f"  {row['date']:<10} | {row['sessions']:>8} | {row['total_turns']:>5} | "
                f"{ch:>9} | {pp:<14} | {row['e3_normalized_units']:>8.4f} | {row['e3_basis']}"
            )
    else:
        lines.append("  No matching sessions found for trend aggregation.")
    lines.append(f"  Note: {trend.get('disclaimer', '')}")
    return "\n".join(lines)


def run_session_autopsy(
    transcripts_dir: Path,
    extra_transcript_dirs: list[Path] | None = None,
    transcript_cache: dict[Path, dict[str, Any]] | None = None,
    since_date: str | None = None,
    session_filter: str | None = None,
    limit: int | None = None,
    include_trend: bool = False,
) -> dict[str, Any]:
    findings: list[Finding] = []
    existing_dirs, loaded_transcripts = load_transcripts_once(
        transcripts_dir,
        extra_transcript_dirs=extra_transcript_dirs,
        cache=transcript_cache,
        since_date=since_date,
        session_filter=session_filter,
        limit=limit,
    )
    if not existing_dirs:
        empty_res: dict[str, Any] = {
            "transcripts_dir": str(transcripts_dir),
            "scanned_roots": [],
            "dir_exists": False,
            "sessions_scanned": 0,
            "sessions": [],
            "findings": [],
        }
        if include_trend:
            empty_res["cost_trend"] = compute_cost_trend([])
        return empty_res

    sessions: list[dict[str, Any]] = []
    for t_entry in loaded_transcripts:
        session_summary, session_findings = _analyze_single_transcript(t_entry)
        sessions.append(session_summary)
        findings.extend(session_findings)

    result: dict[str, Any] = {
        "transcripts_dir": str(transcripts_dir),
        "scanned_roots": [str(d) for d in existing_dirs],
        "dir_exists": True,
        "sessions_scanned": len(sessions),
        "sessions": sessions,
        "findings": [f.to_dict() for f in findings],
    }
    if include_trend:
        result["cost_trend"] = compute_cost_trend(sessions)
    return result


def _evaluate_preflight_route(
    prompt_text: str | None,
    model_name: str | None,
) -> dict[str, Any] | None:
    if prompt_text is None and model_name is None:
        return None

    prompt = (prompt_text or "").strip()
    model = (model_name or "").strip()
    _heavy_reasoning_re, light_model_re, xhigh_re, heavy_standalone_re = _get_session_fence_patterns()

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
    has_xhigh_prompt = bool(_XHIGH_PROMPT_RE.search(prompt))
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


def _collect_route_preflight_and_agents(
    workspace: Path,
    prompt_text: str | None,
    model_name: str | None,
    route_patterns: tuple[Any, Any, Any, Any],
) -> tuple[dict[str, Any] | None, list[dict[str, Any]], list[Finding]]:
    _heavy_reasoning_re, light_model_re, xhigh_re, heavy_standalone_re = route_patterns
    findings: list[Finding] = []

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

    agents_report = _discover_agents(workspace)
    for agent in agents_report:
        role_blob = f"{agent['stem']} {agent['name']} {agent['description']}"
        is_read_only_role = bool(
            _RO_ROLE_RE.search(role_blob)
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
    return preflight_info, agents_report, findings


def run_route_audit(
    workspace: Path,
    transcripts_dir: Path | None = None,
    extra_transcript_dirs: list[Path] | None = None,
    prompt_text: str | None = None,
    model_name: str | None = None,
    transcript_cache: dict[Path, dict[str, Any]] | None = None,
    since_date: str | None = None,
    session_filter: str | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    route_patterns = _get_session_fence_patterns()
    preflight_info, agents_report, findings = _collect_route_preflight_and_agents(
        workspace, prompt_text, model_name, route_patterns
    )

    _existing_dirs, loaded_transcripts = load_transcripts_once(
        transcripts_dir,
        extra_transcript_dirs=extra_transcript_dirs,
        cache=transcript_cache,
        since_date=since_date,
        session_filter=session_filter,
        limit=limit,
    )

    base_prefixes = _build_workspace_prefixes(workspace)
    sessions_route: list[dict[str, Any]] = []
    for t_entry in loaded_transcripts:
        _, route_pair = _scan_transcript_combined(
            t_entry,
            do_autopsy=False,
            do_route=True,
            base_workspace_prefixes=base_prefixes,
            route_patterns=route_patterns,
        )
        assert route_pair is not None
        r_summary, r_findings = route_pair
        sessions_route.append(r_summary)
        findings.extend(r_findings)

    return {
        "workspace": str(workspace),
        "transcripts_dir": str(transcripts_dir) if transcripts_dir is not None else None,
        "agents_scanned": len(agents_report),
        "agents": agents_report,
        "sessions_scanned": len(sessions_route),
        "sessions": sessions_route,
        "preflight": preflight_info,
        "findings": [f.to_dict() for f in findings],
    }


def run_session_autopsy_and_route(
    workspace: Path,
    transcripts_dir: Path,
    extra_transcript_dirs: list[Path] | None = None,
    prompt_text: str | None = None,
    model_name: str | None = None,
    transcript_cache: dict[Path, dict[str, Any]] | None = None,
    since_date: str | None = None,
    session_filter: str | None = None,
    limit: int | None = None,
    include_trend: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run session-autopsy and route-audit in a single transcript discovery and per-record pass."""
    route_patterns = _get_session_fence_patterns()
    preflight_info, agents_report, route_findings = _collect_route_preflight_and_agents(
        workspace, prompt_text, model_name, route_patterns
    )

    existing_dirs, loaded_transcripts = load_transcripts_once(
        transcripts_dir,
        extra_transcript_dirs=extra_transcript_dirs,
        cache=transcript_cache,
        since_date=since_date,
        session_filter=session_filter,
        limit=limit,
    )

    autopsy_sessions: list[dict[str, Any]] = []
    autopsy_findings: list[Finding] = []
    route_sessions: list[dict[str, Any]] = []
    base_prefixes = _build_workspace_prefixes(workspace)

    for t_entry in loaded_transcripts:
        autopsy_pair, route_pair = _scan_transcript_combined(
            t_entry,
            do_autopsy=True,
            do_route=True,
            base_workspace_prefixes=base_prefixes,
            route_patterns=route_patterns,
        )
        assert autopsy_pair is not None and route_pair is not None
        a_summary, a_findings = autopsy_pair
        r_summary, r_findings = route_pair
        autopsy_sessions.append(a_summary)
        autopsy_findings.extend(a_findings)
        route_sessions.append(r_summary)
        route_findings.extend(r_findings)

    if not existing_dirs:
        autopsy_res: dict[str, Any] = {
            "transcripts_dir": str(transcripts_dir),
            "scanned_roots": [],
            "dir_exists": False,
            "sessions_scanned": 0,
            "sessions": [],
            "findings": [],
        }
    else:
        autopsy_res = {
            "transcripts_dir": str(transcripts_dir),
            "scanned_roots": [str(d) for d in existing_dirs],
            "dir_exists": True,
            "sessions_scanned": len(autopsy_sessions),
            "sessions": autopsy_sessions,
            "findings": [f.to_dict() for f in autopsy_findings],
        }
    if include_trend:
        autopsy_res["cost_trend"] = compute_cost_trend(autopsy_sessions)

    route_res = {
        "workspace": str(workspace),
        "transcripts_dir": str(transcripts_dir) if transcripts_dir is not None else None,
        "agents_scanned": len(agents_report),
        "agents": agents_report,
        "sessions_scanned": len(route_sessions),
        "sessions": route_sessions,
        "preflight": preflight_info,
        "findings": [f.to_dict() for f in route_findings],
    }
    return autopsy_res, route_res
