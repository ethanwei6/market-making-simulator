from __future__ import annotations

from market_making_simulator.order_flow import Order


def apply_trade(
    cash: float,
    inventory: int,
    order: Order,
    bid: float | None,
    ask: float | None,
) -> tuple[float, int, float | None]:
    if order == "customer_buy":
        if ask is None:
            return cash, inventory, None
        return cash + ask, inventory - 1, ask
    if order == "customer_sell":
        if bid is None:
            return cash, inventory, None
        return cash - bid, inventory + 1, bid
    return cash, inventory, None


def compute_mtm_value(cash: float, inventory: int, fair_value: float) -> float:
    return cash + inventory * fair_value


def compute_spread_capture(
    order: Order,
    trade_price: float | None,
    fair_value_estimate: float,
) -> float:
    if trade_price is None:
        return 0.0
    if order == "customer_buy":
        return trade_price - fair_value_estimate
    if order == "customer_sell":
        return fair_value_estimate - trade_price
    return 0.0


def compute_adverse_selection(
    order: Order,
    trade_price: float | None,
    next_fair_value: float,
) -> float:
    if trade_price is None:
        return 0.0
    if order == "customer_buy":
        return next_fair_value - trade_price
    if order == "customer_sell":
        return trade_price - next_fair_value
    return 0.0

