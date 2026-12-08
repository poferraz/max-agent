"""Freehand Appendix G paired statistical tests (Python 3.12 stdlib only)."""

from __future__ import annotations

import math
import random
from typing import Any


def paired_sign_flip_permutation(
    deltas: list[float],
    *,
    n_perms: int = 10000,
    seed: int = 42,
) -> dict[str, Any]:
    """Two-sided paired sign-flip permutation test over task-level mean deltas."""
    n = len(deltas)
    if n == 0:
        return {"n_tasks": 0, "mean_delta": 0.0, "p_value_two_sided": 1.0, "exact": True}

    obs_mean = sum(deltas) / n
    abs_obs = abs(obs_mean)
    if abs_obs == 0.0:
        return {"n_tasks": n, "mean_delta": 0.0, "p_value_two_sided": 1.0, "exact": n <= 13}

    if n <= 13:
        total = 1 << n
        extreme = 0
        for mask in range(total):
            signed_sum = 0.0
            for idx, val in enumerate(deltas):
                signed_sum += val if ((mask >> idx) & 1) else -val
            if abs(signed_sum / n) >= abs_obs - 1e-12:
                extreme += 1
        return {
            "n_tasks": n,
            "mean_delta": round(obs_mean, 6),
            "p_value_two_sided": round(extreme / total, 6),
            "exact": True,
        }

    rng = random.Random(seed)
    extreme = 0
    for _ in range(n_perms):
        signed_sum = sum(val if rng.random() < 0.5 else -val for val in deltas)
        if abs(signed_sum / n) >= abs_obs - 1e-12:
            extreme += 1
    return {
        "n_tasks": n,
        "mean_delta": round(obs_mean, 6),
        "p_value_two_sided": round((extreme + 1) / (n_perms + 1), 6),
        "exact": False,
    }


def _average_ranks(abs_vals: list[float]) -> tuple[list[float], list[int]]:
    indexed = sorted(enumerate(abs_vals), key=lambda pair: pair[1])
    ranks = [0.0] * len(abs_vals)
    tie_sizes: list[int] = []
    i = 0
    n = len(indexed)
    while i < n:
        j = i + 1
        while j < n and indexed[j][1] == indexed[i][1]:
            j += 1
        avg_rank = (i + 1 + j) / 2.0
        tie_sizes.append(j - i)
        for k in range(i, j):
            ranks[indexed[k][0]] = avg_rank
        i = j
    return ranks, tie_sizes


def wilcoxon_signed_rank(deltas: list[float]) -> dict[str, Any]:
    """Two-sided Wilcoxon signed-rank test with exact null for n_nonzero <= 15."""
    nz = [d for d in deltas if d != 0.0]
    n = len(nz)
    if n == 0:
        return {
            "n_nonzero": 0,
            "w_plus": 0.0,
            "w_minus": 0.0,
            "statistic": 0.0,
            "p_value_two_sided": 1.0,
        }

    abs_vals = [abs(d) for d in nz]
    ranks, tie_sizes = _average_ranks(abs_vals)
    w_plus = sum(r for d, r in zip(nz, ranks) if d > 0.0)
    w_minus = sum(r for d, r in zip(nz, ranks) if d < 0.0)
    t_stat = min(w_plus, w_minus)

    if n <= 15:
        total_w = sum(ranks)
        mid = total_w / 2.0
        obs_dev = abs(w_plus - mid)
        total = 1 << n
        extreme = 0
        for mask in range(total):
            wp = 0.0
            for idx, r in enumerate(ranks):
                if (mask >> idx) & 1:
                    wp += r
            if abs(wp - mid) >= obs_dev - 1e-12:
                extreme += 1
        p_val = min(1.0, extreme / total)
    else:
        mean_w = n * (n + 1) / 4.0
        tie_corr = sum(t * t * t - t for t in tie_sizes) / 48.0
        var_w = (n * (n + 1) * (2 * n + 1) / 24.0) - tie_corr
        if var_w <= 0.0:
            p_val = 1.0
        else:
            sd_w = math.sqrt(var_w)
            diff = abs(w_plus - mean_w)
            z = max(0.0, diff - 0.5) / sd_w
            p_val = min(1.0, math.erfc(z / math.sqrt(2.0)))

    return {
        "n_nonzero": n,
        "w_plus": round(w_plus, 4),
        "w_minus": round(w_minus, 4),
        "statistic": round(t_stat, 4),
        "p_value_two_sided": round(p_val, 6),
    }


def _quantile(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def cluster_bootstrap_ci(
    task_round_deltas: dict[str, list[float]],
    *,
    n_boot: int = 5000,
    alpha: float = 0.05,
    seed: int = 42,
) -> dict[str, Any]:
    """Two-level cluster bootstrap CI (Level 1: tasks; Level 2: rounds within task)."""
    non_empty = {tid: vals for tid, vals in task_round_deltas.items() if vals}
    tids = sorted(non_empty)
    k = len(tids)
    if k == 0:
        return {"n_tasks": 0, "mean": 0.0, "ci_low": 0.0, "ci_high": 0.0, "alpha": alpha}

    obs_means = [sum(non_empty[t]) / len(non_empty[t]) for t in tids]
    obs_mean = sum(obs_means) / k

    rng = random.Random(seed)
    boot_vals: list[float] = []
    for _ in range(n_boot):
        sampled_tasks = rng.choices(tids, k=k)
        task_est_sum = 0.0
        for tid in sampled_tasks:
            rounds = non_empty[tid]
            r_len = len(rounds)
            if r_len == 1:
                task_est_sum += rounds[0]
            else:
                r_draw = rng.choices(rounds, k=r_len)
                task_est_sum += sum(r_draw) / r_len
        boot_vals.append(task_est_sum / k)

    boot_vals.sort()
    return {
        "n_tasks": k,
        "mean": round(obs_mean, 6),
        "ci_low": round(_quantile(boot_vals, alpha / 2.0), 6),
        "ci_high": round(_quantile(boot_vals, 1.0 - alpha / 2.0), 6),
        "alpha": alpha,
    }


def capability_harness_did(
    low_model_task_deltas: dict[str, list[float]],
    high_model_task_deltas: dict[str, list[float]],
    *,
    n_boot: int = 5000,
    seed: int = 42,
) -> dict[str, Any]:
    """Difference-in-Differences (high_model_delta - low_model_delta) across shared tasks."""
    shared = sorted(t for t in (set(low_model_task_deltas) & set(high_model_task_deltas)) if low_model_task_deltas[t] and high_model_task_deltas[t])
    if not shared:
        return {
            "n_shared_tasks": 0,
            "did_mean": 0.0,
            "permutation": paired_sign_flip_permutation([]),
            "wilcoxon": wilcoxon_signed_rank([]),
            "cluster_ci": {"n_tasks": 0, "mean": 0.0, "ci_low": 0.0, "ci_high": 0.0, "alpha": 0.05},
        }

    did_task_deltas = [
        (sum(high_model_task_deltas[t]) / len(high_model_task_deltas[t]))
        - (sum(low_model_task_deltas[t]) / len(low_model_task_deltas[t]))
        for t in shared
    ]

    rng = random.Random(seed)
    boot_vals: list[float] = []
    k = len(shared)
    for _ in range(n_boot):
        sampled = rng.choices(shared, k=k)
        s = 0.0
        for tid in sampled:
            hi_r = high_model_task_deltas[tid]
            lo_r = low_model_task_deltas[tid]
            hi_draw = hi_r[0] if len(hi_r) == 1 else sum(rng.choices(hi_r, k=len(hi_r))) / len(hi_r)
            lo_draw = lo_r[0] if len(lo_r) == 1 else sum(rng.choices(lo_r, k=len(lo_r))) / len(lo_r)
            s += hi_draw - lo_draw
        boot_vals.append(s / k)
    boot_vals.sort()
    obs_did = sum(did_task_deltas) / k

    return {
        "n_shared_tasks": k,
        "did_mean": round(obs_did, 6),
        "permutation": paired_sign_flip_permutation(did_task_deltas, seed=seed),
        "wilcoxon": wilcoxon_signed_rank(did_task_deltas),
        "cluster_ci": {
            "n_tasks": k,
            "mean": round(obs_did, 6),
            "ci_low": round(_quantile(boot_vals, 0.025), 6),
            "ci_high": round(_quantile(boot_vals, 0.975), 6),
            "alpha": 0.05,
        },
    }
