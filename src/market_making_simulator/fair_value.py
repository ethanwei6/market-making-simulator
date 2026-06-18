from __future__ import annotations

import numpy as np

from market_making_simulator.config import FairValueConfig


def perfect_fair_value(fair_values: np.ndarray) -> np.ndarray:
    return fair_values.astype(float, copy=True)


def noisy_fair_value(fair_values: np.ndarray, noise: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return fair_values + rng.normal(0.0, noise, size=len(fair_values))


def stale_fair_value(fair_values: np.ndarray, latency: int) -> np.ndarray:
    if latency == 0:
        return perfect_fair_value(fair_values)
    estimates = np.empty_like(fair_values, dtype=float)
    estimates[:latency] = fair_values[0]
    estimates[latency:] = fair_values[:-latency]
    return estimates


def precompute_fair_value_estimates(
    fair_values: np.ndarray,
    config: FairValueConfig,
    seed: int,
) -> np.ndarray | None:
    if config.model == "perfect":
        return perfect_fair_value(fair_values)
    if config.model == "noisy":
        return noisy_fair_value(fair_values, config.noise, seed + 17)
    if config.model == "stale":
        return stale_fair_value(fair_values, config.latency)
    if config.model == "ema":
        return None
    raise ValueError(f"Unknown fair value model: {config.model}")


def update_ema_fair_value(
    previous_estimate: float,
    trade_price: float | None,
    alpha: float,
) -> float:
    if trade_price is None:
        return previous_estimate
    return alpha * trade_price + (1.0 - alpha) * previous_estimate

