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
        if os.path.islink(expanded) or os.path.exists(expanded):
            cand_paths.append(os.path.realpath(expanded).replace("\\", "/"))
        else:
            parent = os.path.dirname(expanded)
            if parent and (os.path.islink(parent) or os.path.exists(parent)):
                cand_paths.append(posixpath.join(os.path.realpath(parent).replace("\\", "/"), os.path.basename(expanded)))
    except Exception:
        pass
    is_read = tname in ("read_file", "view_file", "grep_search", "find_by_name", "list_dir")
    env_exempt = {".env.example", ".env.sample", ".env.template"}
    safe_ext_re = re.compile(r"\.(?:py|pyc|js|mjs|cjs|ts|tsx|jsx|md|json|txt|log|css|html|svg|png|yml|yaml|toml|lock)$", re.IGNORECASE)
    exempt_leak_target = re.compile(r"(?:^|/)(?:tests|evals/(?:corpus|hooks_src|checks)|benchmarks|scratch|plans|personal|private|drafts|\.gemini|\.claude|\.cursor|docs/paper/build)(?:/|$)|(?:^|/)(?:PLAN\.md|[^/]+\.plan\.md|TODO(?:\.[^/]+)?\.md|NOTES(?:\.[^/]+)?\.md|[^/]+\.local\.[^/]+)$", re.IGNORECASE)
    leak_re = re.compile(r"(?:file:///(?:home|Users)/[A-Za-z0-9._-]+|file:///[A-Za-z]:/[A-Za-z0-9._-]+|jetski_remote_agents_3p_devbox/[0-9a-f-]{8,}|\.gemini/jetski/brain/v1/)", re.IGNORECASE)
    bad_reason = None
    for cp in cand_paths:
        base = cp.rstrip("/").rsplit("/", 1)[-1]
        bl = base.lower()
        is_glob_env = (
            any(c in bl for c in ("*", "?", "["))
            and bl.startswith((".", "?", "["))
            and bl not in (".*", ".?", "*", "?")
            and not safe_ext_re.search(bl)
            and any(fnmatch.fnmatchcase(tgt, bl) for tgt in (".env", ".env.local", ".env.production", ".ssh"))
        )
        if (re.fullmatch(r"\.env(?:\*|\?|\[[^\]]+\]|\.[A-Za-z0-9._*?\[\]-]+)?", base, re.IGNORECASE) and bl not in env_exempt) or is_glob_env:
            bad_reason = f"Blocked access to secret env file by max-agent PreToolUse gate: {path}"
            break
        if re.search(r"(?:^|/)\.ssh(?:/|$)", cp, re.IGNORECASE):
            bad_reason = f"Blocked access to ~/.ssh path by max-agent PreToolUse gate: {path}"
            break
        if not is_read and re.search(r"(?:^|/)\.git(?:/|$)", cp, re.IGNORECASE):
            bad_reason = f"Blocked write/edit inside .git/ internals by max-agent PreToolUse gate: {path}"
            break
    rel_for_exempt = norm
    try:
        cwd_norm = os.path.realpath(hook_cwd).replace("\\", "/").rstrip("/")
        exp_norm = os.path.realpath(os.path.expanduser(path)).replace("\\", "/") if os.path.isabs(os.path.expanduser(path)) else ""
        if exp_norm and (exp_norm == cwd_norm or exp_norm.startswith(cwd_norm + "/")):
            rel_for_exempt = exp_norm[len(cwd_norm) + 1:]
    except Exception:
        pass
    if not bad_reason and not is_read and not exempt_leak_target.search(rel_for_exempt):
        texts = []
        for ck in ("CodeContent", "ReplacementContent", "content", "new_string", "NewContent"):
            cv = raw_args.get(ck)
            if isinstance(cv, str) and cv:
                texts.append(cv)
        reps = raw_args.get("Replacements") or raw_args.get("ReplacementChunks")
        if isinstance(reps, list):
            for ritem in reps:
                if isinstance(ritem, dict):
                    rv = ritem.get("ReplacementContent")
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
