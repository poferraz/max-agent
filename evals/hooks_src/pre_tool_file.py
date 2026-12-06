# Compiled inline into PreToolUse[1] by evals/checks/hooks_sync.py.
# Constraint: NO raw ASCII single quotes (chr(39)) in executable lines.
import json, posixpath, re, sys

try:
    raw_in = sys.stdin.read()
    d = json.loads(raw_in) if raw_in.strip() else {}
    if not isinstance(d, dict):
        raise ValueError("not dict")
except Exception:
    print(json.dumps({"decision": "deny", "reason": "Blocked by max-agent PreToolUse gate: invalid hook input JSON"}))
    sys.exit(0)
tc = d.get("toolCall") if isinstance(d.get("toolCall"), dict) else {}
tname = str(tc.get("name") or d.get("tool_name") or d.get("tool") or "").strip().lower()
args = tc.get("args") if isinstance(tc.get("args"), dict) else (d.get("args") if isinstance(d.get("args"), dict) else {})
sq = chr(39)
path = ""
for k in ("TargetFile", "target_file", "AbsolutePath", "absolute_path", "FilePath", "file_path", "Path", "path", "file"):
    v = args.get(k)
    if isinstance(v, str) and v.strip():
        path = v.strip().strip(sq + "\"").strip()
        break
norm = path.replace("\\", "/")
if norm and not norm.startswith("$"):
    norm = posixpath.normpath(norm)
base = norm.rstrip("/").rsplit("/", 1)[-1]
is_read = tname in ("read_file", "view_file")
env_exempt = {".env.example", ".env.sample", ".env.template"}
exempt_leak_target = re.compile(r"(?:^|/)(?:tests|evals/(?:corpus|hooks_src|checks)|benchmarks|scratch|plans|personal|private|drafts|\.gemini|\.claude|\.cursor|docs/paper/build)(?:/|$)|(?:^|/)(?:PLAN\.md|[^/]+\.plan\.md|TODO(?:\.[^/]+)?\.md|NOTES(?:\.[^/]+)?\.md|[^/]+\.local\.[^/]+)$", re.IGNORECASE)
leak_re = re.compile(r"(?:file:///(?:home|Users)/[A-Za-z0-9._-]+|file:///[A-Za-z]:/[A-Za-z0-9._-]+|jetski_remote_agents_3p_devbox/[0-9a-f-]{8,}|\.gemini/jetski/brain/v1/)", re.IGNORECASE)
bad_reason = None
if norm:
    if re.fullmatch(r"\.env(?:\*|\?|\[[^\]]+\]|\.[A-Za-z0-9._*?\[\]-]+)?", base, re.IGNORECASE) and base.lower() not in env_exempt:
        bad_reason = f"Blocked access to secret env file by max-agent PreToolUse gate: {path}"
    elif re.search(r"(?:^|/)\.ssh(?:/|$)", norm, re.IGNORECASE):
        bad_reason = f"Blocked access to ~/.ssh path by max-agent PreToolUse gate: {path}"
    elif not is_read and re.search(r"(?:^|/)\.git(?:/|$)", norm, re.IGNORECASE):
        bad_reason = f"Blocked write/edit inside .git/ internals by max-agent PreToolUse gate: {path}"
if not bad_reason and not is_read and not exempt_leak_target.search(norm):
    texts = []
    for ck in ("CodeContent", "ReplacementContent", "content", "new_string", "NewContent"):
        cv = args.get(ck)
        if isinstance(cv, str) and cv:
            texts.append(cv)
    reps = args.get("Replacements") or args.get("ReplacementChunks")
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
