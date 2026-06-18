# Market Making Simulator

Interactive market-making research lab for learning how bid/ask spread capture, inventory risk,
latency, adverse selection, and risk limits interact.

The project is built around a simple but important idea:

> A market maker does not earn the spread for free. The spread compensates for volatility,
> stale quotes, informed flow, and the risk of holding inventory.

## Highlights

- Reusable Python simulator with deterministic random seeds.
- Interactive browser dashboard for live learning and parameter exploration.
- Inventory-aware quote skew and dynamic spread widening.
- Informed and uninformed order-flow models.
- Stale and noisy fair-value estimates.
- Mark-to-market PnL, spread capture, inventory PnL, drawdown, and adverse-selection diagnostics.
- Monte Carlo parameter sweeps across spread width, volatility, latency, informed flow, skew, and
  inventory limits.
- Unit tests for quote logic, inventory limits, trade accounting, PnL, scenario behavior, and
  dashboard assets.

## Demo

Run the dashboard locally:

```bash
python3 -m http.server 8765
```

Then open:

```text
http://127.0.0.1:8765/dashboard/
```

Use the dashboard to:

- watch fair value, estimated fair value, bid, and ask move live,
- see how inventory changes after customer buys and sells,
- observe PnL split into spread capture, inventory PnL, and adverse selection,
- adjust volatility, spread width, quote skew, latency, informed flow, and inventory limits,
- read live explanations of why each trade helped or hurt the market maker.

## Example Research Output

Single-run overview:

![Single run overview](reports/figures/single_run_overview.svg)

Parameter sweep heatmap:

![Sweep PnL heatmap](reports/figures/sweep_pnl_heatmap.svg)

Full writeup:

- [Final report](reports/final_report.md)
- [Scenario summary CSV](reports/data/scenario_summary.csv)
- [Monte Carlo sweep CSV](reports/data/sweep_results.csv)

## Core Model

The market maker quotes around an estimated fair value:

```text
bid = fair_value_estimate - half_spread - inventory_skew
ask = fair_value_estimate + half_spread - inventory_skew
```

Inventory skew shifts both quotes based on the current position:

```text
inventory_skew = skew_coefficient * inventory
```

If the market maker is long, quotes shift lower to discourage more buying and encourage selling.
If the market maker is short, quotes shift higher to encourage buying back inventory.

The half-spread can widen as volatility and inventory risk increase:

```text
half_spread =
  base_half_spread
  + volatility_multiplier * recent_volatility
  + inventory_spread_penalty * abs(inventory)
```

PnL is marked to the hidden true fair value:

```text
mark_to_market_pnl = cash + inventory * fair_value
```

That accounting choice is deliberate. Cash alone can look good while the inventory book is losing
money.

## Quickstart

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python scripts/run_experiments.py
python -m pytest
```

CLI smoke run:

```bash
market-making-sim --steps 1000 --sigma 0.02 --seed 42
```

## Python Usage

```python
from market_making_simulator.config import (
    FairValueConfig,
    MarketConfig,
    MarketMakerConfig,
    OrderFlowConfig,
    SimulationConfig,
)
from market_making_simulator.metrics import summarize_simulation
from market_making_simulator.simulator import Simulator

config = SimulationConfig(
    name="latency_adverse_selection",
    market=MarketConfig(n_steps=10_000, sigma=0.03, random_seed=42),
    fair_value=FairValueConfig(model="stale", latency=5),
    market_maker=MarketMakerConfig(
        base_half_spread=0.04,
        skew_coefficient=0.003,
        inventory_spread_penalty=0.001,
        max_inventory=20,
    ),
    order_flow=OrderFlowConfig(
        prob_no_trade=0.35,
        prob_uninformed=0.45,
        prob_informed=0.20,
    ),
)

results = Simulator(config).run()
summary = summarize_simulation(results, max_inventory_limit=config.market_maker.max_inventory)

print(summary["total_pnl"])
print(summary["max_drawdown"])
print(summary["fill_rate"])
```

## Repository Layout

```text
market_making_simulator/
  dashboard/                  # Static interactive dashboard
  reports/
    data/                     # Reproducible scenario and sweep outputs
    figures/                  # SVG charts used by the report and README
    final_report.md
  scripts/
    run_experiments.py         # Regenerates report artifacts
  src/market_making_simulator/
    accounting.py              # Cash, inventory, and mark-to-market PnL
    config.py                  # Typed simulation configs
    fair_value.py              # Perfect, noisy, stale, and EMA estimators
    market.py                  # Latent fair-value process
    market_maker.py            # Quote construction and risk controls
    metrics.py                 # Summary metrics and sweep aggregation
    order_flow.py              # Informed and uninformed flow
    plots.py                   # Dependency-light SVG chart writer
    simulator.py               # Single-run simulation loop
    sweeps.py                  # Monte Carlo parameter sweeps
  tests/                       # Unit and scenario tests
```

## What This Demonstrates

This project is meant to be discussed in quant trading and market-making interviews. It demonstrates
that:

- spread capture is not the same as total PnL,
- inventory risk can overwhelm small per-trade edge,
- stale quotes are vulnerable to informed flow,
- quote skew helps manage inventory,
- wider spreads protect the market maker but reduce fill rate,
- risk limits can reduce drawdown while lowering quote uptime.

## Limitations

This is a one-asset, discrete-time simulator. It intentionally does not model queue position,
partial fills, maker-taker fees, rebates, order cancellations, tick size, multiple competing market
makers, options Greeks, or multi-asset hedging. Those would be natural extensions, but the current
version focuses on making the core economics visible and testable.

