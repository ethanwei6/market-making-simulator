from __future__ import annotations

import argparse
from pathlib import Path

from market_making_simulator.config import SimulationConfig
from market_making_simulator.metrics import summarize_simulation
from market_making_simulator.simulator import Simulator


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the market-making simulator.")
    parser.add_argument("--steps", type=int, default=10_000, help="Number of simulation steps.")
    parser.add_argument("--sigma", type=float, default=0.02, help="Per-step fair-value volatility.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    parser.add_argument("--output", type=Path, default=None, help="Optional CSV output path.")
    args = parser.parse_args()

    config = SimulationConfig()
    config = config.__class__(
        name="cli_run",
        market=config.market.__class__(
            initial_fair_value=config.market.initial_fair_value,
            n_steps=args.steps,
            sigma=args.sigma,
            random_seed=args.seed,
        ),
        fair_value=config.fair_value,
        market_maker=config.market_maker,
        order_flow=config.order_flow,
        steps_per_day=config.steps_per_day,
    )
    results = Simulator(config).run()
    summary = summarize_simulation(results, max_inventory_limit=config.market_maker.max_inventory)
    for key, value in summary.items():
        print(f"{key}: {value:.6f}")
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        results.to_csv(args.output, index=False)


if __name__ == "__main__":
    main()

