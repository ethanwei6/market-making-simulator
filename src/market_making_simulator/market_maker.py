from __future__ import annotations

from dataclasses import dataclass

from market_making_simulator.config import MarketMakerConfig


@dataclass(frozen=True)
class Quote:
    bid: float | None
    ask: float | None
    half_spread: float
    inventory_skew: float

    @property
    def is_active(self) -> bool:
        return self.bid is not None or self.ask is not None


class MarketMaker:
    def __init__(self, config: MarketMakerConfig) -> None:
        self.config = config

    def compute_half_spread(self, recent_volatility: float, inventory: int) -> float:
        raw_half_spread = (
            self.config.base_half_spread
            + self.config.volatility_multiplier * recent_volatility
            + self.config.inventory_spread_penalty * abs(inventory)
        )
        return max(self.config.min_half_spread, raw_half_spread)

    def compute_inventory_skew(self, inventory: int) -> float:
        return self.config.skew_coefficient * inventory

    def make_quotes(
        self,
        fair_value_estimate: float,
        inventory: int,
        recent_volatility: float = 0.0,
        trading_enabled: bool = True,
    ) -> Quote:
        half_spread = self.compute_half_spread(recent_volatility, inventory)
        inventory_skew = self.compute_inventory_skew(inventory)

        if not trading_enabled:
            return Quote(None, None, half_spread, inventory_skew)

        bid = fair_value_estimate - half_spread - inventory_skew
        ask = fair_value_estimate + half_spread - inventory_skew

        if inventory >= self.config.max_inventory:
            bid = None
        if inventory <= -self.config.max_inventory:
            ask = None

        if bid is not None and ask is not None and bid >= ask:
            midpoint = (bid + ask) / 2.0
            bid = midpoint - self.config.min_half_spread
            ask = midpoint + self.config.min_half_spread

        return Quote(bid, ask, half_spread, inventory_skew)

    def should_stop_trading(self, drawdown: float) -> bool:
        return drawdown <= self.config.max_allowed_drawdown

