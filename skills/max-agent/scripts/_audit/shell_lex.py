"""Shared stdlib shell lexer and segmenter for agy_max_audit and PreToolUse parity.

Zero raw ASCII single quotes (chr(39)) in executable lines so every core helper
remains directly parity-testable against compiled evals/hooks_src/pre_tool_cmd.py.
"""

from __future__ import annotations

import shlex

SQ = chr(39)
BT = chr(96)

SHELL_KEYWORDS = frozenset(
    {
        "{",
        "}",
        "!",
        "if",
        "then",
        "elif",
        "else",
        "fi",
        "do",
        "done",
        "while",
        "until",
        "coproc",
    }
)

SHELL_WRAPPERS = frozenset(
    {
        "env",
        "command",
        "nohup",
        "time",
        "builtin",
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
        "flock",
        "strace",
        "ltrace",
        "taskset",
        "script",
    }
)

SHELL_NAMES = frozenset(
    {
        "sh",
        "bash",
        "zsh",
        "dash",
        "ksh",
        "ash",
        "fish",
        "tcsh",
        "csh",
    }
)


def _decode_ansi_c_quotes(seg: str) -> str:
    if "$" + SQ not in seg:
        return seg
    out: list[str] = []
    in_s = False
    in_d = False
    i = 0
    n = len(seg)
    simple_esc = {
        "a": "\a",
        "b": "\b",
        "e": "\x1b",
        "E": "\x1b",
        "f": "\f",
        "n": "\n",
        "r": "\r",
        "t": "\t",
        "v": "\x0b",
        "\\": "\\",
        SQ: SQ,
        "\"": "\"",
        "?": "?",
    }
    while i < n:
        ch = seg[i]
        if ch == "\\" and not in_s:
            out.append(seg[i : i + 2])
            i += 2
            continue
        if ch == SQ and not in_d:
            in_s = not in_s
            out.append(ch)
            i += 1
            continue
        if ch == "\"" and not in_s:
            in_d = not in_d
            out.append(ch)
            i += 1
            continue
        if not in_s and not in_d and ch == "$" and i + 1 < n and seg[i + 1] == SQ:
            j = i + 2
            dec: list[str] = []
            nul_hit = False
            while j < n:
                c2 = seg[j]
                if c2 == SQ:
                    break
                if c2 == "\\" and j + 1 < n:
                    nx = seg[j + 1]
                    if nx in simple_esc:
                        if not nul_hit:
                            dec.append(simple_esc[nx])
                        j += 2
                        continue
                    if nx == "x":
                        hx = ""
                        k = j + 2
                        while k < n and len(hx) < 2 and seg[k] in "0123456789abcdefABCDEF":
                            hx += seg[k]
                            k += 1
                        if hx:
                            val = int(hx, 16)
                            if val == 0:
                                nul_hit = True
                            elif not nul_hit:
                                dec.append(chr(val))
                            j = k
                            continue
                    if nx in ("u", "U"):
                        lim = 4 if nx == "u" else 8
                        hx = ""
                        k = j + 2
                        while k < n and len(hx) < lim and seg[k] in "0123456789abcdefABCDEF":
                            hx += seg[k]
                            k += 1
                        if hx:
                            val = int(hx, 16)
                            if val == 0:
                                nul_hit = True
                            elif not nul_hit and 0 < val <= 0x10FFFF and not (0xD800 <= val <= 0xDFFF):
                                dec.append(chr(val))
                            j = k
                            continue
                    if nx in "01234567":
                        oc = ""
                        k = j + 1
                        while k < n and len(oc) < 3 and seg[k] in "01234567":
                            oc += seg[k]
                            k += 1
                        val = int(oc, 8) & 0xFF
                        if val == 0:
                            nul_hit = True
                        elif not nul_hit:
                            dec.append(chr(val))
                        j = k
                        continue
                    if nx == "c" and j + 2 < n:
                        cx = seg[j + 2]
                        val = 0x7F if cx == "?" else (ord(cx) & 0x1F)
                        if val == 0:
                            nul_hit = True
                        elif not nul_hit:
                            dec.append(chr(val))
                        j += 3
                        continue
                    if not nul_hit:
                        dec.append("\\" + nx)
                    j += 2
                    continue
                if not nul_hit:
                    dec.append(c2)
                j += 1
            if j < n:
                out.append(shlex.quote("".join(dec)))
                i = j + 1
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def split_seqs_and_pipes(
    text: str,
    *,
    allow_prose_apostrophe: bool = False,
    split_parens: bool = True,
) -> list[list[str]]:
    """Split a shell command line into sequences of pipeline stages.

    Matches evals/hooks_src/pre_tool_cmd.py:split_seqs_and_pipes identically
    when called with default arguments (allow_prose_apostrophe=False, split_parens=True).
    """
    def _parse_hd(src: str, pos: int, end: int) -> tuple[str, bool, bool, int] | None:
        hk = pos + 2
        strip_t = False
        if hk < end and src[hk] == "-":
            strip_t = True
            hk += 1
        while hk < end and src[hk] in (" ", "\t"):
            hk += 1
        d_chars: list[str] = []
        d_quoted = False
        has_tok = False
        while hk < end:
            hc = src[hk]
            if hc.isspace() or hc in ";|&()<>\n\r":
                break
            has_tok = True
            if hc == "\\":
                d_quoted = True
                if hk + 1 < end:
                    if src[hk + 1] == "\n":
                        hk += 2
                        continue
                    if hk + 2 < end and src[hk + 1 : hk + 3] == "\r\n":
                        hk += 3
                        continue
                    d_chars.append(src[hk + 1])
                    hk += 2
                    continue
                hk += 1
                continue
            if hc == SQ:
                d_quoted = True
                hk += 1
                while hk < end and src[hk] != SQ:
                    d_chars.append(src[hk])
                    hk += 1
                if hk < end:
                    hk += 1
                continue
            if hc == "\"":
                d_quoted = True
                hk += 1
                while hk < end and src[hk] != "\"":
                    if src[hk] == "\\" and hk + 1 < end:
                        d_chars.append(src[hk + 1])
                        hk += 2
                        continue
                    d_chars.append(src[hk])
                    hk += 1
                if hk < end:
                    hk += 1
                continue
            d_chars.append(hc)
            hk += 1
        delim = "".join(d_chars)
        if not has_tok:
            return None
        return (delim, strip_t, d_quoted, hk)

    def _consume_hd(src: str, pos: int, end: int, pending: list[tuple[str, bool, bool]]) -> tuple[str, int]:
        chunks: list[str] = []
        for h_delim, h_strip, h_q in pending:
            prev_cont = False
            while pos < end:
                nl_idx = src.find("\n", pos)
                if nl_idx == -1:
                    line_raw = src[pos:end]
                    nxt_pos = end
                else:
                    line_raw = src[pos : nl_idx + 1]
                    nxt_pos = nl_idx + 1
                chunks.append(line_raw)
                pos = nxt_pos
                line_cmp = line_raw[:-1] if line_raw.endswith("\n") else line_raw
                if line_cmp.endswith("\r"):
                    line_cmp = line_cmp[:-1]
                cur_cont = False
                if not h_q:
                    bs_cnt = 0
                    for rc in reversed(line_cmp):
                        if rc == "\\":
                            bs_cnt += 1
                        else:
                            break
                    cur_cont = (bs_cnt % 2) == 1
                if not prev_cont:
                    cmp_target = line_cmp.lstrip("\t") if h_strip else line_cmp
                    if cmp_target == h_delim:
                        break
                prev_cont = cur_cont
        return "".join(chunks), pos

    def _is_arith_dbl_paren(src, pos, end, allow_semi=False):
        j = pos + 2
        d = 2
        ins = False
        ind = False
        inas = False
        esc = False
        st = []
        while j < end:
            c = src[j]
            if inas:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == SQ:
                    inas = False
                j += 1
                continue
            if esc:
                esc = False
                j += 1
                continue
            if c == "\\" and not ins:
                esc = True
                j += 1
                continue
            if c == "$" and not ins and not ind and j + 1 < end and src[j + 1] == SQ:
                inas = True
                j += 2
                continue
            if c == SQ and not ind:
                ins = not ins
                j += 1
                continue
            if c == "\"" and not ins:
                ind = not ind
                j += 1
                continue
            if not ins:
                if src[j : j + 2] == "$(" or (not ind and src[j : j + 2] in ("<(", ">(", "=(")):
                    st.append((ind, d))
                    ind = False
                    d = 1
                    j += 2
                    continue
                if c == BT:
                    jb = j + 1
                    eb = False
                    while jb < end:
                        cb = src[jb]
                        if eb:
                            eb = False
                        elif cb == "\\":
                            eb = True
                        elif cb == BT:
                            break
                        jb += 1
                    if jb < end:
                        j = jb + 1
                        continue
                    return False
            if not ins and not ind:
                if not st and c == ";" and not allow_semi:
                    return False
                if c == "(":
                    d += 1
                elif c == ")":
                    d -= 1
                    if d == 0:
                        if st:
                            ind, d = st.pop()
                        else:
                            return False
                    elif not st and d == 1:
                        return j + 1 < end and src[j + 1] == ")"
            j += 1
        return False

    if "#" in text or "\\\n" in text or "\\\r\n" in text:
        out_p, p_s, p_d, p_as, p_esc, p_paren, p_case, p_cp, p_arith, p_ctx, p_hd, k, m = [], False, False, False, False, 0, [], 1, False, [], [], 0, len(text)
        while k < m:
            c = text[k]
            if p_as:
                out_p.append(c)
                if p_esc:
                    p_esc = False
                elif c == "\\":
                    p_esc = True
                elif c == SQ:
                    p_as = False
                k += 1
                continue
            if p_esc:
                out_p.append(c); p_esc = False; k += 1
                continue
            if c == "\\" and not p_s:
                if k + 1 < m and text[k + 1] == "\n":
                    k += 2
                    continue
                if k + 2 < m and text[k + 1 : k + 3] == "\r\n":
                    k += 3
                    continue
                out_p.append(text[k : k + 2]); k += 2
                continue
            if c == "$" and not p_s and not p_d and k + 1 < m and text[k + 1] == SQ:
                p_as = True; out_p.append(text[k : k + 2]); k += 2
                continue
            if c == SQ and not p_d:
                if not allow_prose_apostrophe or p_s or k == 0 or not text[k - 1].isalnum():
                    p_s = not p_s
                out_p.append(c); k += 1
                continue
            if c == "\"" and not p_s:
                p_d = not p_d; out_p.append(c); k += 1
                continue
            if not p_s:
                if text[k : k + 3] == "$((" and _is_arith_dbl_paren(text, k + 1, m, False):
                    p_ctx.append((p_d, p_paren, p_case, p_cp, p_arith, list(p_hd)))
                    p_d, p_paren, p_case, p_cp, p_arith, p_hd = False, 2, [], 0, True, []
                    out_p.append(text[k : k + 3]); k += 3
                    continue
                if text[k : k + 2] == "$(" or (not p_d and text[k : k + 2] in ("<(", ">(", "=(")):
                    p_ctx.append((p_d, p_paren, p_case, p_cp, p_arith, list(p_hd)))
                    p_d, p_paren, p_case, p_cp, p_arith, p_hd = False, 1, [], 1, False, []
                    out_p.append(text[k : k + 2]); k += 2
                    continue
                if c == BT:
                    kb, eb = k + 1, False
                    while kb < m:
                        cb = text[kb]
                        if eb:
                            eb = False
                        elif cb == "\\":
                            eb = True
                        elif cb == BT:
                            break
                        kb += 1
                    if kb < m:
                        out_p.append(text[k : kb + 1]); k = kb + 1; p_cp = 0
                        continue
            if not p_s and not p_d:
                if not p_arith and text[k : k + 2] == "<<" and text[k : k + 3] != "<<<":
                    hd_info = _parse_hd(text, k, m)
                    if hd_info is not None:
                        p_hd.append((hd_info[0], hd_info[1], hd_info[2]))
                        out_p.append(text[k : hd_info[3]]); k = hd_info[3]; p_cp = 0
                        continue
                if c == "\n" and p_hd:
                    out_p.append("\n")
                    hd_raw, k = _consume_hd(text, k + 1, m, p_hd)
                    out_p.append(hd_raw); p_hd.clear(); p_cp = 1
                    continue
                if c == "#" and not p_arith:
                    prev_c = out_p[-1] if out_p else ""
                    if not out_p or prev_c.isspace() or prev_c in ";|&()<>\n":
                        while k < m and text[k] != "\n":
                            k += 1
                        continue
                if p_arith:
                    if c == "(":
                        p_paren += 1
                    elif c == ")":
                        p_paren -= 1
                        if p_paren == 0 and p_ctx:
                            p_d, p_paren, p_case, p_cp, p_arith, p_hd = p_ctx.pop()
                            p_cp = 0
                    out_p.append(c); k += 1
                    continue
                if text[k : k + 2] == "((" and p_cp in (1, 2, 3, 4, 5) and not (p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P")) and _is_arith_dbl_paren(text, k, m, p_cp == 3):
                    p_ctx.append((p_d, p_paren, p_case, p_cp, p_arith, list(p_hd)))
                    p_d, p_paren, p_case, p_cp, p_arith, p_hd = False, 2, [], 0, True, []
                    out_p.append(text[k : k + 2]); k += 2
                    continue
                if p_cp == 2 and text[k : k + 2] in ("-p", "--") and (k + 2 == m or text[k + 2].isspace() or text[k + 2] in ";|&()\n"):
                    out_p.append(text[k : k + 2]); k += 2
                    continue
                if (c.isalpha() or c == "_") and (k == 0 or not (text[k - 1].isalnum() or text[k - 1] in "_$/-.=")):
                    wk = k + 1
                    while wk < m and (text[wk].isalnum() or text[wk] == "_"):
                        wk += 1
                    if wk == m or not (text[wk].isalnum() or text[wk] in "_/-."):
                        w = text[k:wk]
                        if p_paren > 0 and w == "case" and p_cp in (1, 2, 4, 5):
                            p_case.append([p_paren, "WAIT_IN"]); p_cp = 0
                        elif p_paren > 0 and w == "in" and p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "WAIT_IN":
                            p_case[-1][1] = "PAT"; p_cp = 0
                        elif p_paren > 0 and w == "esac" and p_case and p_case[-1][0] == p_paren and (p_case[-1][1] in ("PAT", "PAT_P") or (p_case[-1][1] == "BODY" and p_cp in (1, 2, 4, 5))):
                            p_case.pop(); p_cp = 0
                        elif w in ("if", "then", "elif", "else", "do", "while", "until"):
                            p_cp = 1
                        elif w == "for":
                            p_cp = 3
                        elif p_cp in (1, 2, 4, 5) and w == "time":
                            p_cp = 2
                        elif p_cp in (1, 2) and w == "coproc":
                            p_cp = 4
                        elif p_cp in (1, 2) and w == "function":
                            p_cp = 6
                        elif p_cp == 6:
                            fp1 = wk
                            while fp1 < m and text[fp1] in (" ", "\t"):
                                fp1 += 1
                            if fp1 < m and text[fp1] == "(":
                                fp2 = fp1 + 1
                                while fp2 < m and text[fp2] in (" ", "\t"):
                                    fp2 += 1
                                if fp2 < m and text[fp2] == ")":
                                    wk = fp2 + 1
                            p_cp = 5
                        elif p_cp == 4:
                            p_cp = 5
                        elif p_cp in (1, 2) and not (p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P")):
                            fp1 = wk
                            while fp1 < m and text[fp1] in (" ", "\t"):
                                fp1 += 1
                            if fp1 < m and text[fp1] == "(":
                                fp2 = fp1 + 1
                                while fp2 < m and text[fp2] in (" ", "\t"):
                                    fp2 += 1
                                if fp2 < m and text[fp2] == ")":
                                    wk = fp2 + 1
                                    p_cp = 5
                                else:
                                    p_cp = 0
                            else:
                                p_cp = 0
                        else:
                            p_cp = 0
                    else:
                        p_cp = 0
                    out_p.append(text[k:wk]); k = wk
                    continue
                if p_paren > 0:
                    if text[k : k + 3] == ";;&":
                        if p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "BODY":
                            p_case[-1][1] = "PAT"
                        p_cp = 1; out_p.append(";;&"); k += 3
                        continue
                    if text[k : k + 2] in ("&&", "||", ";;", ";&", "|&"):
                        if text[k : k + 2] in (";;", ";&") and p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "BODY":
                            p_case[-1][1] = "PAT"
                        p_cp = 1; out_p.append(text[k : k + 2]); k += 2
                        continue
                    if c in (";", "&", "|", "\n", "{"):
                        if not (p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P") and c == "|"):
                            p_cp = 1
                        else:
                            p_cp = 0
                        out_p.append(c); k += 1
                        continue
                    if c == "(":
                        if p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "PAT":
                            p_case[-1][1] = "PAT_P"; p_cp = 0
                        else:
                            p_paren += 1; p_cp = 1
                        out_p.append(c); k += 1
                        continue
                    if c == ")":
                        if p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P"):
                            p_case[-1][1] = "BODY"; p_cp = 1
                        else:
                            p_paren -= 1
                            while p_case and p_case[-1][0] > p_paren:
                                p_case.pop()
                            if p_paren == 0 and p_ctx:
                                p_d, p_paren, p_case, p_cp, p_arith, p_hd = p_ctx.pop()
                            p_cp = 0
                        out_p.append(c); k += 1
                        continue
                    if not c.isspace():
                        p_cp = (1 if p_cp in (1, 2) else 0) if c == "!" else 0
                else:
                    if text[k : k + 2] in ("&&", "||", "|&") or c in (";", "&", "|", "\n", "{", "("):
                        p_cp = 1
                    elif c == ")":
                        p_cp = 0
                    elif not c.isspace():
                        p_cp = (1 if p_cp in (1, 2) else 0) if c == "!" else 0
            out_p.append(c); k += 1
        text = "".join(out_p)
    seqs, pipes, buf = [], [], []
    in_s, in_d, in_ansi_s, esc, i, n = False, False, False, False, 0, len(text)
    paren_keep, case_stack, cp_mode, in_arith, ctx_stack, pending_heredocs = 0, [], 1, False, [], []
    while i < n:
        ch = text[i]
        if in_ansi_s:
            buf.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == SQ:
                in_ansi_s = False
            i += 1
            continue
        if esc:
            buf.append(ch); esc = False; i += 1
            continue
        if ch == "\\" and not in_s:
            buf.append(ch); esc = True; i += 1
            continue
        if ch == "$" and not in_s and not in_d and i + 1 < n and text[i + 1] == SQ:
            in_ansi_s = True; buf.append(text[i : i + 2]); i += 2
            continue
        if ch == SQ and not in_d:
            if not allow_prose_apostrophe or in_s or i == 0 or not text[i - 1].isalnum():
                in_s = not in_s
            buf.append(ch); i += 1
            continue
        if ch == "\"" and not in_s:
            in_d = not in_d; buf.append(ch); i += 1
            continue
        if not in_s:
            if text[i : i + 3] == "$((" and _is_arith_dbl_paren(text, i + 1, n, False):
                ctx_stack.append((in_d, paren_keep, case_stack, cp_mode, in_arith, list(pending_heredocs)))
                in_d, paren_keep, case_stack, cp_mode, in_arith, pending_heredocs = False, 2, [], 0, True, []
                buf.append(text[i : i + 3]); i += 3
                continue
            if text[i : i + 2] == "$(" or (not in_d and text[i : i + 2] in ("<(", ">(", "=(")):
                ctx_stack.append((in_d, paren_keep, case_stack, cp_mode, in_arith, list(pending_heredocs)))
                in_d, paren_keep, case_stack, cp_mode, in_arith, pending_heredocs = False, 1, [], 1, False, []
                buf.append(text[i : i + 2]); i += 2
                continue
            if ch == BT:
                jb, eb = i + 1, False
                while jb < n:
                    cb = text[jb]
                    if eb:
                        eb = False
                    elif cb == "\\":
                        eb = True
                    elif cb == BT:
                        break
                    jb += 1
                if jb < n:
                    buf.append(text[i : jb + 1]); i = jb + 1; cp_mode = 0
                    continue
        if not in_s and not in_d:
            if not in_arith and text[i : i + 2] == "<<" and text[i : i + 3] != "<<<":
                hd_info = _parse_hd(text, i, n)
                if hd_info is not None:
                    pending_heredocs.append((hd_info[0], hd_info[1], hd_info[2]))
                    buf.append(text[i : hd_info[3]]); i = hd_info[3]; cp_mode = 0
                    continue
            if ch == "\n" and pending_heredocs:
                if paren_keep == 0:
                    pipes.append("".join(buf).strip()); buf = []
                    if any(pipes):
                        seqs.append([p for p in pipes if p])
                    pipes = []; cp_mode = 1
                    _hd_body, i = _consume_hd(text, i + 1, n, pending_heredocs)
                else:
                    buf.append("\n")
                    hd_body, i = _consume_hd(text, i + 1, n, pending_heredocs)
                    buf.append(hd_body); cp_mode = 1
                pending_heredocs.clear()
                continue
            if in_arith:
                if ch == "(":
                    paren_keep += 1
                elif ch == ")":
                    paren_keep -= 1
                    if paren_keep == 0 and ctx_stack:
                        in_d, paren_keep, case_stack, cp_mode, in_arith, pending_heredocs = ctx_stack.pop()
                        cp_mode = 0
                buf.append(ch); i += 1
                continue
            if text[i : i + 2] == "((" and cp_mode in (1, 2, 3, 4, 5) and not (case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] in ("PAT", "PAT_P")) and _is_arith_dbl_paren(text, i, n, cp_mode == 3):
                ctx_stack.append((in_d, paren_keep, case_stack, cp_mode, in_arith, list(pending_heredocs)))
                in_d, paren_keep, case_stack, cp_mode, in_arith, pending_heredocs = False, 2, [], 0, True, []
                buf.append(text[i : i + 2]); i += 2
                continue
            if cp_mode == 2 and text[i : i + 2] in ("-p", "--") and (i + 2 == n or text[i + 2].isspace() or text[i + 2] in ";|&()\n"):
                buf.append(text[i : i + 2]); i += 2
                continue
            if (ch.isalpha() or ch == "_") and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] in "_$/-.=")):
                wk = i + 1
                while wk < n and (text[wk].isalnum() or text[wk] == "_"):
                    wk += 1
                if wk == n or not (text[wk].isalnum() or text[wk] in "_/-."):
                    w = text[i:wk]
                    if paren_keep > 0 and w == "case" and cp_mode in (1, 2, 4, 5):
                        case_stack.append([paren_keep, "WAIT_IN"]); cp_mode = 0
                    elif paren_keep > 0 and w == "in" and case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] == "WAIT_IN":
                        case_stack[-1][1] = "PAT"; cp_mode = 0
                    elif paren_keep > 0 and w == "esac" and case_stack and case_stack[-1][0] == paren_keep and (case_stack[-1][1] in ("PAT", "PAT_P") or (case_stack[-1][1] == "BODY" and cp_mode in (1, 2, 4, 5))):
                        case_stack.pop(); cp_mode = 0
                    elif w in ("if", "then", "elif", "else", "do", "while", "until"):
                        cp_mode = 1
                    elif w == "for":
                        cp_mode = 3
                    elif cp_mode in (1, 2, 4, 5) and w == "time":
                        cp_mode = 2
                    elif cp_mode in (1, 2) and w == "coproc":
                        cp_mode = 4
                    elif cp_mode in (1, 2) and w == "function":
                        cp_mode = 6
                    elif cp_mode == 6:
                        fp1 = wk
                        while fp1 < n and text[fp1] in (" ", "\t"):
                            fp1 += 1
                        if fp1 < n and text[fp1] == "(":
                            fp2 = fp1 + 1
                            while fp2 < n and text[fp2] in (" ", "\t"):
                                fp2 += 1
                            if fp2 < n and text[fp2] == ")":
                                wk = fp2 + 1
                        cp_mode = 5
                    elif cp_mode == 4:
                        cp_mode = 5
                    elif cp_mode in (1, 2) and not (case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] in ("PAT", "PAT_P")):
                        fp1 = wk
                        while fp1 < n and text[fp1] in (" ", "\t"):
                            fp1 += 1
                        if fp1 < n and text[fp1] == "(":
                            fp2 = fp1 + 1
                            while fp2 < n and text[fp2] in (" ", "\t"):
                                fp2 += 1
                            if fp2 < n and text[fp2] == ")":
                                wk = fp2 + 1
                                cp_mode = 5
                            else:
                                cp_mode = 0
                        else:
                            cp_mode = 0
                    else:
                        cp_mode = 0
                else:
                    cp_mode = 0
                buf.append(text[i:wk]); i = wk
                continue
            if paren_keep > 0:
                if text[i : i + 3] == ";;&":
                    if case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] == "BODY":
                        case_stack[-1][1] = "PAT"
                    cp_mode = 1; buf.append(";;&"); i += 3
                    continue
                if text[i : i + 2] in ("&&", "||", ";;", ";&", "|&"):
                    if text[i : i + 2] in (";;", ";&") and case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] == "BODY":
                        case_stack[-1][1] = "PAT"
                    cp_mode = 1; buf.append(text[i : i + 2]); i += 2
                    continue
                if ch in (";", "&", "|", "\n", "{"):
                    if not (case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] in ("PAT", "PAT_P") and ch == "|"):
                        cp_mode = 1
                    else:
                        cp_mode = 0
                    buf.append(ch); i += 1
                    continue
                if ch == "(":
                    if case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] == "PAT":
                        case_stack[-1][1] = "PAT_P"; cp_mode = 0
                    else:
                        paren_keep += 1; cp_mode = 1
                    buf.append(ch); i += 1
                    continue
                if ch == ")":
                    if case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] in ("PAT", "PAT_P"):
                        case_stack[-1][1] = "BODY"; cp_mode = 1
                    else:
                        paren_keep -= 1
                        while case_stack and case_stack[-1][0] > paren_keep:
                            case_stack.pop()
                        if paren_keep == 0 and ctx_stack:
                            in_d, paren_keep, case_stack, cp_mode, in_arith, pending_heredocs = ctx_stack.pop()
                        cp_mode = 0
                    buf.append(ch); i += 1
                    continue
                if not ch.isspace():
                    cp_mode = (1 if cp_mode in (1, 2) else 0) if ch == "!" else 0
            if paren_keep == 0:
                if text[i : i + 2] in ("&&", "||"):
                    pipes.append("".join(buf).strip()); buf = []
                    if any(pipes):
                        seqs.append([p for p in pipes if p])
                    pipes = []; cp_mode = 1; i += 2
                    continue
                if split_parens and ch == ")":
                    la = i + 1
                    while la < n and text[la] in (" ", "\t"):
                        la += 1
                    if la < n and text[la] == "|" and (la + 1 >= n or text[la + 1] != "|"):
                        s_buf = "".join(buf).strip()
                        if s_buf:
                            pipes.append(s_buf)
                        buf = []; cp_mode = 0; i += 1
                        continue
                if ch in (";", "\n") or (split_parens and ch in ("(", ")")):
                    pipes.append("".join(buf).strip()); buf = []
                    if any(pipes):
                        seqs.append([p for p in pipes if p])
                    pipes = []; cp_mode = 0 if ch == ")" else 1; i += 1
                    continue
                if ch == "|":
                    pipes.append("".join(buf).strip()); buf = []; cp_mode = 1; i += 1
                    continue
                if ch == "&" and (i == 0 or text[i - 1] not in "><") and (i + 1 >= n or text[i + 1] != ">"):
                    pipes.append("".join(buf).strip()); buf = []
                    if any(pipes):
                        seqs.append([p for p in pipes if p])
                    pipes = []; cp_mode = 1; i += 1
                    continue
                if ch == "{":
                    cp_mode = 1; buf.append(ch); i += 1
                    continue
                if not ch.isspace():
                    cp_mode = (1 if cp_mode in (1, 2) else 0) if ch == "!" else 0
        buf.append(ch); i += 1
    pipes.append("".join(buf).strip())
    if any(pipes):
        seqs.append([p for p in pipes if p])
    return seqs


def extract_substitutions(
    text: str,
    *,
    allow_prose_apostrophe: bool = False,
    include_backticks: bool = True,
) -> list[str]:
    """Extract command/process substitutions ($(...), <(...), >(...), and optional backticks).

    Matches evals/hooks_src/pre_tool_cmd.py:extract_subst identically when called
    with default arguments (allow_prose_apostrophe=False, include_backticks=True).
    """
    def _parse_hd(src: str, pos: int, end: int) -> tuple[str, bool, bool, int] | None:
        hk = pos + 2
        strip_t = False
        if hk < end and src[hk] == "-":
            strip_t = True
            hk += 1
        while hk < end and src[hk] in (" ", "\t"):
            hk += 1
        d_chars: list[str] = []
        d_quoted = False
        has_tok = False
        while hk < end:
            hc = src[hk]
            if hc.isspace() or hc in ";|&()<>\n\r":
                break
            has_tok = True
            if hc == "\\":
                d_quoted = True
                if hk + 1 < end:
                    if src[hk + 1] == "\n":
                        hk += 2
                        continue
                    if hk + 2 < end and src[hk + 1 : hk + 3] == "\r\n":
                        hk += 3
                        continue
                    d_chars.append(src[hk + 1])
                    hk += 2
                    continue
                hk += 1
                continue
            if hc == SQ:
                d_quoted = True
                hk += 1
                while hk < end and src[hk] != SQ:
                    d_chars.append(src[hk])
                    hk += 1
                if hk < end:
                    hk += 1
                continue
            if hc == "\"":
                d_quoted = True
                hk += 1
                while hk < end and src[hk] != "\"":
                    if src[hk] == "\\" and hk + 1 < end:
                        d_chars.append(src[hk + 1])
                        hk += 2
                        continue
                    d_chars.append(src[hk])
                    hk += 1
                if hk < end:
                    hk += 1
                continue
            d_chars.append(hc)
            hk += 1
        delim = "".join(d_chars)
        if not has_tok:
            return None
        return (delim, strip_t, d_quoted, hk)

    def _consume_hd(src: str, pos: int, end: int, pending: list[tuple[str, bool, bool]]) -> tuple[str, list[tuple[str, bool]], int]:
        all_raw: list[str] = []
        bodies: list[tuple[str, bool]] = []
        for h_delim, h_strip, h_q in pending:
            body_chunks: list[str] = []
            prev_cont = False
            while pos < end:
                nl_idx = src.find("\n", pos)
                if nl_idx == -1:
                    line_raw = src[pos:end]; pos = end
                else:
                    line_raw = src[pos : nl_idx + 1]; pos = nl_idx + 1
                all_raw.append(line_raw)
                line_cmp = line_raw[:-1] if line_raw.endswith("\n") else line_raw
                if line_cmp.endswith("\r"):
                    line_cmp = line_cmp[:-1]
                cur_cont = False
                if not h_q:
                    bs_cnt = 0
                    for rc in reversed(line_cmp):
                        if rc == "\\":
                            bs_cnt += 1
                        else:
                            break
                    cur_cont = (bs_cnt % 2) == 1
                if not prev_cont:
                    cmp_target = line_cmp.lstrip("\t") if h_strip else line_cmp
                    if cmp_target == h_delim:
                        break
                body_chunks.append(line_raw)
                prev_cont = cur_cont
            bodies.append(("".join(body_chunks), h_q))
        return "".join(all_raw), bodies, pos

    def _is_arith_dbl_paren(src, pos, end, allow_semi=False):
        j, d, ins, ind, inas, esc, st = pos + 2, 2, False, False, False, False, []
        while j < end:
            c = src[j]
            if inas:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == SQ:
                    inas = False
                j += 1
                continue
            if esc:
                esc = False; j += 1
                continue
            if c == "\\" and not ins:
                esc = True; j += 1
                continue
            if c == "$" and not ins and not ind and j + 1 < end and src[j + 1] == SQ:
                inas = True; j += 2
                continue
            if c == SQ and not ind:
                ins = not ins; j += 1
                continue
            if c == "\"" and not ins:
                ind = not ind; j += 1
                continue
            if not ins:
                if src[j : j + 2] == "$(" or (not ind and src[j : j + 2] in ("<(", ">(", "=(")):
                    st.append((ind, d)); ind = False; d = 1; j += 2
                    continue
                if c == BT:
                    jb, eb = j + 1, False
                    while jb < end:
                        cb = src[jb]
                        if eb:
                            eb = False
                        elif cb == "\\":
                            eb = True
                        elif cb == BT:
                            break
                        jb += 1
                    if jb < end:
                        j = jb + 1
                        continue
                    return False
            if not ins and not ind:
                if not st and c == ";" and not allow_semi:
                    return False
                if c == "(":
                    d += 1
                elif c == ")":
                    d -= 1
                    if d == 0:
                        if st:
                            ind, d = st.pop()
                        else:
                            return False
                    elif not st and d == 1:
                        return j + 1 < end and src[j + 1] == ")"
            j += 1
        return False

    if "#" in text or "\\\n" in text or "\\\r\n" in text:
        out_p, p_s, p_d, p_as, p_esc, p_paren, p_case, p_cp, p_arith, p_ctx, p_hd, k, m = [], False, False, False, False, 0, [], 1, False, [], [], 0, len(text)
        while k < m:
            c = text[k]
            if p_as:
                out_p.append(c)
                if p_esc:
                    p_esc = False
                elif c == "\\":
                    p_esc = True
                elif c == SQ:
                    p_as = False
                k += 1
                continue
            if p_esc:
                out_p.append(c); p_esc = False; k += 1
                continue
            if c == "\\" and not p_s:
                if k + 1 < m and text[k + 1] == "\n":
                    k += 2
                    continue
                if k + 2 < m and text[k + 1 : k + 3] == "\r\n":
                    k += 3
                    continue
                out_p.append(text[k : k + 2]); k += 2
                continue
            if c == "$" and not p_s and not p_d and k + 1 < m and text[k + 1] == SQ:
                p_as = True; out_p.append(text[k : k + 2]); k += 2
                continue
            if c == SQ and not p_d:
                if not allow_prose_apostrophe or p_s or k == 0 or not text[k - 1].isalnum():
                    p_s = not p_s
                out_p.append(c); k += 1
                continue
            if c == "\"" and not p_s:
                p_d = not p_d; out_p.append(c); k += 1
                continue
            if not p_s:
                if text[k : k + 3] == "$((" and _is_arith_dbl_paren(text, k + 1, m, False):
                    p_ctx.append((p_d, p_paren, p_case, p_cp, p_arith, list(p_hd)))
                    p_d, p_paren, p_case, p_cp, p_arith, p_hd = False, 2, [], 0, True, []
                    out_p.append(text[k : k + 3]); k += 3
                    continue
                if text[k : k + 2] == "$(" or (not p_d and text[k : k + 2] in ("<(", ">(", "=(")):
                    p_ctx.append((p_d, p_paren, p_case, p_cp, p_arith, list(p_hd)))
                    p_d, p_paren, p_case, p_cp, p_arith, p_hd = False, 1, [], 1, False, []
                    out_p.append(text[k : k + 2]); k += 2
                    continue
                if c == BT:
                    kb, eb = k + 1, False
                    while kb < m:
                        cb = text[kb]
                        if eb:
                            eb = False
                        elif cb == "\\":
                            eb = True
                        elif cb == BT:
                            break
                        kb += 1
                    if kb < m:
                        out_p.append(text[k : kb + 1]); k = kb + 1; p_cp = 0
                        continue
            if not p_s and not p_d:
                if not p_arith and text[k : k + 2] == "<<" and text[k : k + 3] != "<<<":
                    hd_info = _parse_hd(text, k, m)
                    if hd_info is not None:
                        p_hd.append((hd_info[0], hd_info[1], hd_info[2]))
                        out_p.append(text[k : hd_info[3]]); k = hd_info[3]; p_cp = 0
                        continue
                if c == "\n" and p_hd:
                    out_p.append("\n")
                    hd_raw, _hb, k = _consume_hd(text, k + 1, m, p_hd)
                    out_p.append(hd_raw); p_hd.clear(); p_cp = 1
                    continue
                if c == "#" and not p_arith:
                    prev_c = out_p[-1] if out_p else ""
                    if not out_p or prev_c.isspace() or prev_c in ";|&()<>\n":
                        while k < m and text[k] != "\n":
                            k += 1
                        continue
                if p_arith:
                    if c == "(":
                        p_paren += 1
                    elif c == ")":
                        p_paren -= 1
                        if p_paren == 0 and p_ctx:
                            p_d, p_paren, p_case, p_cp, p_arith, p_hd = p_ctx.pop()
                            p_cp = 0
                    out_p.append(c); k += 1
                    continue
                if text[k : k + 2] == "((" and p_cp in (1, 2, 3, 4, 5) and not (p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P")) and _is_arith_dbl_paren(text, k, m, p_cp == 3):
                    p_ctx.append((p_d, p_paren, p_case, p_cp, p_arith, list(p_hd)))
                    p_d, p_paren, p_case, p_cp, p_arith, p_hd = False, 2, [], 0, True, []
                    out_p.append(text[k : k + 2]); k += 2
                    continue
                if p_cp == 2 and text[k : k + 2] in ("-p", "--") and (k + 2 == m or text[k + 2].isspace() or text[k + 2] in ";|&()\n"):
                    out_p.append(text[k : k + 2]); k += 2
                    continue
                if (c.isalpha() or c == "_") and (k == 0 or not (text[k - 1].isalnum() or text[k - 1] in "_$/-.=")):
                    wk = k + 1
                    while wk < m and (text[wk].isalnum() or text[wk] == "_"):
                        wk += 1
                    if wk == m or not (text[wk].isalnum() or text[wk] in "_/-."):
                        w = text[k:wk]
                        if p_paren > 0 and w == "case" and p_cp in (1, 2, 4, 5):
                            p_case.append([p_paren, "WAIT_IN"]); p_cp = 0
                        elif p_paren > 0 and w == "in" and p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "WAIT_IN":
                            p_case[-1][1] = "PAT"; p_cp = 0
                        elif p_paren > 0 and w == "esac" and p_case and p_case[-1][0] == p_paren and (p_case[-1][1] in ("PAT", "PAT_P") or (p_case[-1][1] == "BODY" and p_cp in (1, 2, 4, 5))):
                            p_case.pop(); p_cp = 0
                        elif w in ("if", "then", "elif", "else", "do", "while", "until"):
                            p_cp = 1
                        elif w == "for":
                            p_cp = 3
                        elif p_cp in (1, 2, 4, 5) and w == "time":
                            p_cp = 2
                        elif p_cp in (1, 2) and w == "coproc":
                            p_cp = 4
                        elif p_cp in (1, 2) and w == "function":
                            p_cp = 6
                        elif p_cp == 6:
                            fp1 = wk
                            while fp1 < m and text[fp1] in (" ", "\t"):
                                fp1 += 1
                            if fp1 < m and text[fp1] == "(":
                                fp2 = fp1 + 1
                                while fp2 < m and text[fp2] in (" ", "\t"):
                                    fp2 += 1
                                if fp2 < m and text[fp2] == ")":
                                    wk = fp2 + 1
                            p_cp = 5
                        elif p_cp == 4:
                            p_cp = 5
                        elif p_cp in (1, 2) and not (p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P")):
                            fp1 = wk
                            while fp1 < m and text[fp1] in (" ", "\t"):
                                fp1 += 1
                            if fp1 < m and text[fp1] == "(":
                                fp2 = fp1 + 1
                                while fp2 < m and text[fp2] in (" ", "\t"):
                                    fp2 += 1
                                if fp2 < m and text[fp2] == ")":
                                    wk = fp2 + 1
                                    p_cp = 5
                                else:
                                    p_cp = 0
                            else:
                                p_cp = 0
                        else:
                            p_cp = 0
                    else:
                        p_cp = 0
                    out_p.append(text[k:wk]); k = wk
                    continue
                if p_paren > 0:
                    if text[k : k + 3] == ";;&":
                        if p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "BODY":
                            p_case[-1][1] = "PAT"
                        p_cp = 1; out_p.append(";;&"); k += 3
                        continue
                    if text[k : k + 2] in ("&&", "||", ";;", ";&", "|&"):
                        if text[k : k + 2] in (";;", ";&") and p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "BODY":
                            p_case[-1][1] = "PAT"
                        p_cp = 1; out_p.append(text[k : k + 2]); k += 2
                        continue
                    if c in (";", "&", "|", "\n", "{"):
                        if not (p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P") and c == "|"):
                            p_cp = 1
                        else:
                            p_cp = 0
                        out_p.append(c); k += 1
                        continue
                    if c == "(":
                        if p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "PAT":
                            p_case[-1][1] = "PAT_P"; p_cp = 0
                        else:
                            p_paren += 1; p_cp = 1
                        out_p.append(c); k += 1
                        continue
                    if c == ")":
                        if p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P"):
                            p_case[-1][1] = "BODY"; p_cp = 1
                        else:
                            p_paren -= 1
                            while p_case and p_case[-1][0] > p_paren:
                                p_case.pop()
                            if p_paren == 0 and p_ctx:
                                p_d, p_paren, p_case, p_cp, p_arith, p_hd = p_ctx.pop()
                            p_cp = 0
                        out_p.append(c); k += 1
                        continue
                    if not c.isspace():
                        p_cp = (1 if p_cp in (1, 2) else 0) if c == "!" else 0
                else:
                    if text[k : k + 2] in ("&&", "||", "|&") or c in (";", "&", "|", "\n", "{", "("):
                        p_cp = 1
                    elif c == ")":
                        p_cp = 0
                    elif not c.isspace():
                        p_cp = (1 if p_cp in (1, 2) else 0) if c == "!" else 0
            out_p.append(c); k += 1
        text = "".join(out_p)

    def _scan_sub_end(src: str, start_idx: int, end: int, init_arith: bool = False) -> tuple[int, bool]:
        depth_p, j, esc2, in_s2, in_d2, in_as2 = (2 if init_arith else 1), start_idx, False, False, False, False
        case_stack, cp_mode, in_arith, ctx_stack2, pending_hd2 = [], (0 if init_arith else 1), init_arith, [], []
        while j < end:
            c2 = src[j]
            if in_as2:
                if esc2:
                    esc2 = False
                elif c2 == "\\":
                    esc2 = True
                elif c2 == SQ:
                    in_as2 = False
                j += 1
                continue
            if esc2:
                esc2 = False; j += 1
                continue
            if c2 == "\\" and not in_s2:
                esc2 = True; j += 1
                continue
            if c2 == "$" and not in_s2 and not in_d2 and j + 1 < end and src[j + 1] == SQ:
                in_as2 = True; j += 2
                continue
            if c2 == SQ and not in_d2:
                in_s2 = not in_s2; j += 1
                continue
            if c2 == "\"" and not in_s2:
                in_d2 = not in_d2; j += 1
                continue
            if not in_s2:
                if src[j : j + 3] == "$((" and _is_arith_dbl_paren(src, j + 1, end, False):
                    ctx_stack2.append((in_d2, depth_p, case_stack, cp_mode, in_arith, list(pending_hd2)))
                    in_d2, depth_p, case_stack, cp_mode, in_arith, pending_hd2 = False, 2, [], 0, True, []
                    j += 3
                    continue
                if src[j : j + 2] == "$(" or (not in_d2 and src[j : j + 2] in ("<(", ">(")):
                    ctx_stack2.append((in_d2, depth_p, case_stack, cp_mode, in_arith, list(pending_hd2)))
                    in_d2, depth_p, case_stack, cp_mode, in_arith, pending_hd2 = False, 1, [], 1, False, []
                    j += 2
                    continue
                if c2 == BT:
                    jb, eb = j + 1, False
                    while jb < end:
                        cb = src[jb]
                        if eb:
                            eb = False
                        elif cb == "\\":
                            eb = True
                        elif cb == BT:
                            break
                        jb += 1
                    if jb < end:
                        j = jb + 1; cp_mode = 0
                        continue
            if not in_s2 and not in_d2:
                if not in_arith and src[j : j + 2] == "<<" and src[j : j + 3] != "<<<":
                    hd_info = _parse_hd(src, j, end)
                    if hd_info is not None:
                        pending_hd2.append((hd_info[0], hd_info[1], hd_info[2]))
                        j = hd_info[3]; cp_mode = 0
                        continue
                if c2 == "\n" and pending_hd2:
                    _hd_r, _hb, j = _consume_hd(src, j + 1, end, pending_hd2)
                    pending_hd2.clear(); cp_mode = 1
                    continue
                if in_arith:
                    if c2 == "(":
                        depth_p += 1
                    elif c2 == ")":
                        depth_p -= 1
                        if depth_p == 0:
                            if ctx_stack2:
                                in_d2, depth_p, case_stack, cp_mode, in_arith, pending_hd2 = ctx_stack2.pop()
                                cp_mode = 0
                            else:
                                return j + 1, True
                    j += 1
                    continue
                if c2 == "#" and (j == start_idx or src[j - 1].isspace() or src[j - 1] in ";|&()\n<>"):
                    while j < end and src[j] != "\n":
                        j += 1
                    continue
                if src[j : j + 2] == "((" and cp_mode in (1, 2, 3, 4, 5) and not (case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] in ("PAT", "PAT_P")) and _is_arith_dbl_paren(src, j, end, cp_mode == 3):
                    ctx_stack2.append((in_d2, depth_p, case_stack, cp_mode, in_arith, list(pending_hd2)))
                    in_d2, depth_p, case_stack, cp_mode, in_arith, pending_hd2 = False, 2, [], 0, True, []
                    j += 2
                    continue
                if cp_mode == 2 and src[j : j + 2] in ("-p", "--") and (j + 2 == end or src[j + 2].isspace() or src[j + 2] in ";|&()\n"):
                    j += 2
                    continue
                if (c2.isalpha() or c2 == "_") and (j == start_idx or not (src[j - 1].isalnum() or src[j - 1] in "_$/-.=")):
                    wk = j + 1
                    while wk < end and (src[wk].isalnum() or src[wk] == "_"):
                        wk += 1
                    if wk == end or not (src[wk].isalnum() or src[wk] in "_/-."):
                        w = src[j:wk]
                        if w == "case" and cp_mode in (1, 2, 4, 5):
                            case_stack.append([depth_p, "WAIT_IN"]); cp_mode = 0
                        elif w == "in" and case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] == "WAIT_IN":
                            case_stack[-1][1] = "PAT"; cp_mode = 0
                        elif w == "esac" and case_stack and case_stack[-1][0] == depth_p and (case_stack[-1][1] in ("PAT", "PAT_P") or (case_stack[-1][1] == "BODY" and cp_mode in (1, 2, 4, 5))):
                            case_stack.pop(); cp_mode = 0
                        elif w in ("if", "then", "elif", "else", "do", "while", "until"):
                            cp_mode = 1
                        elif w == "for":
                            cp_mode = 3
                        elif cp_mode in (1, 2, 4, 5) and w == "time":
                            cp_mode = 2
                        elif cp_mode in (1, 2) and w == "coproc":
                            cp_mode = 4
                        elif cp_mode in (1, 2) and w == "function":
                            cp_mode = 6
                        elif cp_mode == 6:
                            fp1 = wk
                            while fp1 < end and src[fp1] in (" ", "\t"):
                                fp1 += 1
                            if fp1 < end and src[fp1] == "(":
                                fp2 = fp1 + 1
                                while fp2 < end and src[fp2] in (" ", "\t"):
                                    fp2 += 1
                                if fp2 < end and src[fp2] == ")":
                                    wk = fp2 + 1
                            cp_mode = 5
                        elif cp_mode == 4:
                            cp_mode = 5
                        elif cp_mode in (1, 2) and not (case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] in ("PAT", "PAT_P")):
                            fp1 = wk
                            while fp1 < end and src[fp1] in (" ", "\t"):
                                fp1 += 1
                            if fp1 < end and src[fp1] == "(":
                                fp2 = fp1 + 1
                                while fp2 < end and src[fp2] in (" ", "\t"):
                                    fp2 += 1
                                if fp2 < end and src[fp2] == ")":
                                    wk = fp2 + 1
                                    cp_mode = 5
                                else:
                                    cp_mode = 0
                            else:
                                cp_mode = 0
                        else:
                            cp_mode = 0
                    else:
                        cp_mode = 0
                    j = wk
                    continue
                if src[j : j + 3] == ";;&":
                    if case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] == "BODY":
                        case_stack[-1][1] = "PAT"
                    cp_mode = 1; j += 3
                    continue
                if src[j : j + 2] in ("&&", "||", ";;", ";&", "|&"):
                    if src[j : j + 2] in (";;", ";&") and case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] == "BODY":
                        case_stack[-1][1] = "PAT"
                    cp_mode = 1; j += 2
                    continue
                if c2 in (";", "&", "|", "\n", "{"):
                    cp_mode = 0 if (case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] in ("PAT", "PAT_P") and c2 == "|") else 1
                elif c2 == "(":
                    if case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] == "PAT" and src[j - 1] not in ("$", "<", ">"):
                        case_stack[-1][1] = "PAT_P"; cp_mode = 0
                    else:
                        depth_p += 1; cp_mode = 1
                elif c2 == ")":
                    if case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] in ("PAT", "PAT_P"):
                        case_stack[-1][1] = "BODY"; cp_mode = 1
                    else:
                        depth_p -= 1
                        while case_stack and case_stack[-1][0] > depth_p:
                            case_stack.pop()
                        if depth_p == 0:
                            if ctx_stack2:
                                in_d2, depth_p, case_stack, cp_mode, in_arith, pending_hd2 = ctx_stack2.pop()
                                cp_mode = 0
                            else:
                                return j + 1, True
                        else:
                            cp_mode = 0
                elif not c2.isspace():
                    cp_mode = (1 if cp_mode in (1, 2) else 0) if c2 == "!" else 0
            j += 1
        return j, False

    subs, in_s, in_d, in_ansi_s, esc, i, n = [], False, False, False, False, 0, len(text)
    cp_mode, in_arith, arith_p, ctx_main, pending_heredocs = 1, False, 0, [], []
    while i < n:
        ch = text[i]
        if in_ansi_s:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == SQ:
                in_ansi_s = False
            i += 1
            continue
        if esc:
            esc = False; i += 1
            continue
        if ch == "\\" and not in_s:
            esc = True; i += 1
            continue
        if ch == "$" and not in_s and not in_d and i + 1 < n and text[i + 1] == SQ:
            in_ansi_s = True; i += 2
            continue
        if ch == SQ and not in_d:
            if not allow_prose_apostrophe or in_s or i == 0 or not text[i - 1].isalnum():
                in_s = not in_s
            i += 1
            continue
        if ch == "\"" and not in_s:
            in_d = not in_d; i += 1
            continue
        if not in_s and not in_d:
            if not in_arith and text[i : i + 2] == "<<" and text[i : i + 3] != "<<<":
                hd_info = _parse_hd(text, i, n)
                if hd_info is not None:
                    pending_heredocs.append((hd_info[0], hd_info[1], hd_info[2]))
                    i = hd_info[3]; cp_mode = 0
                    continue
            if ch == "\n" and pending_heredocs:
                _hd_r, hb_list, cur_pos = _consume_hd(text, i + 1, n, pending_heredocs)
                for hb, h_q in hb_list:
                    if not h_q and hb:
                        hi, hn, hesc = 0, len(hb), False
                        while hi < hn:
                            hc = hb[hi]
                            if hesc:
                                hesc = False; hi += 1
                                continue
                            if hc == "\\":
                                hesc = True; hi += 1
                                continue
                            if hb[hi : hi + 3] == "$((" and _is_arith_dbl_paren(hb, hi + 1, hn, False):
                                hj, _closed = _scan_sub_end(hb, hi + 3, hn, True)
                                for sub_h in extract_substitutions(hb[hi + 1 : hj], allow_prose_apostrophe=allow_prose_apostrophe, include_backticks=include_backticks):
                                    subs.append(sub_h)
                                hi = hj
                                continue
                            if hb[hi : hi + 2] == "$(":
                                hj, closed = _scan_sub_end(hb, hi + 2, hn)
                                subs.append(hb[hi + 2 : hj - 1] if closed else hb[hi + 2 :])
                                hi = hj
                                continue
                            if include_backticks and hc == BT:
                                hj, eb = hi + 1, False
                                while hj < hn:
                                    c2 = hb[hj]
                                    if eb:
                                        eb = False
                                    elif c2 == "\\":
                                        eb = True
                                    elif c2 == BT:
                                        break
                                    hj += 1
                                if hj < hn:
                                    subs.append(hb[hi + 1 : hj]); hi = hj + 1
                                else:
                                    subs.append(hb[hi + 1 :]); hi = hn
                                continue
                            hi += 1
                pending_heredocs.clear(); i = cur_pos; cp_mode = 1
                continue
        if not in_s:
            if text[i : i + 3] == "$((" and _is_arith_dbl_paren(text, i + 1, n, False):
                ctx_main.append((in_d, cp_mode, in_arith, arith_p, list(pending_heredocs)))
                in_d, cp_mode, in_arith, arith_p, pending_heredocs = False, 0, True, 2, []
                i += 3
                continue
            if text[i : i + 2] == "$(" or (not in_d and text[i : i + 2] in ("<(", ">(")):
                j, closed = _scan_sub_end(text, i + 2, n)
                subs.append(text[i + 2 : j - 1] if closed else text[i + 2 :])
                i = j; cp_mode = 0
                continue
            if include_backticks and ch == BT:
                j, esc2 = i + 1, False
                while j < n:
                    c2 = text[j]
                    if esc2:
                        esc2 = False
                    elif c2 == "\\":
                        esc2 = True
                    elif c2 == BT:
                        break
                    j += 1
                if j < n:
                    subs.append(text[i + 1 : j]); i = j + 1; cp_mode = 0
                    continue
                subs.append(text[i + 1 :]); i = n
                continue
        if not in_s and not in_d:
            if in_arith:
                if ch == "(":
                    arith_p += 1
                elif ch == ")":
                    arith_p -= 1
                    if arith_p == 0 and ctx_main:
                        in_d, cp_mode, in_arith, arith_p, pending_heredocs = ctx_main.pop()
                        cp_mode = 0
                i += 1
                continue
            if text[i : i + 2] == "((" and cp_mode in (1, 2, 3, 4, 5) and _is_arith_dbl_paren(text, i, n, cp_mode == 3):
                ctx_main.append((in_d, cp_mode, in_arith, arith_p, list(pending_heredocs)))
                in_d, cp_mode, in_arith, arith_p, pending_heredocs = False, 0, True, 2, []
                i += 2
                continue
            if cp_mode == 2 and text[i : i + 2] in ("-p", "--") and (i + 2 == n or text[i + 2].isspace() or text[i + 2] in ";|&()\n"):
                i += 2
                continue
            if (ch.isalpha() or ch == "_") and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] in "_$/-.=")):
                wk = i + 1
                while wk < n and (text[wk].isalnum() or text[wk] == "_"):
                    wk += 1
                if wk == n or not (text[wk].isalnum() or text[wk] in "_/-."):
                    w = text[i:wk]
                    if w in ("if", "then", "elif", "else", "do", "while", "until"):
                        cp_mode = 1
                    elif w == "for":
                        cp_mode = 3
                    elif cp_mode in (1, 2, 4, 5) and w == "time":
                        cp_mode = 2
                    elif cp_mode in (1, 2) and w == "coproc":
                        cp_mode = 4
                    elif cp_mode in (1, 2) and w == "function":
                        cp_mode = 6
                    elif cp_mode == 6:
                        fp1 = wk
                        while fp1 < n and text[fp1] in (" ", "\t"):
                            fp1 += 1
                        if fp1 < n and text[fp1] == "(":
                            fp2 = fp1 + 1
                            while fp2 < n and text[fp2] in (" ", "\t"):
                                fp2 += 1
                            if fp2 < n and text[fp2] == ")":
                                wk = fp2 + 1
                        cp_mode = 5
                    elif cp_mode == 4:
                        cp_mode = 5
                    elif cp_mode in (1, 2):
                        fp1 = wk
                        while fp1 < n and text[fp1] in (" ", "\t"):
                            fp1 += 1
                        if fp1 < n and text[fp1] == "(":
                            fp2 = fp1 + 1
                            while fp2 < n and text[fp2] in (" ", "\t"):
                                fp2 += 1
                            if fp2 < n and text[fp2] == ")":
                                wk = fp2 + 1
                                cp_mode = 5
                            else:
                                cp_mode = 0
                        else:
                            cp_mode = 0
                    else:
                        cp_mode = 0
                else:
                    cp_mode = 0
                i = wk
                continue
            if text[i : i + 2] in ("&&", "||", "|&") or ch in (";", "&", "|", "\n", "{", "("):
                cp_mode = 1
            elif ch == ")":
                cp_mode = 0
            elif not ch.isspace():
                cp_mode = (1 if cp_mode in (1, 2) else 0) if ch == "!" else 0
        i += 1
    return subs


def _strip_unquoted_redirs_str(seg: str) -> str:
    out: list[str] = []
    in_s, in_d, in_as, esc = False, False, False, False
    paren_d, in_arith, in_dbl_brack = 0, False, False
    cp_pos = True
    tok_start = 0
    i, n = 0, len(seg)
    while i < n:
        ch = seg[i]
        if in_as:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == SQ:
                in_as = False
            i += 1
            continue
        if esc:
            out.append(ch)
            esc = False
            i += 1
            continue
        if ch == "\\" and not in_s:
            out.append(ch)
            esc = True
            i += 1
            continue
        if ch == "$" and not in_s and not in_d and i + 1 < n and seg[i + 1] == SQ:
            in_as = True
            out.append(seg[i : i + 2])
            i += 2
            continue
        if ch == SQ and not in_d:
            in_s = not in_s
            out.append(ch)
            cp_pos = False
            i += 1
            continue
        if ch == "\"" and not in_s:
            in_d = not in_d
            out.append(ch)
            cp_pos = False
            i += 1
            continue
        if not in_s:
            if seg[i : i + 2] == "$(" or (not in_d and seg[i : i + 2] in ("<(", ">(", "=(")):
                paren_d += 1
                out.append(seg[i : i + 2])
                i += 2
                continue
            if ch == BT:
                jb, eb = i + 1, False
                while jb < n:
                    cb = seg[jb]
                    if eb:
                        eb = False
                    elif cb == "\\":
                        eb = True
                    elif cb == BT:
                        break
                    jb += 1
                if jb < n:
                    out.append(seg[i : jb + 1])
                    i = jb + 1
                    cp_pos = False
                    continue
        if not in_s and not in_d:
            if in_arith:
                out.append(ch)
                if ch == "(":
                    paren_d += 1
                elif ch == ")":
                    paren_d -= 1
                    if paren_d == 0:
                        in_arith = False
                        cp_pos = False
                i += 1
                continue
            if paren_d > 0:
                out.append(ch)
                if ch == "(":
                    paren_d += 1
                elif ch == ")":
                    paren_d -= 1
                i += 1
                continue
            if cp_pos and seg[i : i + 2] == "((" and (i == 0 or seg[i - 1].isspace() or seg[i - 1] in ";|&()\n{"):
                in_arith = True
                paren_d = 2
                out.append("((")
                i += 2
                continue
            if not in_dbl_brack and cp_pos and seg[i : i + 2] == "[[" and (i + 2 == n or seg[i + 2].isspace()):
                in_dbl_brack = True
                out.append("[[")
                i += 2
                tok_start = len(out)
                continue
            if in_dbl_brack:
                if seg[i : i + 2] == "]]" and (i == 0 or seg[i - 1].isspace()) and (i + 2 == n or seg[i + 2].isspace() or seg[i + 2] in ";|&()\n<>"):
                    in_dbl_brack = False
                    cp_pos = False
                    out.append("]]")
                    i += 2
                    tok_start = len(out)
                    continue
                out.append(ch)
                i += 1
                continue
            if ch in ("<", ">"):
                pref = "".join(out[tok_start:])
                if (pref and all(c.isdigit() for c in pref)) or (pref == "&" and ch == ">"):
                    del out[tok_start:]
                k = i + 1
                if seg[i : i + 3] in ("<<<", "<<-"):
                    k = i + 3
                elif seg[i : i + 2] in ("<<", ">>", "<>", ">|", "<&", ">&"):
                    k = i + 2
                while k < n and seg[k] in (" ", "\t"):
                    k += 1
                w_s, w_d, w_as, w_e, w_p = False, False, False, False, 0
                while k < n:
                    cw = seg[k]
                    if w_as:
                        if w_e:
                            w_e = False
                        elif cw == "\\":
                            w_e = True
                        elif cw == SQ:
                            w_as = False
                        k += 1
                        continue
                    if w_e:
                        w_e = False
                        k += 1
                        continue
                    if cw == "\\" and not w_s:
                        w_e = True
                        k += 1
                        continue
                    if cw == "$" and not w_s and not w_d and k + 1 < n and seg[k + 1] == SQ:
                        w_as = True
                        k += 2
                        continue
                    if cw == SQ and not w_d:
                        w_s = not w_s
                        k += 1
                        continue
                    if cw == "\"" and not w_s:
                        w_d = not w_d
                        k += 1
                        continue
                    if not w_s:
                        if seg[k : k + 2] == "$(":
                            w_p += 1
                            k += 2
                            continue
                        if cw == BT:
                            kb, eb2 = k + 1, False
                            while kb < n:
                                cb2 = seg[kb]
                                if eb2:
                                    eb2 = False
                                elif cb2 == "\\":
                                    eb2 = True
                                elif cb2 == BT:
                                    break
                                kb += 1
                            if kb < n:
                                k = kb + 1
                                continue
                    if not w_s and not w_d:
                        if w_p > 0:
                            if cw == "(":
                                w_p += 1
                            elif cw == ")":
                                w_p -= 1
                            k += 1
                            continue
                        if cw.isspace() or cw in "<>;|&()":
                            break
                    k += 1
                if out and not out[-1].isspace() and k < n and not seg[k].isspace():
                    out.append(" ")
                tok_start = len(out)
                i = k
                continue
            if ch.isspace() or ch in ";|&()\n":
                out.append(ch)
                tok_start = len(out)
                if ch in ";|&\n(":
                    cp_pos = True
                i += 1
                continue
            cp_pos = (ch == "!" and cp_pos)
        out.append(ch)
        i += 1
    return "".join(out)


def unwrap_shell_c_argument(seg: str) -> str | None:
    """Return the inner command string if seg invokes a shell with -c (including wrappers)."""
    seg_dec = _strip_unquoted_redirs_str(_decode_ansi_c_quotes(seg))
    try:
        toks = shlex.split(seg_dec)
    except ValueError:
        return None
    if not toks:
        return None

    def _step_opt(idx: int, short_vals: str, long_vals: tuple[str, ...]) -> int:
        opt = toks[idx]
        if opt in long_vals and idx + 1 < len(toks):
            return idx + 2
        if opt.startswith("--"):
            return idx + 1
        for k_ch in range(1, len(opt)):
            if opt[k_ch] in short_vals:
                if k_ch + 1 < len(opt):
                    return idx + 1
                if idx + 1 < len(toks):
                    return idx + 2
                return idx + 1
        return idx + 1

    j = 0
    env_s_cnt = 0
    while j < len(toks):
        raw_tok = toks[j]
        base = raw_tok.rsplit("/", 1)[-1]
        if raw_tok in SHELL_KEYWORDS:
            j += 1
            continue
        if "=" in raw_tok and not raw_tok.startswith("-"):
            j += 1
            continue
        if base in SHELL_WRAPPERS:
            j += 1
            if base == "flock":
                while j < len(toks):
                    opt = toks[j]
                    if opt == "--":
                        j += 1
                        break
                    if opt in ("-c", "--command") and j + 1 < len(toks):
                        return toks[j + 1]
                    if opt.startswith("--command="):
                        return opt.split("=", 1)[1]
                    if opt.startswith("-") and not opt.startswith("--"):
                        c_idx = opt.find("c")
                        if c_idx != -1:
                            if c_idx + 1 < len(opt):
                                return opt[c_idx + 1 :]
                            if j + 1 < len(toks):
                                return toks[j + 1]
                        j = _step_opt(j, "wEc", ("-w", "--timeout", "-E", "--conflict-exit-code"))
                        continue
                    if opt.startswith("-"):
                        j = _step_opt(j, "", ("--timeout", "--conflict-exit-code"))
                        continue
                    break
                if j < len(toks):
                    j += 1
                if j < len(toks) and toks[j] in ("-c", "--command") and j + 1 < len(toks):
                    return toks[j + 1]
                if j < len(toks) and toks[j].startswith("--command="):
                    return toks[j].split("=", 1)[1]
                continue
            if base == "script":
                while j < len(toks):
                    opt = toks[j]
                    if opt == "--":
                        j += 1
                        break
                    if opt in ("-c", "--command") and j + 1 < len(toks):
                        return toks[j + 1]
                    if opt.startswith("--command="):
                        return opt.split("=", 1)[1]
                    if opt.startswith("-") and not opt.startswith("--"):
                        handled = False
                        for k_ch in range(1, len(opt)):
                            ch_o = opt[k_ch]
                            if ch_o == "c":
                                if k_ch + 1 < len(opt):
                                    return opt[k_ch + 1 :]
                                if j + 1 < len(toks):
                                    return toks[j + 1]
                                handled = True
                                break
                            if ch_o in "IOBTmEo":
                                j = (j + 1) if (k_ch + 1 < len(opt)) else (j + 2 if j + 1 < len(toks) else j + 1)
                                handled = True
                                break
                        if not handled:
                            j += 1
                        continue
                    if opt.startswith("-"):
                        j = _step_opt(j, "", ("--log-in", "--log-out", "--log-io", "--log-timing", "--logging-format", "--echo", "--output-limit"))
                        continue
                    break
                return None
            while j < len(toks):
                opt = toks[j]
                if opt == "--":
                    j += 1
                    break
                if base == "env":
                    if opt in ("-u", "-C", "--unset", "--chdir", "--argv0") and j + 1 < len(toks):
                        j += 2
                        continue
                    s_payload = None
                    s_next = j + 1
                    if opt in ("-S", "--split-string") and j + 1 < len(toks):
                        s_payload = toks[j + 1]
                        s_next = j + 2
                    elif opt.startswith("--split-string="):
                        s_payload = opt.split("=", 1)[1]
                        s_next = j + 1
                    elif opt.startswith("-") and not opt.startswith("--"):
                        consumed_val = False
                        for k_ch in range(1, len(opt)):
                            ch_o = opt[k_ch]
                            if ch_o == "S":
                                rest_s = opt[k_ch + 1 :]
                                if rest_s:
                                    s_payload = rest_s
                                    s_next = j + 1
                                elif j + 1 < len(toks):
                                    s_payload = toks[j + 1]
                                    s_next = j + 2
                                consumed_val = True
                                break
                            if ch_o in "uC":
                                j = (j + 1) if (k_ch + 1 < len(opt)) else (j + 2 if j + 1 < len(toks) else j + 1)
                                consumed_val = True
                                break
                        if s_payload is None and consumed_val:
                            continue
                    if s_payload is not None:
                        env_s_cnt += 1
                        if env_s_cnt > 8:
                            return None
                        try:
                            split_toks = shlex.split(s_payload)
                        except ValueError:
                            return None
                        toks = toks[:j] + split_toks + toks[s_next:]
                        continue
                    if opt.startswith("-") or ("=" in opt and not opt.startswith("-")):
                        j += 1
                        continue
                    break
                if base == "exec":
                    if opt.startswith("-"):
                        j = _step_opt(j, "a", ())
                        continue
                    break
                if base == "timeout":
                    if opt.startswith("-"):
                        j = _step_opt(j, "ks", ("-k", "-s", "--kill-after", "--signal"))
                        continue
                    j += 1
                    break
                if base == "chrt":
                    if opt.startswith("-"):
                        j = _step_opt(j, "TPD", ("-T", "--sched-runtime", "-P", "--sched-period", "-D", "--sched-deadline"))
                        continue
                    if opt.isdigit():
                        j += 1
                    break
                if base == "taskset":
                    if opt.startswith("-"):
                        j += 1
                        continue
                    j += 1
                    break
                if base == "strace":
                    if opt.startswith("-"):
                        j = _step_opt(j, "IbeaosXOSPpuEU", ("--env", "--attach", "--user", "--argv0", "--detach-on", "--output", "--string-size", "--string-limit", "--columns", "--signal", "--trace", "--trace-path", "--trace-fds", "--raw", "--verbose", "--decode-pids", "--abbrev", "--read", "--write", "--kvm", "--const-print-style", "--interruptible", "--syscall-limit", "--status", "--silence", "--decode-fds", "--stack-trace-frame-limit", "--summary-sort-by", "--summary-columns", "--summary-syscall-overhead", "--inject", "--fault"))
                        continue
                    break
                if base == "ltrace":
                    if opt.startswith("-"):
                        j = _step_opt(j, "aAbDeFlnopsuwx", ("--align", "--config", "--debug", "--expr", "--library", "--output", "--attach", "--strsize", "--user", "--where"))
                        continue
                    break
                if base == "stdbuf":
                    if opt.startswith("-"):
                        j = _step_opt(j, "ioe", ("-i", "-o", "-e", "--input", "--output", "--error"))
                        continue
                    break
                if base == "ionice":
                    if opt.startswith("-"):
                        j = _step_opt(j, "cnpPu", ("-c", "-n", "-p", "-P", "-u", "--class", "--classdata"))
                        continue
                    break
                if base == "nice":
                    if opt.startswith("-"):
                        j = _step_opt(j, "n", ("-n", "--adjustment"))
                        continue
                    break
                if base == "sudo":
                    if opt.startswith("-"):
                        j = _step_opt(j, "ugCDhprtU", ("-u", "-g", "-C", "-D", "-h", "-p", "-r", "-t", "-U"))
                        continue
                    break
                if opt.startswith("-"):
                    j += 1
                    continue
                break
            continue
        break

    if j >= len(toks) or toks[j].rsplit("/", 1)[-1] not in SHELL_NAMES:
        return None

    k = j + 1
    while k < len(toks):
        tok = toks[k]
        if tok == "--":
            break
        if tok in ("-o", "+o", "-O", "+O", "--init-file", "--rcfile") and k + 1 < len(toks):
            k += 2
            continue
        if tok == "--command" and k + 1 < len(toks):
            return toks[k + 1]
        if tok.startswith("--command="):
            return tok.split("=", 1)[1]
        if tok.startswith("-") and not tok.startswith("--") and "c" in tok[1:] and k + 1 < len(toks):
            nxt = k + 1
            if toks[nxt] == "--" and nxt + 1 < len(toks):
                nxt += 1
            return toks[nxt]
        if not tok.startswith("-") and not (tok.startswith("+") and len(tok) > 1):
            break
        k += 1
    return None


def split_shell_segments(text: str, depth: int = 0, max_depth: int = 4) -> list[str]:
    """Flatten shell sequences, pipelines, subshells, substitutions, and sh -c args."""
    seqs = split_seqs_and_pipes(text, allow_prose_apostrophe=True, split_parens=True)
    raw_segments = [stage for pipe in seqs for stage in pipe if stage]
    if depth >= max_depth:
        return raw_segments

    expanded: list[str] = []
    for seg in raw_segments:
        cleaned = seg.strip()
        while cleaned.startswith("{") and len(cleaned) > 1 and cleaned[1].isspace():
            cleaned = cleaned[1:].strip()
        while cleaned.endswith("}") and len(cleaned) > 1 and cleaned[-2].isspace():
            cleaned = cleaned[:-1].strip()
        if not cleaned:
            continue

        inner = unwrap_shell_c_argument(cleaned)
        if inner is not None:
            expanded.extend(split_shell_segments(inner, depth + 1, max_depth))
        else:
            expanded.append(cleaned)

        for sub in extract_substitutions(cleaned, allow_prose_apostrophe=True, include_backticks=True):
            sub_clean = sub.strip()
            if sub_clean:
                expanded.extend(split_shell_segments(sub_clean, depth + 1, max_depth))

    return expanded
