# Compiled inline into PreToolUse[0] by evals/checks/hooks_sync.py.
# Constraint: NO raw ASCII single quotes (chr(39)) in executable lines.
import fnmatch, json, os, posixpath, re, shlex, sys


def _deny(reason):
    print(json.dumps({"decision": "deny", "reason": reason}))
    sys.exit(0)


try:
    raw_in = sys.stdin.read()
    if not raw_in.strip():
        _deny("Blocked by max-agent PreToolUse gate: empty hook input JSON")
    d = json.loads(raw_in)
    if not isinstance(d, dict):
        raise ValueError("not dict")
except SystemExit:
    raise
except Exception:
    _deny("Blocked by max-agent PreToolUse gate: invalid hook input JSON")

try:
    tc = d.get("toolCall") if isinstance(d.get("toolCall"), dict) else {}
    raw_args = None
    for src in (tc, d):
        for ak in ("args", "arguments", "tool_input"):
            if ak in src and src[ak] is not None:
                raw_args = src[ak]
                break
        if raw_args is not None:
            break
    if isinstance(raw_args, str):
        raw_args = json.loads(raw_args)
    if not isinstance(raw_args, dict):
        _deny("Blocked by max-agent PreToolUse gate: missing or invalid tool args")
    cmd = None
    for ck in ("CommandLine", "command", "commandLine", "cmd"):
        if ck in raw_args and raw_args[ck] is not None:
            cmd = raw_args[ck]
            break
    if not isinstance(cmd, str) or not cmd.strip():
        _deny("Blocked by max-agent PreToolUse gate: missing or non-string CommandLine")
    hook_cwd = d.get("cwd") if isinstance(d.get("cwd"), str) and d.get("cwd").strip() else os.getcwd()
    sq = chr(39)
    bt = chr(96)
    qchars = "\"" + sq
    HOME_ROOT = "/__AGY_HOME__"
    danger_rm = re.compile(
        r"/+(?:\*|\.\*|\.)?"
        r"|/__AGY_HOME__(?:/+(?:\*|\.\*|\.)?)?"
        r"|~(?:/+(?:\*|\.\*|\.)?)?"
        r"|\$\{?HOME\}?(?:/+(?:\*|\.\*|\.)?)?"
        r"|\.\.(?:/.*)?|\.(?:/+(?:\*|\.\*)?)?"
        r"|\*|\.\*"
    )
    danger_find_root = re.compile(
        r"/+(?:\*|\.\*|\.)?"
        r"|/__AGY_HOME__(?:/+(?:\*|\.\*|\.)?)?"
        r"|~(?:/+(?:\*|\.\*|\.)?)?"
        r"|\$\{?HOME\}?(?:/+(?:\*|\.\*|\.)?)?"
        r"|\.\.(?:/.*)?"
    )
    env_secret_re = re.compile(r"\.env(?:\*|\?|\[[^\]]+\]|\.[A-Za-z0-9._*?\[\]-]+)?", re.IGNORECASE)
    env_inline_re = re.compile(r"(?<![\\A-Za-z0-9_])\.env(?:\*|\?|\[[^\]]+\]|\.[A-Za-z0-9._*?\[\]-]+)?", re.IGNORECASE)
    ssh_re = re.compile(r"(?:^|/)\.ssh(?:/|$)", re.IGNORECASE)
    git_path_re = re.compile(r"(?:^|/)\.git(?:/|$)", re.IGNORECASE)
    ssh_inline_re = re.compile(r"(?:^|[^A-Za-z0-9_])\.ssh(?:/|[" + sq + r"\"\s,;)]|$)", re.IGNORECASE)
    git_inline_re = re.compile(r"(?:^|[^A-Za-z0-9_])\.git(?:/|[" + sq + r"\"\s,;)]|$)", re.IGNORECASE)
    git_mut_re = re.compile(r"(?:\b(?:write_text|write_bytes|writeFile|writeFileSync|appendFile|appendFileSync|unlink|unlinkSync|rmtree|rmdir|rmSync|remove|rename|replace|truncate|chmod|chown)\b|\.write\s*\(|\bopen\s*\([^)]*[" + qchars + r"][wax+])", re.IGNORECASE)
    inline_fs_del_re = re.compile(r"\b(?:rmtree|rmSync|rmdirSync|unlinkSync|unlink|remove)\b", re.IGNORECASE)
    plan_or_personal_re = re.compile(r"(?:^|/)(?:PLAN\.md|[^/]+\.plan\.md|plans(?:/.*)?|TODO(?:\.[^/]+)?\.md|NOTES(?:\.[^/]+)?\.md|scratch(?:/.*)?|personal(?:/.*)?|private(?:/.*)?|drafts(?:/.*)?|[^/]+\.local\.[^/]+|[^/]+\.wip\.[^/]+|prompt-draft[^/]*\.md|improved-prompt[^/]*\.md|transcript[^/]*\.jsonl|[^/]+\.transcript\.jsonl|\.(?:gemini|antigravity|claude|cursor|windsurf|hyperresearch|codex)(?:/.*)?)$", re.IGNORECASE)
    env_exempt = {".env.example", ".env.sample", ".env.template"}
    safe_ext_re = re.compile(r"\.(?:py|pyc|js|mjs|cjs|ts|tsx|jsx|md|json|txt|log|css|html|svg|png|yml|yaml|toml|lock|swp|bak|tmp|o|so|a)$", re.IGNORECASE)
    shell_keywords = {"{", "}", "!", "if", "then", "elif", "else", "fi", "do", "done", "while", "until", "coproc", "nohup", "time", "exec", "builtin", "setsid", "busybox"}
    priv_cmds = {"sudo", "doas", "pkexec", "su"}
    shell_names = {"sh", "bash", "zsh", "dash", "ksh", "ash", "fish", "tcsh", "csh"}

    def norm_p(p):
        np = p.strip().strip(qchars).replace("\\", "/")
        if not np:
            return np
        if np == "~" or np.startswith("~/"):
            np = HOME_ROOT + np[1:]
        elif np == "$HOME" or np.startswith("$HOME/"):
            np = HOME_ROOT + np[5:]
        elif np == "${HOME}" or np.startswith("${HOME}/"):
            np = HOME_ROOT + np[7:]
        if not np.startswith("$"):
            np = posixpath.normpath(np)
        return np

    def real_variants(p):
        out = []
        raw_clean = p.strip().strip(qchars)
        if not raw_clean or any(c in raw_clean for c in ("$", "*", "?", "[", bt)):
            return out
        cand = os.path.expanduser(raw_clean)
        if not os.path.isabs(cand):
            cand = os.path.join(hook_cwd, cand)
        try:
            if os.path.islink(cand) or os.path.exists(cand):
                rp = os.path.realpath(cand).replace("\\", "/")
                out.append(rp)
        except Exception:
            pass
        return out

    def path_hits_git(p):
        if git_path_re.search(norm_p(p)):
            return True
        for rv in real_variants(p):
            if git_path_re.search(rv):
                return True
        return False

    def is_glob_secret_base(base):
        bl = base.lower()
        if bl in env_exempt or bl in (".*", ".?", "*", "?", "??", "???", "????", "[!.]*"):
            return False
        if not any(c in bl for c in ("*", "?", "[")):
            return False
        if not bl.startswith((".", "?", "[")):
            return False
        if safe_ext_re.search(bl):
            return False
        for target in (".env", ".env.local", ".env.production", ".ssh"):
            if fnmatch.fnmatchcase(target, bl):
                return True
        return False

    def is_secret_tok(tok):
        cands = []
        for chunk in re.split(r"[<>]+", tok):
            if not chunk:
                continue
            cands.append(chunk)
            if "=" in chunk:
                cands.append(chunk.split("=", 1)[1])
        for cand in cands:
            cand = cand.lstrip("@")
            if not cand:
                continue
            paths_to_check = [norm_p(cand)] + real_variants(cand)
            for norm_c in paths_to_check:
                base = norm_c.rstrip("/").rsplit("/", 1)[-1]
                if env_secret_re.fullmatch(base) and base.lower() not in env_exempt:
                    return True
                if is_glob_secret_base(base):
                    return True
                if ssh_re.search(norm_c):
                    return True
                for seg_part in norm_c.split("/"):
                    if seg_part and is_glob_secret_base(seg_part) and fnmatch.fnmatchcase(".ssh", seg_part.lower()):
                        return True
        return False

    def is_danger_rm_target(p):
        raw_clean = p.strip().strip(qchars)
        np = norm_p(p)
        if "$" in raw_clean or "$" in np:
            return True
        if danger_rm.fullmatch(raw_clean) or danger_rm.fullmatch(np):
            return True
        home_real = os.path.realpath(os.path.expanduser("~")).replace("\\", "/")
        for rv in real_variants(p):
            if rv in ("/", home_real) or danger_rm.fullmatch(rv):
                return True
        return False

    def split_seqs_and_pipes(text):
        seqs, pipes, buf = [], [], []
        in_s, in_d, esc, i, n = False, False, False, 0, len(text)
        paren_keep = 0
        while i < n:
            ch = text[i]
            if esc:
                buf.append(ch); esc = False; i += 1; continue
            if ch == "\\" and not in_s:
                buf.append(ch); esc = True; i += 1; continue
            if ch == sq and not in_d:
                in_s = not in_s; buf.append(ch); i += 1; continue
            if ch == "\"" and not in_s:
                in_d = not in_d; buf.append(ch); i += 1; continue
            if not in_s and not in_d:
                if text[i:i+2] in ("$(", "<(", ">(", "=("):
                    paren_keep += 1
                    buf.append(text[i:i+2]); i += 2; continue
                if ch == "(" and paren_keep > 0:
                    paren_keep += 1
                    buf.append(ch); i += 1; continue
                if ch == ")" and paren_keep > 0:
                    paren_keep -= 1
                    buf.append(ch); i += 1; continue
                if paren_keep == 0:
                    if text[i:i+2] in ("&&", "||"):
                        pipes.append("".join(buf).strip()); buf = []
                        if any(pipes):
                            seqs.append([p for p in pipes if p])
                        pipes = []; i += 2; continue
                    if ch in (";", "\n", "(", ")"):
                        pipes.append("".join(buf).strip()); buf = []
                        if any(pipes):
                            seqs.append([p for p in pipes if p])
                        pipes = []; i += 1; continue
                    if ch == "|":
                        pipes.append("".join(buf).strip()); buf = []; i += 1; continue
                    if ch == "&" and (i == 0 or text[i-1] not in "><") and (i + 1 >= n or text[i+1] != ">"):
                        pipes.append("".join(buf).strip()); buf = []
                        if any(pipes):
                            seqs.append([p for p in pipes if p])
                        pipes = []; i += 1; continue
            buf.append(ch); i += 1
        pipes.append("".join(buf).strip())
        if any(pipes):
            seqs.append([p for p in pipes if p])
        return seqs

    def extract_subst(text):
        subs, in_s, in_d, esc, i, n = [], False, False, False, 0, len(text)
        while i < n:
            ch = text[i]
            if esc:
                esc = False; i += 1; continue
            if ch == "\\" and not in_s:
                esc = True; i += 1; continue
            if ch == sq and not in_d:
                in_s = not in_s; i += 1; continue
            if ch == "\"" and not in_s:
                in_d = not in_d; i += 1; continue
            if not in_s:
                if text[i:i+2] == "$(" or (not in_d and text[i:i+2] in ("<(", ">(")):
                    depth_p, j, esc2, in_s2, in_d2 = 1, i + 2, False, False, False
                    while j < n and depth_p > 0:
                        c2 = text[j]
                        if esc2:
                            esc2 = False
                        elif c2 == "\\" and not in_s2:
                            esc2 = True
                        elif c2 == sq and not in_d2:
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
                        subs.append(text[i+2:j-1])
                    else:
                        subs.append(text[i+2:])
                    i = j; continue
                if ch == bt:
                    j, esc2 = i + 1, False
                    while j < n:
                        c2 = text[j]
                        if esc2:
                            esc2 = False
                        elif c2 == "\\":
                            esc2 = True
                        elif c2 == bt:
                            break
                        j += 1
                    if j < n:
                        subs.append(text[i+1:j])
                        i = j + 1; continue
                    subs.append(text[i+1:])
                    i = n; continue
            i += 1
        return subs

    def extract_redir_targets(seg):
        outs, ins = [], []
        in_s, in_d, esc, i, n = False, False, False, 0, len(seg)
        while i < n:
            ch = seg[i]
            if esc:
                esc = False; i += 1; continue
            if ch == "\\" and not in_s:
                esc = True; i += 1; continue
            if ch == sq and not in_d:
                in_s = not in_s; i += 1; continue
            if ch == "\"" and not in_s:
                in_d = not in_d; i += 1; continue
            if not in_s and not in_d and ch in (">", "<"):
                if seg[i:i+3] == "<<<" or seg[i:i+2] in ("<(", ">(", "<<"):
                    i += 2; continue
                is_out = ch == ">"
                j = i + 1
                if j < n and seg[j] in (">", "|"):
                    j += 1
                if j < n and seg[j] == "&":
                    i = j + 1; continue
                while j < n and seg[j].isspace():
                    j += 1
                tbuf, ts, td, te = [], False, False, False
                while j < n:
                    c2 = seg[j]
                    if te:
                        tbuf.append(c2); te = False; j += 1; continue
                    if c2 == "\\" and not ts:
                        te = True; j += 1; continue
                    if c2 == sq and not td:
                        ts = not ts; j += 1; continue
                    if c2 == "\"" and not ts:
                        td = not td; j += 1; continue
                    if not ts and not td and (c2.isspace() or c2 in (">", "<", ";", "|", "&")):
                        break
                    tbuf.append(c2); j += 1
                target = "".join(tbuf)
                if target:
                    (outs if is_out else ins).append(target)
                i = j; continue
            i += 1
        return outs, ins

    def extract_code_cmds(code_str):
        folded = re.sub("[" + qchars + r"]\s*\+\s*[" + qchars + "]", "", code_str)
        lits, i, n = [], 0, len(folded)
        while i < n:
            ch = folded[i]
            if ch in (sq, "\"", bt):
                q = ch
                if folded[i:i+3] == q * 3:
                    end = folded.find(q * 3, i + 3)
                    if end != -1:
                        lits.append(folded[i+3:end]); i = end + 3; continue
                j, esc2, buf2 = i + 1, False, []
                while j < n:
                    c2 = folded[j]
                    if esc2:
                        buf2.append(c2); esc2 = False
                    elif c2 == "\\":
                        esc2 = True
                    elif c2 == q:
                        break
                    else:
                        buf2.append(c2)
                    j += 1
                if j < n:
                    lits.append("".join(buf2)); i = j + 1; continue
            i += 1
        lst_pat = "(?:[" + qchars + "]([^" + qchars + "]+)[" + qchars + r"]\s*,\s*)?\[([^\[\]]+)\]"
        item_pat = "[" + qchars + "]([^" + qchars + "]*)[" + qchars + "]"
        for m_lst in re.finditer(lst_pat, folded):
            parts = []
            if m_lst.group(1):
                parts.append(m_lst.group(1))
            for item in re.findall(item_pat, m_lst.group(2)):
                parts.append(item)
            if len(parts) >= 2:
                lits.append(" ".join(parts))
        return lits

    def is_bad(s, depth=0, xargs_root=False, xargs_ph="{}"):
        if depth > 6:
            return True
        for sub_cmd in extract_subst(s):
            if is_bad(sub_cmd, depth + 1, xargs_root=xargs_root, xargs_ph=xargs_ph):
                return True
        for pipeline in split_seqs_and_pipes(s):
            pipe_has_root, prev_pipe_cmds = False, []
            for seg in pipeline:
                r_outs, r_ins = extract_redir_targets(seg)
                for ro in r_outs:
                    if path_hits_git(ro) or is_secret_tok(ro):
                        return True
                for ri in r_ins:
                    if is_secret_tok(ri):
                        return True
                try:
                    toks = shlex.split(seg)
                    unmatched_q = False
                except ValueError:
                    toks = [w.strip(qchars) or w for w in seg.split()]
                    unmatched_q = True
                i, saw_xargs, seg_ph = 0, False, xargs_ph
                while i < len(toks):
                    cur = toks[i]
                    base_cur = cur.rsplit("/", 1)[-1]
                    if base_cur in priv_cmds:
                        return True
                    if cur in shell_keywords or base_cur in ("nohup", "time", "exec", "builtin", "setsid", "busybox"):
                        i += 1
                        if base_cur == "time":
                            while i < len(toks) and toks[i].startswith("-"):
                                i += 1
                    elif "=" in cur and not cur.startswith("-"):
                        if is_secret_tok(cur.split("=", 1)[1]):
                            return True
                        i += 1
                    elif base_cur == "env":
                        i += 1
                        while i < len(toks):
                            a = toks[i]
                            if a == "--":
                                i += 1; break
                            if a in ("-S", "--split-string") and i + 1 < len(toks):
                                if is_bad(toks[i + 1], depth + 1, xargs_root=xargs_root or pipe_has_root, xargs_ph=seg_ph):
                                    return True
                                i += 2
                            elif a.startswith("--split-string="):
                                if is_bad(a.split("=", 1)[1], depth + 1, xargs_root=xargs_root or pipe_has_root, xargs_ph=seg_ph):
                                    return True
                                i += 1
                            elif a.startswith("-") and not a.startswith("--") and "S" in a[1:]:
                                s_idx = a.find("S")
                                rest_s = a[s_idx + 1:]
                                if rest_s:
                                    if is_bad(rest_s, depth + 1, xargs_root=xargs_root or pipe_has_root, xargs_ph=seg_ph):
                                        return True
                                    i += 1
                                elif i + 1 < len(toks):
                                    if is_bad(toks[i + 1], depth + 1, xargs_root=xargs_root or pipe_has_root, xargs_ph=seg_ph):
                                        return True
                                    i += 2
                                else:
                                    i += 1
                            elif a in ("-u", "--unset", "-C", "--chdir", "--argv0") and i + 1 < len(toks):
                                i += 2
                            elif a.startswith("-"):
                                i += 1
                            elif "=" in a:
                                if is_secret_tok(a.split("=", 1)[1]):
                                    return True
                                i += 1
                            else:
                                break
                    elif base_cur == "command":
                        i += 1
                        while i < len(toks) and toks[i].startswith("-"):
                            if toks[i] == "--":
                                i += 1; break
                            i += 1
                    elif base_cur == "xargs":
                        saw_xargs = True
                        i += 1
                        while i < len(toks):
                            a = toks[i]
                            if a == "--":
                                i += 1; break
                            if a == "-I" and i + 1 < len(toks):
                                seg_ph = toks[i + 1] or "{}"; i += 2
                            elif a.startswith("-I") and len(a) > 2:
                                seg_ph = a[2:]; i += 1
                            elif a.startswith("--replace="):
                                seg_ph = a.split("=", 1)[1] or "{}"; i += 1
                            elif a == "--replace":
                                seg_ph = "{}"; i += 1
                            elif a in ("-n", "-P", "-L", "-s", "-d", "-E", "-a", "--max-args", "--max-procs", "--max-lines", "--max-chars", "--delimiter", "--eof", "--arg-file") and i + 1 < len(toks):
                                i += 2
                            elif a.startswith("-"):
                                i += 1
                            else:
                                break
                    elif base_cur == "nice":
                        i += 1
                        while i < len(toks) and toks[i].startswith("-"):
                            if toks[i] in ("-n", "--adjustment") and i + 1 < len(toks):
                                i += 2
                            else:
                                i += 1
                    elif base_cur == "timeout":
                        i += 1
                        while i < len(toks) and toks[i].startswith("-"):
                            if toks[i] in ("-s", "--signal", "-k", "--kill-after") and i + 1 < len(toks):
                                i += 2
                            else:
                                i += 1
                        if i < len(toks) and not toks[i].startswith("-"):
                            i += 1
                    elif base_cur == "stdbuf":
                        i += 1
                        while i < len(toks) and toks[i].startswith("-"):
                            if toks[i] == "--":
                                i += 1; break
                            if toks[i] in ("-i", "-o", "-e", "--input", "--output", "--error") and i + 1 < len(toks):
                                i += 2
                            else:
                                i += 1
                    elif base_cur == "ionice":
                        i += 1
                        while i < len(toks) and toks[i].startswith("-"):
                            if toks[i] == "--":
                                i += 1; break
                            if toks[i] in ("-c", "-n", "-p", "-P", "-u", "--class", "--classdata") and i + 1 < len(toks):
                                i += 2
                            else:
                                i += 1
                    elif base_cur == "chrt":
                        i += 1
                        while i < len(toks) and toks[i].startswith("-"):
                            if toks[i] == "--":
                                i += 1; break
                            if toks[i] in ("-p", "--pid") and i + 1 < len(toks):
                                i += 2
                            else:
                                i += 1
                        if i < len(toks) and re.fullmatch(r"\d+", toks[i]):
                            i += 1
                    elif base_cur == "watch":
                        i += 1
                        while i < len(toks) and toks[i].startswith("-"):
                            if toks[i] == "--":
                                i += 1; break
                            if toks[i] in ("-n", "--interval", "-d", "--differences", "-w", "--equexit") and i + 1 < len(toks):
                                i += 2
                            else:
                                i += 1
                        if i < len(toks):
                            if is_bad(" ".join(toks[i:]), depth + 1, xargs_root=xargs_root or pipe_has_root, xargs_ph=seg_ph):
                                return True
                    else:
                        break
                t = toks[i:]
                if not t:
                    continue
                if any(c in t[0] for c in ("$", bt, "*", "?", "[")):
                    return True
                name = t[0].rsplit("/", 1)[-1]
                eff_xroot = xargs_root or (saw_xargs and pipe_has_root)
                if name in shell_names:
                    for hi, ha in enumerate(t[1:], 1):
                        if ha == "<<<" and hi + 1 < len(t):
                            hs_val = " ".join(t[hi + 1:]) if unmatched_q else t[hi + 1]
                            if is_bad(hs_val, depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                                return True
                        elif ha.startswith("<<<") and len(ha) > 3:
                            if is_bad(ha[3:], depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                                return True
                    j, saw_c, saw_s, shell_ops = 1, False, False, []
                    while j < len(t):
                        a = t[j]
                        if a == "--":
                            shell_ops.extend(t[j + 1:])
                            break
                        if a == "<<<" and j + 1 < len(t):
                            j += 2; continue
                        if a in ("-o", "+o") and j + 1 < len(t):
                            j += 2; continue
                        if a == "--command" and j + 1 < len(t):
                            saw_c = True
                            if is_bad(t[j + 1], depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                                return True
                            break
                        if a.startswith("--command="):
                            saw_c = True
                            if is_bad(a.split("=", 1)[1], depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                                return True
                            break
                        if a.startswith("-") and not a.startswith("--") and "c" in a[1:]:
                            saw_c = True
                            k = j + 1
                            if k < len(t) and t[k] == "--":
                                k += 1
                            if k < len(t) and is_bad(t[k], depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                                return True
                            break
                        if a.startswith("-") and not a.startswith("--") and "s" in a[1:]:
                            saw_s = True
                        elif not a.startswith("-"):
                            shell_ops.append(a)
                        j += 1
                    if not saw_c and prev_pipe_cmds and (saw_s or not shell_ops or shell_ops[0] == "-"):
                        for p_cmd in prev_pipe_cmds:
                            if is_bad(p_cmd, depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                                return True
                if name == "eval":
                    ev_args = [a for a in t[1:] if a != "--"]
                    if ev_args and is_bad(" ".join(ev_args), depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                        return True
                if name.startswith("python") or name in ("node", "nodejs", "ruby", "perl", "awk", "eval"):
                    for arg in t[1:]:
                        for m in env_inline_re.finditer(arg):
                            if m.group(0).lower() not in env_exempt:
                                return True
                        if ssh_inline_re.search(arg):
                            return True
                        if git_inline_re.search(arg) and git_mut_re.search(arg):
                            return True
                        if name not in ("eval", "awk"):
                            has_inline_del = bool(inline_fs_del_re.search(arg))
                            for code_cmd in extract_code_cmds(arg):
                                if has_inline_del:
                                    nlit = norm_p(code_cmd)
                                    if danger_rm.fullmatch(code_cmd.strip(qchars)) or danger_rm.fullmatch(nlit) or git_path_re.search(nlit) or is_secret_tok(code_cmd):
                                        return True
                                if is_bad(code_cmd, depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                                    return True
                if any(is_secret_tok(tok) for tok in t):
                    return True
                for ti, tok in enumerate(t):
                    if re.fullmatch(r"(?:\d+|&)?>>?\|?", tok) and ti + 1 < len(t):
                        if path_hits_git(t[ti + 1]):
                            return True
                    else:
                        m_rd = re.match(r"^(?:\d+|&)?>>?\|?(.+)$", tok)
                        if m_rd and path_hits_git(m_rd.group(1)):
                            return True
                if name == "tee":
                    if any(not a.startswith("-") and path_hits_git(a) for a in t[1:]):
                        return True
                elif name == "dd":
                    if any(a.startswith("of=") and path_hits_git(a[3:]) for a in t[1:]):
                        return True
                elif name in ("cp", "mv", "install", "ln"):
                    pos_args, t_dirs, k = [], [], 1
                    while k < len(t):
                        a = t[k]
                        if a == "--":
                            pos_args.extend(t[k + 1:])
                            break
                        if a in ("-t", "--target-directory") and k + 1 < len(t):
                            t_dirs.append(t[k + 1]); k += 2; continue
                        if a.startswith("--target-directory="):
                            t_dirs.append(a.split("=", 1)[1]); k += 1; continue
                        if a.startswith("-t") and len(a) > 2:
                            t_dirs.append(a[2:]); k += 1; continue
                        if not a.startswith("-"):
                            pos_args.append(a)
                        k += 1
                    if any(path_hits_git(td) for td in t_dirs):
                        return True
                    if name in ("mv", "ln"):
                        if any(path_hits_git(pa) for pa in pos_args):
                            return True
                    elif len(pos_args) >= 2 and path_hits_git(pos_args[-1]):
                        return True
                elif name == "sed":
                    has_ip, skip_n, s_args = False, False, []
                    for a in t[1:]:
                        if skip_n:
                            skip_n = False; continue
                        if a in ("-e", "-f", "--expression", "--file"):
                            skip_n = True; continue
                        if a.startswith("--in-place") or (a.startswith("-") and not a.startswith("--") and "i" in a[1:]):
                            has_ip = True
                        elif not a.startswith("-"):
                            s_args.append(a)
                    if has_ip and any(path_hits_git(a) for a in s_args):
                        return True
                elif name in ("truncate", "chmod", "chown"):
                    if any(not a.startswith("-") and path_hits_git(a) for a in t[1:]):
                        return True
                elif name == "find":
                    f_roots = []
                    for fa in t[1:]:
                        if fa in ("(", "!", "-not") or fa.startswith("-"):
                            break
                        f_roots.append(fa)
                    if not f_roots:
                        f_roots = ["."]
                    # Inspect -exec / -execdir / -ok / -okdir sub-commands
                    fi = 1
                    while fi < len(t):
                        if t[fi] in ("-exec", "-execdir", "-ok", "-okdir"):
                            fj = fi + 1
                            ex_toks = []
                            while fj < len(t) and t[fj] not in (";", "+"):
                                ex_toks.append(t[fj])
                                fj += 1
                            if ex_toks:
                                for fr in f_roots:
                                    sub_parts = [fr if x == "{}" else x.replace("{}", fr) for x in ex_toks]
                                    if is_bad(" ".join(shlex.quote(sp) for sp in sub_parts), depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                                        return True
                            fi = fj + 1
                            continue
                        fi += 1
                    if "-delete" in t[1:]:
                        has_narrow_filter = False
                        for fi2, fa2 in enumerate(t[1:], 1):
                            if fa2 in ("-name", "-iname", "-regex", "-iregex", "-path", "-ipath", "-wholename") and fi2 + 1 < len(t):
                                pat = t[fi2 + 1].strip(qchars)
                                if pat and pat not in ("*", ".*", "**", "*.*"):
                                    has_narrow_filter = True
                        for fr in f_roots:
                            nfr = norm_p(fr)
                            if path_hits_git(fr) or danger_find_root.fullmatch(fr.strip(qchars)) or danger_find_root.fullmatch(nfr) or "$" in fr:
                                return True
                            if nfr == "." and not has_narrow_filter:
                                return True
                if name == "rm":
                    opts, pos, stop = [], [], False
                    for a in t[1:]:
                        if a == "--" and not stop:
                            stop = True
                        elif not stop and a.startswith("-") and a != "-":
                            opts.append(a)
                        else:
                            pos.append(a)
                    if any(path_hits_git(p) for p in pos):
                        return True
                    has_r = any(o == "--recursive" or (not o.startswith("--") and any(c in "rR" for c in o[1:])) for o in opts)
                    if has_r:
                        for p in pos:
                            if is_danger_rm_target(p):
                                return True
                        if eff_xroot and (not pos or any(seg_ph in p for p in pos)):
                            return True
                elif name == "git":
                    j = 1
                    while j < len(t):
                        a = t[j]
                        if a in ("-C", "-c", "--config-env", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--super-prefix"):
                            j += 2
                        elif a.startswith("-"):
                            j += 1
                        else:
                            break
                    sub = t[j] if j < len(t) else ""
                    p = t[j + 1:]
                    if sub == "reset" and "--hard" in p:
                        return True
                    if sub == "clean":
                        has_f = any(a == "--force" or (a.startswith("-") and not a.startswith("--") and "f" in a[1:]) for a in p)
                        has_n = any(a in ("-n", "--dry-run") or (a.startswith("-") and not a.startswith("--") and "n" in a[1:]) for a in p)
                        if has_f and not has_n:
                            return True
                    if sub == "add":
                        stop_add = False
                        for a in p:
                            if a == "--" and not stop_add:
                                stop_add = True; continue
                            if not stop_add and (a in ("-f", "--force") or (a.startswith("-") and not a.startswith("--") and "f" in a[1:])):
                                return True
                            if stop_add or not a.startswith("-"):
                                na = norm_p(a)
                                while na.startswith("./"):
                                    na = na[2:]
                                if na and plan_or_personal_re.search(na):
                                    return True
                                for rv in real_variants(a):
                                    if plan_or_personal_re.search(rv):
                                        return True
                    if sub == "push":
                        has_lease, has_del, pos_push, stop_p = False, False, [], False
                        for a in p:
                            if a == "--" and not stop_p:
                                stop_p = True; continue
                            if not stop_p and (a == "--force" or a == "--mirror" or (a.startswith("-") and not a.startswith("--") and "f" in a[1:])):
                                return True
                            if not stop_p and (a == "--delete" or (a.startswith("-") and not a.startswith("--") and "d" in a[1:])):
                                has_del = True
                            elif not stop_p and a.startswith("--force-with-lease="):
                                has_lease = True
                                spec = a.split("=", 1)[1].strip()
                                if not spec or spec.endswith(":"):
                                    return True
                                ref = spec.split(":", 1)[0].strip().lower()
                                if ref in ("main", "master", "refs/heads/main", "refs/heads/master") or ref.endswith(("/main", "/master")):
                                    return True
                            elif not stop_p and a == "--force-with-lease":
                                has_lease = True
                            elif (stop_p or not a.startswith("-")) and a.startswith("+") and len(a) > 1:
                                return True
                            elif stop_p or not a.startswith("-"):
                                pos_push.append(a)
                        for a in pos_push:
                            if ":" in a:
                                src_r, dst_r = a.split(":", 1)
                                if dst_r.startswith("+"):
                                    return True
                                dst_clean = dst_r.lstrip("+").strip().lower()
                                if src_r == "" and (dst_clean in ("main", "master", "refs/heads/main", "refs/heads/master") or dst_clean.endswith(("/main", "/master"))):
                                    return True
                        if has_lease or has_del:
                            targets = pos_push[1:] if len(pos_push) >= 2 else pos_push
                            for r in targets:
                                dst = r.lower().split(":")[-1].lstrip("+").strip()
                                if dst in ("main", "master", "refs/heads/main", "refs/heads/master") or dst.endswith(("/main", "/master")):
                                    return True
                if name in ("echo", "printf"):
                    p_args = list(t[1:])
                    if name == "echo":
                        while p_args and re.fullmatch(r"-[neE]+", p_args[0]):
                            p_args.pop(0)
                    prev_pipe_cmds = [a for a in p_args if a] + ([" ".join(p_args)] if len(p_args) > 1 else [])
                elif name == "cat" and not any(a != "-" and not a.startswith("-") for a in t[1:]):
                    pass
                else:
                    prev_pipe_cmds = []
                pipe_has_root = pipe_has_root or any(is_danger_rm_target(tok) for tok in t[1:])
        return False

    print(json.dumps({"decision": "deny", "reason": f"Blocked irreversible command by max-agent PreToolUse gate: {cmd.strip()}"}) if is_bad(cmd) else json.dumps({"decision": "allow"}))
except SystemExit:
    raise
except Exception:
    _deny("Blocked by max-agent PreToolUse gate: internal parser error")
