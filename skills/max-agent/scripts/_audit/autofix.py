"""Safe, dry-run-by-default autofixer for agy_max_audit (Python 3.12 stdlib only).

Handles three deterministic, low-risk fix categories without mutating always-on
prefix files (AGENTS.md / GEMINI.md):
  1. quiet-runners  -- add quiet test runner flags in package.json, Makefile,
                       .github/workflows/*.{yml,yaml}, pyproject.toml, pytest.ini
  2. rules-trigger  -- convert bloated `trigger: always_on` rules (>500t) to
                       `trigger: model_decision`
  3. hooks-parity   -- restore byte-identical 3-way hooks.json parity
"""

from __future__ import annotations

import difflib
import importlib.util
import json
import re
import tomllib
from pathlib import Path
from typing import Any

from .common import ALWAYS_ON_SINGLE_LIMIT, _strip_yaml_inline_comment, estimate_tokens, parse_frontmatter
from .prompt_output import (
    _MAKEFILE_VAR_RE,
    _check_noisy_command_line,
    _discover_subpackage_manifests,
    _has_trailing_line_continuation,
    _is_makefile_path_or_tool_var,
    _is_watch_or_interactive_script,
    _split_ini_inline_comment,
    analyze_command_segment,
    split_command_spans,
)


def safe_read_text(path: Path) -> str:
    with path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        return fh.read()


AUTOFIX_CATEGORIES = ("quiet-runners", "rules-trigger", "hooks-parity")


def _unified_diff(rel_path: str, old_text: str, new_text: str) -> str:
    return "".join(
        difflib.unified_diff(
            old_text.splitlines(keepends=True),
            new_text.splitlines(keepends=True),
            fromfile=f"a/{rel_path}",
            tofile=f"b/{rel_path}",
        )
    )


def rewrite_noisy_command(command: str) -> str:
    """Apply targeted quiet-flag rewrites to a command or compound shell line using exact token spans."""
    if not _check_noisy_command_line(command):
        return command

    all_edits: list[tuple[int, int, str]] = []
    for seg_text, seg_start, _seg_end in split_command_spans(command):
        for hit in analyze_command_segment(seg_text, base_offset=seg_start):
            all_edits.extend(hit.get("edits") or [])

    if not all_edits:
        return command

    updated = command
    for start, end, repl in sorted(all_edits, key=lambda item: (item[0], item[1]), reverse=True):
        updated = updated[:start] + repl + updated[end:]

    # Only accept rewrite if it reduces or eliminates noisy command findings
    if len(_check_noisy_command_line(updated)) < len(_check_noisy_command_line(command)):
        return updated
    return command


def _rewrite_logical_chunks(chunks: list[tuple[int, str]]) -> dict[int, str]:
    """Rewrite a logical multiline command and map edits back to exact physical chunk indices."""
    non_empty = [(idx, txt) for idx, txt in chunks if txt]
    if not non_empty:
        return {}

    parts: list[str] = []
    spans_map: list[tuple[int, str, int, int]] = []
    cursor = 0
    for idx, txt in non_empty:
        if parts:
            parts.append(" ")
            cursor += 1
        ls = cursor
        parts.append(txt)
        cursor += len(txt)
        spans_map.append((idx, txt, ls, cursor))

    logical_cmd = "".join(parts)
    if not _check_noisy_command_line(logical_cmd):
        return {}

    all_edits: list[tuple[int, int, str]] = []
    for seg_text, seg_start, _seg_end in split_command_spans(logical_cmd):
        for hit in analyze_command_segment(seg_text, base_offset=seg_start):
            all_edits.extend(hit.get("edits") or [])
    if not all_edits:
        return {}

    per_line_edits: dict[int, list[tuple[int, int, str]]] = {}
    for es, ee, repl in all_edits:
        mapped = False
        for idx, txt, ls, le in spans_map:
            if ls <= es and ee <= le:
                per_line_edits.setdefault(idx, []).append((es - ls, ee - ls, repl))
                mapped = True
                break
            if es == ls - 1 and ee <= le and repl == "":
                loc_e = ee - ls
                if loc_e < len(txt) and txt[loc_e].isspace():
                    loc_e += 1
                per_line_edits.setdefault(idx, []).append((0, loc_e, ""))
                mapped = True
                break
        if not mapped:
            return {}

    updated_chunks: dict[int, str] = {}
    for idx, txt, _ls, _le in spans_map:
        edits = per_line_edits.get(idx)
        if not edits:
            updated_chunks[idx] = txt
            continue
        cur = txt
        for s, e, r in sorted(edits, key=lambda item: (item[0], item[1]), reverse=True):
            cur = cur[:s] + r + cur[e:]
        updated_chunks[idx] = cur.rstrip()

    new_logical = " ".join(updated_chunks[idx] for idx, _txt, _ls, _le in spans_map if updated_chunks[idx])
    if len(_check_noisy_command_line(new_logical)) >= len(_check_noisy_command_line(logical_cmd)):
        return {}

    return {
        idx: updated_chunks[idx]
        for idx, orig_txt, _ls, _le in spans_map
        if updated_chunks[idx] != orig_txt
    }


def _plan_package_json_fix(path: Path) -> tuple[str, str] | None:
    raw = safe_read_text(path)
    try:
        pkg = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(pkg, dict) or not isinstance(pkg.get("scripts"), dict):
        return None

    changed_keys: list[str] = []
    scripts = dict(pkg["scripts"])
    for key, val in list(scripts.items()):
        if not isinstance(val, str) or _is_watch_or_interactive_script(str(key), val):
            continue
        rewritten = rewrite_noisy_command(val)
        if rewritten != val:
            scripts[key] = rewritten
            changed_keys.append(key)

    if not changed_keys:
        return None
    pkg_new = dict(pkg)
    pkg_new["scripts"] = scripts
    new_text = json.dumps(pkg_new, indent=2, ensure_ascii=False) + "\n"
    return new_text, f"Added quiet runner flags to package.json script(s): {', '.join(changed_keys)}"


def _plan_makefile_fix(path: Path) -> tuple[str, str] | None:
    raw = safe_read_text(path)
    lines = raw.splitlines(keepends=True)
    out_lines = list(lines)
    changed = 0
    i = 0
    n = len(lines)
    skip_cont = False

    while i < n:
        ln = lines[i]
        eol = "\r\n" if ln.endswith("\r\n") else ("\n" if ln.endswith("\n") else "")
        body = ln[:-len(eol)] if eol else ln
        if skip_cont:
            if not _has_trailing_line_continuation(body):
                skip_cont = False
            i += 1
            continue

        stripped = body.lstrip(" \t")
        indent = body[: len(body) - len(stripped)]
        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        if not indent.startswith("\t"):
            m_var = _MAKEFILE_VAR_RE.match(stripped)
            if m_var:
                lhs, op, rhs = m_var.group(1), m_var.group(2), m_var.group(3)
                if _is_makefile_path_or_tool_var(lhs, rhs):
                    if _has_trailing_line_continuation(body):
                        skip_cont = True
                    i += 1
                    continue
                # Rewrite RHS only (preserving `VAR := `)
                rhs_prefix_end = body.find(op) + len(op)
                while rhs_prefix_end < len(body) and body[rhs_prefix_end].isspace():
                    rhs_prefix_end += 1
                var_prefix = body[:rhs_prefix_end]
                group_v: list[tuple[int, str, str, bool, str]] = []
                j = i
                while j < n:
                    gln = lines[j]
                    geol = "\r\n" if gln.endswith("\r\n") else ("\n" if gln.endswith("\n") else "")
                    gbody = gln[:-len(geol)] if geol else gln
                    has_cont = _has_trailing_line_continuation(gbody)
                    if j == i:
                        gind = var_prefix
                        frag = (gbody[len(var_prefix) : -1].rstrip() if has_cont else gbody[len(var_prefix) :].strip())
                    else:
                        gstrip = gbody.lstrip(" \t")
                        gind = gbody[: len(gbody) - len(gstrip)]
                        frag = (gbody[len(gind) : -1].rstrip() if has_cont else gstrip)
                    group_v.append((j, gind, frag, has_cont, geol))
                    j += 1
                    if not has_cont:
                        break
                updates = _rewrite_logical_chunks([(idx, frag) for idx, _ind, frag, _hc, _geol in group_v])
                for idx, gind, _frag, has_cont, geol in group_v:
                    if idx in updates:
                        suffix = " \\" if has_cont else ""
                        out_lines[idx] = gind + updates[idx] + suffix + geol
                        changed += 1
                i = j
                continue
            if ":" in stripped and not stripped.startswith(";"):
                if ";" in stripped:
                    semi_idx = body.find(";")
                    recipe_start = semi_idx + 1
                    while recipe_start < len(body) and body[recipe_start] in (" ", "\t"):
                        recipe_start += 1
                    after_semi = body[recipe_start:].strip()
                    if after_semi:
                        rule_prefix = body[:recipe_start]
                        group_r: list[tuple[int, str, str, bool, str]] = []
                        j = i
                        while j < n:
                            gln = lines[j]
                            geol = "\r\n" if gln.endswith("\r\n") else ("\n" if gln.endswith("\n") else "")
                            gbody = gln[:-len(geol)] if geol else gln
                            has_cont = _has_trailing_line_continuation(gbody)
                            if j == i:
                                gind = rule_prefix
                                frag = (
                                    gbody[len(rule_prefix) : -1].rstrip()
                                    if has_cont
                                    else gbody[len(rule_prefix) :].strip()
                                )
                            else:
                                gstrip = gbody.lstrip(" \t")
                                gind = gbody[: len(gbody) - len(gstrip)]
                                frag = gbody[len(gind) : -1].rstrip() if has_cont else gstrip
                            group_r.append((j, gind, frag, has_cont, geol))
                            j += 1
                            if not has_cont:
                                break
                        updates = _rewrite_logical_chunks([(idx, frag) for idx, _ind, frag, _hc, _geol in group_r])
                        for idx, gind, _frag, has_cont, geol in group_r:
                            if idx in updates:
                                suffix = " \\" if has_cont else ""
                                out_lines[idx] = gind + updates[idx] + suffix + geol
                                changed += 1
                        i = j
                        continue
                if _has_trailing_line_continuation(body):
                    skip_cont = True
                i += 1
                continue
            if not indent:
                if _has_trailing_line_continuation(body):
                    skip_cont = True
                i += 1
                continue

        group: list[tuple[int, str, str, bool, str]] = []
        j = i
        while j < n:
            gln = lines[j]
            geol = "\r\n" if gln.endswith("\r\n") else ("\n" if gln.endswith("\n") else "")
            gbody = gln[:-len(geol)] if geol else gln
            gstrip = gbody.lstrip(" \t")
            gind = gbody[: len(gbody) - len(gstrip)]
            has_cont = _has_trailing_line_continuation(gbody)
            frag = (gbody[len(gind) : -1].rstrip() if has_cont else gstrip)
            group.append((j, gind, frag, has_cont, geol))
            j += 1
            if not has_cont:
                break

        updates = _rewrite_logical_chunks([(idx, frag) for idx, _ind, frag, _hc, _geol in group])
        for idx, gind, _frag, has_cont, geol in group:
            if idx in updates:
                suffix = " \\" if has_cont else ""
                out_lines[idx] = gind + updates[idx] + suffix + geol
                changed += 1
        i = j

    if not changed:
        return None
    return "".join(out_lines), f"Added quiet runner flags on {changed} Makefile line(s)"


def _plan_workflow_fix(path: Path) -> tuple[str, str] | None:
    raw = safe_read_text(path)
    lines = raw.splitlines(keepends=True)
    out_lines = list(lines)
    changed = 0
    i = 0
    n = len(lines)
    with_indent: int | None = None

    while i < n:
        ln = lines[i]
        eol = "\r\n" if ln.endswith("\r\n") else ("\n" if ln.endswith("\n") else "")
        body = ln[:-len(eol)] if eol else ln
        stripped = body.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        cur_indent = len(body) - len(body.lstrip(" "))
        if with_indent is not None:
            if cur_indent <= with_indent:
                with_indent = None
            else:
                i += 1
                continue

        if re.match(r"^\s*(?:-\s*)?with\s*:\s*(?:#.*)?$", body):
            with_indent = cur_indent
            i += 1
            continue

        m_run = re.match(r"^(\s*(?:-\s*)?run\s*:\s*)(.*)$", body)
        if not m_run:
            m_other_blk = re.match(r"^(\s*)(?:-\s*)?[\w.-]+\s*:\s*[|>][+-]?\d*(?:\s+#.*)?$", body)
            if m_other_blk:
                blk_base = len(m_other_blk.group(1))
                j = i + 1
                blk_ind: int | None = None
                while j < n:
                    sub_ln = lines[j]
                    sub_body = sub_ln.rstrip("\r\n")
                    if not sub_body.strip():
                        j += 1
                        continue
                    sub_ind = len(sub_body) - len(sub_body.lstrip(" "))
                    if blk_ind is None:
                        if sub_ind <= blk_base:
                            break
                        blk_ind = sub_ind
                    elif sub_ind < blk_ind:
                        break
                    j += 1
                i = j
                continue
            i += 1
            continue

        prefix, rest = m_run.group(1), m_run.group(2)
        stripped_rest = rest.strip()
        base_indent = cur_indent
        scalar_m = re.match(r"^([|>])([+-])?(\d+)?(?:\s+#.*)?$", stripped_rest)
        if scalar_m:
            style = scalar_m.group(1)
            j = i + 1
            block_indent: int | None = None
            blk_entries: list[tuple[int, str, str, str]] = []
            while j < n:
                sub_ln = lines[j]
                sub_eol = "\r\n" if sub_ln.endswith("\r\n") else ("\n" if sub_ln.endswith("\n") else "")
                sub_body = sub_ln[:-len(sub_eol)] if sub_eol else sub_ln
                if not sub_body.strip():
                    blk_entries.append((j, "", "", sub_eol))
                    j += 1
                    continue
                sub_ind = len(sub_body) - len(sub_body.lstrip(" "))
                if block_indent is None:
                    if sub_ind <= base_indent:
                        break
                    block_indent = sub_ind
                elif sub_ind < block_indent:
                    break
                blk_entries.append((j, sub_body[:sub_ind], sub_body[sub_ind:], sub_eol))
                j += 1

            if style == ">":
                para_entries: list[tuple[int, str, str, str, str]] = []

                def _apply_folded_para(entries_list: list[tuple[int, str, str, str, str]]) -> int:
                    if not entries_list:
                        return 0
                    updates = _rewrite_logical_chunks(
                        [(e_idx, e_code) for e_idx, _ei, e_code, _etr, _eeol in entries_list]
                    )
                    para_changed = 0
                    for e_idx, e_ind, _e_code, e_tr, e_eol in entries_list:
                        if e_idx in updates:
                            if not updates[e_idx] and e_tr.strip() in ("", "\\"):
                                out_lines[e_idx] = ""
                            else:
                                out_lines[e_idx] = e_ind + updates[e_idx] + e_tr + e_eol
                            para_changed += 1
                    return para_changed

                for idx, c_ind, c_txt, c_eol in blk_entries:
                    if not c_txt or c_txt.startswith("#"):
                        changed += _apply_folded_para(para_entries)
                        para_entries = []
                        continue
                    no_cont = c_txt[:-1].rstrip() if _has_trailing_line_continuation(c_txt) else c_txt
                    clean_code = _strip_yaml_inline_comment(no_cont).strip()
                    trailing = c_txt[len(clean_code) :] if clean_code and c_txt.startswith(clean_code) else ""
                    if block_indent is not None and len(c_ind) > block_indent:
                        changed += _apply_folded_para(para_entries)
                        para_entries = []
                        if clean_code:
                            changed += _apply_folded_para([(idx, c_ind, clean_code, trailing, c_eol)])
                        continue
                    if clean_code:
                        para_entries.append((idx, c_ind, clean_code, trailing, c_eol))
                changed += _apply_folded_para(para_entries)
            else:
                k = 0
                while k < len(blk_entries):
                    idx, c_ind, c_txt, c_eol = blk_entries[k]
                    if not c_txt or c_txt.startswith("#"):
                        k += 1
                        continue
                    grp: list[tuple[int, str, str, bool, str, str]] = []
                    while k < len(blk_entries):
                        g_idx, g_ind, g_txt, g_eol = blk_entries[k]
                        has_cont = _has_trailing_line_continuation(g_txt)
                        no_cont = g_txt[:-1].rstrip() if has_cont else g_txt
                        clean_code = no_cont if has_cont else _strip_yaml_inline_comment(no_cont).strip()
                        trailing = no_cont[len(clean_code) :] if (not has_cont and clean_code and no_cont.startswith(clean_code)) else ""
                        grp.append((g_idx, g_ind, clean_code, has_cont, trailing, g_eol))
                        k += 1
                        if not has_cont:
                            break
                    updates = _rewrite_logical_chunks([(g_idx, g_code) for g_idx, _gi, g_code, _hc, _tr, _ge in grp])
                    last_kept: tuple[int, str, str, str, str] | None = None
                    for g_idx, g_ind, g_code, has_cont, trailing, g_eol in grp:
                        if g_idx in updates:
                            if not updates[g_idx] and not trailing.strip():
                                out_lines[g_idx] = ""
                                changed += 1
                                continue
                            suffix = " \\" if has_cont else trailing
                            out_lines[g_idx] = g_ind + updates[g_idx] + suffix + g_eol
                            last_kept = (g_idx, g_ind, updates[g_idx], trailing, g_eol)
                            changed += 1
                        else:
                            last_kept = (g_idx, g_ind, g_code, trailing, g_eol)
                    if grp and grp[-1][0] in updates and not updates[grp[-1][0]] and not grp[-1][4].strip() and last_kept is not None:
                        lk_idx, lk_ind, lk_code, lk_tr, lk_eol = last_kept
                        out_lines[lk_idx] = lk_ind + lk_code + lk_tr + lk_eol
            i = j
            continue

        # Single-line or plain multiline run: command
        j = i + 1
        plain_entries: list[tuple[int, str, str, bool, str, str]] = []
        if stripped_rest:
            has_cont_0 = _has_trailing_line_continuation(stripped_rest)
            no_cont_0 = stripped_rest[:-1].rstrip() if has_cont_0 else stripped_rest
            clean_0 = no_cont_0 if has_cont_0 else _strip_yaml_inline_comment(no_cont_0).strip()
            trailing_0 = no_cont_0[len(clean_0) :] if (not has_cont_0 and clean_0 and no_cont_0.startswith(clean_0)) else ""
            if clean_0:
                plain_entries.append((i, prefix, clean_0, has_cont_0, trailing_0, eol))
        while j < n:
            nxt_ln = lines[j]
            nxt_eol = "\r\n" if nxt_ln.endswith("\r\n") else ("\n" if nxt_ln.endswith("\n") else "")
            nxt_body = nxt_ln[:-len(nxt_eol)] if nxt_eol else nxt_ln
            nxt_stripped = nxt_body.strip()
            if not nxt_stripped or nxt_stripped.startswith("#"):
                break
            nxt_ind_len = len(nxt_body) - len(nxt_body.lstrip(" "))
            if nxt_ind_len <= base_indent or re.match(r"^(?:-\s+|\w[\w-]*\s*:)", nxt_stripped):
                break
            has_cont_k = _has_trailing_line_continuation(nxt_stripped)
            no_cont_k = nxt_stripped[:-1].rstrip() if has_cont_k else nxt_stripped
            clean_k = no_cont_k if has_cont_k else _strip_yaml_inline_comment(no_cont_k).strip()
            trailing_k = no_cont_k[len(clean_k) :] if (not has_cont_k and clean_k and no_cont_k.startswith(clean_k)) else ""
            if clean_k:
                plain_entries.append((j, nxt_body[:nxt_ind_len], clean_k, has_cont_k, trailing_k, nxt_eol))
            j += 1

        if j == i + 1:
            quote = ""
            inner = _strip_yaml_inline_comment(stripped_rest).strip()
            trailing_cmt = stripped_rest[len(inner) :] if stripped_rest.startswith(inner) else ""
            if len(inner) >= 2 and inner[0] == inner[-1] and inner[0] in ("'", '"'):
                quote = inner[0]
                inner = inner[1:-1]
            rewritten = rewrite_noisy_command(inner)
            if rewritten != inner and (not quote or quote not in rewritten):
                changed += 1
                out_lines[i] = f"{prefix}{quote}{rewritten}{quote}{trailing_cmt}{eol}"
        elif plain_entries:
            updates = _rewrite_logical_chunks([(p_idx, p_code) for p_idx, _pi, p_code, _hc, _tr, _pe in plain_entries])
            last_kept_p: tuple[int, str, str, str, str] | None = None
            for p_idx, p_ind, p_code, has_cont_k, trailing_k, p_eol in plain_entries:
                if p_idx in updates:
                    if not updates[p_idx] and not trailing_k.strip():
                        out_lines[p_idx] = ""
                        changed += 1
                        continue
                    suffix = " \\" if has_cont_k else trailing_k
                    out_lines[p_idx] = p_ind + updates[p_idx] + suffix + p_eol
                    last_kept_p = (p_idx, p_ind, updates[p_idx], trailing_k, p_eol)
                    changed += 1
                else:
                    last_kept_p = (p_idx, p_ind, p_code, trailing_k, p_eol)
            if plain_entries and plain_entries[-1][0] in updates and not updates[plain_entries[-1][0]] and not plain_entries[-1][4].strip() and last_kept_p is not None:
                lk_idx, lk_ind, lk_code, lk_tr, lk_eol = last_kept_p
                out_lines[lk_idx] = lk_ind + lk_code + lk_tr + lk_eol
        i = j

    if not changed:
        return None
    return "".join(out_lines), f"Added quiet runner flags on {changed} workflow run line(s)"


def _split_ini_tokens(text: str) -> list[str]:
    toks: list[str] = []
    buf: list[str] = []
    in_s = False
    in_d = False
    esc = False
    for ch in text:
        if esc:
            buf.append(ch)
            esc = False
            continue
        if ch == "\\" and (in_s or in_d):
            buf.append(ch)
            esc = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
            buf.append(ch)
            continue
        if ch == '"' and not in_s:
            in_d = not in_d
            buf.append(ch)
            continue
        if ch.isspace() and not in_s and not in_d:
            if buf:
                toks.append("".join(buf))
                buf = []
            continue
        buf.append(ch)
    if buf:
        toks.append("".join(buf))
    return toks


def _merge_quiet_addopts_str(existing: str) -> str:
    raw_toks = _split_ini_tokens(existing)
    tokens: list[str] = []
    skip_next = False
    for idx_t, tok in enumerate(raw_toks):
        if skip_next:
            skip_next = False
            continue
        if not tok or re.fullmatch(r"-(?:v{1,}|-verbose)", tok):
            continue
        if re.fullmatch(r"--tb=(?:long|native)", tok):
            continue
        if tok == "--tb" and idx_t + 1 < len(raw_toks) and raw_toks[idx_t + 1] in ("long", "native"):
            skip_next = True
            continue
        tokens.append(tok)
    joined = " ".join(tokens)
    has_q = bool(re.search(r"(?:^|\s)(?:-q+|--quiet)(?:\s|$)", joined))
    has_tb = bool(re.search(r"--tb=(?:short|line|no)\b", joined))
    if not has_q:
        tokens.append("-q")
    if not has_tb:
        tokens.append("--tb=short")
    return " ".join(tokens)


def _find_toml_pytest_addopts_span(lines: list[str]) -> tuple[int | None, int | None, int | None]:
    """Return (header_idx, addopts_start_idx, addopts_end_idx) for [tool.pytest.ini_options]."""
    in_ml_basic = False
    in_ml_lit = False
    arr_depth = 0
    header_idx: int | None = None
    in_section = False
    addopts_start: int | None = None
    addopts_end: int | None = None
    addopts_saw_val = False

    def _scan_toml_line(line: str, start_col: int) -> None:
        nonlocal in_ml_basic, in_ml_lit, arr_depth, addopts_saw_val
        in_basic = False
        in_lit = False
        p = start_col
        ln_len = len(line)
        while p < ln_len:
            if in_ml_basic:
                if line[p] == "\\":
                    p += 2
                    continue
                if line[p : p + 3] == '"""':
                    p += 3
                    while p < ln_len and line[p] == '"' and p < ln_len:
                        # Handle trailing extra quotes inside multiline basic string
                        if p + 1 < ln_len and line[p + 1] == '"':
                            p += 1
                        else:
                            break
                    in_ml_basic = False
                    addopts_saw_val = True
                    continue
                p += 1
                continue
            if in_ml_lit:
                if line[p : p + 3] == "'''":
                    p += 3
                    while p < ln_len and line[p] == "'" and p < ln_len:
                        if p + 1 < ln_len and line[p + 1] == "'":
                            p += 1
                        else:
                            break
                    in_ml_lit = False
                    addopts_saw_val = True
                    continue
                p += 1
                continue
            if in_basic:
                if line[p] == "\\":
                    p += 2
                    continue
                if line[p] == '"':
                    in_basic = False
                    addopts_saw_val = True
                p += 1
                continue
            if in_lit:
                if line[p] == "'":
                    in_lit = False
                    addopts_saw_val = True
                p += 1
                continue
            ch = line[p]
            if ch == "#":
                break
            if ch.isspace():
                p += 1
                continue
            if line[p : p + 3] == '"""':
                in_ml_basic = True
                addopts_saw_val = True
                p += 3
                continue
            if line[p : p + 3] == "'''":
                in_ml_lit = True
                addopts_saw_val = True
                p += 3
                continue
            if ch == '"':
                in_basic = True
                addopts_saw_val = True
                p += 1
                continue
            if ch == "'":
                in_lit = True
                addopts_saw_val = True
                p += 1
                continue
            if ch == "[":
                arr_depth += 1
                addopts_saw_val = True
                p += 1
                continue
            if ch == "]":
                arr_depth = max(0, arr_depth - 1)
                p += 1
                continue
            addopts_saw_val = True
            p += 1

    for idx, ln in enumerate(lines):
        if addopts_start is not None and addopts_end is None:
            _scan_toml_line(ln, 0)
            if addopts_saw_val and not in_ml_basic and not in_ml_lit and arr_depth == 0:
                addopts_end = idx
                break
            continue

        if not in_ml_basic and not in_ml_lit and arr_depth == 0:
            stripped = ln.strip()
            if stripped.startswith("["):
                hdr_m = re.match(r"^\[\s*([^\[\]]+?)\s*\](?:\s*#.*)?$", stripped)
                if hdr_m:
                    norm_hdr = re.sub(r"\s*\.\s*", ".", hdr_m.group(1).strip())
                    if header_idx is None and norm_hdr == "tool.pytest.ini_options":
                        header_idx = idx
                        in_section = True
                        continue
                    if in_section:
                        break
                elif in_section:
                    break
            if in_section:
                eq_m = re.match(r"^\s*addopts\s*=", ln)
                if eq_m:
                    addopts_start = idx
                    addopts_saw_val = False
                    _scan_toml_line(ln, eq_m.end())
                    if addopts_saw_val and not in_ml_basic and not in_ml_lit and arr_depth == 0:
                        addopts_end = idx
                        break
                    continue

        _scan_toml_line(ln, 0)

    if addopts_start is not None and addopts_end is None:
        addopts_end = addopts_start
    return header_idx, addopts_start, addopts_end


def _plan_pyproject_fix(path: Path) -> tuple[str, str] | None:
    raw = safe_read_text(path)
    try:
        toml_data = tomllib.loads(raw)
    except tomllib.TOMLDecodeError:
        return None
    tool_cfg = toml_data.get("tool") if isinstance(toml_data, dict) else None
    if not (
        isinstance(tool_cfg, dict)
        and isinstance(tool_cfg.get("pytest"), dict)
        and isinstance(tool_cfg["pytest"].get("ini_options"), dict)
    ):
        return None

    pytest_opts = tool_cfg["pytest"]["ini_options"]
    addopts_val = pytest_opts.get("addopts", "")
    addopts_str = " ".join(str(x) for x in addopts_val) if isinstance(addopts_val, list) else str(addopts_val)
    has_q = bool(re.search(r"(?:^|\s)(?:-q+|--quiet)(?:\s|$)", addopts_str))
    has_tb = bool(re.search(r"--tb=(?:short|line|no)\b", addopts_str))
    has_bad_tb = bool(re.search(r"--tb(?:=|\s+)(?:long|native)\b", addopts_str))
    has_v = bool(re.search(r"(?:^|\s)(?:-v{1,}|--verbose)(?:\s|$)", addopts_str))
    if not has_v and not has_bad_tb and (has_q or has_tb):
        return None

    lines = raw.splitlines(keepends=True)
    header_idx, addopts_idx, addopts_end_idx = _find_toml_pytest_addopts_span(lines)
    if header_idx is None:
        return None

    new_lines = list(lines)
    if addopts_idx is not None and addopts_end_idx is not None:
        eol = "\r\n" if new_lines[addopts_end_idx].endswith("\r\n") else "\n"
        indent = new_lines[addopts_idx][: len(new_lines[addopts_idx]) - len(new_lines[addopts_idx].lstrip(" "))]
        if isinstance(addopts_val, list):
            new_items: list[str] = []
            skip_next = False
            str_items = [str(x) for x in addopts_val]
            for it_i, x in enumerate(str_items):
                if skip_next:
                    skip_next = False
                    continue
                xs = x.strip()
                if re.fullmatch(r"-(?:v{1,}|-verbose)", xs) or re.fullmatch(r"--tb=(?:long|native)", xs):
                    continue
                if xs == "--tb" and it_i + 1 < len(str_items) and str_items[it_i + 1].strip() in ("long", "native"):
                    skip_next = True
                    continue
                new_items.append(x)
            joined = " ".join(new_items)
            if not re.search(r"(?:^|\s)(?:-q+|--quiet)(?:\s|$)", joined):
                new_items.append("-q")
            if not re.search(r"--tb=(?:short|line|no)\b", joined):
                new_items.append("--tb=short")
            new_lines[addopts_idx : addopts_end_idx + 1] = [f"{indent}addopts = {json.dumps(new_items)}{eol}"]
        else:
            merged_str = _merge_quiet_addopts_str(addopts_str)
            new_lines[addopts_idx : addopts_end_idx + 1] = [f"{indent}addopts = {json.dumps(merged_str)}{eol}"]
    else:
        eol = "\r\n" if new_lines[header_idx].endswith("\r\n") else "\n"
        if not new_lines[header_idx].endswith(("\n", "\r\n")):
            new_lines[header_idx] += eol
        new_lines.insert(header_idx + 1, f'addopts = "-q --tb=short"{eol}')

    new_text = "".join(new_lines)
    try:
        tomllib.loads(new_text)
    except tomllib.TOMLDecodeError:
        return None
    if new_text == raw:
        return None
    return new_text, 'Set quiet pytest addopts under [tool.pytest.ini_options]'


def _plan_pytest_ini_fix(path: Path) -> tuple[str, str] | None:
    raw = safe_read_text(path)
    lines = raw.splitlines(keepends=True)
    header_idx: int | None = None
    section_end = len(lines)
    for idx, ln in enumerate(lines):
        s = re.sub(r"(\])\s*[#;].*$", r"\1", ln.strip())
        if header_idx is None:
            if s.lower() == "[pytest]":
                header_idx = idx
        elif s.startswith("["):
            section_end = idx
            break
    if header_idx is None:
        return None

    addopts_idx: int | None = None
    addopts_end_idx: int | None = None
    existing_val = ""
    cmts: list[str] = []
    has_inline_cmt = False
    indent_str = ""
    idx = header_idx + 1
    while idx < section_end:
        ln = lines[idx]
        stripped = ln.strip()
        if not stripped or stripped.startswith(("#", ";")):
            idx += 1
            continue
        if re.match(r"^addopts\s*=", stripped, re.IGNORECASE):
            base_ind = len(ln) - len(ln.lstrip(" \t"))
            indent_str = ln[:base_ind]
            raw_rhs = stripped.split("=", 1)[1].strip()
            first_val, cmt0 = _split_ini_inline_comment(raw_rhs)
            if cmt0:
                cmts.append(cmt0)
                has_inline_cmt = True
            val_parts = [first_val]
            end_idx = idx
            j_ini = idx + 1
            while j_ini < section_end:
                nxt_ln = lines[j_ini]
                nxt_stripped = nxt_ln.strip()
                if not nxt_stripped or nxt_stripped.startswith(("#", ";")):
                    has_more_cont = False
                    k_ini = j_ini + 1
                    while k_ini < section_end:
                        k_ln = lines[k_ini]
                        k_st = k_ln.strip()
                        if not k_st or k_st.startswith(("#", ";")):
                            k_ini += 1
                            continue
                        k_ind = len(k_ln) - len(k_ln.lstrip(" \t"))
                        if not k_st.startswith("[") and k_ind > base_ind:
                            has_more_cont = True
                        break
                    nxt_ind = len(nxt_ln) - len(nxt_ln.lstrip(" \t"))
                    if nxt_stripped.startswith(("#", ";")):
                        if nxt_ind > base_ind or has_more_cont:
                            cmts.append(nxt_stripped)
                            end_idx = j_ini
                            j_ini += 1
                            continue
                        break
                    if has_more_cont:
                        end_idx = j_ini
                        j_ini += 1
                        continue
                    break
                if nxt_stripped.startswith("["):
                    break
                nxt_ind = len(nxt_ln) - len(nxt_ln.lstrip(" \t"))
                if nxt_ind > base_ind:
                    val_k, cmt_k = _split_ini_inline_comment(nxt_stripped)
                    val_parts.append(val_k)
                    if cmt_k:
                        cmts.append(cmt_k)
                        has_inline_cmt = True
                    end_idx = j_ini
                    j_ini += 1
                else:
                    break
            val = " ".join(p for p in val_parts if p).strip()
            has_q = bool(re.search(r"(?:^|\s)(?:-q+|--quiet)(?:\s|$)", val))
            has_tb = bool(re.search(r"--tb=(?:short|line|no)\b", val))
            has_bad_tb = bool(re.search(r"--tb(?:=|\s+)(?:long|native)\b", val))
            has_v = bool(re.search(r"(?:^|\s)(?:-v{1,}|--verbose)(?:\s|$)", val))
            if not has_v and not has_bad_tb and (has_q or has_tb) and not has_inline_cmt:
                return None
            addopts_idx = idx
            addopts_end_idx = end_idx
            existing_val = val
            break
        idx += 1

    new_lines = list(lines)
    if addopts_idx is not None and addopts_end_idx is not None:
        eol = "\r\n" if new_lines[addopts_end_idx].endswith("\r\n") else "\n"
        merged_val = _merge_quiet_addopts_str(existing_val)
        cmt_lines = [f"{indent_str}{c}{eol}" for c in cmts if c]
        new_lines[addopts_idx : addopts_end_idx + 1] = [*cmt_lines, f"{indent_str}addopts = {merged_val}{eol}"]
    else:
        eol = "\r\n" if new_lines[header_idx].endswith("\r\n") else "\n"
        if not new_lines[header_idx].endswith(("\n", "\r\n")):
            new_lines[header_idx] += eol
        new_lines.insert(header_idx + 1, f"addopts = -q --tb=short{eol}")

    new_text = "".join(new_lines)
    if new_text == raw:
        return None
    return new_text, "Set quiet pytest addopts under [pytest]"


def _plan_quiet_runner_fixes(workspace: Path) -> list[dict[str, Any]]:
    planned: list[dict[str, Any]] = []
    planner_by_name = {
        "package.json": _plan_package_json_fix,
        "Makefile": _plan_makefile_fix,
        "pyproject.toml": _plan_pyproject_fix,
        "pytest.ini": _plan_pytest_ini_fix,
    }
    fixed_targets: list[tuple[Path, Any]] = [
        (workspace / "package.json", _plan_package_json_fix),
        (workspace / "Makefile", _plan_makefile_fix),
        (workspace / "pyproject.toml", _plan_pyproject_fix),
        (workspace / "pytest.ini", _plan_pytest_ini_fix),
    ]
    wf_dir = workspace / ".github" / "workflows"
    if wf_dir.is_dir():
        for wf in sorted({*wf_dir.glob("*.yml"), *wf_dir.glob("*.yaml")}):
            fixed_targets.append((wf, _plan_workflow_fix))

    for sub_path in _discover_subpackage_manifests(workspace):
        planner = planner_by_name.get(sub_path.name)
        if planner is not None:
            fixed_targets.append((sub_path, planner))

    seen: set[Path] = set()
    for path, planner in fixed_targets:
        if not path.is_file():
            continue
        rp = path.resolve()
        if rp in seen:
            continue
        seen.add(rp)
        res = planner(path)
        if res is None:
            continue
        new_text, summary = res
        old_text = safe_read_text(path)
        rel = path.relative_to(workspace).as_posix()
        planned.append(
            {
                "file": rel,
                "abs_path": path,
                "category": "quiet-runners",
                "rule_ids": ["NOISY_COMMAND_OUTPUT"],
                "summary": summary,
                "old_text": old_text,
                "new_text": new_text,
                "diff": _unified_diff(rel, old_text, new_text),
            }
        )
    return planned


def _plan_rules_trigger_fixes(workspace: Path) -> list[dict[str, Any]]:
    planned: list[dict[str, Any]] = []
    rule_dirs = [workspace / ".agents" / "rules"]
    if (workspace / "plugin.json").is_file():
        rule_dirs.append(workspace / "rules")

    seen: set[Path] = set()
    for rdir in rule_dirs:
        if not rdir.is_dir():
            continue
        for rule_md in sorted(rdir.glob("*.md")):
            if rule_md.name in ("CONTEXT.md", "_index.md"):
                continue
            rp = rule_md.resolve()
            if rp in seen:
                continue
            seen.add(rp)
            raw = safe_read_text(rule_md)
            fm, _body, has_fm = parse_frontmatter(raw)
            if not has_fm:
                continue
            trigger = str(fm.get("trigger", "")).strip().lower()
            if trigger != "always_on" or estimate_tokens(raw) <= ALWAYS_ON_SINGLE_LIMIT:
                continue

            bom = "\ufeff" if raw.startswith("\ufeff") else ""
            raw_nb = raw[len(bom) :]
            m_fm = re.match(r"^(---\r?\n)(.*?)(\r?\n(?:---|\.\.\.)(?:\r?\n|$))", raw_nb, re.DOTALL)
            if not m_fm:
                continue
            fm_body = m_fm.group(2)
            new_fm_body, count = re.subn(
                r"^(\s*trigger\s*:\s*)(?:[\"']?always_on[\"']?)(\s*(?:#[^\r\n]*)?\r?)$",
                r"\g<1>model_decision\g<2>",
                fm_body,
                count=1,
                flags=re.MULTILINE | re.IGNORECASE,
            )
            if count == 0 or new_fm_body == fm_body:
                continue
            new_text = bom + m_fm.group(1) + new_fm_body + m_fm.group(3) + raw_nb[m_fm.end() :]
            rel = rule_md.relative_to(workspace).as_posix()
            planned.append(
                {
                    "file": rel,
                    "abs_path": rule_md,
                    "category": "rules-trigger",
                    "rule_ids": ["ALWAYS_ON_FILE_BLOAT"],
                    "summary": f"Converted bloated always_on rule `{rule_md.name}` to `trigger: model_decision`",
                    "old_text": raw,
                    "new_text": new_text,
                    "diff": _unified_diff(rel, raw, new_text),
                }
            )
    return planned


def _canonical_hooks_text(workspace: Path) -> str | None:
    hooks_sync_path = workspace / "evals" / "checks" / "hooks_sync.py"
    hooks_src_dir = workspace / "evals" / "hooks_src"
    if hooks_sync_path.is_file() and hooks_src_dir.is_dir():
        try:
            spec = importlib.util.spec_from_file_location("hooks_sync_autofix", str(hooks_sync_path))
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return json.dumps(mod.build_hooks_dict(hooks_src_dir), indent=2) + "\n"
        except Exception:
            pass

    for cand in (
        workspace / "skills" / "max-agent" / "assets" / "hooks.json",
        workspace / "hooks.json",
        workspace / ".agents" / "hooks.json",
    ):
        if cand.is_file():
            text = safe_read_text(cand)
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                return text
    return None


def _plan_hooks_parity_fixes(workspace: Path) -> list[dict[str, Any]]:
    candidates = [
        workspace / "hooks.json",
        workspace / ".agents" / "hooks.json",
        workspace / "skills" / "max-agent" / "assets" / "hooks.json",
    ]
    existing = [p for p in candidates if p.is_file()]
    if not existing:
        return []

    is_plugin_repo = (workspace / "plugin.json").is_file() and (workspace / "skills" / "max-agent" / "SKILL.md").is_file()
    if not is_plugin_repo and len(existing) < 2:
        return []

    canonical = _canonical_hooks_text(workspace)
    if canonical is None:
        return []

    targets = candidates if is_plugin_repo else existing
    planned: list[dict[str, Any]] = []
    for path in targets:
        old_text = safe_read_text(path) if path.is_file() else ""
        if path.is_file() and old_text == canonical:
            continue
        rel = path.relative_to(workspace).as_posix()
        verb = "Restored missing" if not path.is_file() else "Synchronized drifted"
        planned.append(
            {
                "file": rel,
                "abs_path": path,
                "category": "hooks-parity",
                "rule_ids": ["HOOKS_PARITY_DRIFT"],
                "summary": f"{verb} `{rel}` to canonical byte-identical hooks.json",
                "old_text": old_text,
                "new_text": canonical,
                "diff": _unified_diff(rel, old_text, canonical),
            }
        )
    return planned


def run_autofix(
    workspace: Path,
    *,
    apply: bool = False,
    categories: list[str] | None = None,
) -> dict[str, Any]:
    """Plan (or apply) safe autofixes and return structured results with unified diffs."""
    selected = list(AUTOFIX_CATEGORIES) if not categories else [c for c in categories if c in AUTOFIX_CATEGORIES]
    planned: list[dict[str, Any]] = []
    if "quiet-runners" in selected:
        planned.extend(_plan_quiet_runner_fixes(workspace))
    if "rules-trigger" in selected:
        planned.extend(_plan_rules_trigger_fixes(workspace))
    if "hooks-parity" in selected:
        planned.extend(_plan_hooks_parity_fixes(workspace))

    changes: list[dict[str, Any]] = []
    for item in planned:
        if apply:
            target: Path = item["abs_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(item["new_text"], encoding="utf-8", newline="\n")
        changes.append(
            {
                "file": item["file"],
                "category": item["category"],
                "rule_ids": item["rule_ids"],
                "summary": item["summary"],
                "applied": apply,
                "diff": item["diff"],
            }
        )

    return {
        "tool": "agy_max_audit",
        "command": "fix",
        "workspace": str(workspace),
        "dry_run": not apply,
        "applied": apply,
        "categories": selected,
        "changes_count": len(changes),
        "changes": changes,
        "ok": True,
    }


def format_autofix_report(result: dict[str, Any]) -> str:
    mode = "APPLIED" if result["applied"] else "DRY-RUN"
    lines = [
        f"agy_max_audit [fix:{mode}] | workspace={result['workspace']} | changes={result['changes_count']}"
    ]
    if not result["changes"]:
        lines.append("NO_CHANGES: workspace already clean for selected autofix categories.")
        return "\n".join(lines)

    for idx, ch in enumerate(result["changes"], start=1):
        lines.append(f"  {idx}. [{ch['category']}] {ch['file']} — {ch['summary']}")
        if ch.get("diff"):
            lines.append(ch["diff"].rstrip("\n"))
    if result["dry_run"]:
        lines.append("Re-run with `--apply` to write the changes above.")
    return "\n".join(lines)
