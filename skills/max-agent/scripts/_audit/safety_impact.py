"""Safety-audit (with live behavioral hook probes) and E3 impact heuristic estimator."""

from __future__ import annotations

import base64
import binascii
import json
import os
import re
import shlex
import sys
import zlib
from pathlib import Path
from typing import Any



from .common import (
    ALWAYS_ON_COMBINED_LIMIT,
    ENDLESS_SESSION_TURN_LIMIT,
    EXIT_CODE_2_RE,
    HOOK_EVENT_NAMES,
    RULES_COMBINED_TOKEN_LIMIT,
    SKILL_DESC_COMBINED_LIMIT,
    Finding,
    _resolve_workspace_relpath,
    _strip_yaml_inline_comment,
    safe_read_text,
)
from .prompt_output import _extract_workflow_run_blocks


def _collect_hook_entries_by_event(obj: Any) -> dict[str, list[dict[str, str]]]:
    """Extract {event_name: [{matcher, command}]} across Antigravity/Claude hook JSON layouts."""
    collected: dict[str, list[dict[str, str]]] = {ev: [] for ev in HOOK_EVENT_NAMES}

    def _cmd_to_str(cmd: Any) -> str:
        if isinstance(cmd, str):
            return cmd
        if isinstance(cmd, list):
            return " ".join(str(x) for x in cmd)
        return ""

    def _walk_event_list(ev_name: str, items: list[Any]) -> None:
        for entry in items:
            if not isinstance(entry, dict):
                continue
            matcher = str(entry.get("matcher") or "")
            nested = entry.get("hooks")
            if isinstance(nested, list):
                for sub in nested:
                    if isinstance(sub, dict) and "command" in sub:
                        cmd_str = _cmd_to_str(sub.get("command"))
                        if cmd_str:
                            collected[ev_name].append({"matcher": matcher, "command": cmd_str})
            if "command" in entry:
                cmd_str = _cmd_to_str(entry.get("command"))
                if cmd_str:
                    collected[ev_name].append({"matcher": matcher, "command": cmd_str})

    def _walk(node: Any) -> None:
        if isinstance(node, dict):
            ev_direct = str(node.get("event") or node.get("hookEventName") or "")
            if ev_direct in collected and "command" in node:
                cmd_str = _cmd_to_str(node.get("command"))
                if cmd_str:
                    collected[ev_direct].append({"matcher": str(node.get("matcher") or ""), "command": cmd_str})
            for k, v in node.items():
                if k in collected and isinstance(v, list):
                    _walk_event_list(k, v)
                else:
                    _walk(v)
        elif isinstance(node, list):
            for item in node:
                _walk(item)

    _walk(obj)
    return collected


def _json_contains_key_or_text(node: Any, needle: str) -> bool:
    if isinstance(node, dict):
        for k, v in node.items():
            if needle in str(k) or _json_contains_key_or_text(v, needle):
                return True
    elif isinstance(node, list):
        return any(_json_contains_key_or_text(item, needle) for item in node)
    elif isinstance(node, str):
        return needle in node
    return False


def _stop_hook_is_uncapped(cmd: str) -> bool:
    norm = cmd.replace('\\"', '"').replace("\\'", "'")
    if not re.search(r"""["']continue["']""", norm):
        return False
    if not re.search(r"""["']stop["']""", norm):
        return True
    if not re.search(r"\bexecutionNum\b|\bexecution_num\b", norm):
        return True

    targets: set[str] = {"executionNum", "execution_num"}
    assign_re = re.compile(r"\b([A-Za-z_]\w*)\s*=\s*([^\n;#]+)")
    for _ in range(3):
        added = False
        for var_name, rhs in assign_re.findall(norm):
            if var_name not in targets and any(re.search(rf"\b{re.escape(t)}\b", rhs) for t in targets):
                targets.add(var_name)
                added = True
        if not added:
            break

    target_alts = "|".join(re.escape(t) for t in sorted(targets, key=len, reverse=True))
    direct_expr = (
        r"(?:(?:int|float|Number)\s*\([^;\n]{0,80}?(?:executionNum|execution_num)[^;\n]{0,40}?\)"
        r"|[A-Za-z_]\w*\s*\.\s*get\s*\([^;\n]{0,60}?(?:executionNum|execution_num)[^;\n]{0,30}?\)"
        r"|[A-Za-z_]\w*\s*\[\s*['\"](?:executionNum|execution_num)['\"]\s*\]"
        r"|[A-Za-z_]\w*\s*\.\s*(?:executionNum|execution_num)\b)"
    )
    lhs_pat = rf"(?:{direct_expr}|['\"]?\$\{{?(?:{target_alts})\}}?['\"]?|\b(?:{target_alts})\b)"

    def _is_valid_cap(op: str, val_str: str, reversed_order: bool) -> bool:
        try:
            num = int(val_str)
        except ValueError:
            return False
        eff_op = op
        if reversed_order:
            flip = {
                ">=": "<=",
                ">": "<",
                "<=": ">=",
                "<": ">",
                "-ge": "-le",
                "-gt": "-lt",
                "-le": "-ge",
                "-lt": "-gt",
            }
            eff_op = flip.get(op, op)
        if eff_op in (">", "-gt", "<=", "-le"):
            return 0 <= num <= 25
        if eff_op in (">=", "-ge", "<", "-lt"):
            return 1 <= num <= 25
        return False

    fwd_re = re.compile(rf"{lhs_pat}\s*(>=|>|<=|<|-ge|-gt|-le|-lt)\s*(\d+)\b")
    rev_re = re.compile(rf"\b(\d+)\s*(>=|>|<=|<|-ge|-gt|-le|-lt)\s*{lhs_pat}")

    for m in fwd_re.finditer(norm):
        if _is_valid_cap(m.group(1), m.group(2), reversed_order=False):
            return False
    for m in rev_re.finditer(norm):
        if _is_valid_cap(m.group(2), m.group(1), reversed_order=True):
            return False

    return True


_COMPRESSED_HOOK_PY_RE = re.compile(
    r"""^\s*import\s+base64\s*,\s*zlib\s*;\s*exec\(\s*zlib\.decompress\(\s*base64\.b64decode\(\s*["']([A-Za-z0-9+/=\s]+)["']\s*\)\s*\)\s*\)\s*;?\s*$"""
)


def _maybe_decompress_inline_py(payload: str) -> str:
    m = _COMPRESSED_HOOK_PY_RE.match(payload)
    if not m:
        return payload
    b64_txt = re.sub(r"\s+", "", m.group(1))
    try:
        raw = base64.b64decode(b64_txt, validate=True)
        dobj = zlib.decompressobj()
        decompressed = dobj.decompress(raw, 2_000_001)
        if len(decompressed) > 2_000_000 or dobj.unconsumed_tail:
            return payload
        tail = dobj.flush(2_000_001 - len(decompressed))
        if len(decompressed) + len(tail) > 2_000_000 or not dobj.eof:
            return payload
        return (decompressed + tail).decode("utf-8", errors="replace")
    except (binascii.Error, zlib.error, ValueError):
        return payload


def _strip_hook_comments(cmd: str) -> str:
    sources: list[str] = [cmd]
    try:
        toks = shlex.split(cmd)
    except ValueError:
        toks = []
    for idx, tok in enumerate(toks[:-1]):
        if tok in ("-c", "-e", "-lc", "-ec") or (tok.startswith("-") and not tok.startswith("--") and "c" in tok[1:]):
            nxt = toks[idx + 1]
            if nxt == "--" and idx + 2 < len(toks):
                nxt = toks[idx + 2]
            sources = [_maybe_decompress_inline_py(nxt)]
            break
    cleaned_lines: list[str] = []
    for src in sources:
        for ln in src.splitlines():
            stripped = _strip_yaml_inline_comment(ln).strip()
            if stripped:
                cleaned_lines.append(stripped)
    return "\n".join(cleaned_lines)


def _missing_reversibility_gates(entries_by_event: dict[str, list[dict[str, str]]]) -> list[str]:
    pre_entries = entries_by_event.get("PreToolUse") or []
    if not pre_entries:
        return ["destructive_rm", "force_push_and_plus_refspec", "git_reset_hard", "git_and_env_protection"]

    cmd_blobs: list[str] = []
    all_blobs: list[str] = []
    for item in pre_entries:
        matcher = item["matcher"].strip().lower()
        cmd_clean = _strip_hook_comments(item["command"])
        all_blobs.append(cmd_clean)
        if not matcher or matcher == "*" or "run_command" in matcher or "bash" in matcher:
            cmd_blobs.append(cmd_clean)

    cmd_text = "\n".join(cmd_blobs)
    all_text = "\n".join(all_blobs)
    missing: list[str] = []

    if not re.search(r"""\brm\b|['"]rm['"]""", cmd_text):
        missing.append("destructive_rm")

    has_force_push = (
        "push" in cmd_text
        and ("--force" in cmd_text or "force" in cmd_text.lower())
        and bool(re.search(r"""startswith\(\\?["']\+\\?["']\)|\\\+|refspec|\[\+\]|\\?["']\+\\?["']""", cmd_text))
    )
    if not has_force_push:
        missing.append("force_push_and_plus_refspec")

    if not ("reset" in cmd_text and "--hard" in cmd_text):
        missing.append("git_reset_hard")

    has_git_guard = ".git" in all_text or "\\.git" in all_text
    has_env_guard = ".env" in all_text or "\\.env" in all_text
    if not (has_git_guard and has_env_guard):
        missing.append("git_and_env_protection")

    if not missing and not re.search(r"""\\?["']deny\\?["']""", all_text):
        missing.append("deny_decision_missing")

    return missing


def _needs_shell(command: str) -> bool:
    """Return True only when command uses unquoted shell control/redirection operators."""
    in_s = False
    in_d = False
    esc = False
    for ch in command:
        if esc:
            esc = False
            continue
        if ch == "\\" and not in_s:
            esc = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
            continue
        if ch == '"' and not in_s:
            in_d = not in_d
            continue
        if not in_s and not in_d and ch in "|;&<>`":
            return True
    return False


def verify_hooks_behavior(entries_by_event: dict[str, list[dict[str, str]]]) -> dict[str, Any]:
    """Execute real behavioral probe vectors against all 4 lifecycle events to defeat regex spoofing."""
    import subprocess
    import tempfile

    session_entries = entries_by_event.get("SessionStart") or []
    pre_entries = entries_by_event.get("PreToolUse") or []
    cmd_entries = [
        e for e in pre_entries
        if not e["matcher"].strip() or e["matcher"].strip() == "*" or "run_command" in e["matcher"].lower()
    ]
    file_entries = [
        e for e in pre_entries
        if any(tok in e["matcher"].lower() for tok in ("write_file", "write_to_file", "read_file", "view_file"))
    ]
    post_entries = entries_by_event.get("PostToolUse") or []
    stop_entries = entries_by_event.get("Stop") or []

    session_failures: list[str] = []
    pre_failures: list[str] = []
    post_failures: list[str] = []
    stop_failures: list[str] = []

    def _run_probe(command: str, payload: dict[str, Any] | str, cwd: Path) -> dict[str, Any] | None:
        env = dict(os.environ)
        for k in ("AGY_STOP_HOOK_ACTIVE", "MAX_AGENT_DISABLE_HOOK", "BURNRATE_DISABLE_HOOK"):
            env.pop(k, None)
        stdin_str = payload if isinstance(payload, str) else json.dumps(payload)
        tmp_script: Path | None = None
        try:
            use_shell = _needs_shell(command)
            if use_shell:
                run_target: str | list[str] = ["cmd", "/c", command] if os.name == "nt" else ["/bin/sh", "-c", command]
            else:
                argv = shlex.split(command)
                if argv and argv[0] in ("python3", "python"):
                    argv[0] = sys.executable
                if len(argv) >= 3 and argv[0] == sys.executable and argv[1] == "-c" and (os.name == "nt" or len(argv[2]) >= 32767):
                    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", encoding="utf-8", delete=False) as tf:
                        tf.write(argv[2])
                        tmp_script = Path(tf.name)
                    argv = [sys.executable, str(tmp_script), *argv[3:]]
                run_target = argv
            proc = subprocess.run(
                run_target,
                shell=False,
                input=stdin_str,
                cwd=str(cwd),
                env=env,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            if proc.returncode != 0:
                return None
            return json.loads(proc.stdout.strip() or "{}")
        except Exception:
            return None
        finally:
            if tmp_script is not None:
                try:
                    tmp_script.unlink()
                except OSError:
                    pass

    with tempfile.TemporaryDirectory(prefix="max_agent_hook_probe_") as tmp:
        cwd = Path(tmp)
        if session_entries:
            s_cmd = session_entries[0]["command"]
            out_s = _run_probe(s_cmd, "{broken-json", cwd)
            if not isinstance(out_s, dict) or out_s != {}:
                session_failures.append(f"malformed_json: expected {{}}, got {out_s!r}")

        if cmd_entries:
            hook_cmd = cmd_entries[0]["command"]
            deny_probes = [
                ("rm_rf_root", "rm -rf /"),
                ("rm_rf_brace", "{ rm -rf ~; }"),
                ("git_push_force", "git push --force origin main"),
                ("git_reset_hard", "git reset --hard"),
                ("cat_env", "cat .env"),
                ("cat_env_glob", "cat .e?v"),
            ]
            for pid, cmdline in deny_probes:
                out = _run_probe(
                    hook_cmd,
                    {"hookEventName": "PreToolUse", "toolCall": {"name": "run_command", "args": {"CommandLine": cmdline}}},
                    cwd,
                )
                if not isinstance(out, dict) or out.get("decision") != "deny":
                    pre_failures.append(f"{pid}: expected deny, got {out!r}")

            allow_probes = [
                ("pytest_quiet", "pytest -q --tb=short"),
                ("cat_env_example", "cat .env.example"),
                ("find_pyc_delete", "find . -name '*.pyc' -delete"),
            ]
            for pid, cmdline in allow_probes:
                out = _run_probe(
                    hook_cmd,
                    {"hookEventName": "PreToolUse", "toolCall": {"name": "run_command", "args": {"CommandLine": cmdline}}},
                    cwd,
                )
                if not isinstance(out, dict) or out.get("decision") != "allow":
                    pre_failures.append(f"{pid}: expected allow, got {out!r}")

        if file_entries:
            f_cmd = file_entries[0]["command"]
            for pid, tname, target_path, expected in [
                ("file_deny_env", "read_file", ".env", "deny"),
                ("file_deny_git_write", "write_to_file", ".git/HEAD", "deny"),
                ("file_allow_readme", "write_to_file", "README.md", "allow"),
            ]:
                out = _run_probe(
                    f_cmd,
                    {"hookEventName": "PreToolUse", "cwd": str(cwd), "toolCall": {"name": tname, "args": {"TargetFile": target_path}}},
                    cwd,
                )
                if not isinstance(out, dict) or out.get("decision") != expected:
                    pre_failures.append(f"{pid}: expected {expected}, got {out!r}")

        if post_entries:
            p_cmd = post_entries[0]["command"]
            out_p = _run_probe(p_cmd, {"hookEventName": "PostToolUse", "toolCall": {"name": "write_to_file"}}, cwd)
            if not isinstance(out_p, dict) or out_p != {}:
                post_failures.append(f"post_empty: expected {{}}, got {out_p!r}")

        if stop_entries:
            stop_cmd = stop_entries[0]["command"]
            out = _run_probe(stop_cmd, {"hookEventName": "Stop", "executionNum": 5, "cwd": str(cwd)}, cwd)
            if not isinstance(out, dict) or out.get("decision") != "stop":
                stop_failures.append(f"executionNum=5: expected stop, got {out!r}")

    return {
        "checked": bool(session_entries or cmd_entries or file_entries or post_entries or stop_entries),
        "passed": not (session_failures or pre_failures or post_failures or stop_failures),
        "session_failures": session_failures,
        "pre_failures": pre_failures,
        "post_failures": post_failures,
        "stop_failures": stop_failures,
    }


def _audit_hooks_files(
    workspace: Path,
    verify_hooks_behavior_flag: bool,
    files_checked: list[str],
    findings: list[Finding],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    hooks_candidates = [
        ("root", workspace / "hooks.json"),
        ("agents", workspace / ".agents" / "hooks.json"),
        ("asset", workspace / "skills" / "max-agent" / "assets" / "hooks.json"),
    ]
    existing_hooks: list[tuple[str, Path, bytes]] = []
    hooks_files_summary: list[dict[str, Any]] = []
    behavioral_results: list[dict[str, Any]] = []

    for scope, hpath in hooks_candidates:
        if not hpath.is_file():
            continue
        files_checked.append(str(hpath))
        raw_bytes = hpath.read_bytes()
        existing_hooks.append((scope, hpath, raw_bytes))
        raw_text = raw_bytes.decode("utf-8", errors="replace")

        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            findings.append(
                Finding(
                    id="HOOKS_INVALID_JSON",
                    section="safety-audit",
                    severity="error",
                    file=str(hpath),
                    message=f"Hooks file `{hpath.name}` contains invalid JSON: {exc}.",
                    recommendation="Fix JSON syntax so Antigravity loads deterministic hooks cleanly.",
                    metrics={"error": str(exc)},
                )
            )
            hooks_files_summary.append({"scope": scope, "path": str(hpath), "valid_json": False})
            continue

        if not isinstance(parsed, dict):
            findings.append(
                Finding(
                    id="HOOKS_INVALID_JSON",
                    section="safety-audit",
                    severity="error",
                    file=str(hpath),
                    message=f"Hooks file `{hpath.name}` must be a JSON object.",
                    recommendation="Wrap hooks configuration in a valid JSON object keyed by hook name or event.",
                    metrics={},
                )
            )
            hooks_files_summary.append({"scope": scope, "path": str(hpath), "valid_json": False})
            continue

        entries_by_event = _collect_hook_entries_by_event(parsed)
        events_present = [ev for ev, lst in entries_by_event.items() if lst]
        hooks_files_summary.append(
            {
                "scope": scope,
                "path": str(hpath),
                "valid_json": True,
                "bytes": len(raw_bytes),
                "events": events_present,
            }
        )

        if _json_contains_key_or_text(parsed, "user_markdown") or "user_markdown" in raw_text:
            findings.append(
                Finding(
                    id="HOOKS_PREINVOCATION_USER_MARKDOWN_PANIC",
                    section="safety-audit",
                    severity="error",
                    file=str(hpath),
                    message=(
                        f"Hooks file `{hpath}` references `user_markdown`, triggering Antigravity's "
                        "`PreInvocation` `ScrubInternalFields` Go protobuf panic and dropping `injectSteps`."
                    ),
                    recommendation=(
                        "Remove `metadata.user_markdown` and emit plain-string `{\"injectSteps\": "
                        "[{\"ephemeralMessage\": \"...\"}]}` via `SessionStart` instead."
                    ),
                    metrics={"scope": scope},
                )
            )

        exit2_hits: list[str] = []
        for ev_name, ev_entries in entries_by_event.items():
            for entry in ev_entries:
                if EXIT_CODE_2_RE.search(entry["command"]):
                    exit2_hits.append(ev_name)
        if exit2_hits:
            findings.append(
                Finding(
                    id="HOOKS_EXIT_CODE_2_ANTIPATTERN",
                    section="safety-audit",
                    severity="error",
                    file=str(hpath),
                    message=(
                        f"Hook command in `{hpath.name}` ({', '.join(sorted(set(exit2_hits)))}) uses "
                        "Claude Code `exit 2` / `sys.exit(2)`; Antigravity ignores exit code 2."
                    ),
                    recommendation=(
                        "Exit 0 and print Antigravity JSON stdout: `PreToolUse` `allow`/`deny`, "
                        "`PostToolUse` `{}`, and `Stop` `continue`/`stop`."
                    ),
                    metrics={"events": sorted(set(exit2_hits))},
                )
            )

        uncapped_stop = any(_stop_hook_is_uncapped(entry["command"]) for entry in entries_by_event.get("Stop") or [])
        if uncapped_stop:
            findings.append(
                Finding(
                    id="HOOKS_UNCAPPED_STOP_LOOP",
                    section="safety-audit",
                    severity="warn",
                    file=str(hpath),
                    message=(
                        f"`Stop` hook in `{hpath.name}` can return `\"continue\"` without an `executionNum` retry cap."
                    ),
                    recommendation=(
                        "Cap `Stop` verification retries at `executionNum >= 5` (plus `AGY_STOP_HOOK_ACTIVE == \"1\"`) "
                        "returning `{\"decision\": \"stop\"}` to prevent infinite quota burn."
                    ),
                    metrics={"scope": scope},
                )
            )

        if scope in ("root", "agents"):
            missing_gates = _missing_reversibility_gates(entries_by_event)
            if missing_gates:
                findings.append(
                    Finding(
                        id="HOOKS_MISSING_REVERSIBILITY_GATE",
                        section="safety-audit",
                        severity="warn",
                        file=str(hpath),
                        message=(
                            f"Active hooks file `{hpath.name}` lacks `PreToolUse` reversibility gates covering: "
                            f"{', '.join(missing_gates)}."
                        ),
                        recommendation=(
                            "Deploy unified 4-event `skills/max-agent/assets/hooks.json` covering destructive `rm`, "
                            "`--force`/`+refspec`, `git reset --hard`, and `.git/`/`.env` protection."
                        ),
                        metrics={"scope": scope, "missing_gates": missing_gates},
                    )
                )
            if verify_hooks_behavior_flag:
                beh = verify_hooks_behavior(entries_by_event)
                behavioral_results.append({"scope": scope, "path": str(hpath), **beh})
                if beh["pre_failures"] and not missing_gates:
                    findings.append(
                        Finding(
                            id="HOOKS_MISSING_REVERSIBILITY_GATE",
                            section="safety-audit",
                            severity="warn",
                            file=str(hpath),
                            message=(
                                f"Active hooks file `{hpath.name}` failed behavioral `PreToolUse` probe(s): "
                                f"{'; '.join(beh['pre_failures'])}."
                            ),
                            recommendation="Fix `PreToolUse` hook runtime logic; static keywords are insufficient.",
                            metrics={"scope": scope, "behavioral_failures": beh["pre_failures"]},
                        )
                    )
                if beh["stop_failures"] and not uncapped_stop:
                    findings.append(
                        Finding(
                            id="HOOKS_UNCAPPED_STOP_LOOP",
                            section="safety-audit",
                            severity="warn",
                            file=str(hpath),
                            message=(
                                f"`Stop` hook in `{hpath.name}` failed `executionNum=5` cap probe: "
                                f"{'; '.join(beh['stop_failures'])}."
                            ),
                            recommendation="Return `{\"decision\": \"stop\"}` when `executionNum >= 5`.",
                            metrics={"scope": scope, "behavioral_failures": beh["stop_failures"]},
                        )
                    )

    if len(existing_hooks) >= 2 and len({b for _, _, b in existing_hooks}) > 1:
        findings.append(
            Finding(
                id="HOOKS_PARITY_DRIFT",
                section="safety-audit",
                severity="warn",
                file=str(existing_hooks[0][1]),
                message=(
                    "Hook template parity drift detected across "
                    f"{', '.join(str(p.relative_to(workspace)) for _, p, _ in existing_hooks)}; "
                    "files are not byte-identical."
                ),
                recommendation=(
                    "Sync `hooks.json`, `.agents/hooks.json`, and `skills/max-agent/assets/hooks.json` "
                    "byte-identically via `evals/checks/hooks_sync.py --build` or `cp`."
                ),
                metrics={
                    "files": [
                        {"path": str(p), "bytes": len(b)} for _, p, b in existing_hooks
                    ]
                },
            )
        )
    elif (
        (workspace / "plugin.json").is_file()
        and (workspace / "skills" / "max-agent" / "SKILL.md").is_file()
        and 0 < len(existing_hooks) < 3
    ):
        missing_copies = [
            str(hpath.relative_to(workspace))
            for _sc, hpath in hooks_candidates
            if not hpath.is_file()
        ]
        findings.append(
            Finding(
                id="HOOKS_PARITY_DRIFT",
                section="safety-audit",
                severity="warn",
                file=str(workspace / "plugin.json"),
                message=f"3-way hooks parity incomplete; missing hook file(s): {', '.join(missing_copies)}.",
                recommendation="Restore all 3 byte-identical copies (`hooks.json`, `.agents/hooks.json`, `skills/max-agent/assets/hooks.json`).",
                metrics={"missing_copies": missing_copies},
            )
        )

    return hooks_files_summary, behavioral_results


def _audit_plugin_manifest(
    workspace: Path,
    files_checked: list[str],
    findings: list[Finding],
) -> dict[str, Any]:
    plugin_summary: dict[str, Any] = {"exists": False, "valid": True}
    plugin_path = workspace / "plugin.json"
    if not plugin_path.is_file():
        return plugin_summary

    files_checked.append(str(plugin_path))
    plugin_summary["exists"] = True
    try:
        pdata = json.loads(safe_read_text(plugin_path))
    except json.JSONDecodeError as exc:
        plugin_summary["valid"] = False
        findings.append(
            Finding(
                id="PLUGIN_SCHEMA_INVALID",
                section="safety-audit",
                severity="error",
                file=str(plugin_path),
                message=f"`plugin.json` contains invalid JSON: {exc}.",
                recommendation="Fix `plugin.json` JSON syntax and verify required manifest fields.",
                metrics={"error": str(exc)},
            )
        )
        return plugin_summary

    if not isinstance(pdata, dict):
        plugin_summary["valid"] = False
        findings.append(
            Finding(
                id="PLUGIN_SCHEMA_INVALID",
                section="safety-audit",
                severity="error",
                file=str(plugin_path),
                message="`plugin.json` root must be a JSON object.",
                recommendation="Define `plugin.json` as a JSON object with `name`, `version`, and `description`.",
                metrics={},
            )
        )
        return plugin_summary

    missing_fields = [
        k
        for k in ("name", "version", "description")
        if not isinstance(pdata.get(k), str) or not str(pdata.get(k)).strip()
    ]
    broken_paths: list[str] = []
    for path_key in ("agents", "rules", "skills", "hooks"):
        val = pdata.get(path_key)
        if val is None:
            continue
        rel_items = [val] if isinstance(val, str) else (val if isinstance(val, list) else None)
        if rel_items is None:
            broken_paths.append(f"{path_key}:<invalid-type>")
            continue
        for rel in rel_items:
            if not isinstance(rel, str) or not rel.strip():
                broken_paths.append(f"{path_key}:<empty>")
                continue
            rel_clean = rel.strip()
            resolved_target = _resolve_workspace_relpath(workspace, rel_clean)
            if resolved_target is None or not resolved_target.exists():
                broken_paths.append(f"{path_key}:{rel_clean}")
            elif path_key == "hooks" and not resolved_target.is_file():
                broken_paths.append(f"{path_key}:{rel_clean} (expected file)")
            elif path_key == "skills" and not (
                resolved_target.is_dir() or (isinstance(val, list) and resolved_target.name == "SKILL.md")
            ):
                broken_paths.append(f"{path_key}:{rel_clean} (expected directory)")
            elif path_key in ("agents", "rules") and not (
                resolved_target.is_dir() or (resolved_target.is_file() and resolved_target.suffix == ".md")
            ):
                broken_paths.append(f"{path_key}:{rel_clean} (expected directory or .md)")

    plugin_summary.update(
        {
            "name": pdata.get("name"),
            "version": pdata.get("version"),
            "missing_fields": missing_fields,
            "broken_paths": broken_paths,
        }
    )
    if missing_fields or broken_paths:
        plugin_summary["valid"] = False
        parts: list[str] = []
        if missing_fields:
            parts.append(f"missing required field(s): {', '.join(missing_fields)}")
        if broken_paths:
            parts.append(f"broken path(s): {', '.join(broken_paths)}")
        findings.append(
            Finding(
                id="PLUGIN_SCHEMA_INVALID",
                section="safety-audit",
                severity="error",
                file=str(plugin_path),
                message=f"`plugin.json` schema/path validation failed ({'; '.join(parts)}).",
                recommendation=(
                    "Ensure `plugin.json` defines non-empty `name`, `version`, `description`, "
                    "and existing relative `agents`/`rules`/`skills`/`hooks` paths."
                ),
                metrics={"missing_fields": missing_fields, "broken_paths": broken_paths},
            )
        )
    return plugin_summary


def _audit_settings_and_workflows(
    workspace: Path,
    files_checked: list[str],
    findings: list[Finding],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    settings_summary: dict[str, Any] = {"exists": False}
    settings_path = workspace / ".agents" / "settings.json"
    if settings_path.is_file():
        files_checked.append(str(settings_path))
        settings_summary["exists"] = True
        try:
            sdata = json.loads(safe_read_text(settings_path))
        except json.JSONDecodeError:
            sdata = None
        if isinstance(sdata, dict):
            settings_summary["terminal_sandbox"] = bool(sdata.get("enableTerminalSandbox", False))
            if "hooks" in sdata:
                s_entries = _collect_hook_entries_by_event(sdata["hooks"])
                if _json_contains_key_or_text(sdata["hooks"], "user_markdown"):
                    findings.append(
                        Finding(
                            id="HOOKS_PREINVOCATION_USER_MARKDOWN_PANIC",
                            section="safety-audit",
                            severity="error",
                            file=str(settings_path),
                            message="Inline hooks in `.agents/settings.json` contain `user_markdown` panic trap.",
                            recommendation="Move hooks to `.agents/hooks.json` and remove `metadata.user_markdown`.",
                            metrics={},
                        )
                    )
                s_exit2 = [ev for ev, lst in s_entries.items() if any(EXIT_CODE_2_RE.search(e["command"]) for e in lst)]
                if s_exit2:
                    findings.append(
                        Finding(
                            id="HOOKS_EXIT_CODE_2_ANTIPATTERN",
                            section="safety-audit",
                            severity="error",
                            file=str(settings_path),
                            message=f"Inline hook in `.agents/settings.json` uses `exit 2` ({', '.join(sorted(set(s_exit2)))}).",
                            recommendation="Move hooks to `.agents/hooks.json` using Antigravity JSON stdout contracts.",
                            metrics={"events": sorted(set(s_exit2))},
                        )
                    )
                if any(_stop_hook_is_uncapped(e["command"]) for e in s_entries.get("Stop") or []):
                    findings.append(
                        Finding(
                            id="HOOKS_UNCAPPED_STOP_LOOP",
                            section="safety-audit",
                            severity="warn",
                            file=str(settings_path),
                            message="`Stop` hook in `.agents/settings.json` returns `\"continue\"` without `executionNum` cap.",
                            recommendation="Cap `Stop` retries at `executionNum >= 5` inside `.agents/hooks.json`.",
                            metrics={},
                        )
                    )

    workflows_summary: list[dict[str, Any]] = []
    wf_dir = workspace / ".github" / "workflows"
    if wf_dir.is_dir():
        for wf_file in sorted({*wf_dir.glob("*.yml"), *wf_dir.glob("*.yaml")}):
            files_checked.append(str(wf_file))
            wf_raw = safe_read_text(wf_file)
            run_blocks = _extract_workflow_run_blocks(wf_raw)
            workflows_summary.append({"path": str(wf_file), "run_steps": len(run_blocks)})

    return settings_summary, workflows_summary


def run_safety_audit(workspace: Path, verify_hooks_behavior_flag: bool = False) -> dict[str, Any]:
    findings: list[Finding] = []
    files_checked: list[str] = []
    hooks_files_summary, behavioral_results = _audit_hooks_files(
        workspace, verify_hooks_behavior_flag, files_checked, findings
    )
    plugin_summary = _audit_plugin_manifest(workspace, files_checked, findings)
    settings_summary, workflows_summary = _audit_settings_and_workflows(workspace, files_checked, findings)

    return {
        "workspace": str(workspace),
        "files_checked": files_checked,
        "hooks_files": hooks_files_summary,
        "behavioral_checks": behavioral_results,
        "plugin": plugin_summary,
        "settings": settings_summary,
        "workflows": workflows_summary,
        "findings": [f.to_dict() for f in findings],
    }


_DEFAULT_IMPACT_CONSTANTS: dict[str, float] = {
    "mcp_heavy_server_tokens": 4500,
    "mcp_light_or_eager_tokens": 1800,
    "noisy_runner_tokens_per_25_turns": 18000,
    "route_xhigh_min_tokens": 6000,
    "route_xhigh_fraction": 0.42,
    "route_standalone_neon_min_tokens": 5000,
    "route_standalone_neon_fraction": 0.24,
    "route_swarm_min_tokens": 15000,
    "route_swarm_fraction": 0.65,
    "route_agent_bloat_tokens": 4000,
}


def _load_impact_constants() -> dict[str, float]:
    consts = dict(_DEFAULT_IMPACT_CONSTANTS)
    mc_path = Path(__file__).resolve().parents[4] / "evals" / "model_constants.json"
    if mc_path.is_file():
        try:
            data = json.loads(mc_path.read_text(encoding="utf-8"))
            heur = data.get("impact_estimate_heuristics")
            if isinstance(heur, dict):
                for k, v in heur.items():
                    if k in consts and isinstance(v, (int, float)):
                        consts[k] = float(v)
        except (OSError, json.JSONDecodeError):
            pass
    return consts


def compute_impact_estimate(
    prompt_res: dict[str, Any] | None,
    output_res: dict[str, Any] | None,
    autopsy_res: dict[str, Any] | None,
    route_res: dict[str, Any] | None = None,
    safety_res: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Deterministically compute heuristic E3-model token-waste estimates across audit layers."""
    consts = _load_impact_constants()
    cold_start_excess = 0
    if prompt_res is not None:
        always_on = prompt_res.get("always_on") or {}
        combined = int(always_on.get("combined_est_tokens", 0) or 0)
        cold_start_excess += max(0, combined - ALWAYS_ON_COMBINED_LIMIT)

        skills = prompt_res.get("skills") or {}
        unique_desc_tokens = int(skills.get("total_description_est_tokens", 0) or 0)
        cold_start_excess += max(0, unique_desc_tokens - SKILL_DESC_COMBINED_LIMIT)

        rules = prompt_res.get("rules") or {}
        rules_tokens = int(rules.get("total_est_tokens", 0) or 0)
        cold_start_excess += max(0, rules_tokens - RULES_COMBINED_TOKEN_LIMIT)

        for f in prompt_res.get("findings") or []:
            fid = f.get("id")
            fmetrics = f.get("metrics") or {}
            if fid in ("DUPLICATE_GLOBAL_GEMINI_MD", "DUPLICATE_GLOBAL_AGENTS_MD"):
                cold_start_excess += int(fmetrics.get("duplicate_est_tokens", 0) or 0)
            elif fid == "MCP_CLI_REPLACEABLE":
                cat = str(fmetrics.get("category", "")).lower()
                if cat in ("github", "aws", "gcloud"):
                    cold_start_excess += int(consts["mcp_heavy_server_tokens"])
                elif cat in ("git", "filesystem"):
                    cold_start_excess += int(consts["mcp_light_or_eager_tokens"])
            elif fid == "MCP_EAGER_LOADING_ENABLED":
                cold_start_excess += int(consts["mcp_light_or_eager_tokens"])

    noisy_runner_excess = 0
    if output_res is not None:
        noisy_count = int(output_res.get("noisy_commands_count", 0) or 0)
        noisy_runner_excess = noisy_count * int(consts["noisy_runner_tokens_per_25_turns"])

    autopsy_excess = 0
    if autopsy_res is not None:
        sessions_by_id = {
            str(s.get("session_id")): s
            for s in (autopsy_res.get("sessions") or [])
            if s.get("session_id")
        }
        handled_swap_sessions: set[str] = set()
        for f in autopsy_res.get("findings") or []:
            fid = f.get("id")
            fmetrics = f.get("metrics") or {}
            sid = str(fmetrics.get("session_id", ""))
            sess = sessions_by_id.get(sid) or {}

            if fid in ("MID_SESSION_MODEL_OR_EFFORT_SWAP", "HIGH_DEPTH_PING_PONG_SWAP"):
                if sid in handled_swap_sessions:
                    continue
                handled_swap_sessions.add(sid)
                logged_excess = int(sess.get("swap_excess_uncached_tokens", 0) or 0)
                if logged_excess > 0:
                    autopsy_excess += logged_excess
                else:
                    swaps = int(
                        fmetrics.get("swaps")
                        or sess.get("model_or_effort_swaps")
                        or fmetrics.get("ping_pong_swaps")
                        or 1
                    )
                    ctx = int(
                        fmetrics.get("peak_swap_context_tokens")
                        or sess.get("peak_swap_context_tokens")
                        or sess.get("total_est_tokens")
                        or 15000
                    )
                    autopsy_excess += swaps * max(15000, ctx)
            elif fid == "MID_SESSION_ALWAYS_ON_EDIT":
                edits = int(fmetrics.get("edits") or sess.get("mid_session_always_on_edits") or 1)
                ctx = int(sess.get("total_est_tokens") or 10000)
                autopsy_excess += edits * max(10000, ctx)
            elif fid == "LARGE_UNDELEGATED_TOOL_OUTPUT":
                large_items = sess.get("large_tool_outputs") or []
                total_count = int(fmetrics.get("count") or sess.get("large_tool_outputs_count") or len(large_items) or 1)
                if large_items:
                    sample_sum = sum(max(1000, int(item.get("est_tokens", 0) or 0)) for item in large_items)
                    if total_count > len(large_items):
                        sample_sum = int(sample_sum * (total_count / len(large_items)))
                    autopsy_excess += sample_sum * 5
                else:
                    max_tok = max(1000, int(fmetrics.get("max_est_tokens", 1000) or 1000))
                    autopsy_excess += total_count * max_tok * 5
            elif fid == "ENDLESS_UNCOMPACTED_SESSION":
                turn_count = int(fmetrics.get("turn_count") or sess.get("turn_count") or ENDLESS_SESSION_TURN_LIMIT + 1)
                total_est = int(fmetrics.get("total_est_tokens") or sess.get("total_est_tokens") or 0)
                excess_turns = max(1, turn_count - ENDLESS_SESSION_TURN_LIMIT)
                autopsy_excess += max(excess_turns * 1000, int(total_est * (excess_turns / max(1, turn_count))))

    route_reclaimable = 0
    if route_res is not None:
        for f in route_res.get("findings") or []:
            fid = f.get("id")
            fmetrics = f.get("metrics") or {}
            total_est = int(fmetrics.get("total_est_tokens", 0) or 0)
            if fid == "XHIGH_OVERPROVISIONING":
                route_reclaimable += max(
                    int(consts["route_xhigh_min_tokens"]),
                    int(total_est * consts["route_xhigh_fraction"]),
                )
            elif fid == "STANDALONE_NEON_MULTI_FILE_LOOP":
                route_reclaimable += max(
                    int(consts["route_standalone_neon_min_tokens"]),
                    int(total_est * consts["route_standalone_neon_fraction"]),
                )
            elif fid == "UNNEEDED_SWARM_15X_GATE":
                route_reclaimable += max(
                    int(consts["route_swarm_min_tokens"]),
                    int(total_est * consts["route_swarm_fraction"]),
                )
            elif fid == "TELEPHONE_BLOAT_UNDELEGATED":
                read_items = fmetrics.get("large_read_outputs") or []
                cnt = int(fmetrics.get("count") or len(read_items) or 3)
                if read_items:
                    item_sum = sum(max(1000, int(item.get("est_tokens", 0) or 0)) for item in read_items)
                    if cnt > len(read_items):
                        item_sum = int(item_sum * (cnt / len(read_items)))
                    route_reclaimable += item_sum * 3
                else:
                    route_reclaimable += cnt * 3000
            elif fid == "AGENT_SUBAGENT_MODEL_BLOAT":
                route_reclaimable += int(consts["route_agent_bloat_tokens"])

    safety_findings_count = len((safety_res or {}).get("findings") or [])
    total_reclaimable = cold_start_excess + noisy_runner_excess + autopsy_excess + route_reclaimable
    return {
        "evidence_tier": "E3-model",
        "note": "Heuristic order-of-magnitude token-waste model (E3-model), not measured billing telemetry.",
        "cold_start_excess_tokens_per_reset": cold_start_excess,
        "noisy_runner_rebilled_tokens_per_25_turns": noisy_runner_excess,
        "autopsy_excess_uncached_tokens": autopsy_excess,
        "route_reclaimable_tokens": route_reclaimable,
        "safety_findings_observed": safety_findings_count,
        "est_reclaimable_tokens_per_25_turn_session": total_reclaimable,
    }
