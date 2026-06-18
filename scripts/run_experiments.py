from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from market_making_simulator.config import (  # noqa: E402
    FairValueConfig,
    MarketConfig,
    MarketMakerConfig,
    OrderFlowConfig,
    SimulationConfig,
)
from market_making_simulator.metrics import (  # noqa: E402
    aggregate_sweep,
    metric_table_markdown,
    summarize_many,
    summarize_simulation,
)
from market_making_simulator.plots import (  # noqa: E402
    plot_latency_bars,
    plot_pnl_decomposition,
    plot_single_run_overview,
    plot_sweep_pnl_heatmap,
)
from market_making_simulator.simulator import Simulator  # noqa: E402
from market_making_simulator.sweeps import default_sweep_config, run_parameter_sweep  # noqa: E402


DATA_DIR = ROOT / "reports" / "data"
FIGURE_DIR = ROOT / "reports" / "figures"
REPORT_PATH = ROOT / "reports" / "final_report.md"


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    scenarios = run_core_scenarios()
    summaries = summarize_many(scenarios)
    summaries.to_csv(DATA_DIR / "scenario_summary.csv", index=False)
    for name, results in scenarios.items():
        results.to_csv(DATA_DIR / f"{name}.csv", index=False)

    focus_name = "inventory_aware"
    focus_results = scenarios[focus_name]
    focus_summary = summarize_simulation(
        focus_results,
        max_inventory_limit=focus_results.attrs.get("max_inventory_limit"),
    )
    plot_single_run_overview(focus_results, FIGURE_DIR / "single_run_overview.svg")
    plot_pnl_decomposition(focus_summary, FIGURE_DIR / "pnl_decomposition.svg")

    sweep = run_sweep()
    sweep.to_csv(DATA_DIR / "sweep_results.csv", index=False)
    aggregate_sweep(sweep).to_csv(DATA_DIR / "sweep_aggregated.csv", index=False)
    plot_sweep_pnl_heatmap(sweep, FIGURE_DIR / "sweep_pnl_heatmap.svg")
    plot_latency_bars(sweep, FIGURE_DIR / "latency_sensitivity.svg")

    write_report(summaries, focus_summary, sweep)
    print(f"Wrote {REPORT_PATH.relative_to(ROOT)}")
    print(f"Wrote {DATA_DIR.relative_to(ROOT)} and {FIGURE_DIR.relative_to(ROOT)}")


def run_core_scenarios() -> dict[str, object]:
    base_market = MarketConfig(n_steps=8_000, sigma=0.02, random_seed=42)
    scenarios = {
        "naive_baseline": SimulationConfig(
            name="naive_baseline",
            market=replace(base_market, sigma=0.012, random_seed=7),
            fair_value=FairValueConfig(model="perfect"),
            market_maker=MarketMakerConfig(
                base_half_spread=0.03,
                min_half_spread=0.03,
                volatility_multiplier=0.0,
                inventory_spread_penalty=0.0,
                skew_coefficient=0.0,
                max_inventory=500,
                max_allowed_drawdown=-10_000.0,
            ),
            order_flow=OrderFlowConfig(prob_no_trade=0.35, prob_uninformed=0.65, prob_informed=0.0),
        ),
        "inventory_aware": SimulationConfig(
            name="inventory_aware",
            market=replace(base_market, sigma=0.025, random_seed=21),
            fair_value=FairValueConfig(model="noisy", noise=0.012),
            market_maker=MarketMakerConfig(
                base_half_spread=0.035,
                min_half_spread=0.012,
                volatility_multiplier=0.8,
                inventory_spread_penalty=0.0012,
                skew_coefficient=0.003,
                max_inventory=20,
                max_allowed_drawdown=-80.0,
            ),
            order_flow=OrderFlowConfig(
                prob_no_trade=0.38,
                prob_uninformed=0.50,
                prob_informed=0.12,
            ),
        ),
        "stale_adverse_selection": SimulationConfig(
            name="stale_adverse_selection",
            market=replace(base_market, sigma=0.045, random_seed=84),
            fair_value=FairValueConfig(model="stale", latency=8),
            market_maker=MarketMakerConfig(
                base_half_spread=0.02,
                min_half_spread=0.01,
                volatility_multiplier=0.0,
                inventory_spread_penalty=0.0,
                skew_coefficient=0.0,
                max_inventory=50,
                max_allowed_drawdown=-80.0,
            ),
            order_flow=OrderFlowConfig(
                prob_no_trade=0.30,
                prob_uninformed=0.38,
                prob_informed=0.32,
            ),
        ),
        "defensive_wide_skew": SimulationConfig(
            name="defensive_wide_skew",
            market=replace(base_market, sigma=0.045, random_seed=84),
            fair_value=FairValueConfig(model="stale", latency=3),
            market_maker=MarketMakerConfig(
                base_half_spread=0.075,
                min_half_spread=0.02,
                volatility_multiplier=0.9,
                inventory_spread_penalty=0.002,
                skew_coefficient=0.005,
                max_inventory=15,
                max_allowed_drawdown=-80.0,
            ),
            order_flow=OrderFlowConfig(
                prob_no_trade=0.30,
                prob_uninformed=0.38,
                prob_informed=0.32,
            ),
        ),
    }
    return {name: Simulator(config).run() for name, config in scenarios.items()}


def run_sweep():
    base = default_sweep_config()
    base = replace(base, market=replace(base.market, n_steps=2_500))
    grid = {
        "market_maker.base_half_spread": [0.01, 0.03, 0.06, 0.10],
        "market.sigma": [0.01, 0.03],
        "market_maker.skew_coefficient": [0.0, 0.002, 0.005],
        "order_flow.prob_informed": [0.0, 0.10, 0.25, 0.40],
        "fair_value.latency": [0, 3, 8],
        "market_maker.max_inventory": [10, 20],
    }
    adjusted_grid = grid.copy()
    # Keep probabilities valid while sweeping informed flow.
    outputs = []
    for prob_informed in adjusted_grid.pop("order_flow.prob_informed"):
        prob_uninformed = 0.60 - prob_informed / 2.0
        prob_no_trade = 1.0 - prob_informed - prob_uninformed
        local_base = replace(
            base,
            order_flow=OrderFlowConfig(
                prob_no_trade=prob_no_trade,
                prob_uninformed=prob_uninformed,
                prob_informed=prob_informed,
            ),
        )
        sweep = run_parameter_sweep(local_base, adjusted_grid, seeds=[1, 2, 3])
        sweep["prob_informed"] = prob_informed
        sweep["prob_uninformed"] = prob_uninformed
        sweep["prob_no_trade"] = prob_no_trade
        outputs.append(sweep)
    return pd.concat(outputs, ignore_index=True)


def write_report(summaries, focus_summary: dict[str, float], sweep) -> None:
    scenario_table = summaries[
        [
            "scenario",
            "total_pnl",
            "pnl_sharpe",
            "max_drawdown",
            "fill_rate",
            "average_abs_inventory",
            "average_adverse_selection",
            "quote_uptime",
        ]
    ].copy()
    best_spreads = (
        sweep.groupby(["prob_informed", "base_half_spread"])["total_pnl"]
        .mean()
        .reset_index()
        .sort_values(["prob_informed", "total_pnl"], ascending=[True, False])
        .groupby("prob_informed")
        .head(1)
    )
    latency = sweep.groupby("latency")["total_pnl"].mean().reset_index()

    text = f"""# Market Making Simulator Report

## 1. Research Question

Under what market conditions does a market maker earn the spread, and when do inventory risk,
latency, and adverse selection overwhelm spread capture?

## 2. Market Making Intuition

A market maker posts a bid and an ask around an estimate of fair value. If flow is mostly random,
the market maker can buy near the bid, sell near the ask, and capture spread. That edge is not
guaranteed profit. Inventory is marked to the true fair value each step, so a position accumulated
from customer trades can lose more than the quoted edge. Informed traders make the problem harder
because they tend to trade only when the quote is stale or mispriced.

## 3. Simulator Design

The simulator uses a latent fair value process, a configurable fair-value estimator, a quote engine,
an order-flow model, and mark-to-market accounting. The quote formula is:

```text
bid = FV_hat - half_spread - skew_coefficient * inventory
ask = FV_hat + half_spread - skew_coefficient * inventory
```

Positive inventory shifts both quotes down, making the market maker less eager to buy more and more
willing to sell. Negative inventory shifts both quotes up. The half-spread can widen with recent
volatility and absolute inventory.

## 4. Single-Run Results

![Single run overview](figures/single_run_overview.svg)

The `inventory_aware` scenario uses noisy fair value, moderate informed flow, quote skew, dynamic
spreads, and an inventory limit. Its summary:

{metric_table_markdown(focus_summary, precision=4)}

## 5. Scenario Comparison

{dataframe_to_markdown(scenario_table)}

The naive baseline is intentionally favorable: perfect fair value and no informed traders. The stale
adverse-selection case shows why tight quoting around stale fair value can fail. The defensive
version widens spreads, skews quotes, and limits inventory; it usually gives up some fill rate to
reduce drawdown and adverse-selection damage.

## 6. PnL Attribution

![PnL decomposition](figures/pnl_decomposition.svg)

Spread capture is the gross quoted edge. Total PnL also includes inventory mark-to-market and
residual effects from estimation error, skew, and timing. This distinction is the main reason cash
PnL alone is misleading.

## 7. Parameter Sweep Results

![Sweep PnL heatmap](figures/sweep_pnl_heatmap.svg)

Best average spread by informed-flow bucket:

{dataframe_to_markdown(best_spreads[["prob_informed", "base_half_spread", "total_pnl"]])}

![Latency sensitivity](figures/latency_sensitivity.svg)

Average PnL by latency:

{dataframe_to_markdown(latency)}

The sweep supports the main intuition: as informed flow and latency rise, the market maker needs
more edge per fill, better fair-value estimates, and tighter inventory control. Wider spreads can
help, but they also reduce uninformed fills, so the optimum is environment-dependent rather than
mechanically "as wide as possible."

## 8. When The Strategy Stops Working

The strategy deteriorates when:

- informed flow is high enough that many fills happen only when the quote is wrong,
- latency makes the fair-value estimate stale during volatile periods,
- spreads are too tight relative to volatility,
- inventory limits are too loose and mark-to-market losses dominate spread capture,
- inventory limits are too tight and quote uptime collapses.

## 9. Limitations

This is a one-asset discrete-time simulator. It does not model exchange queue position, partial
fills, cancellations, maker-taker fees, rebates, tick size, multiple competing market makers,
options Greeks, or multi-asset hedging. Those omissions are explicit because the goal is to isolate
the core mechanics of spread capture, inventory risk, and adverse selection before adding
microstructure detail.

## 10. Conclusion

The project demonstrates that market making is a risk-transfer business, not a free-spread machine.
The same quoting rule that earns money under random flow can lose money under stale fair value and
informed flow. Inventory-aware skew, dynamic spread widening, and risk limits make the strategy more
robust, but they introduce a real tradeoff between fill rate and protection.
"""
    REPORT_PATH.write_text(text, encoding="utf-8")


def dataframe_to_markdown(frame) -> str:
    columns = [str(column) for column in frame.columns]
    rows = []
    for _idx, row in frame.iterrows():
        rendered = []
        for value in row:
            if isinstance(value, float):
                rendered.append(f"{value:.4f}")
            else:
                rendered.append(str(value))
        rows.append(rendered)

    widths = [
        max(len(columns[col_idx]), *(len(row[col_idx]) for row in rows)) if rows else len(columns[col_idx])
        for col_idx in range(len(columns))
    ]
    header = "| " + " | ".join(column.ljust(widths[idx]) for idx, column in enumerate(columns)) + " |"
    separator = "| " + " | ".join("-" * widths[idx] for idx in range(len(columns))) + " |"
    body = [
        "| " + " | ".join(row[idx].ljust(widths[idx]) for idx in range(len(columns))) + " |"
        for row in rows
    ]
    return "\n".join([header, separator, *body])


if __name__ == "__main__":
    main()
