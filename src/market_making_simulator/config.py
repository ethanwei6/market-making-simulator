from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


FairValueModel = Literal["perfect", "noisy", "stale", "ema"]


@dataclass(frozen=True)
class MarketConfig:
    initial_fair_value: float = 100.0
    n_steps: int = 50_000
    sigma: float = 0.02
    random_seed: int = 42
    mean_reversion_speed: float = 0.0
    long_run_mean: float | None = None

    def __post_init__(self) -> None:
        if self.n_steps <= 1:
            raise ValueError("n_steps must be greater than 1.")
        if self.sigma < 0:
            raise ValueError("sigma must be non-negative.")
        if self.mean_reversion_speed < 0:
            raise ValueError("mean_reversion_speed must be non-negative.")


@dataclass(frozen=True)
class FairValueConfig:
    model: FairValueModel = "noisy"
    noise: float = 0.01
    latency: int = 0
    alpha: float = 0.05

    def __post_init__(self) -> None:
        if self.noise < 0:
            raise ValueError("noise must be non-negative.")
        if self.latency < 0:
            raise ValueError("latency must be non-negative.")
        if not 0 < self.alpha <= 1:
            raise ValueError("alpha must be in (0, 1].")


@dataclass(frozen=True)
class MarketMakerConfig:
    base_half_spread: float = 0.03
    min_half_spread: float = 0.01
    volatility_multiplier: float = 1.0
    inventory_spread_penalty: float = 0.001
    skew_coefficient: float = 0.002
    max_inventory: int = 20
    max_allowed_drawdown: float = -100.0
    volatility_window: int = 100

    def __post_init__(self) -> None:
        if self.base_half_spread < 0:
            raise ValueError("base_half_spread must be non-negative.")
        if self.min_half_spread < 0:
            raise ValueError("min_half_spread must be non-negative.")
        if self.volatility_multiplier < 0:
            raise ValueError("volatility_multiplier must be non-negative.")
        if self.inventory_spread_penalty < 0:
            raise ValueError("inventory_spread_penalty must be non-negative.")
        if self.max_inventory <= 0:
            raise ValueError("max_inventory must be positive.")
        if self.max_allowed_drawdown > 0:
            raise ValueError("max_allowed_drawdown should be zero or negative.")
        if self.volatility_window <= 1:
            raise ValueError("volatility_window must be greater than 1.")


@dataclass(frozen=True)
class OrderFlowConfig:
    prob_no_trade: float = 0.40
    prob_uninformed: float = 0.50
    prob_informed: float = 0.10
    uninformed_fill_sensitivity: float = 0.08
    min_uninformed_fill_prob: float = 0.15

    def __post_init__(self) -> None:
        probabilities = [self.prob_no_trade, self.prob_uninformed, self.prob_informed]
        if any(prob < 0 for prob in probabilities):
            raise ValueError("Order-flow probabilities must be non-negative.")
        if abs(sum(probabilities) - 1.0) > 1e-9:
            raise ValueError("Order-flow probabilities must sum to 1.0.")
        if self.uninformed_fill_sensitivity <= 0:
            raise ValueError("uninformed_fill_sensitivity must be positive.")
        if not 0 <= self.min_uninformed_fill_prob <= 1:
            raise ValueError("min_uninformed_fill_prob must be in [0, 1].")


@dataclass(frozen=True)
class SimulationConfig:
    name: str = "base"
    market: MarketConfig = MarketConfig()
    fair_value: FairValueConfig = FairValueConfig()
    market_maker: MarketMakerConfig = MarketMakerConfig()
    order_flow: OrderFlowConfig = OrderFlowConfig()
    steps_per_day: int = 390

    def __post_init__(self) -> None:
        if self.steps_per_day <= 0:
            raise ValueError("steps_per_day must be positive.")

