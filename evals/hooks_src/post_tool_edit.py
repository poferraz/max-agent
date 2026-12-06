# Compiled inline into PostToolUse by evals/checks/hooks_sync.py.
# Constraint: NO raw ASCII single quotes (chr(39)) in executable lines.
import json, os, posixpath, re, sys

try:
    for kv in ("MAX_AGENT_DISABLE_HOOK", "BURNRATE_DISABLE_HOOK"):
        if str(os.environ.get(kv, "")).strip().lower() in ("1", "true", "yes", "on"):
            print("{}")
            sys.exit(0)
    raw_in = sys.stdin.read()
    if not raw_in.strip():
        print("{}")
        sys.exit(0)
    d = json.loads(raw_in)
    if not isinstance(d, dict):
        print("{}")
        sys.exit(0)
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
        print("{}")
        sys.exit(0)
    sq = chr(39)
    path = ""
    for k in ("TargetFile", "target_file", "AbsolutePath", "absolute_path", "FilePath", "file_path", "Path", "path", "file"):
        v = raw_args.get(k)
        if isinstance(v, str) and v.strip():
            path = v.strip().strip(sq + "\"").strip()
            break
    if not path:
        print("{}")
        sys.exit(0)
    hook_cwd = d.get("cwd") if isinstance(d.get("cwd"), str) and d.get("cwd").strip() else os.getcwd()
    norm = posixpath.normpath(path.replace("\\", "/"))
    base = norm.rsplit("/", 1)[-1]
    bl = base.lower()
    rel = norm
    try:
        exp = os.path.expanduser(path)
        if os.path.isabs(exp):
            cwd_r = os.path.realpath(hook_cwd).replace("\\", "/").rstrip("/")
            exp_r = os.path.realpath(exp).replace("\\", "/")
            if exp_r == cwd_r or exp_r.startswith(cwd_r + "/"):
                rel = exp_r[len(cwd_r) + 1:]
    except Exception:
        pass
    rel_l = rel.lstrip("./").lower()
    is_prefix = False
    if bl in ("agents.md", "gemini.md", "claude.md"):
        if "/" not in rel_l or re.search(r"(?:^|/)\.gemini/(?:config/)?(?:agents|gemini|claude)\.md$", norm.lower()):
            is_prefix = True
    elif bl.endswith(".md") and re.search(r"(?:^|/)(?:\.agents/rules|\.gemini/config/rules|rules)/[^/]+\.md$", rel_l):
        cand = os.path.expanduser(path)
        if not os.path.isabs(cand):
            cand = os.path.join(hook_cwd, cand)
        if os.path.isfile(cand):
            try:
                head = open(cand, encoding="utf-8", errors="ignore").read(1024)
                m_fm = re.match(r"^---\r?\n(.*?)\r?\n---", head, re.DOTALL)
                if m_fm and re.search(r"^\s*trigger\s*:\s*[" + sq + r"\"]?always_on[" + sq + r"\"]?\s*(?:#.*)?$", m_fm.group(1), re.MULTILINE | re.IGNORECASE):
                    is_prefix = True
            except Exception:
                pass
    if is_prefix:
        msg = (
            f"[max-agent PostToolUse] Mid-session edit to always-on prefix file ({base}): "
            "downstream turns will cold-prefill unless you run warm `/compact <next-step>` now "
            "(silence via MAX_AGENT_DISABLE_HOOK=1)."
        )
        print(json.dumps({"injectSteps": [{"ephemeralMessage": msg}]}))
    else:
        print("{}")
except SystemExit:
    raise
except Exception:
    print("{}")
