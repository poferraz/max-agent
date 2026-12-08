# Compiled inline into Stop by evals/checks/hooks_sync.py.
# Constraint: NO raw ASCII single quotes (chr(39)) in executable lines.
import json, os, pathlib, shutil, subprocess, sys, time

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
if (wd / ".git").exists() and shutil.which("git"):
    try:
        gst = subprocess.run(["git", "status", "--porcelain"], cwd=str(wd), capture_output=True, text=True, timeout=3)
        if gst.returncode == 0 and not gst.stdout.strip():
            print(json.dumps({"decision": "stop"}))
            sys.exit(0)
    except Exception:
        pass
env = {**os.environ, "AGY_STOP_HOOK_ACTIVE": "1"}
cmds = []
has_pytest = False
try:
    if (wd / "pytest.ini").is_file() or (wd / "conftest.py").is_file():
        has_pytest = True
    elif (wd / "pyproject.toml").is_file():
        pt = (wd / "pyproject.toml").read_text(encoding="utf-8", errors="ignore")
        if "[tool.pytest" in pt:
            has_pytest = True
except Exception:
    pass
try:
    if has_pytest:
        cmds.append([sys.executable, "-m", "pytest", "-q", "--tb=short"])
    elif (wd / "tests").is_dir() and list((wd / "tests").glob("test_*.py")):
        cmds.append([sys.executable, "-m", "unittest", "discover", "-s", "tests"])
    elif (wd / "package.json").is_file():
        scripts = json.loads((wd / "package.json").read_text(encoding="utf-8")).get("scripts", {})
        if isinstance(scripts, dict) and "test" in scripts and "no test specified" not in str(scripts["test"]):
            cmds.append(["npm", "test", "--silent"])
    elif (wd / "go.mod").is_file() and shutil.which("go"):
        cmds.append(["go", "test", "./..."])
    elif (wd / "Cargo.toml").is_file() and shutil.which("cargo"):
        cmds.append(["cargo", "test", "--quiet"])
except Exception:
    pass
try:
    if (wd / "_tools" / "links.py").is_file():
        cmds.append([sys.executable, "-I", "_tools/links.py"])
except Exception:
    pass
try:
    if (wd / "evals" / "checks" / "hygiene_audit.py").is_file():
        cmds.append([sys.executable, "evals/checks/hygiene_audit.py", "--workspace", ".", "--quick"])
except Exception:
    pass
if not cmds:
    print(json.dumps({"decision": "stop"}))
    sys.exit(0)
deadline = time.monotonic() + 105.0
for cmd in cmds:
    rem = deadline - time.monotonic()
    if rem <= 5.0:
        print(json.dumps({"decision": "stop"}))
        sys.exit(0)
    try:
        res = subprocess.run(cmd, cwd=str(wd), env=env, capture_output=True, text=True, timeout=rem)
    except Exception:
        print(json.dumps({"decision": "stop"}))
        sys.exit(0)
    if res.returncode != 0:
        out = (res.stdout + "\n" + res.stderr).strip()[-1200:]
        print(json.dumps({"decision": "continue", "reason": f"Verification failed (executionNum={exec_num}):\n{out}"}))
        sys.exit(0)
print(json.dumps({"decision": "stop"}))
