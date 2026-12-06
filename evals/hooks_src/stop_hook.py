# Compiled inline into Stop by evals/checks/hooks_sync.py.
# Constraint: NO raw ASCII single quotes (chr(39)) in executable lines.
import json, os, pathlib, subprocess, sys

try:
    raw_in = sys.stdin.read()
    d = json.loads(raw_in) if raw_in.strip() else {}
    if not isinstance(d, dict):
        raise ValueError("not dict")
    exec_raw = d.get("executionNum", 0)
    if exec_raw is None:
        exec_num = 0
    elif isinstance(exec_raw, bool):
        raise ValueError("bool")
    else:
        exec_num = int(exec_raw)
except Exception:
    print(json.dumps({"decision": "stop"}))
    sys.exit(0)
if exec_num < 0 or exec_num >= 5 or os.environ.get("AGY_STOP_HOOK_ACTIVE") == "1":
    print(json.dumps({"decision": "stop"}))
    sys.exit(0)
wd_raw = d.get("cwd")
if not isinstance(wd_raw, str) or not wd_raw.strip():
    wps = d.get("workspacePaths")
    wd_raw = wps[0] if isinstance(wps, list) and wps and isinstance(wps[0], str) else "."
wd = pathlib.Path(wd_raw or ".")
env = {**os.environ, "AGY_STOP_HOOK_ACTIVE": "1"}
cmds = []
try:
    if (wd / "tests").is_dir() and list((wd / "tests").glob("test_*.py")):
        cmds.append([sys.executable, "-m", "unittest", "discover", "-s", "tests"])
    elif (wd / "pytest.ini").is_file():
        cmds.append([sys.executable, "-m", "pytest", "-q", "--tb=short"])
    elif (wd / "package.json").is_file():
        scripts = json.loads((wd / "package.json").read_text(encoding="utf-8")).get("scripts", {})
        if isinstance(scripts, dict) and "test" in scripts and "no test specified" not in str(scripts["test"]):
            cmds.append(["npm", "test", "--silent"])
    if (wd / "_tools" / "links.py").is_file():
        cmds.append([sys.executable, "-I", "_tools/links.py"])
    if (wd / "evals" / "checks" / "hygiene_audit.py").is_file():
        cmds.append([sys.executable, "evals/checks/hygiene_audit.py", "--workspace", ".", "--quick"])
except Exception:
    cmds = []
if not cmds:
    print(json.dumps({"decision": "stop"}))
    sys.exit(0)
for cmd in cmds:
    try:
        res = subprocess.run(cmd, cwd=str(wd), env=env, capture_output=True, text=True, timeout=110)
    except Exception:
        print(json.dumps({"decision": "stop"}))
        sys.exit(0)
    if res.returncode != 0:
        out = (res.stdout + "\n" + res.stderr).strip()[-1200:]
        print(json.dumps({"decision": "continue", "reason": f"Verification failed (executionNum={exec_num}):\n{out}"}))
        sys.exit(0)
print(json.dumps({"decision": "stop"}))
