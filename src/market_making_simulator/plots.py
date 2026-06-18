from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


Color = str


COLORS: dict[str, Color] = {
    "ink": "#1f2420",
    "muted": "#667166",
    "line": "#d7ddd2",
    "green": "#16784f",
    "red": "#b53632",
    "blue": "#286a9c",
    "amber": "#a76514",
    "surface": "#ffffff",
    "bg": "#f6f7f3",
}


def plot_single_run_overview(results: pd.DataFrame, output_path: str | Path) -> None:
    sampled = _sample(results, max_points=1_200)
    panels = [
        _line_panel(
            sampled,
            title="Fair value, estimate, and quotes",
            series=[
                ("fair_value", COLORS["ink"]),
                ("fair_value_estimate", COLORS["blue"]),
                ("bid", COLORS["green"]),
                ("ask", COLORS["red"]),
            ],
            y_label="Price",
            height=210,
        ),
        _line_panel(
            sampled,
            title="Inventory",
            series=[("inventory", COLORS["amber"])],
            y_label="Units",
            height=170,
        ),
        _line_panel(
            sampled,
            title="Mark-to-market PnL and drawdown",
            series=[("mtm_value", COLORS["green"]), ("drawdown", COLORS["red"])],
            y_label="PnL",
            height=190,
        ),
        _histogram_panel(
            results["pnl_change"].to_numpy(),
            title="Step PnL distribution",
            height=160,
        ),
    ]
    _write_stacked_svg(output_path, panels, width=1180, title="Market Making Simulation Overview")


def plot_pnl_decomposition(summary: dict[str, float], output_path: str | Path) -> None:
    rows = [
        ("Total PnL", summary["total_pnl"], COLORS["ink"]),
        ("Spread capture", summary["total_spread_capture"], COLORS["green"]),
        ("Inventory PnL", summary["total_inventory_pnl"], COLORS["blue"]),
        ("Residual", summary["residual_pnl"], COLORS["amber"]),
        ("Adverse selection", -summary["total_adverse_selection"], COLORS["red"]),
    ]
    panel = _bar_panel(rows, title="PnL attribution diagnostics", height=330)
    _write_stacked_svg(output_path, [panel], width=900, title="PnL Decomposition")


def plot_sweep_pnl_heatmap(sweep: pd.DataFrame, output_path: str | Path) -> None:
    grouped = (
        sweep.groupby(["prob_informed", "base_half_spread"])["total_pnl"]
        .mean()
        .reset_index()
        .pivot(index="prob_informed", columns="base_half_spread", values="total_pnl")
        .sort_index(ascending=False)
    )
    panel = _heatmap_panel(grouped, title="Mean total PnL by spread and informed flow")
    _write_stacked_svg(output_path, [panel], width=920, title="Spread vs Informed Flow")


def plot_latency_bars(sweep: pd.DataFrame, output_path: str | Path) -> None:
    grouped = sweep.groupby("latency")["total_pnl"].mean().sort_index()
    rows = [
        (f"Latency {int(latency)}", float(value), COLORS["blue"])
        for latency, value in grouped.items()
    ]
    panel = _bar_panel(rows, title="Mean total PnL by fair-value latency", height=320)
    _write_stacked_svg(output_path, [panel], width=900, title="Latency Sensitivity")


def _sample(results: pd.DataFrame, max_points: int) -> pd.DataFrame:
    if len(results) <= max_points:
        return results.copy()
    idx = np.linspace(0, len(results) - 1, max_points).round().astype(int)
    return results.iloc[idx].reset_index(drop=True)


def _line_panel(
    data: pd.DataFrame,
    *,
    title: str,
    series: list[tuple[str, Color]],
    y_label: str,
    height: int,
) -> dict[str, object]:
    return {
        "kind": "line",
        "data": data,
        "title": title,
        "series": series,
        "y_label": y_label,
        "height": height,
    }


def _histogram_panel(values: np.ndarray, *, title: str, height: int) -> dict[str, object]:
    clean = values[np.isfinite(values)]
    counts, edges = np.histogram(clean, bins=36)
    return {"kind": "hist", "counts": counts, "edges": edges, "title": title, "height": height}


def _bar_panel(rows: list[tuple[str, float, Color]], *, title: str, height: int) -> dict[str, object]:
    return {"kind": "bar", "rows": rows, "title": title, "height": height}


def _heatmap_panel(data: pd.DataFrame, *, title: str) -> dict[str, object]:
    return {"kind": "heatmap", "data": data, "title": title, "height": 430}


def _write_stacked_svg(
    output_path: str | Path,
    panels: list[dict[str, object]],
    *,
    width: int,
    title: str,
) -> None:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    margin = 54
    title_height = 58
    gap = 34
    height = (
        title_height
        + sum(int(panel["height"]) for panel in panels)
        + gap * (len(panels) - 1)
        + 38
    )
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="{COLORS["bg"]}"/>',
        _text(margin, 36, title, size=24, weight=800, color=COLORS["ink"]),
    ]
    y = title_height
    for panel in panels:
        panel_height = int(panel["height"])
        parts.append(
            f'<rect x="{margin - 18}" y="{y - 20}" width="{width - 2 * margin + 36}" '
            f'height="{panel_height + 28}" rx="8" fill="{COLORS["surface"]}" '
            f'stroke="{COLORS["line"]}"/>'
        )
        if panel["kind"] == "line":
            parts.append(_render_line_panel(panel, margin, y, width - 2 * margin, panel_height))
        elif panel["kind"] == "hist":
            parts.append(_render_hist_panel(panel, margin, y, width - 2 * margin, panel_height))
        elif panel["kind"] == "bar":
            parts.append(_render_bar_panel(panel, margin, y, width - 2 * margin, panel_height))
        elif panel["kind"] == "heatmap":
            parts.append(
                _render_heatmap_panel(panel, margin, y, width - 2 * margin, panel_height)
            )
        y += panel_height + gap
    parts.append("</svg>")
    output.write_text("\n".join(parts), encoding="utf-8")


def _render_line_panel(panel: dict[str, object], x: int, y: int, width: int, height: int) -> str:
    data = panel["data"]
    assert isinstance(data, pd.DataFrame)
    series = panel["series"]
    assert isinstance(series, list)
    plot_top = y + 32
    plot_height = height - 54
    values = []
    for column, _color in series:
        col = pd.to_numeric(data[column], errors="coerce")
        values.extend(col[np.isfinite(col)].tolist())
    ymin, ymax = _nice_range(values)

    parts = [
        _text(x, y + 2, str(panel["title"]), size=16, weight=800, color=COLORS["ink"]),
        _axis_box(x, plot_top, width, plot_height),
        _text(x, y + height - 6, "t", size=11, color=COLORS["muted"]),
        _text(x + width - 80, y + height - 6, str(panel["y_label"]), size=11, color=COLORS["muted"]),
    ]
    for i, (tick, label) in enumerate(_y_ticks(ymin, ymax)):
        ty = plot_top + plot_height - (tick - ymin) / (ymax - ymin) * plot_height
        parts.append(
            f'<line x1="{x}" y1="{ty:.2f}" x2="{x + width}" y2="{ty:.2f}" '
            f'stroke="{COLORS["line"]}" stroke-width="1"/>'
        )
        parts.append(_text(x - 8, ty + 4, label, size=10, color=COLORS["muted"], anchor="end"))

    n = len(data)
    for column, color in series:
        points = []
        for idx, value in enumerate(pd.to_numeric(data[column], errors="coerce")):
            if not np.isfinite(value):
                continue
            px = x + (idx / max(1, n - 1)) * width
            py = plot_top + plot_height - (float(value) - ymin) / (ymax - ymin) * plot_height
            points.append(f"{px:.2f},{py:.2f}")
        if points:
            parts.append(
                f'<polyline fill="none" stroke="{color}" stroke-width="2" '
                f'points="{" ".join(points)}"/>'
            )
    legend_x = x + width - 270
    for i, (column, color) in enumerate(series):
        lx = legend_x + i * 112
        parts.append(
            f'<line x1="{lx}" y1="{y + 2}" x2="{lx + 20}" y2="{y + 2}" '
            f'stroke="{color}" stroke-width="3"/>'
        )
        parts.append(_text(lx + 26, y + 6, column, size=10, color=COLORS["muted"]))
    return "\n".join(parts)


def _render_hist_panel(panel: dict[str, object], x: int, y: int, width: int, height: int) -> str:
    counts = panel["counts"]
    edges = panel["edges"]
    assert isinstance(counts, np.ndarray)
    assert isinstance(edges, np.ndarray)
    plot_top = y + 32
    plot_height = height - 54
    max_count = max(1, int(counts.max()))
    bar_width = width / len(counts)
    parts = [
        _text(x, y + 2, str(panel["title"]), size=16, weight=800, color=COLORS["ink"]),
        _axis_box(x, plot_top, width, plot_height),
    ]
    for idx, count in enumerate(counts):
        h = (int(count) / max_count) * plot_height
        bx = x + idx * bar_width + 1
        by = plot_top + plot_height - h
        parts.append(
            f'<rect x="{bx:.2f}" y="{by:.2f}" width="{max(1, bar_width - 2):.2f}" '
            f'height="{h:.2f}" fill="{COLORS["blue"]}" opacity="0.82"/>'
        )
    parts.append(_text(x, y + height - 6, f"{edges[0]:.3f}", size=10, color=COLORS["muted"]))
    parts.append(
        _text(x + width, y + height - 6, f"{edges[-1]:.3f}", size=10, color=COLORS["muted"], anchor="end")
    )
    return "\n".join(parts)


def _render_bar_panel(panel: dict[str, object], x: int, y: int, width: int, height: int) -> str:
    rows = panel["rows"]
    assert isinstance(rows, list)
    values = [float(row[1]) for row in rows]
    low, high = _nice_range(values + [0.0])
    plot_top = y + 44
    plot_height = height - 70
    zero_x = x + (0 - low) / (high - low) * width
    row_height = plot_height / max(1, len(rows))
    parts = [
        _text(x, y + 2, str(panel["title"]), size=16, weight=800, color=COLORS["ink"]),
        _axis_box(x, plot_top, width, plot_height),
        f'<line x1="{zero_x:.2f}" y1="{plot_top}" '
        f'x2="{zero_x:.2f}" y2="{plot_top + plot_height}" '
        f'stroke="{COLORS["ink"]}" stroke-width="1"/>',
    ]
    for idx, (label, value, color) in enumerate(rows):
        cy = plot_top + idx * row_height + row_height * 0.22
        vx = x + (float(value) - low) / (high - low) * width
        bx = min(zero_x, vx)
        bw = abs(vx - zero_x)
        parts.append(_text(x, cy + row_height * 0.34, label, size=11, color=COLORS["muted"]))
        parts.append(
            f'<rect x="{bx:.2f}" y="{cy:.2f}" width="{bw:.2f}" height="{row_height * 0.46:.2f}" '
            f'rx="3" fill="{color}" opacity="0.88"/>'
        )
        anchor = "start" if value >= 0 else "end"
        text_x = vx + 6 if value >= 0 else vx - 6
        parts.append(
            _text(
                text_x,
                cy + row_height * 0.36,
                f"{value:,.2f}",
                size=11,
                color=COLORS["ink"],
                anchor=anchor,
            )
        )
    return "\n".join(parts)


def _render_heatmap_panel(panel: dict[str, object], x: int, y: int, width: int, height: int) -> str:
    data = panel["data"]
    assert isinstance(data, pd.DataFrame)
    plot_top = y + 48
    left_label_width = 96
    plot_width = width - left_label_width
    plot_height = height - 94
    values = data.to_numpy(dtype=float)
    finite = values[np.isfinite(values)]
    low = float(finite.min()) if len(finite) else 0.0
    high = float(finite.max()) if len(finite) else 1.0
    if low == high:
        high = low + 1.0
    cell_w = plot_width / max(1, len(data.columns))
    cell_h = plot_height / max(1, len(data.index))
    parts = [_text(x, y + 2, str(panel["title"]), size=16, weight=800, color=COLORS["ink"])]
    for r, idx in enumerate(data.index):
        parts.append(
            _text(
                x + left_label_width - 12,
                plot_top + r * cell_h + cell_h * 0.57,
                f"{idx:.2f}",
                size=11,
                color=COLORS["muted"],
                anchor="end",
            )
        )
        for c, col in enumerate(data.columns):
            value = float(data.loc[idx, col])
            color = _diverging_color(value, low, high)
            cx = x + left_label_width + c * cell_w
            cy = plot_top + r * cell_h
            parts.append(
                f'<rect x="{cx:.2f}" y="{cy:.2f}" width="{cell_w:.2f}" height="{cell_h:.2f}" '
                f'fill="{color}" stroke="{COLORS["surface"]}" stroke-width="2"/>'
            )
            parts.append(
                _text(
                    cx + cell_w / 2,
                    cy + cell_h * 0.56,
                    f"{value:.1f}",
                    size=10,
                    color="#ffffff",
                    anchor="middle",
                )
            )
    for c, col in enumerate(data.columns):
        parts.append(
            _text(
                x + left_label_width + c * cell_w + cell_w / 2,
                y + height - 14,
                f"{col:.2f}",
                size=11,
                color=COLORS["muted"],
                anchor="middle",
            )
        )
    parts.append(_text(x, plot_top - 8, "prob informed", size=11, color=COLORS["muted"]))
    parts.append(
        _text(
            x + left_label_width,
            y + height - 2,
            "base half spread",
            size=11,
            color=COLORS["muted"],
        )
    )
    return "\n".join(parts)


def _axis_box(x: int, y: int, width: int, height: int) -> str:
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="none" stroke="{COLORS["line"]}"/>'


def _nice_range(values: list[float]) -> tuple[float, float]:
    finite = [float(value) for value in values if np.isfinite(value)]
    if not finite:
        return 0.0, 1.0
    ymin = min(finite)
    ymax = max(finite)
    if ymin == ymax:
        pad = abs(ymin) * 0.05 or 1.0
        return ymin - pad, ymax + pad
    pad = (ymax - ymin) * 0.08
    return ymin - pad, ymax + pad


def _y_ticks(ymin: float, ymax: float) -> list[tuple[float, str]]:
    ticks = np.linspace(ymin, ymax, 4)
    return [(float(tick), f"{tick:.2f}") for tick in ticks]


def _diverging_color(value: float, low: float, high: float) -> str:
    if value >= 0:
        scale = 0.35 + 0.65 * min(1.0, value / max(abs(high), 1e-9))
        return _mix("#dfeee7", COLORS["green"], scale)
    scale = 0.35 + 0.65 * min(1.0, abs(value) / max(abs(low), 1e-9))
    return _mix("#f4dedb", COLORS["red"], scale)


def _mix(left: str, right: str, amount: float) -> str:
    amount = max(0.0, min(1.0, amount))
    l = _hex_to_rgb(left)
    r = _hex_to_rgb(right)
    mixed = tuple(round(lc * (1 - amount) + rc * amount) for lc, rc in zip(l, r))
    return "#" + "".join(f"{channel:02x}" for channel in mixed)


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _text(
    x: float,
    y: float,
    value: str,
    *,
    size: int,
    color: str,
    weight: int = 500,
    anchor: str = "start",
) -> str:
    escaped = (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
    return (
        f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-family="Inter, Arial, sans-serif" '
        f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escaped}</text>'
    )
