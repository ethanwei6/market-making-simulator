from __future__ import annotations

import math

import numpy as np
import pandas as pd

from market_making_simulator.accounting import (
    apply_trade,
    compute_adverse_selection,
    compute_mtm_value,
    compute_spread_capture,
)
from market_making_simulator.config import SimulationConfig
from market_making_simulator.fair_value import (
    precompute_fair_value_estimates,
    update_ema_fair_value,
)
from market_making_simulator.market import simulate_fair_value
from market_making_simulator.market_maker import MarketMaker
from market_making_simulator.order_flow import OrderFlowModel


class Simulator:
    def __init__(self, config: SimulationConfig) -> None:
        self.config = config
        self.market_maker = MarketMaker(config.market_maker)
        self.order_flow = OrderFlowModel(config.order_flow)
        self.rng = np.random.default_rng(config.market.random_seed + 10_003)

    def run(self) -> pd.DataFrame:
        fair_values = simulate_fair_value(self.config.market)
        precomputed_estimates = precompute_fair_value_estimates(
            fair_values,
            self.config.fair_value,
            self.config.market.random_seed,
        )

        cash = 0.0
        inventory = 0
        mtm_value = 0.0
        running_max = 0.0
        trading_enabled = True
        ema_estimate = self.config.market.initial_fair_value
        rows: list[dict[str, float | int | str | bool | None]] = []

        fair_value_changes = np.diff(fair_values, prepend=fair_values[0])

        for t, fair_value in enumerate(fair_values):
            previous_fair_value = fair_values[t - 1] if t > 0 else fair_value
            previous_mtm_value = mtm_value
            inventory_start = inventory

            if precomputed_estimates is None:
                fair_value_estimate = ema_estimate
            else:
                fair_value_estimate = float(precomputed_estimates[t])

            recent_volatility = self._recent_volatility(fair_value_changes, t)
            quote = self.market_maker.make_quotes(
                fair_value_estimate,
                inventory,
                recent_volatility,
                trading_enabled,
            )

            order = self.order_flow.sample_order(fair_value, fair_value_estimate, quote, self.rng)
            cash, inventory, trade_price = apply_trade(cash, inventory, order, quote.bid, quote.ask)

            if trade_price is None:
                order = "none"

            next_fair_value = fair_values[t + 1] if t + 1 < len(fair_values) else fair_value
            mtm_value = compute_mtm_value(cash, inventory, fair_value)
            pnl_change = mtm_value - previous_mtm_value
            inventory_pnl = inventory_start * (fair_value - previous_fair_value)
            spread_capture = compute_spread_capture(order, trade_price, fair_value_estimate)
            adverse_selection = compute_adverse_selection(order, trade_price, next_fair_value)

            running_max = max(running_max, mtm_value)
            drawdown = mtm_value - running_max
            risk_stopped = self.market_maker.should_stop_trading(drawdown)
            if risk_stopped:
                trading_enabled = False

            rows.append(
                {
                    "t": t,
                    "fair_value": fair_value,
                    "fair_value_estimate": fair_value_estimate,
                    "bid": quote.bid,
                    "ask": quote.ask,
                    "half_spread": quote.half_spread,
                    "inventory_skew": quote.inventory_skew,
                    "recent_volatility": recent_volatility,
                    "order": order,
                    "trade_price": trade_price,
                    "cash": cash,
                    "inventory": inventory,
                    "inventory_start": inventory_start,
                    "mtm_value": mtm_value,
                    "pnl_change": pnl_change,
                    "spread_capture": spread_capture,
                    "inventory_pnl": inventory_pnl,
                    "adverse_selection": adverse_selection,
                    "drawdown": drawdown,
                    "trading_enabled": trading_enabled,
                    "risk_stopped": risk_stopped,
                }
            )

            if self.config.fair_value.model == "ema":
                ema_estimate = update_ema_fair_value(
                    ema_estimate,
                    trade_price,
                    self.config.fair_value.alpha,
                )

        result = pd.DataFrame(rows)
        result.attrs["scenario"] = self.config.name
        result.attrs["max_inventory_limit"] = self.config.market_maker.max_inventory
        result.attrs["steps_per_day"] = self.config.steps_per_day
        return result

    def _recent_volatility(self, fair_value_changes: np.ndarray, t: int) -> float:
        window = self.config.market_maker.volatility_window
        if t <= 1:
            return 0.0
        start = max(1, t - window + 1)
        sample = fair_value_changes[start : t + 1]
        if len(sample) <= 1:
            return 0.0
        volatility = float(np.std(sample, ddof=1))
        if math.isnan(volatility):
            return 0.0
        return volatility

