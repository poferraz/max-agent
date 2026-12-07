#!/usr/bin/env python3
"""Max-Agent SessionStart pre-flight routing fence hook for Google Antigravity.

Python 3.12 stdlib-only port of Burnrate `session-fence.mjs`. Inspects
`modelName` and `lastUserInput` once at conversation startup (preserving prompt
caching) and emits a single plain-string `ephemeralMessage` only when a likely
quota leak is detected. Emits `{}` (0 injected tokens) for right-sized sessions,
invalid inputs, or whenever `MAX_AGENT_DISABLE_HOOK` / `BURNRATE_DISABLE_HOOK`
is set to `1` or `true`.
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections.abc import Mapping
from typing import Any

HEAVY_REASONING_RE = re.compile(
    r"\b(architect(?:ure|ural|s)?|rfc(?:s)?|design doc(?:s)?|formal proof(?:s)?|theorem(?:s)?|"
    r"benchmark(?:s)?|eval(?:s|uation)?|race condition(?:s)?|deadlock(?:s)?|memory leak(?:s)?|"
    r"root cause|security audit(?:s)?|threat model(?:s|ing)?|cryptograph[a-z]*|"
    r"algorithm(?:ic|s)?|science|scientific|physics|math(?:ematics|ematical)?|"
    r"migration plan(?:s)?|postmortem(?:s)?)\b",
    re.IGNORECASE,
)

PARALLEL_SWEEP_RE = re.compile(
    r"\b(every file|all files|each file|all packages|each package|every module|across the repo|"
    r"codebase audit|repo audit|security scan|research\s+\d+|compare\s+\d+|review all|audit all|check all)\b",
    re.IGNORECASE,
)

MULTI_FILE_LOOP_RE = re.compile(
    r"\b(refactor(?:ing|s|ed)?|implement(?:ing|s|ed)?|feature(?:s)?|migrat(?:e|ing|ion|ions)|"
    r"add tests|write tests|unit tests|fix all tests|build and test|multi-file|"
    r"boilerplate|scaffold(?:ing)?|crud|endpoint(?:s)?|component(?:s)?)\b",
    re.IGNORECASE,
)

TRIVIAL_TASK_RE = re.compile(
    r"\b(commit message|typo|rename|format|prettier|eslint|lint fix|one-liner|quick question|"
    r"what does|how do i|explain this line|syntax check|changelog|pr description|gitignore)\b",
    re.IGNORECASE,
)

TRIVIAL_OVERRIDE_RE = re.compile(
    r"(?:^\s*(?:rename|format\s+(?:the\s+|this\s+)?(?:code|file|files|doc|docs|markdown)\b|"
    r"update\s+(?:button|padding|alignment|label|copy|whitespace)\b|"
    r"(?:fix|correct)\s+(?:a\s+|the\s+|this\s+)?(?:typo|typos|spelling|whitespace)\b)"
    r"|\b(?:fix\s+(?:a\s+|the\s+)?typos?|rename\s+(?:var|variable|helper|function|method|symbol|file|foo|bar)|"
    r"commit\s+message|pr\s+description|update\s+changelog|edit\s+gitignore|quick\s+question|one-liner|"
    r"lint\s+fix|prettier|eslint|what\s+does|how\s+do\s+i|explain\s+this\s+line|"
    r"syntax\s+check|check\s+syntax)\b)",
    re.IGNORECASE,
)

LIGHT_OR_ORCHESTRATED_MODEL_RE = re.compile(
    r"(?:^|[-_/\s.()])(orchestrator|hydrogen|flash|lite|haiku|mini|nano|low|medium)(?:$|[-_/\s.()])",
    re.IGNORECASE,
)

XHIGH_OR_MAX_RE = re.compile(
    r"(?:^|[-_/\s.()])(xhigh|extra[-_ ]?high)(?:$|[-_/\s.()])"
    r"|^\s*max\s*$"
    r"|\(\s*max\s*\)"
    r"|(?:^|[-_/\s.()])(?:neon|carbon|argon|opus|fable|mythos|pro|gpt-5|gpt-6)\b[^()]*[-_\s]max(?:$|[-_/\s.()])",
    re.IGNORECASE,
)

HEAVY_STANDALONE_RE = re.compile(
    r"(?:^|[-_/\s.()])(neon|carbon|argon|opus|fable|mythos|pro|gpt-5|gpt-6)(?:$|[-_/\s.()])",
    re.IGNORECASE,
)


def is_heavy_reasoning_prompt(prompt: str) -> bool:
    """Return True only when prompt genuinely asks for heavy reasoning (not a trivial typo/question)."""
    if not prompt or not HEAVY_REASONING_RE.search(prompt):
        return False
    if TRIVIAL_OVERRIDE_RE.search(prompt):
        return False
    return True


def _fence(message: str) -> dict[str, Any]:
    """Return a plain-string ephemeralMessage step."""
    return {"injectSteps": [{"ephemeralMessage": message}]}


def _is_hook_disabled(env: Mapping[str, str]) -> bool:
    for var in ("MAX_AGENT_DISABLE_HOOK", "BURNRATE_DISABLE_HOOK"):
        raw = env.get(var)
        if raw is not None and str(raw).strip().lower() in ("1", "true"):
            return True
    return False


def evaluate_session(
    payload: dict[str, Any],
    env: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Evaluate a SessionStart payload and return Antigravity hook JSON output."""
    effective_env: Mapping[str, str] = os.environ if env is None else env
    if _is_hook_disabled(effective_env):
        return {}

    if not isinstance(payload, Mapping):
        return {}

    raw_model = payload.get("modelName")
    model_name = raw_model.strip() if isinstance(raw_model, str) else ""
    if not model_name:
        return {}

    raw_effort = payload.get("thinkingEffort") or payload.get("effort")
    effort = raw_effort.strip().lower() if isinstance(raw_effort, str) else ""
    is_xhigh = bool(XHIGH_OR_MAX_RE.search(model_name)) or effort in ("xhigh", "extra-high", "extra_high", "max")
    is_light_effort = effort in ("low", "medium")

    raw_prompt = payload.get("lastUserInput")
    prompt = raw_prompt.strip() if isinstance(raw_prompt, str) else ""

    # Already running Orchestrator, Hydrogen, Flash, or low/medium effort.
    if (LIGHT_OR_ORCHESTRATED_MODEL_RE.search(model_name) or is_light_effort) and not is_xhigh:
        return {}

    is_heavy_reasoning = is_heavy_reasoning_prompt(prompt)
    is_parallel_sweep = bool(PARALLEL_SWEEP_RE.search(prompt))
    is_multi_file_loop = bool(MULTI_FILE_LOOP_RE.search(prompt))
    is_trivial = bool(TRIVIAL_TASK_RE.search(prompt)) or (
        0 < len(prompt) <= 90
        and not is_heavy_reasoning
        and not is_parallel_sweep
        and not is_multi_file_loop
    )

    # Fence 1: xhigh / extra-high / max effort on non-heavy-reasoning tasks (+72% cost vs high).
    if is_xhigh and not is_heavy_reasoning:
        label = f"{model_name} ({effort})" if effort and not XHIGH_OR_MAX_RE.search(model_name) else model_name
        return _fence(
            f"[Max-Agent fence] Active model is `{label}` (+72% cost vs `high`). "
            "If this task does not require deep architecture, science, or tricky root-cause reasoning, "
            "mention briefly that switching to `high` (`/effort high` or Model picker) saves ~42% quota, "
            "and offload read-only codebase scans to `@repo-scout` (flash) or diff checks to `@diff-reviewer` (flash)."
        )

    if not HEAVY_STANDALONE_RE.search(model_name):
        return {}

    # Fence 2: Standalone frontier model on parallel read-only sweeps / audits.
    if is_parallel_sweep:
        return _fence(
            f"[Max-Agent fence] Active model is standalone `{model_name}` for a broad parallel sweep. "
            "Prefer `/run-workflow` with `flash`/`flash_lite` workers (or `@repo-scout` for read-only discovery) "
            "instead of scanning everything in one thread or spawning `/swarm`. "
            "Apply \"Files, not telephone\": write long findings to disk and pass only file paths + compact summaries."
        )

    # Fence 3: Standalone frontier model on trivial/short one-shot work.
    if is_trivial and not is_heavy_reasoning:
        return _fence(
            f"[Max-Agent fence] Active model is standalone `{model_name}` for a short/routine prompt. "
            "Answer directly in one pass without spawning subagents (avoid parent orchestration tax). "
            "Add a 1-line note if follow-up routine work is better started in a `Hydrogen` or `--effort low` session."
        )

    # Fence 4: Standalone frontier model on multi-file edit-test-build loops.
    if is_multi_file_loop and not is_heavy_reasoning:
        return _fence(
            f"[Max-Agent fence] Active model is standalone `{model_name}` for a multi-file implementation/refactor loop. "
            "Offload initial file mapping to `@repo-scout` (flash) and final diff review to `@diff-reviewer` (flash); "
            "if this spans many edit-test cycles (<120K context), switching the Model picker to "
            "`Orchestrator (Neon)` saves ~24% quota (~19% faster) — run warm `/compact` before `>120K-150K` frontier hand-backs."
        )

    return {}


def main() -> int:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        result = evaluate_session(payload) if isinstance(payload, dict) else {}
        sys.stdout.write(f"{json.dumps(result)}\n")
    except Exception:
        # Always fail open: never block or crash an Antigravity session.
        sys.stdout.write("{}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
