#!/usr/bin/env python3
"""Deterministic SVG & TikZ figure renderer from verified benchmark & model constants (Python 3.12 stdlib only)."""

from __future__ import annotations

import argparse
import html
import json
import math
import sys
from pathlib import Path
from typing import Any


def _esc(s: str) -> str:
    return html.escape(s, quote=True)


def _short_regime_label(regime_id: str) -> str:
    mapping = {
        "R1_unoptimized_heavy": "R1 Unoptimized",
        "R2_locked_neon_unpruned": "R2 Neon Unpruned",
        "R3_sub120k_orchestrator_burst": "R3 <120K Orch",
        "R4_over150k_ping_pong": "R4 >150K Ping-Pong",
        "R5_noisy_runner": "R5 Noisy Logs",
        "R5_quiet_runner": "R5 Quiet Runner",
        "R6_max_agent_full_stack": "R6 max-agent (1.0x)",
        "R7_xhigh_routine_overkill": "R7 xhigh Overkill",
        "R7_ref_high_effort": "R7 high Ref",
        "R8_swarm_15x_sequential_waste": "R8 Uncapped Swarm",
        "R8_ref_orchestrator_capped": "R8 Capped Orch",
    }
    return mapping.get(regime_id, regime_id)


def _plugin_minor_label(workspace: Path | None) -> str:
    if workspace is not None:
        p = workspace / "plugin.json"
        if p.is_file():
            try:
                ver = str(json.loads(p.read_text(encoding="utf-8")).get("version", "")).strip()
                parts = ver.split(".")
                if len(parts) >= 2:
                    return f"v{parts[0]}.{parts[1]}"
            except Exception:
                pass
    return "v3.2"


_DEFAULT_SVG_PALETTE: dict[str, str] = {
    "bg": "#F7F8F4",
    "ink": "#151515",
    "muted": "#666A68",
    "grid": "#C8BFB5",
    "baseline": "#8B867F",
    "e1": "#0E352C",
    "e3Primary": "#518DD2",
    "e3Conservative": "#8B867F",
    "fontDisplay": "Figtree",
    "fontUi": "Space Grotesk",
    "fontMono": "JetBrains Mono",
}


def _load_svg_palette(workspace: Path | None) -> dict[str, str]:
    pal = dict(_DEFAULT_SVG_PALETTE)
    if workspace is not None:
        design_path = workspace / ".impeccable" / "design.json"
        if design_path.is_file():
            try:
                data = json.loads(design_path.read_text(encoding="utf-8"))
                raw = data.get("extensions", {}).get("figurePalette", {})
                if isinstance(raw, dict):
                    for k, v in raw.items():
                        if k in pal and isinstance(v, str) and v.strip():
                            pal[k] = v.strip()
            except Exception:
                pass
    return pal


def render_suite1_3_svg(
    bench: dict[str, Any],
    version_label: str = "v3.2",
    palette: dict[str, str] | None = None,
) -> str:
    pal = {**_DEFAULT_SVG_PALETTE, **(palette or {})}
    s1 = bench["suite1_detection"]
    s3 = bench["suite3_hooks"]
    v1_s1 = s1.get("v1")
    v3_s1 = s1["v3"]
    v1_s3 = s3.get("v1")
    v3_s3 = s3["v3"]

    metrics = [
        (
            "Case Precision",
            v1_s1["case_level"]["precision"] if v1_s1 else 0.0,
            v3_s1["case_level"]["precision"],
        ),
        (
            "Case Recall",
            v1_s1["case_level"]["recall"] if v1_s1 else 0.0,
            v3_s1["case_level"]["recall"],
        ),
        (
            "Rule Precision",
            v1_s1["rule_level"]["precision"] if v1_s1 else 0.0,
            v3_s1["rule_level"]["precision"],
        ),
        (
            "Rule Recall",
            v1_s1["rule_level"]["recall"] if v1_s1 else 0.0,
            v3_s1["rule_level"]["recall"],
        ),
        (
            "Rule F1",
            v1_s1["rule_level"]["f1"] if v1_s1 else 0.0,
            v3_s1["rule_level"]["f1"],
        ),
        (
            "Hook Accuracy",
            v1_s3["accuracy"] if v1_s3 else 0.0,
            v3_s3["accuracy"],
        ),
    ]

    w, h = 880, 420
    margin_l, margin_r, margin_t, chart_h = 72, 36, 94, 220
    chart_w = w - margin_l - margin_r
    base_y = margin_t + chart_h
    group_w = chart_w / len(metrics)
    bar_w = 34

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="Suite 1 and Suite 3 convergence chart">',
        '  <defs><style>',
        f'    .bg {{ fill: {pal["bg"]}; }}',
        f'    .title {{ font: 600 18px \'{pal["fontDisplay"]}\', system-ui, sans-serif; fill: {pal["ink"]}; }}',
        f'    .sub {{ font: 400 12px \'{pal["fontDisplay"]}\', system-ui, -apple-system, sans-serif; fill: {pal["muted"]}; }}',
        f'    .axis {{ font: 400 11px \'{pal["fontMono"]}\', ui-monospace, monospace; fill: {pal["muted"]}; }}',
        f'    .lbl {{ font: 600 11.5px \'{pal["fontUi"]}\', system-ui, sans-serif; fill: {pal["ink"]}; }}',
        f'    .val {{ font: 600 10.5px \'{pal["fontMono"]}\', ui-monospace, monospace; fill: {pal["ink"]}; }}',
        f'    .grid {{ stroke: {pal["grid"]}; stroke-width: 1; }}',
        f'    .v1 {{ fill: {pal["baseline"]}; }}',
        f'    .v3 {{ fill: {pal["e1"]}; }}',
        f'    .foot {{ font: 400 11px \'{pal["fontDisplay"]}\', system-ui, -apple-system, sans-serif; fill: {pal["muted"]}; }}',
        '  </style></defs>',
        f'  <rect class="bg" width="{w}" height="{h}" rx="2" stroke="{pal["grid"]}"/>',
        f'  <text class="title" x="32" y="34">Detection &amp; Hook Safety Convergence (v1 Baseline ca6da4a vs. {version_label} HEAD)</text>',
        f'  <text class="sub" x="32" y="54">E1 Executable Ground Truth: Suite 1 ({s1["corpus_size"]} workspaces, 33 rules) and Suite 3 ({v3_s3["total"]} live hook subprocess assertions)</text>',
        '  <rect class="v1" x="32" y="66" width="12" height="12" rx="0"/>',
        '  <text class="sub" x="50" y="76">v1 Baseline (ca6da4a)</text>',
        '  <rect class="v3" x="210" y="66" width="12" height="12" rx="0"/>',
        f'  <text class="sub" x="228" y="76">{version_label} Converged (HEAD)</text>',
    ]

    for pct in (0.0, 0.25, 0.50, 0.75, 1.0):
        y = base_y - pct * chart_h
        lines.append(f'  <line class="grid" x1="{margin_l}" y1="{y:.1f}" x2="{w - margin_r}" y2="{y:.1f}"/>')
        lines.append(f'  <text class="axis" x="{margin_l - 10}" y="{y + 4:.1f}" text-anchor="end">{int(pct * 100)}%</text>')

    lines.append(f'  <line stroke="{pal["ink"]}" stroke-width="1.2" x1="{margin_l}" y1="{base_y:.1f}" x2="{w - margin_r}" y2="{base_y:.1f}"/>')

    for idx, (label, v1_val, v3_val) in enumerate(metrics):
        cx = margin_l + (idx + 0.5) * group_w
        x1 = cx - bar_w - 3
        x2 = cx + 3
        h1 = max(0.0, min(1.0, float(v1_val))) * chart_h
        h2 = max(0.0, min(1.0, float(v3_val))) * chart_h
        y1 = base_y - h1
        y2 = base_y - h2
        lines.append(f'  <rect class="v1" x="{x1:.1f}" y="{y1:.1f}" width="{bar_w}" height="{h1:.1f}" rx="0"/>')
        lines.append(f'  <text class="val" x="{x1 + bar_w / 2:.1f}" y="{y1 - 5:.1f}" text-anchor="middle">{v1_val * 100:.1f}%</text>')
        lines.append(f'  <rect class="v3" x="{x2:.1f}" y="{y2:.1f}" width="{bar_w}" height="{h2:.1f}" rx="0"/>')
        lines.append(f'  <text class="val" x="{x2 + bar_w / 2:.1f}" y="{y2 - 5:.1f}" text-anchor="middle">{v3_val * 100:.1f}%</text>')
        lines.append(f'  <text class="lbl" x="{cx:.1f}" y="{base_y + 22:.1f}" text-anchor="middle">{_esc(label)}</text>')

    s6 = bench["suite6_polyglot_fuzz"]
    tps = bench["suite7_dogfood_scale"]["scale_stress"]["v3"]["turns_per_sec"]
    lines.append(
        f'  <text class="foot" x="32" y="{h - 24}">'
        f'Additional E1 invariants: Suite 6 fuzz recall={s6["trap_recall"]:.2f}, FP={s6["false_positives"]}, crashes={s6["crashes"]}; '
        f'Suite 7 throughput={tps:.1f} turns/s.'
        '</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def render_suite2_svg(
    bench: dict[str, Any],
    palette: dict[str, str] | None = None,
) -> str:
    pal = {**_DEFAULT_SVG_PALETTE, **(palette or {})}
    s2 = bench["suite2_cacheonomics"]
    regimes: list[dict[str, Any]] = s2["regimes"]
    max_ratio = max(max(r["relative_cost_vs_r6_005x"], r["relative_cost_vs_r6_010x"]) for r in regimes)
    use_log = max_ratio > 12.0

    def _scale(val: float, max_w: float) -> float:
        if use_log:
            # Map [0..max_ratio] using log1p so both ~1x and >20x outliers remain cleanly readable
            return (math.log1p(val) / math.log1p(max_ratio)) * max_w
        return (val / max_ratio) * max_w

    w, row_h = 920, 36
    margin_l, margin_r, margin_t, margin_b = 188, 125, 96, 56
    chart_w = w - margin_l - margin_r
    h = margin_t + len(regimes) * row_h + margin_b

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="Suite 2 E3-model sensitivity chart">',
        '  <defs><style>',
        f'    .bg {{ fill: {pal["bg"]}; }}',
        f'    .title {{ font: 600 18px \'{pal["fontDisplay"]}\', system-ui, sans-serif; fill: {pal["ink"]}; }}',
        f'    .sub {{ font: 400 12px \'{pal["fontDisplay"]}\', system-ui, -apple-system, sans-serif; fill: {pal["muted"]}; }}',
        f'    .lbl {{ font: 600 11.5px \'{pal["fontUi"]}\', system-ui, sans-serif; fill: {pal["ink"]}; }}',
        f'    .val {{ font: 600 10.5px \'{pal["fontMono"]}\', ui-monospace, monospace; fill: {pal["ink"]}; }}',
        f'    .axis {{ font: 400 10.5px \'{pal["fontMono"]}\', ui-monospace, monospace; fill: {pal["muted"]}; }}',
        f'    .grid {{ stroke: {pal["grid"]}; stroke-width: 1; }}',
        f'    .ref {{ stroke: {pal["e1"]}; stroke-width: 1.5; stroke-dasharray: 4 3; }}',
        f'    .c005 {{ fill: {pal["e3Primary"]}; }}',
        f'    .c010 {{ fill: {pal["e3Conservative"]}; }}',
        f'    .foot {{ font: 400 11px \'{pal["fontDisplay"]}\', system-ui, -apple-system, sans-serif; fill: {pal["muted"]}; }}',
        '  </style></defs>',
        f'  <rect class="bg" width="{w}" height="{h}" rx="2" stroke="{pal["grid"]}"/>',
        '  <text class="title" x="28" y="34">Normalized Modeled Cost Sensitivity vs. R6 Stack (E3-model)</text>',
        '  <text class="sub" x="28" y="54">Source: evals/model_constants.json (ratio to R6 = 1.00x; R7 uses uniform out_tok=280; not measured billing)</text>',
        '  <rect class="c005" x="28" y="66" width="12" height="12" rx="0"/>',
        '  <text class="sub" x="46" y="76">Primary Cache Read (0.05x)</text>',
        '  <rect class="c010" x="240" y="66" width="12" height="12" rx="0"/>',
        '  <text class="sub" x="258" y="76">Conservative Cache Read (0.10x)</text>',
        f'  <text class="sub" x="500" y="76">Scale: {"log1p" if use_log else "linear"} (R6 reference = 1.00x dashed)</text>',
    ]

    ticks = [0.0, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0]
    ticks = [t for t in ticks if t <= max_ratio * 1.02]
    y_bot = margin_t + len(regimes) * row_h
    for t in ticks:
        tx = margin_l + _scale(t, chart_w)
        cls = "ref" if abs(t - 1.0) < 1e-6 else "grid"
        lines.append(f'  <line class="{cls}" x1="{tx:.1f}" y1="{margin_t - 6}" x2="{tx:.1f}" y2="{y_bot}"/>')
        lines.append(f'  <text class="axis" x="{tx:.1f}" y="{y_bot + 16}" text-anchor="middle">{t:g}x</text>')

    ref_x = margin_l + _scale(1.0, chart_w)
    for idx, r in enumerate(regimes):
        y0 = margin_t + idx * row_h
        r005 = float(r["relative_cost_vs_r6_005x"])
        r010 = float(r["relative_cost_vs_r6_010x"])
        w005 = max(2.0, _scale(r005, chart_w))
        w010 = max(2.0, _scale(r010, chart_w))
        x005_lbl = margin_l + w005 + 6.0
        if (margin_l + w005) <= ref_x and (ref_x - (margin_l + w005)) < 20.0:
            x005_lbl = max(x005_lbl, ref_x + 6.0)
        x010_lbl = margin_l + w010 + 6.0
        if (margin_l + w010) <= ref_x and (ref_x - (margin_l + w010)) < 20.0:
            x010_lbl = max(x010_lbl, ref_x + 6.0)
        lines.append(f'  <text class="lbl" x="{margin_l - 10}" y="{y0 + 18}" text-anchor="end">{_esc(_short_regime_label(r["regime_id"]))}</text>')
        lines.append(f'  <rect class="c005" x="{margin_l}" y="{y0 + 4}" width="{w005:.1f}" height="11" rx="0"/>')
        lines.append(f'  <text class="val" x="{x005_lbl:.1f}" y="{y0 + 13}">{r005:.2f}x</text>')
        lines.append(f'  <rect class="c010" x="{margin_l}" y="{y0 + 18}" width="{w010:.1f}" height="11" rx="0"/>')
        lines.append(f'  <text class="val" x="{x010_lbl:.1f}" y="{y0 + 27}">{r010:.2f}x</text>')

    lines.append(
        f'  <text class="foot" x="28" y="{h - 14}">'
        f'Parametric E3-model sensitivity only; R1/R6 ratio = {s2["headline_comparison"]["r1_vs_r6_cost_multiplier_005x"]:.2f}x (0.05x) '
        f'/ {s2["headline_comparison"]["r1_vs_r6_cost_multiplier_010x"]:.2f}x (0.10x).'
        '</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def render_suite1_3_tikz(bench: dict[str, Any], version_label: str = "v3.2") -> str:
    s1 = bench["suite1_detection"]
    s3 = bench["suite3_hooks"]
    v1_s1 = s1.get("v1")
    v3_s1 = s1["v3"]
    v1_s3 = s3.get("v1")
    v3_s3 = s3["v3"]

    rows = [
        ("Case Prec.", (v1_s1["case_level"]["precision"] if v1_s1 else 0.0) * 100.0, v3_s1["case_level"]["precision"] * 100.0),
        ("Case Rec.", (v1_s1["case_level"]["recall"] if v1_s1 else 0.0) * 100.0, v3_s1["case_level"]["recall"] * 100.0),
        ("Rule Prec.", (v1_s1["rule_level"]["precision"] if v1_s1 else 0.0) * 100.0, v3_s1["rule_level"]["precision"] * 100.0),
        ("Rule Rec.", (v1_s1["rule_level"]["recall"] if v1_s1 else 0.0) * 100.0, v3_s1["rule_level"]["recall"] * 100.0),
        ("Rule F1", (v1_s1["rule_level"]["f1"] if v1_s1 else 0.0) * 100.0, v3_s1["rule_level"]["f1"] * 100.0),
        ("Hook Acc.", (v1_s3["accuracy"] if v1_s3 else 0.0) * 100.0, v3_s3["accuracy"] * 100.0),
    ]

    lines = [
        "% AUTO-GENERATED by evals/render_figures.py from benchmarks/results/latest.json",
        "\\begin{tikzpicture}[x=1.0cm,y=0.042cm]",
        "  \\draw[gray!35] (0,0) grid[xstep=2.15,ystep=25] (12.9,100);",
        "  \\foreach \\y in {0,25,50,75,100} {",
        "    \\node[anchor=east,font=\\scriptsize] at (-0.15,\\y) {\\y\\%};",
        "  }",
        "  \\draw[thick] (0,0) -- (12.9,0);",
    ]
    for idx, (lbl, b1, b3) in enumerate(rows):
        cx = 1.07 + idx * 2.15
        lines.append(f"  \\fill[gray!55] ({cx - 0.55:.2f},0) rectangle ({cx - 0.05:.2f},{b1:.2f});")
        lines.append(f"  \\fill[teal!70!black] ({cx + 0.05:.2f},0) rectangle ({cx + 0.55:.2f},{b3:.2f});")
        lines.append(f"  \\node[above,font=\\tiny] at ({cx - 0.30:.2f},{b1:.2f}) {{{b1:.1f}}};")
        lines.append(f"  \\node[above,font=\\tiny] at ({cx + 0.30:.2f},{b3:.2f}) {{{b3:.1f}}};")
        lines.append(f"  \\node[below,font=\\scriptsize] at ({cx:.2f},0) {{{lbl}}};")

    lines.extend(
        [
            "  \\fill[gray!55] (1.2,113) rectangle (1.6,120);",
            "  \\node[right,font=\\scriptsize] at (1.7,116.5) {v1 Baseline (ca6da4a)};",
            "  \\fill[teal!70!black] (6.2,113) rectangle (6.6,120);",
            f"  \\node[right,font=\\scriptsize] at (6.7,116.5) {{{version_label} Converged (HEAD)}};",
            "\\end{tikzpicture}",
        ]
    )
    return "\n".join(lines) + "\n"


def render_suite2_tikz(bench: dict[str, Any]) -> str:
    s2 = bench["suite2_cacheonomics"]
    regimes: list[dict[str, Any]] = s2["regimes"]
    max_ratio = max(max(r["relative_cost_vs_r6_005x"], r["relative_cost_vs_r6_010x"]) for r in regimes)
    use_log = max_ratio > 12.0
    max_cm = 8.4

    def _xlen(val: float) -> float:
        if use_log:
            return (math.log1p(val) / math.log1p(max_ratio)) * max_cm
        return (val / max_ratio) * max_cm

    lines = [
        "% AUTO-GENERATED by evals/render_figures.py from benchmarks/results/latest.json",
        "\\begin{tikzpicture}[x=1cm,y=0.58cm]",
    ]
    n = len(regimes)
    ref_x = _xlen(1.0)
    lines.append(f"  \\draw[teal!70!black,dashed,thick] ({ref_x:.2f},0.2) -- ({ref_x:.2f},{n + 0.55:.2f});")
    lines.append(f"  \\node[above,font=\\tiny,teal!70!black] at ({ref_x:.2f},{n + 0.60:.2f}) {{R6=1.00x}};")

    for idx, r in enumerate(regimes):
        y_row = n - idx
        lbl = _short_regime_label(r["regime_id"]).replace("&", "\\&").replace("<", "$<$").replace(">", "$>$")
        v005 = float(r["relative_cost_vs_r6_005x"])
        v010 = float(r["relative_cost_vs_r6_010x"])
        x005 = max(0.08, _xlen(v005))
        x010 = max(0.08, _xlen(v010))
        lines.append(f"  \\node[anchor=east,font=\\scriptsize] at (-0.15,{y_row:.2f}) {{{lbl}}};")
        lines.append(f"  \\fill[blue!70!black] (0,{y_row + 0.04:.2f}) rectangle ({x005:.2f},{y_row + 0.34:.2f});")
        lines.append(f"  \\fill[orange!85!black] (0,{y_row - 0.32:.2f}) rectangle ({x010:.2f},{y_row - 0.02:.2f});")
        max_x = max(x005, x010)
        lbl_text = f"{v005:.2f}x / {v010:.2f}x"
        lbl_x = max_x + 0.12
        est_lbl_cm = len(lbl_text) * 0.11 + 0.16
        if max_x <= ref_x and (lbl_x + est_lbl_cm) >= (ref_x - 0.08):
            lbl_x = max(lbl_x, ref_x + 0.12)
        lines.append(
            f"  \\node[anchor=west,font=\\tiny,fill=white,inner sep=1.2pt] at ({lbl_x:.2f},{y_row:.2f}) "
            f"{{{lbl_text}}};"
        )

    lines.extend(
        [
            f"  \\fill[blue!70!black] (0,{n + 1.45:.2f}) rectangle (0.35,{n + 1.75:.2f});",
            f"  \\node[right,font=\\scriptsize] at (0.45,{n + 1.60:.2f}) {{0.05x cache read}};",
            f"  \\fill[orange!85!black] (3.6,{n + 1.45:.2f}) rectangle (3.95,{n + 1.75:.2f});",
            f"  \\node[right,font=\\scriptsize] at (4.05,{n + 1.60:.2f}) {{0.10x cache read}};",
            "\\end{tikzpicture}",
        ]
    )
    return "\n".join(lines) + "\n"


def render_all(workspace: Path) -> dict[Path, str]:
    bench_path = workspace / "benchmarks" / "results" / "latest.json"
    bench = json.loads(bench_path.read_text(encoding="utf-8"))
    vlabel = _plugin_minor_label(workspace)
    svg_palette = _load_svg_palette(workspace)
    return {
        workspace / "docs" / "assets" / "fig-suite1-3-convergence.svg": render_suite1_3_svg(bench, vlabel, svg_palette),
        workspace / "docs" / "assets" / "fig-suite2-sensitivity.svg": render_suite2_svg(bench, svg_palette),
        workspace / "docs" / "paper" / "figures" / "fig_suite1_3.tex": render_suite1_3_tikz(bench, vlabel),
        workspace / "docs" / "paper" / "figures" / "fig_suite2.tex": render_suite2_tikz(bench),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render deterministic SVG & TikZ figures from latest.json.")
    parser.add_argument("--workspace", default=".", help="Workspace root directory")
    parser.add_argument("--render", action="store_true", help="Render figures (default when --verify is omitted)")
    parser.add_argument("--verify", action="store_true", help="Verify existing figures match byte-for-byte")
    args = parser.parse_args(argv)

    workspace = Path(args.workspace).resolve()
    outputs = render_all(workspace)

    if args.verify:
        mismatches: list[str] = []
        for path, expected in outputs.items():
            if not path.is_file():
                mismatches.append(f"Missing rendered figure: {path.relative_to(workspace)}")
            elif path.read_text(encoding="utf-8") != expected:
                mismatches.append(f"Stale figure (re-run evals/render_figures.py): {path.relative_to(workspace)}")
        if mismatches:
            for msg in mismatches:
                print(f"ERROR: {msg}", file=sys.stderr)
            return 1
        print(f"FIGURES_OK: verified={len(outputs)}")
        return 0

    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print(f"FIGURES_RENDERED: count={len(outputs)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
