from __future__ import annotations

import math
from collections.abc import Mapping

import numpy as np
import pandas as pd


def summarize_simulation(
    results: pd.DataFrame,
    *,
    max_inventory_limit: int | None = None,
    steps_per_day: int | None = None,
) -> dict[str, float]:
    if results.empty:
        raise ValueError("results must not be empty.")

    limit = max_inventory_limit or results.attrs.get("max_inventory_limit")
    annualizer = steps_per_day or results.attrs.get("steps_per_day", 390)
    trades = results[results["order"] != "none"]
    pnl_changes = results["pnl_change"].astype(float)
    pnl_std = float(pnl_changes.std(ddof=1))
    pnl_mean = float(pnl_changes.mean())
    sharpe = 0.0 if pnl_std == 0 else pnl_mean / pnl_std * math.sqrt(float(annualizer))
    quote_active = results["bid"].notna() | results["ask"].notna()
    at_limit = (
        (results["inventory"].abs() >= int(limit))
        if limit is not None
        else pd.Series(False, index=results.index)
    )
    trade_count = int(len(trades))

    summary = {
        "total_pnl": float(results["mtm_value"].iloc[-1]),
        "mean_pnl_per_step": pnl_mean,
        "pnl_volatility": pnl_std,
        "pnl_sharpe": float(sharpe),
        "max_drawdown": float(results["drawdown"].min()),
        "mean_inventory": float(results["inventory"].mean()),
        "average_abs_inventory": float(results["inventory"].abs().mean()),
        "max_inventory": float(results["inventory"].abs().max()),
        "inventory_standard_deviation": float(results["inventory"].std(ddof=1)),
        "number_of_trades": float(trade_count),
        "fill_rate": float(trade_count / len(results)),
        "average_spread_captured": float(trades["spread_capture"].mean()) if trade_count else 0.0,
        "total_spread_capture": float(results["spread_capture"].sum()),
        "total_inventory_pnl": float(results["inventory_pnl"].sum()),
        "average_adverse_selection": (
            float(trades["adverse_selection"].mean()) if trade_count else 0.0
        ),
        "total_adverse_selection": float(trades["adverse_selection"].sum()) if trade_count else 0.0,
        "percentage_time_at_inventory_limit": float(at_limit.mean()),
        "quote_uptime": float(quote_active.mean()),
        "bid_hit_count": float((results["order"] == "customer_sell").sum()),
        "ask_lift_count": float((results["order"] == "customer_buy").sum()),
    }
    summary["residual_pnl"] = (
        summary["total_pnl"] - summary["total_spread_capture"] - summary["total_inventory_pnl"]
    )
    return summary


def summarize_many(scenarios: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for name, results in scenarios.items():
        summary = summarize_simulation(
            results,
            max_inventory_limit=results.attrs.get("max_inventory_limit"),
            steps_per_day=results.attrs.get("steps_per_day", 390),
        )
        summary["scenario"] = name
        rows.append(summary)
    columns = ["scenario"] + [col for col in rows[0] if col != "scenario"] if rows else []
    return pd.DataFrame(rows, columns=columns)


def aggregate_sweep(results: pd.DataFrame) -> pd.DataFrame:
    group_cols = [
        "base_half_spread",
        "sigma",
        "skew_coefficient",
        "prob_informed",
        "latency",
        "max_inventory",
    ]
    metric_cols = [
        "total_pnl",
        "pnl_sharpe",
        "max_drawdown",
        "fill_rate",
        "inventory_standard_deviation",
        "average_adverse_selection",
    ]
    grouped = results.groupby(group_cols, dropna=False)[metric_cols]
    aggregated = grouped.agg(["mean", "median", "std"]).reset_index()
    aggregated.columns = [
        "_".join(part for part in col if part) if isinstance(col, tuple) else col
        for col in aggregated.columns
    ]
    return aggregated


def metric_table_markdown(summary: dict[str, float], precision: int = 4) -> str:
    lines = ["| Metric | Value |", "|---|---:|"]
    for key, value in summary.items():
        if isinstance(value, float) and np.isfinite(value):
            rendered = f"{value:,.{precision}f}"
        else:
            rendered = str(value)
        lines.append(f"| `{key}` | {rendered} |")
    return "\n".join(lines)
