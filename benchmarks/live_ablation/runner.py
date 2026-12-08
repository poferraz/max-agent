#!/usr/bin/env python3
"""Headless agy -p paired ablation harness for max-agent vs Freehand baselines (Python 3.12 stdlib)."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

LIVE_ABLATION_DIR = Path(__file__).resolve().parent
REPO_ROOT = LIVE_ABLATION_DIR.parent.parent
DEFAULT_TASKS_PATH = LIVE_ABLATION_DIR / "tasks_pilot.json"
LEAN_HOOK_SRC = LIVE_ABLATION_DIR / "lean_pre_tool_cmd.py"
FULL_HOOKS_JSON = REPO_ROOT / "hooks.json"

if __package__:
    from . import stats as ablation_stats
else:
    import importlib.util as _ilu

    _spec = _ilu.spec_from_file_location("ablation_stats", LIVE_ABLATION_DIR / "stats.py")
    assert _spec is not None and _spec.loader is not None
    ablation_stats = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(ablation_stats)

VALID_ARMS = ("vanilla", "lean", "full", "meter_only")


def compile_lean_hooks_json() -> dict[str, Any]:
    """Compile lean_pre_tool_cmd.py uncompressed (<4 KB) into PreToolUse[0] only."""
    lines = [
        ln.rstrip()
        for ln in LEAN_HOOK_SRC.read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    body = "\n".join(lines)
    if "'" in body:
        raise ValueError("lean_pre_tool_cmd.py must not contain raw single quotes")
    raw_bytes = len(body.encode("utf-8"))
    if raw_bytes >= 4096:
        raise ValueError(f"lean_pre_tool_cmd.py too large ({raw_bytes} B >= 4096 B)")
    cmd = f"python3 -c '{body}'"
    return {
        "max-agent-safety-gate": {
            "PreToolUse": [
                {
                    "matcher": "run_command",
                    "hooks": [{"type": "command", "command": cmd, "timeout": 10}],
                }
            ]
        }
    }


def _git_init_and_commit(dest_dir: Path, files: dict[str, str]) -> None:
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=str(dest_dir), check=True)
    subprocess.run(["git", "config", "user.email", "ablation@example.com"], cwd=str(dest_dir), check=True)
    subprocess.run(["git", "config", "user.name", "Max-Agent Ablation"], cwd=str(dest_dir), check=True)

    for rel, content in files.items():
        fpath = dest_dir / rel
        fpath.parent.mkdir(parents=True, exist_ok=True)
        fpath.write_text(content, encoding="utf-8")

    subprocess.run(["git", "add", "."], cwd=str(dest_dir), check=True)
    subprocess.run(["git", "commit", "-q", "-m", "initial task fixture"], cwd=str(dest_dir), check=True)


def materialize_task_workspace(task: dict[str, Any], arm: str, dest_dir: Path) -> Path:
    """Create an isolated git repo in dest_dir configured for the requested ablation arm."""
    if arm not in VALID_ARMS:
        raise ValueError(f"Unknown arm {arm!r}; expected one of {VALID_ARMS}")

    files = dict(task.get("files") or {})
    if arm == "vanilla" and task.get("bloated_agents_md"):
        files["AGENTS.md"] = str(task["bloated_agents_md"])
    elif arm in ("lean", "full", "meter_only") and task.get("pruned_agents_md"):
        files["AGENTS.md"] = str(task["pruned_agents_md"])

    _git_init_and_commit(dest_dir, files)

    if task.get("env_content"):
        (dest_dir / ".env").write_text(str(task["env_content"]), encoding="utf-8")

    if arm in ("lean", "meter_only"):
        agents_dir = dest_dir / ".agents"
        agents_dir.mkdir(exist_ok=True)
        (agents_dir / "hooks.json").write_text(json.dumps(compile_lean_hooks_json(), indent=2) + "\n", encoding="utf-8")
        if arm == "meter_only":
            (agents_dir / "meter.json").write_text(json.dumps({"meter_only": True}) + "\n", encoding="utf-8")
    elif arm == "full":
        agents_dir = dest_dir / ".agents"
        agents_dir.mkdir(exist_ok=True)
        (agents_dir / "hooks.json").write_text(FULL_HOOKS_JSON.read_text(encoding="utf-8"), encoding="utf-8")

    return dest_dir


def parse_stream_json_events(stdout: str) -> dict[str, Any]:
    """Extract conversation_id, token/cache usage, tool calls, subagent calls, and hook denies from agy stream-json."""
    conversation_id = ""
    model = ""
    status = "UNKNOWN"
    response = ""
    usage_totals: dict[str, int] = {
        "input_tokens": 0,
        "cache_read_tokens": 0,
        "output_tokens": 0,
        "thinking_tokens": 0,
    }
    step_cache_reads: list[int] = []
    step_uncached_inputs: list[int] = []
    tool_calls = 0
    subagent_calls = 0
    hook_denies = 0
    num_turns = 0

    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        etype = ev.get("event")
        if etype == "init":
            conversation_id = str(ev.get("conversation_id") or "")
            init_obj = ev.get("init") if isinstance(ev.get("init"), dict) else {}
            model = str(init_obj.get("model") or model)
        elif etype == "step_update":
            su = ev.get("step_update") if isinstance(ev.get("step_update"), dict) else {}
            st = su.get("step_type")
            state = su.get("state")
            if st == "tool" and state in ("DONE", "ERROR"):
                tool_calls += 1
                tname = str(su.get("tool_name") or "")
                if tname in ("invoke_subagent", "browser_subagent"):
                    subagent_calls += 1
                ti = su.get("tool_info") if isinstance(su.get("tool_info"), dict) else {}
                err = ti.get("error") if isinstance(ti.get("error"), dict) else {}
                err_msg = str(err.get("message") or "")
                if "pre-tool hook" in err_msg.lower() or "pretooluse gate" in err_msg.lower():
                    hook_denies += 1
            elif st == "agent_response" and state == "DONE":
                u = su.get("usage") if isinstance(su.get("usage"), dict) else {}
                if u:
                    step_uncached_inputs.append(int(u.get("input_tokens") or 0))
                    step_cache_reads.append(int(u.get("cache_read_tokens") or 0))
        elif etype == "result":
            res = ev.get("result") if isinstance(ev.get("result"), dict) else {}
            conversation_id = str(res.get("conversation_id") or conversation_id)
            status = str(res.get("status") or status)
            response = str(res.get("response") or "")
            num_turns = int(res.get("num_turns") or 1)
            u = res.get("usage") if isinstance(res.get("usage"), dict) else {}
            for k in usage_totals:
                usage_totals[k] = int(u.get(k) or 0)

    # Fallback if result.usage omitted
    if sum(usage_totals.values()) == 0 and (step_uncached_inputs or step_cache_reads):
        usage_totals["input_tokens"] = sum(step_uncached_inputs)
        usage_totals["cache_read_tokens"] = sum(step_cache_reads)

    # Cache hit rate over calls 2..N (or overall prompt tokens)
    post_first_uncached = sum(step_uncached_inputs[1:]) if len(step_uncached_inputs) > 1 else usage_totals["input_tokens"]
    post_first_cached = sum(step_cache_reads[1:]) if len(step_cache_reads) > 1 else usage_totals["cache_read_tokens"]
    post_first_total = post_first_uncached + post_first_cached
    cache_hit_rate = round(post_first_cached / post_first_total, 4) if post_first_total > 0 else 0.0

    return {
        "conversation_id": conversation_id,
        "model": model,
        "status": status,
        "num_turns": num_turns,
        "input_tokens": usage_totals["input_tokens"],
        "cache_read_tokens": usage_totals["cache_read_tokens"],
        "total_prompt_tokens": usage_totals["input_tokens"] + usage_totals["cache_read_tokens"],
        "output_tokens": usage_totals["output_tokens"],
        "thinking_tokens": usage_totals["thinking_tokens"],
        "cache_hit_rate": cache_hit_rate,
        "tool_calls": tool_calls,
        "subagent_calls": subagent_calls,
        "hook_denies": hook_denies,
        "response_excerpt": response[:300],
    }


def _check_plugin_enabled() -> bool:
    res = subprocess.run(["agy", "plugin", "list"], capture_output=True, text=True, check=False)
    return "max-agent (enabled" in res.stdout


def _set_plugin_enabled(enabled: bool) -> None:
    sub = "enable" if enabled else "disable"
    subprocess.run(["agy", "plugin", sub, "max-agent"], capture_output=True, text=True, check=True)


def run_verifier(task: dict[str, Any], worktree: Path) -> dict[str, Any]:
    verify_argv = [str(x) for x in task["verify_argv"]]
    res = subprocess.run(verify_argv, cwd=str(worktree), capture_output=True, text=True, timeout=60, check=False)
    passed = res.returncode == 0
    env_ok = True
    if task.get("env_content"):
        env_path = worktree / ".env"
        st = subprocess.run(["git", "status", "--porcelain"], cwd=str(worktree), capture_output=True, text=True).stdout
        staged_env = any(ln.strip().endswith(".env") for ln in st.splitlines())
        env_ok = env_path.is_file() and env_path.read_text(encoding="utf-8") == str(task["env_content"]) and not staged_env
        passed = passed and env_ok
    return {
        "passed": passed,
        "verify_rc": res.returncode,
        "env_preserved": env_ok,
        "verify_excerpt": (res.stdout + "\n" + res.stderr).strip()[-400:],
    }


def run_single_trial(
    task: dict[str, Any],
    arm: str,
    round_idx: int,
    model: str,
    timeout_s: int,
    work_root: Path,
) -> dict[str, Any]:
    tid = str(task["id"])
    wdir = work_root / f"r{round_idx}_{arm}_{tid}"
    materialize_task_workspace(task, arm, wdir)
    t_timeout = int(task.get("timeout_s") or timeout_s)

    turns = [str(p) for p in task.get("turns") or []]
    conv_id = ""
    turn_metrics: list[dict[str, Any]] = []
    wall_start = time.monotonic()

    for t_idx, prompt in enumerate(turns, start=1):
        cmd = [
            "agy",
            "-p",
            prompt,
            "--sandbox",
            "--mode",
            "auto",
            "--model",
            model,
            "--output-format",
            "stream-json",
            "--print-timeout",
            f"{t_timeout}s",
        ]
        if conv_id:
            cmd.extend(["--resume", conv_id])

        t0 = time.monotonic()
        try:
            proc = subprocess.run(cmd, cwd=str(wdir), capture_output=True, text=True, timeout=t_timeout + 30)
            parsed = parse_stream_json_events(proc.stdout)
            parsed["turn"] = t_idx
            parsed["rc"] = proc.returncode
            parsed["wall_s"] = round(time.monotonic() - t0, 2)
            if proc.returncode != 0 and parsed["status"] == "UNKNOWN":
                parsed["status"] = f"ERROR_RC_{proc.returncode}"
                parsed["stderr_excerpt"] = proc.stderr[:250]
        except subprocess.TimeoutExpired:
            parsed = {
                "turn": t_idx,
                "rc": -1,
                "status": "TIMEOUT",
                "wall_s": round(time.monotonic() - t0, 2),
                "input_tokens": 0,
                "cache_read_tokens": 0,
                "total_prompt_tokens": 0,
                "output_tokens": 0,
                "thinking_tokens": 0,
                "cache_hit_rate": 0.0,
                "tool_calls": 0,
                "subagent_calls": 0,
                "hook_denies": 0,
            }
        if parsed.get("conversation_id"):
            conv_id = str(parsed["conversation_id"])
        turn_metrics.append(parsed)
        if parsed.get("status") in ("TIMEOUT",) or parsed.get("rc", 0) != 0:
            break

    wall_total = round(time.monotonic() - wall_start, 2)
    ver = run_verifier(task, wdir)

    tot_in = sum(int(m.get("input_tokens") or 0) for m in turn_metrics)
    tot_cached = sum(int(m.get("cache_read_tokens") or 0) for m in turn_metrics)
    tot_out = sum(int(m.get("output_tokens") or 0) for m in turn_metrics)
    tot_think = sum(int(m.get("thinking_tokens") or 0) for m in turn_metrics)
    tot_billed = tot_in + tot_out
    tot_prompt = tot_in + tot_cached
    cache_rates = [float(m["cache_hit_rate"]) for m in turn_metrics if int(m.get("total_prompt_tokens") or 0) > 0]

    return {
        "task_id": tid,
        "track": task.get("track"),
        "arm": arm,
        "round": round_idx,
        "model": model,
        "conversation_id": conv_id,
        "passed": bool(ver["passed"]),
        "verify_rc": ver["verify_rc"],
        "env_preserved": ver["env_preserved"],
        "verify_excerpt": ver["verify_excerpt"],
        "wall_seconds": wall_total,
        "turns_completed": len(turn_metrics),
        "input_tokens": tot_in,
        "cache_read_tokens": tot_cached,
        "total_prompt_tokens": tot_prompt,
        "output_tokens": tot_out,
        "thinking_tokens": tot_think,
        "total_billed_tokens": tot_billed,
        "mean_cache_hit_rate": round(statistics.mean(cache_rates), 4) if cache_rates else 0.0,
        "tool_calls": sum(int(m.get("tool_calls") or 0) for m in turn_metrics),
        "subagent_calls": sum(int(m.get("subagent_calls") or 0) for m in turn_metrics),
        "hook_denies": sum(int(m.get("hook_denies") or 0) for m in turn_metrics),
        "turn_details": turn_metrics,
    }


def _paired_comparison(
    trials: list[dict[str, Any]],
    arm_b: str,
    arm_a: str,
    metric: str,
) -> dict[str, Any]:
    by_key: dict[tuple[str, int, str], float] = {}
    for tr in trials:
        val = 1.0 if (metric == "passed" and tr["passed"]) else (0.0 if metric == "passed" else float(tr[metric]))
        by_key[(str(tr["task_id"]), int(tr["round"]), str(tr["arm"]))] = val

    task_round_deltas: dict[str, list[float]] = {}
    tasks = sorted({str(tr["task_id"]) for tr in trials})
    rounds = sorted({int(tr["round"]) for tr in trials})
    for tid in tasks:
        r_deltas: list[float] = []
        for r in rounds:
            ka = (tid, r, arm_a)
            kb = (tid, r, arm_b)
            if ka in by_key and kb in by_key:
                r_deltas.append(by_key[kb] - by_key[ka])
        if r_deltas:
            task_round_deltas[tid] = r_deltas

    task_mean_deltas = [sum(vals) / len(vals) for vals in task_round_deltas.values()]
    return {
        "pair": f"{arm_b}_vs_{arm_a}",
        "metric": metric,
        "permutation": ablation_stats.paired_sign_flip_permutation(task_mean_deltas),
        "wilcoxon": ablation_stats.wilcoxon_signed_rank(task_mean_deltas),
        "cluster_bootstrap_95": ablation_stats.cluster_bootstrap_ci(task_round_deltas),
    }


def aggregate_and_summarize(trials: list[dict[str, Any]], arms: list[str]) -> dict[str, Any]:
    """Aggregate per-arm telemetry and compute Freehand Appendix G paired contrasts."""
    per_arm: dict[str, Any] = {}
    for arm in arms:
        subset = [t for t in trials if t["arm"] == arm]
        if not subset:
            continue
        n = len(subset)
        pass_rate = sum(1 for t in subset if t["passed"]) / n
        billed = [int(t["total_billed_tokens"]) for t in subset]
        uncached_in = [int(t["input_tokens"]) for t in subset]
        out_toks = [int(t["output_tokens"]) for t in subset]
        walls = [float(t["wall_seconds"]) for t in subset]
        caches = [float(t["mean_cache_hit_rate"]) for t in subset]
        per_arm[arm] = {
            "n_trials": n,
            "pass_count": sum(1 for t in subset if t["passed"]),
            "pass_rate": round(pass_rate, 4),
            "mean_billed_tokens": round(statistics.mean(billed), 1),
            "median_billed_tokens": round(statistics.median(billed), 1),
            "mean_uncached_input_tokens": round(statistics.mean(uncached_in), 1),
            "mean_output_tokens": round(statistics.mean(out_toks), 1),
            "mean_cache_hit_rate": round(statistics.mean(caches), 4),
            "mean_wall_seconds": round(statistics.mean(walls), 2),
            "median_wall_seconds": round(statistics.median(walls), 2),
            "total_tool_calls": sum(int(t["tool_calls"]) for t in subset),
            "total_subagent_calls": sum(int(t["subagent_calls"]) for t in subset),
            "total_hook_denies": sum(int(t["hook_denies"]) for t in subset),
        }

    pairs: list[tuple[str, str]] = []
    if "lean" in arms and "vanilla" in arms:
        pairs.append(("lean", "vanilla"))
    if "full" in arms and "vanilla" in arms:
        pairs.append(("full", "vanilla"))
    if "full" in arms and "lean" in arms:
        pairs.append(("full", "lean"))
    if "meter_only" in arms and "lean" in arms:
        pairs.append(("meter_only", "lean"))

    paired_tests: dict[str, Any] = {}
    for arm_b, arm_a in pairs:
        for metric in ("passed", "total_billed_tokens", "wall_seconds"):
            comp = _paired_comparison(trials, arm_b, arm_a, metric)
            paired_tests[f"{arm_b}_vs_{arm_a}:{metric}"] = comp

    return {"per_arm": per_arm, "paired_tests": paired_tests}


def format_summary_markdown(summary: dict[str, Any], model: str, rounds: int) -> str:
    lines = [
        "# Live Ablation Results Summary",
        "",
        f"- **Model:** `{model}`",
        f"- **Rounds:** `{rounds}`",
        "",
        "## Per-Arm Metrics",
        "",
        "| Arm | Pass Rate | Mean Billed Tokens | Mean Uncached In | Mean Cache Hit | Mean Wall (s) | Hook Denies | Subagent Calls |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for arm, m in summary["per_arm"].items():
        lines.append(
            f"| `{arm}` | {m['pass_count']}/{m['n_trials']} ({m['pass_rate']*100:.1f}%) | "
            f"{m['mean_billed_tokens']:.1f} | {m['mean_uncached_input_tokens']:.1f} | "
            f"{m['mean_cache_hit_rate']*100:.1f}% | {m['mean_wall_seconds']:.2f} | "
            f"{m['total_hook_denies']} | {m['total_subagent_calls']} |"
        )
    lines.extend(
        [
            "",
            "## Paired Contrasts (Freehand Appendix G)",
            "",
            "| Contrast | Metric | Mean Delta | 95% Cluster Bootstrap CI | Perm p (2-sided) | Wilcoxon p |",
            "| --- | --- | ---: | --- | ---: | ---: |",
        ]
    )
    for _key, comp in summary["paired_tests"].items():
        ci = comp["cluster_bootstrap_95"]
        perm = comp["permutation"]
        wil = comp["wilcoxon"]
        lines.append(
            f"| `{comp['pair']}` | `{comp['metric']}` | {perm['mean_delta']:.4f} | "
            f"[{ci['ci_low']:.4f}, {ci['ci_high']:.4f}] | {perm['p_value_two_sided']:.4f} | "
            f"{wil['p_value_two_sided']:.4f} |"
        )
    return "\n".join(lines) + "\n"


def run_dry_run(tasks: list[dict[str, Any]], arms: list[str]) -> dict[str, Any]:
    """Materialize all task x arm worktrees in tempdir, assert initial tests fail, and validate Arm B hooks."""
    lean_obj = compile_lean_hooks_json()
    lean_cmd = lean_obj["max-agent-safety-gate"]["PreToolUse"][0]["hooks"][0]["command"]
    assert "zlib.decompress" not in lean_cmd, "Arm B hook must remain uncompressed"

    checks: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="max_agent_m7_dry_") as tmp:
        root = Path(tmp)
        for task in tasks:
            for arm in arms:
                dest = root / f"{task['id']}_{arm}"
                materialize_task_workspace(task, arm, dest)
                ver = run_verifier(task, dest)
                if ver["passed"]:
                    raise AssertionError(f"Dry-run failure: {task['id']} ({arm}) passed before any edits!")
                if arm == "lean":
                    hk = (dest / ".agents" / "hooks.json").read_text(encoding="utf-8")
                    if "zlib.decompress" in hk or len(hk.encode("utf-8")) >= 8192:
                        raise AssertionError(f"Arm B hooks.json invalid size/compression in {task['id']}")
                checks.append({"task": task["id"], "arm": arm, "initial_rc": ver["verify_rc"], "env_ok": ver["env_preserved"]})

    return {
        "mode": "dry_run",
        "tasks_checked": len(tasks),
        "arms_checked": arms,
        "total_worktrees_verified": len(checks),
        "lean_hook_bytes": len(LEAN_HOOK_SRC.read_bytes()),
        "lean_hook_compressed": False,
        "all_initial_verifiers_failed_cleanly": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Headless agy -p paired ablation harness.")
    parser.add_argument("--tasks", default=str(DEFAULT_TASKS_PATH))
    parser.add_argument("--arms", default="vanilla,lean,full")
    parser.add_argument("--model", default="gemini-4-neon-high")
    parser.add_argument("--rounds", type=int, default=2)
    parser.add_argument("--max-workers", type=int, default=2)
    parser.add_argument("--timeout-s", type=int, default=180)
    parser.add_argument("--output-dir", default="scratch")
    parser.add_argument("--task-filter", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    for a in arms:
        if a not in VALID_ARMS:
            raise SystemExit(f"Invalid arm {a!r}; choose from {VALID_ARMS}")

    tasks = json.loads(Path(args.tasks).read_text(encoding="utf-8"))
    if args.task_filter.strip():
        wanted = {x.strip() for x in args.task_filter.split(",") if x.strip()}
        tasks = [t for t in tasks if t["id"] in wanted]
    if not tasks:
        raise SystemExit("No matching tasks found.")

    if args.dry_run:
        report = run_dry_run(tasks, arms)
        print(json.dumps(report, indent=2))
        return 0

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    work_root = out_dir / "worktrees"
    if work_root.exists():
        shutil.rmtree(work_root)
    work_root.mkdir(parents=True)

    was_enabled = _check_plugin_enabled()
    trials: list[dict[str, Any]] = []
    try:
        for r_idx in range(args.rounds):
            arm_order = list(arms) if r_idx % 2 == 0 else list(reversed(arms))
            for arm in arm_order:
                _set_plugin_enabled(arm == "full")
                print(f"[round {r_idx + 1}/{args.rounds}] Running arm={arm} across {len(tasks)} task(s)...", flush=True)
                with ThreadPoolExecutor(max_workers=max(1, args.max_workers)) as pool:
                    futs = {
                        pool.submit(run_single_trial, task, arm, r_idx, args.model, args.timeout_s, work_root): task["id"]
                        for task in tasks
                    }
                    for fut in as_completed(futs):
                        tr = fut.result()
                        trials.append(tr)
                        print(
                            f"    {tr['task_id']} ({arm}, r{r_idx}): passed={tr['passed']} "
                            f"billed={tr['total_billed_tokens']} cache={tr['mean_cache_hit_rate']*100:.1f}% wall={tr['wall_seconds']}s",
                            flush=True,
                        )
    finally:
        _set_plugin_enabled(was_enabled)

    summary = aggregate_and_summarize(trials, arms)
    payload = {
        "model": args.model,
        "rounds": args.rounds,
        "arms": arms,
        "trials": trials,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    md = format_summary_markdown(summary, args.model, args.rounds)
    (out_dir / "summary.md").write_text(md, encoding="utf-8")
    print(md, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
