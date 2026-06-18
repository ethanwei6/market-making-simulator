from __future__ import annotations

import math
from typing import Literal

import numpy as np

from market_making_simulator.config import OrderFlowConfig
from market_making_simulator.market_maker import Quote


Order = Literal["customer_buy", "customer_sell", "none"]


class OrderFlowModel:
    def __init__(self, config: OrderFlowConfig) -> None:
        self.config = config

    def sample_order(
        self,
        fair_value: float,
        fair_value_estimate: float,
        quote: Quote,
        rng: np.random.Generator,
    ) -> Order:
        if quote.bid is None and quote.ask is None:
            return "none"

        draw = rng.random()
        if draw < self.config.prob_no_trade:
            return "none"
        if draw < self.config.prob_no_trade + self.config.prob_uninformed:
            return self.sample_uninformed_order(quote, fair_value_estimate, rng)
        return self.sample_informed_order(fair_value, quote)

    def sample_uninformed_order(
        self,
        quote: Quote,
        fair_value_estimate: float,
        rng: np.random.Generator,
    ) -> Order:
        quoted_half_spread = quote.half_spread
        fill_prob = self.config.min_uninformed_fill_prob + (
            1.0 - self.config.min_uninformed_fill_prob
        ) * math.exp(-quoted_half_spread / self.config.uninformed_fill_sensitivity)
        if rng.random() > fill_prob:
            return "none"

        wants_to_buy = rng.random() < 0.5
        if wants_to_buy and quote.ask is not None:
            return "customer_buy"
        if not wants_to_buy and quote.bid is not None:
            return "customer_sell"

        if quote.ask is not None and quote.bid is None:
            return "customer_buy"
        if quote.bid is not None and quote.ask is None:
            return "customer_sell"
        return "none"

    def sample_informed_order(self, fair_value: float, quote: Quote) -> Order:
        if quote.ask is not None and fair_value > quote.ask:
            return "customer_buy"
        if quote.bid is not None and fair_value < quote.bid:
            return "customer_sell"
        return "none"

