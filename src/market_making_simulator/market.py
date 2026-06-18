from __future__ import annotations

import numpy as np

from market_making_simulator.config import MarketConfig


def simulate_fair_value(config: MarketConfig) -> np.ndarray:
    """Simulate a random-walk or mean-reverting latent fair value."""
    rng = np.random.default_rng(config.random_seed)
    values = np.empty(config.n_steps, dtype=float)
    values[0] = config.initial_fair_value
    mean = config.initial_fair_value if config.long_run_mean is None else config.long_run_mean

    for t in range(1, config.n_steps):
        shock = config.sigma * rng.normal()
        reversion = config.mean_reversion_speed * (mean - values[t - 1])
        values[t] = values[t - 1] + reversion + shock

    return values

