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
        "nohup",
        "time",
        "exec",
        "builtin",
        "setsid",
        "busybox",
    }
)

SHELL_WRAPPERS = frozenset(
    {
        "env",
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
    seqs: list[list[str]] = []
    pipes: list[str] = []
    buf: list[str] = []
    in_s = False
    in_d = False
    esc = False
    i = 0
    n = len(text)
    paren_keep = 0

    while i < n:
        ch = text[i]
        if esc:
            buf.append(ch)
            esc = False
            i += 1
            continue
        if ch == "\\" and not in_s:
            buf.append(ch)
            esc = True
            i += 1
            continue
        if ch == SQ and not in_d:
            if not allow_prose_apostrophe or in_s or i == 0 or not text[i - 1].isalnum():
                in_s = not in_s
            buf.append(ch)
            i += 1
            continue
        if ch == "\"" and not in_s:
            in_d = not in_d
            buf.append(ch)
            i += 1
            continue
        if not in_s and not in_d:
            if text[i : i + 2] in ("$(", "<(", ">(", "=("):
                paren_keep += 1
                buf.append(text[i : i + 2])
                i += 2
                continue
            if ch == "(" and paren_keep > 0:
                paren_keep += 1
                buf.append(ch)
                i += 1
                continue
            if ch == ")" and paren_keep > 0:
                paren_keep -= 1
                buf.append(ch)
                i += 1
                continue
            if paren_keep == 0:
                if text[i : i + 2] in ("&&", "||"):
                    pipes.append("".join(buf).strip())
                    buf = []
                    if any(pipes):
                        seqs.append([p for p in pipes if p])
                    pipes = []
                    i += 2
                    continue
                if ch in (";", "\n") or (split_parens and ch in ("(", ")")):
                    pipes.append("".join(buf).strip())
                    buf = []
                    if any(pipes):
                        seqs.append([p for p in pipes if p])
                    pipes = []
                    i += 1
                    continue
                if ch == "|":
                    pipes.append("".join(buf).strip())
                    buf = []
                    i += 1
                    continue
                if (
                    ch == "&"
                    and (i == 0 or text[i - 1] not in "><")
                    and (i + 1 >= n or text[i + 1] != ">")
                ):
                    pipes.append("".join(buf).strip())
                    buf = []
                    if any(pipes):
                        seqs.append([p for p in pipes if p])
                    pipes = []
                    i += 1
                    continue
        buf.append(ch)
        i += 1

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
    subs: list[str] = []
    in_s = False
    in_d = False
    esc = False
    i = 0
    n = len(text)

    while i < n:
        ch = text[i]
        if esc:
            esc = False
            i += 1
            continue
        if ch == "\\" and not in_s:
            esc = True
            i += 1
            continue
        if ch == SQ and not in_d:
            if not allow_prose_apostrophe or in_s or i == 0 or not text[i - 1].isalnum():
                in_s = not in_s
            i += 1
            continue
        if ch == "\"" and not in_s:
            in_d = not in_d
            i += 1
            continue
        if not in_s:
            if text[i : i + 2] == "$(" or (not in_d and text[i : i + 2] in ("<(", ">(")):
                depth_p = 1
                j = i + 2
                esc2 = False
                in_s2 = False
                in_d2 = False
                while j < n and depth_p > 0:
                    c2 = text[j]
                    if esc2:
                        esc2 = False
                    elif c2 == "\\" and not in_s2:
                        esc2 = True
                    elif c2 == SQ and not in_d2:
                        in_s2 = not in_s2
                    elif c2 == "\"" and not in_s2:
                        in_d2 = not in_d2
                    elif not in_s2 and not in_d2:
                        if c2 == "(":
                            depth_p += 1
                        elif c2 == ")":
                            depth_p -= 1
                    j += 1
                if depth_p == 0:
                    subs.append(text[i + 2 : j - 1])
                else:
                    subs.append(text[i + 2 :])
                i = j
                continue
            if include_backticks and ch == BT:
                j = i + 1
                esc2 = False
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
                    subs.append(text[i + 1 : j])
                    i = j + 1
                    continue
                subs.append(text[i + 1 :])
                i = n
                continue
        i += 1
    return subs


def unwrap_shell_c_argument(seg: str) -> str | None:
    """Return the inner command string if seg invokes a shell with -c (including wrappers)."""
    try:
        toks = shlex.split(seg)
    except ValueError:
        return None
    if not toks:
        return None

    j = 0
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
            while j < len(toks):
                opt = toks[j]
                if opt == "--":
                    j += 1
                    break
                if base == "env":
                    if opt in ("-u", "-C", "--unset", "--chdir") and j + 1 < len(toks):
                        j += 2
                        continue
                    if opt.startswith("-") and "S" in opt[1:] and not opt.startswith("--") and j + 1 < len(toks):
                        try:
                            split_toks = shlex.split(toks[j + 1])
                            toks = toks[:j] + split_toks + toks[j + 2 :]
                            continue
                        except ValueError:
                            return None
                    if opt.startswith("-") or ("=" in opt and not opt.startswith("-")):
                        j += 1
                        continue
                    break
                if base == "timeout":
                    if opt in ("-k", "-s", "--kill-after", "--signal") and j + 1 < len(toks):
                        j += 2
                        continue
                    if opt.startswith("-"):
                        j += 1
                        continue
                    j += 1
                    break
                if base in ("stdbuf", "ionice", "chrt", "nice", "sudo"):
                    if opt in ("-i", "-o", "-e", "-u", "-g", "-n", "-c", "-p") and j + 1 < len(toks):
                        j += 2
                        continue
                    if opt.startswith("-"):
                        j += 1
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
        if tok in ("-o", "+o") and k + 1 < len(toks):
            k += 2
            continue
        if tok.startswith("-") and not tok.startswith("--") and "c" in tok[1:] and k + 1 < len(toks):
            return toks[k + 1]
        if not tok.startswith("-"):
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

        for sub in extract_substitutions(cleaned, allow_prose_apostrophe=True, include_backticks=False):
            sub_clean = sub.strip()
            if sub_clean:
                expanded.extend(split_shell_segments(sub_clean, depth + 1, max_depth))

    return expanded
