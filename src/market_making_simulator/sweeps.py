from __future__ import annotations

from dataclasses import replace
from itertools import product
from typing import Any

import pandas as pd

from market_making_simulator.config import (
    FairValueConfig,
    MarketConfig,
    MarketMakerConfig,
    SimulationConfig,
)
from market_making_simulator.metrics import summarize_simulation
from market_making_simulator.simulator import Simulator


def with_parameter(config: SimulationConfig, dotted_name: str, value: Any) -> SimulationConfig:
    section, field = dotted_name.split(".", maxsplit=1)
    if section == "market":
        return replace(config, market=replace(config.market, **{field: value}))
    if section == "fair_value":
        return replace(config, fair_value=replace(config.fair_value, **{field: value}))
    if section == "market_maker":
        return replace(config, market_maker=replace(config.market_maker, **{field: value}))
    if section == "order_flow":
        return replace(config, order_flow=replace(config.order_flow, **{field: value}))
    raise ValueError(f"Unknown config section: {section}")


def with_parameters(config: SimulationConfig, params: dict[str, Any]) -> SimulationConfig:
    updated = config
    for name, value in params.items():
        updated = with_parameter(updated, name, value)
    return updated


def run_parameter_sweep(
    base_config: SimulationConfig,
    parameter_grid: dict[str, list[Any]],
    *,
    seeds: list[int],
) -> pd.DataFrame:
    keys = list(parameter_grid)
    rows = []
    for values in product(*(parameter_grid[key] for key in keys)):
        params = dict(zip(keys, values))
        for seed in seeds:
            config = with_parameters(base_config, params)
            config = replace(
                config,
                name="sweep",
                market=replace(config.market, random_seed=seed),
            )
            results = Simulator(config).run()
            summary = summarize_simulation(
                results,
                max_inventory_limit=config.market_maker.max_inventory,
                steps_per_day=config.steps_per_day,
            )
            row = _flatten_config(config)
            row["seed"] = seed
            row.update(summary)
            rows.append(row)
    return pd.DataFrame(rows)


def _flatten_config(config: SimulationConfig) -> dict[str, Any]:
    return {
        "scenario": config.name,
        "n_steps": config.market.n_steps,
        "sigma": config.market.sigma,
        "fair_value_model": config.fair_value.model,
        "fair_value_noise": config.fair_value.noise,
        "latency": config.fair_value.latency,
        "base_half_spread": config.market_maker.base_half_spread,
        "min_half_spread": config.market_maker.min_half_spread,
        "volatility_multiplier": config.market_maker.volatility_multiplier,
        "inventory_spread_penalty": config.market_maker.inventory_spread_penalty,
        "skew_coefficient": config.market_maker.skew_coefficient,
        "max_inventory": config.market_maker.max_inventory,
        "prob_no_trade": config.order_flow.prob_no_trade,
        "prob_uninformed": config.order_flow.prob_uninformed,
        "prob_informed": config.order_flow.prob_informed,
    }


def default_sweep_config() -> SimulationConfig:
    return SimulationConfig(
        name="sweep",
        market=MarketConfig(n_steps=4_000, sigma=0.02, random_seed=1),
        fair_value=FairValueConfig(model="stale", latency=0, noise=0.01),
        market_maker=MarketMakerConfig(
            base_half_spread=0.03,
            min_half_spread=0.01,
            volatility_multiplier=0.8,
            inventory_spread_penalty=0.001,
            skew_coefficient=0.002,
            max_inventory=20,
            max_allowed_drawdown=-50.0,
        ),
    )

