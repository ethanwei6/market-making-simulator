# Market Making Simulator Report

## 1. Research Question

Under what market conditions does a market maker earn the spread, and when do inventory risk,
latency, and adverse selection overwhelm spread capture?

## 2. Market Making Intuition

A market maker posts a bid and an ask around an estimate of fair value. If flow is mostly random,
the market maker can buy near the bid, sell near the ask, and capture spread. That edge is not
guaranteed profit. Inventory is marked to the true fair value each step, so a position accumulated
from customer trades can lose more than the quoted edge. Informed traders make the problem harder
because they tend to trade only when the quote is stale or mispriced.

## 3. Simulator Design

The simulator uses a latent fair value process, a configurable fair-value estimator, a quote engine,
an order-flow model, and mark-to-market accounting. The quote formula is:

```text
bid = FV_hat - half_spread - skew_coefficient * inventory
ask = FV_hat + half_spread - skew_coefficient * inventory
```

Positive inventory shifts both quotes down, making the market maker less eager to buy more and more
willing to sell. Negative inventory shifts both quotes up. The half-spread can widen with recent
volatility and absolute inventory.

## 4. Single-Run Results

![Single run overview](figures/single_run_overview.svg)

The `inventory_aware` scenario uses noisy fair value, moderate informed flow, quote skew, dynamic
spreads, and an inventory limit. Its summary:

| Metric | Value |
|---|---:|
| `total_pnl` | 132.8262 |
| `mean_pnl_per_step` | 0.0166 |
| `pnl_volatility` | 0.2854 |
| `pnl_sharpe` | 1.1487 |
| `max_drawdown` | -13.1859 |
| `mean_inventory` | 7.5769 |
| `average_abs_inventory` | 9.5739 |
| `max_inventory` | 20.0000 |
| `inventory_standard_deviation` | 8.5005 |
| `number_of_trades` | 2,083.0000 |
| `fill_rate` | 0.2604 |
| `average_spread_captured` | 0.0644 |
| `total_spread_capture` | 134.1399 |
| `total_inventory_pnl` | -0.3720 |
| `average_adverse_selection` | -0.0648 |
| `total_adverse_selection` | -134.9440 |
| `percentage_time_at_inventory_limit` | 0.0271 |
| `quote_uptime` | 1.0000 |
| `bid_hit_count` | 1,051.0000 |
| `ask_lift_count` | 1,032.0000 |
| `residual_pnl` | -0.9417 |

## 5. Scenario Comparison

| scenario                | total_pnl | pnl_sharpe | max_drawdown | fill_rate | average_abs_inventory | average_adverse_selection | quote_uptime |
| ----------------------- | --------- | ---------- | ------------ | --------- | --------------------- | ------------------------- | ------------ |
| naive_baseline          | 30.8092   | 0.1116     | -93.3591     | 0.4859    | 50.0876               | -0.0300                   | 1.0000       |
| inventory_aware         | 132.8262  | 1.1487     | -13.1859     | 0.2604    | 9.5739                | -0.0648                   | 1.0000       |
| stale_adverse_selection | -99.3141  | -0.1507    | -276.2610    | 0.1129    | 34.6250               | 0.0377                    | 0.1953       |
| defensive_wide_skew     | 107.5566  | 1.3555     | -11.2728     | 0.1665    | 3.2729                | -0.0803                   | 1.0000       |

The naive baseline is intentionally favorable: perfect fair value and no informed traders. The stale
adverse-selection case shows why tight quoting around stale fair value can fail. The defensive
version widens spreads, skews quotes, and limits inventory; it usually gives up some fill rate to
reduce drawdown and adverse-selection damage.

## 6. PnL Attribution

![PnL decomposition](figures/pnl_decomposition.svg)

Spread capture is the gross quoted edge. Total PnL also includes inventory mark-to-market and
residual effects from estimation error, skew, and timing. This distinction is the main reason cash
PnL alone is misleading.

## 7. Parameter Sweep Results

![Sweep PnL heatmap](figures/sweep_pnl_heatmap.svg)

Best average spread by informed-flow bucket:

| prob_informed | base_half_spread | total_pnl |
| ------------- | ---------------- | --------- |
| 0.0000        | 0.1000           | 55.9149   |
| 0.1000        | 0.1000           | 50.6516   |
| 0.2500        | 0.0600           | 47.1532   |
| 0.4000        | 0.1000           | 36.1387   |

![Latency sensitivity](figures/latency_sensitivity.svg)

Average PnL by latency:

| latency | total_pnl |
| ------- | --------- |
| 0.0000  | 38.8214   |
| 3.0000  | 36.2983   |
| 8.0000  | 32.8049   |

The sweep supports the main intuition: as informed flow and latency rise, the market maker needs
more edge per fill, better fair-value estimates, and tighter inventory control. Wider spreads can
help, but they also reduce uninformed fills, so the optimum is environment-dependent rather than
mechanically "as wide as possible."

## 8. When The Strategy Stops Working

The strategy deteriorates when:

- informed flow is high enough that many fills happen only when the quote is wrong,
- latency makes the fair-value estimate stale during volatile periods,
- spreads are too tight relative to volatility,
- inventory limits are too loose and mark-to-market losses dominate spread capture,
- inventory limits are too tight and quote uptime collapses.

## 9. Limitations

This is a one-asset discrete-time simulator. It does not model exchange queue position, partial
fills, cancellations, maker-taker fees, rebates, tick size, multiple competing market makers,
options Greeks, or multi-asset hedging. Those omissions are explicit because the goal is to isolate
the core mechanics of spread capture, inventory risk, and adverse selection before adding
microstructure detail.

## 10. Conclusion

The project demonstrates that market making is a risk-transfer business, not a free-spread machine.
The same quoting rule that earns money under random flow can lose money under stale fair value and
informed flow. Inventory-aware skew, dynamic spread widening, and risk limits make the strategy more
robust, but they introduce a real tradeoff between fill rate and protection.
