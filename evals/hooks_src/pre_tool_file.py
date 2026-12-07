# Compiled inline into PreToolUse[1] by evals/checks/hooks_sync.py.
# Constraint: NO raw ASCII single quotes (chr(39)) in executable lines.
import fnmatch, json, os, posixpath, re, sys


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
    tname = str(tc.get("name") or d.get("tool_name") or d.get("tool") or "").strip().lower()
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
    sq = chr(39)
    path = ""
    for k in ("TargetFile", "target_file", "AbsolutePath", "absolute_path", "FilePath", "file_path", "Path", "path", "file", "SearchPath", "search_path", "SearchDirectory", "search_directory", "DirectoryPath", "directory_path"):
        v = raw_args.get(k)
        if isinstance(v, str) and v.strip():
            path = v.strip().strip(sq + "\"").strip()
            break
    if not path:
        _deny("Blocked by max-agent PreToolUse gate: missing file path in tool args")
    hook_cwd = d.get("cwd") if isinstance(d.get("cwd"), str) and d.get("cwd").strip() else os.getcwd()
    norm = path.replace("\\", "/")
    if norm == "~" or norm.startswith("~/"):
        norm = "/__AGY_HOME__" + norm[1:]
    elif norm == "$HOME" or norm.startswith("$HOME/"):
        norm = "/__AGY_HOME__" + norm[5:]
    elif norm == "${HOME}" or norm.startswith("${HOME}/"):
        norm = "/__AGY_HOME__" + norm[7:]
    if norm and not norm.startswith("$"):
        norm = posixpath.normpath(norm)
    cand_paths = [norm]
    try:
        expanded = os.path.expanduser(path)
        if not os.path.isabs(expanded):
            expanded = os.path.join(hook_cwd, expanded)
        cand_paths.append(os.path.realpath(expanded).replace("\\", "/"))
    except Exception:
        pass
    is_read = tname in ("read_file", "view_file", "grep_search", "find_by_name", "list_dir")
    env_exempt = {".env.example", ".env.sample", ".env.template"}
    env_exempt_extra_re = re.compile(r"^\.env(?:\.[A-Za-z0-9._-]+)?\.(?:example|sample|template)$|^\.env\.(?:d\.ts|defaults)$", re.IGNORECASE)
    safe_ext_re = re.compile(r"\.(?:py|pyc|js|mjs|cjs|ts|tsx|jsx|md|json|txt|log|css|html|svg|png|yml|yaml|toml|lock)$", re.IGNORECASE)
    exempt_leak_target = re.compile(r"(?:^|/)(?:tests|evals/(?:corpus|hooks_src|checks)|benchmarks|scratch|plans|personal|private|drafts|\.gemini|\.claude|\.cursor|docs/paper/build)(?:/|$)|(?:^|/)(?:PLAN\.md|[^/]+\.plan\.md|TODO(?:\.[^/]+)?\.md|NOTES(?:\.[^/]+)?\.md|[^/]+\.local\.[^/]+)$", re.IGNORECASE)
    leak_re = re.compile(r"(?:file:///(?:home|Users)/[A-Za-z0-9._-]+|file:///[A-Za-z]:/[A-Za-z0-9._-]+|jetski_remote_agents_3p_devbox/[0-9a-f-]{8,}|\.gemini/jetski/brain/v1/)", re.IGNORECASE)

    def _norm_cand(raw_p):
        np = raw_p.replace("\\", "/")
        if np == "~" or np.startswith("~/"):
            np = "/__AGY_HOME__" + np[1:]
        elif np == "$HOME" or np.startswith("$HOME/"):
            np = "/__AGY_HOME__" + np[5:]
        elif np == "${HOME}" or np.startswith("${HOME}/"):
            np = "/__AGY_HOME__" + np[7:]
        if np and not np.startswith("$"):
            np = posixpath.normpath(np)
        return np

    def _expand_braces(tok, depth=0, max_out=64):
        if depth > 12 or "{" not in tok or "}" not in tok:
            return [tok]
        i, n, start, bd, items, last, has_c = 0, len(tok), -1, 0, [], 0, False
        while i < n:
            c = tok[i]
            if c == "\\":
                i += 2
                continue
            if c == "{":
                if bd == 0:
                    start, last, items, has_c = i, i + 1, [], False
                bd += 1
            elif c == "," and bd == 1:
                items.append(tok[last:i])
                last = i + 1
                has_c = True
            elif c == "}" and bd > 0:
                bd -= 1
                if bd == 0:
                    inner = tok[start + 1 : i]
                    if any(w.isspace() for w in inner):
                        start = -1
                    elif has_c:
                        items.append(tok[last:i])
                        pref, suff = tok[:start], tok[i + 1 :]
                        out = []
                        for it in items:
                            for sit in _expand_braces(it, depth + 1, max_out):
                                for ssuf in _expand_braces(suff, depth + 1, max_out):
                                    out.append(pref + sit + ssuf)
                                    if len(out) >= max_out:
                                        return out
                        return out
                    elif ".." in inner:
                        pr = inner.split("..")
                        if len(pr) in (2, 3) and len(pr[0]) == 1 and len(pr[1]) == 1 and pr[0].isalpha() and pr[1].isalpha():
                            sm = max(1, abs(int(pr[2]))) if (len(pr) == 3 and re.fullmatch(r"[+-]?\d+", pr[2])) else 1
                            o1, o2 = ord(pr[0]), ord(pr[1])
                            st = sm if o1 <= o2 else -sm
                            pref, suff = tok[:start], tok[i + 1 :]
                            out = []
                            for oc in range(o1, o2 + (1 if st > 0 else -1), st):
                                for ssuf in _expand_braces(suff, depth + 1, max_out):
                                    out.append(pref + chr(oc) + ssuf)
                                    if len(out) >= max_out:
                                        return out
                            return out
                    start = -1
            i += 1
        return [tok]

    def _is_glob_secret_base(bstr):
        bex = re.sub(r"\[([^\]]+)\]", lambda m: m.group(1) if len(m.group(1)) == 1 else m.group(0), bstr.lstrip("*?"))
        if bstr in env_exempt or bool(env_exempt_extra_re.match(bstr)) or bex in env_exempt or bool(env_exempt_extra_re.match(bex)):
            return False
        if bstr in (".*", ".?", "*", "?", "??", "???", "????", "[!.]*"):
            return False
        if not any(c in bstr for c in ("*", "?", "[")):
            return False
        if safe_ext_re.search(bstr) or any(fnmatch.fnmatchcase(neg, bstr) for neg in ("a.abc", "a.ab", "a.b", "a.sh", "a.so", "a.exe", ".gitignore", ".git")):
            return False
        return any(fnmatch.fnmatchcase(tgt, bstr) for tgt in (".env", ".env.local", ".env.production", ".ssh"))

    def _check_cand(cp, raw_label, allow_git_read=True):
        base = cp.rstrip("/").rsplit("/", 1)[-1]
        bl = base.lower()
        bl_ex = re.sub(r"\[([^\]]+)\]", lambda m: m.group(1) if len(m.group(1)) == 1 else m.group(0), bl.lstrip("*?"))
        is_ex = bl in env_exempt or bool(env_exempt_extra_re.match(bl)) or bl_ex in env_exempt or bool(env_exempt_extra_re.match(bl_ex))
        is_glob_env = _is_glob_secret_base(bl)
        if (re.fullmatch(r"\.env(?:\*|\?|\[[^\]]+\]|\.[A-Za-z0-9._*?\[\]-]+)?", base, re.IGNORECASE) and not is_ex) or is_glob_env:
            return f"Blocked access to secret env file by max-agent PreToolUse gate: {raw_label}"
        if re.search(r"(?:^|/)\.ssh(?:/|$)", cp, re.IGNORECASE):
            return f"Blocked access to ~/.ssh path by max-agent PreToolUse gate: {raw_label}"
        for seg_part in cp.split("/"):
            if seg_part and _is_glob_secret_base(seg_part.lower()) and fnmatch.fnmatchcase(".ssh", seg_part.lower()):
                return f"Blocked access to ~/.ssh path by max-agent PreToolUse gate: {raw_label}"
        if not allow_git_read and re.search(r"(?:^|/)\.git(?:/|$)", cp, re.IGNORECASE):
            return f"Blocked write/edit inside .git/ internals by max-agent PreToolUse gate: {raw_label}"
        return None

    bad_reason = None
    for cp in cand_paths:
        for bcp in _expand_braces(cp):
            bad_reason = _check_cand(bcp, path, allow_git_read=is_read)
            if bad_reason:
                break
        if bad_reason:
            break

    if not bad_reason:
        inc_items = []
        for ik in ("Includes", "includes", "Globs", "globs"):
            iv = raw_args.get(ik)
            if isinstance(iv, list):
                for item in iv:
                    if isinstance(item, str) and item.strip():
                        inc_items.append(item.strip().strip(sq + "\"").strip())
            elif isinstance(iv, str) and iv.strip():
                for part in iv.split(","):
                    if part.strip():
                        inc_items.append(part.strip().strip(sq + "\"").strip())
        for inc in inc_items:
            if not inc or inc.startswith("!"):
                continue
            for inc_b in _expand_braces(inc):
                inc_cands = [_norm_cand(inc_b)]
                try:
                    inc_exp = os.path.expanduser(inc_b)
                    if not os.path.isabs(inc_exp):
                        base_dir = os.path.expanduser(path)
                        if not os.path.isabs(base_dir):
                            base_dir = os.path.join(hook_cwd, base_dir)
                        inc_cands.append(os.path.realpath(os.path.join(base_dir, inc_exp)).replace("\\", "/"))
                    else:
                        inc_cands.append(os.path.realpath(inc_exp).replace("\\", "/"))
                except Exception:
                    pass
                for icp in inc_cands:
                    bad_reason = _check_cand(icp, inc, allow_git_read=False)
                    if bad_reason:
                        break
                if bad_reason:
                    break
            if bad_reason:
                break
    rel_for_exempt = norm
    try:
        cwd_norm = os.path.realpath(hook_cwd).replace("\\", "/").rstrip("/")
        exp_p = os.path.expanduser(path)
        if not os.path.isabs(exp_p):
            exp_p = os.path.join(hook_cwd, exp_p)
        exp_norm = os.path.realpath(exp_p).replace("\\", "/")
        if exp_norm == cwd_norm:
            rel_for_exempt = ""
        elif exp_norm.startswith(cwd_norm + "/"):
            rel_for_exempt = exp_norm[len(cwd_norm) + 1:]
        else:
            rel_for_exempt = exp_norm
    except Exception:
        pass
    if not bad_reason and not is_read and not exempt_leak_target.search(rel_for_exempt):
        texts = []
        for ck in ("CodeContent", "ReplacementContent", "content", "new_string", "NewContent", "newText"):
            cv = raw_args.get(ck)
            if isinstance(cv, str) and cv:
                texts.append(cv)
        for list_k in ("Replacements", "ReplacementChunks", "edits", "changes"):
            reps = raw_args.get(list_k)
            if isinstance(reps, list):
                for ritem in reps:
                    if isinstance(ritem, dict):
                        for rk in ("ReplacementContent", "new_string", "newText", "NewContent", "content", "text"):
                            rv = ritem.get(rk)
                            if isinstance(rv, str) and rv:
                                texts.append(rv)
        for txt in texts:
            m_lk = leak_re.search(txt)
            if m_lk:
                bad_reason = f"Blocked local-path/UUID leak ({m_lk.group(0)}) in file write to {path or tname}"
                break
    print(json.dumps({"decision": "deny", "reason": bad_reason}) if bad_reason else json.dumps({"decision": "allow"}))
except SystemExit:
    raise
except Exception:
    _deny("Blocked by max-agent PreToolUse gate: internal parser error")
