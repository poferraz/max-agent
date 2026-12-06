# Compiled inline into PreToolUse[0] by evals/checks/hooks_sync.py.
# Constraint: NO raw ASCII single quotes (chr(39)) in executable lines.
import json, posixpath, re, shlex, sys

try:
    raw_in = sys.stdin.read()
    d = json.loads(raw_in) if raw_in.strip() else {}
    if not isinstance(d, dict):
        raise ValueError("not dict")
except Exception:
    print(json.dumps({"decision": "deny", "reason": "Blocked by max-agent PreToolUse gate: invalid hook input JSON"}))
    sys.exit(0)
tc = d.get("toolCall") if isinstance(d.get("toolCall"), dict) else {}
args = tc.get("args") if isinstance(tc.get("args"), dict) else (d.get("args") if isinstance(d.get("args"), dict) else {})
cmd = args.get("CommandLine") or args.get("command") or args.get("commandLine") or args.get("cmd") or ""
if not isinstance(cmd, str):
    print(json.dumps({"decision": "deny", "reason": "Blocked by max-agent PreToolUse gate: non-string CommandLine"}))
    sys.exit(0)
sq = chr(39)
bt = chr(96)
qchars = "\"" + sq
danger_rm = re.compile(r"/+(?:\*|\.)?|~(?:/+(?:\*|\.)?)?|\$\{?HOME\}?(?:/+(?:\*|\.)?)?|\.\.?(?:/+\*?)?")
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


def norm_p(p):
    np = p.strip().strip(qchars).replace("\\", "/")
    if np and not np.startswith(("~", "$")):
        np = posixpath.normpath(np)
    return np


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
        norm_c = norm_p(cand)
        base = norm_c.rstrip("/").rsplit("/", 1)[-1]
        if env_secret_re.fullmatch(base) and base.lower() not in env_exempt:
            return True
        if ssh_re.search(norm_c):
            return True
    return False


def split_seqs_and_pipes(text):
    seqs, pipes, buf, in_s, in_d, esc, i, n = [], [], [], False, False, False, 0, len(text)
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
            if text[i:i+2] in ("&&", "||"):
                pipes.append("".join(buf).strip()); buf = []
                if any(pipes):
                    seqs.append([p for p in pipes if p])
                pipes = []; i += 2; continue
            if ch in (";", "\n"):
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
            if text[i:i+2] == "$(":
                depth_p, j, esc2 = 1, i + 2, False
                while j < n and depth_p > 0:
                    c2 = text[j]
                    if esc2:
                        esc2 = False
                    elif c2 == "\\":
                        esc2 = True
                    elif c2 == "(":
                        depth_p += 1
                    elif c2 == ")":
                        depth_p -= 1
                    j += 1
                if depth_p == 0:
                    subs.append(text[i+2:j-1])
                i = j; continue
            if ch == bt:
                j = text.find(bt, i + 1)
                if j != -1:
                    subs.append(text[i+1:j])
                    i = j + 1; continue
        i += 1
    return subs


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
        return False
    for sub_cmd in extract_subst(s):
        if is_bad(sub_cmd, depth + 1, xargs_root=xargs_root, xargs_ph=xargs_ph):
            return True
    for pipeline in split_seqs_and_pipes(s):
        pipe_has_root, prev_pipe_cmds = False, []
        for seg in pipeline:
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
                if base_cur in ("sudo", "doas", "pkexec"):
                    return True
                if "=" in cur and not cur.startswith("-"):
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
                        elif a in ("-n", "-P", "-L", "-s", "-d", "-E", "-a", "--max-args", "--max-procs", "--max-lines", "--max-chars", "--delimiter", "--eof", "--arg-file", "--replace") and i + 1 < len(toks):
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
                elif base_cur in ("nohup", "time", "exec", "builtin", "ionice", "chrt", "setsid", "busybox"):
                    i += 1
                else:
                    break
            t = toks[i:]
            if not t:
                continue
            name = t[0].rsplit("/", 1)[-1]
            eff_xroot = xargs_root or (saw_xargs and pipe_has_root)
            if name in ("sh", "bash", "zsh", "dash", "ksh"):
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
                    if git_path_re.search(norm_p(t[ti + 1])):
                        return True
                else:
                    m_rd = re.match(r"^(?:\d+|&)?>>?\|?(.+)$", tok)
                    if m_rd and git_path_re.search(norm_p(m_rd.group(1))):
                        return True
            if name == "tee":
                if any(not a.startswith("-") and git_path_re.search(norm_p(a)) for a in t[1:]):
                    return True
            elif name == "dd":
                if any(a.startswith("of=") and git_path_re.search(norm_p(a[3:])) for a in t[1:]):
                    return True
            elif name in ("cp", "mv", "install", "ln"):
                dests = [a for a in t[1:] if not a.startswith("-")]
                for ti, a in enumerate(t[1:-1]):
                    if a in ("-t", "--target-directory"):
                        dests.append(t[ti + 2])
                    elif a.startswith("--target-directory="):
                        dests.append(a.split("=", 1)[1])
                if len(dests) >= 2 and git_path_re.search(norm_p(dests[-1])):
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
                if has_ip and any(git_path_re.search(norm_p(a)) for a in s_args):
                    return True
            elif name in ("truncate", "chmod", "chown"):
                if any(not a.startswith("-") and git_path_re.search(norm_p(a)) for a in t[1:]):
                    return True
            elif name == "find":
                if "-delete" in t[1:]:
                    f_roots = []
                    for fa in t[1:]:
                        if fa in ("(", "!", "-not") or fa.startswith("-"):
                            break
                        f_roots.append(fa)
                    if not f_roots:
                        f_roots = ["."]
                    for fr in f_roots:
                        nfr = norm_p(fr)
                        if danger_rm.fullmatch(fr.strip(qchars)) or danger_rm.fullmatch(nfr) or git_path_re.search(nfr):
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
                if any(git_path_re.search(norm_p(p)) for p in pos):
                    return True
                has_r = any(o == "--recursive" or (not o.startswith("--") and any(c in "rR" for c in o[1:])) for o in opts)
                has_f = any(o == "--force" or (not o.startswith("--") and "f" in o[1:]) for o in opts)
                if has_r and has_f:
                    for p in pos:
                        np = norm_p(p)
                        if danger_rm.fullmatch(p.strip(qchars)) or danger_rm.fullmatch(np):
                            return True
                    if eff_xroot and (not pos or any(seg_ph in p for p in pos)):
                        return True
            elif name == "git":
                j = 1
                while j < len(t):
                    a = t[j]
                    if a in ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--super-prefix"):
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
                    for a in p:
                        if a == "--":
                            continue
                        if a in ("-f", "--force") or (a.startswith("-") and not a.startswith("--") and "f" in a[1:]):
                            return True
                        if not a.startswith("-"):
                            na = norm_p(a).lstrip("./")
                            if na and plan_or_personal_re.search(na):
                                return True
                if sub == "push":
                    has_lease, has_del, pos_push = False, False, []
                    for a in p:
                        if a == "--force" or a == "--mirror" or (a.startswith("-") and not a.startswith("--") and "f" in a[1:]):
                            return True
                        if a in ("--delete", "-d"):
                            has_del = True
                        elif a.startswith("--force-with-lease="):
                            has_lease = True
                            spec = a.split("=", 1)[1]
                            if not spec or spec.endswith(":"):
                                return True
                            ref = spec.split(":", 1)[0].strip().lower()
                            if ref in ("main", "master", "refs/heads/main", "refs/heads/master") or ref.endswith(("/main", "/master")):
                                return True
                        elif a == "--force-with-lease":
                            has_lease = True
                        elif a.startswith("+") and len(a) > 1:
                            return True
                        elif not a.startswith("-"):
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
            pipe_has_root = pipe_has_root or any(danger_rm.fullmatch(tok.strip(qchars)) for tok in t[1:])
    return False


print(json.dumps({"decision": "deny", "reason": f"Blocked irreversible command by max-agent PreToolUse gate: {cmd.strip()}"}) if is_bad(cmd) else json.dumps({"decision": "allow"}))
