from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from market_making_simulator.config import (
    FairValueConfig,
    MarketConfig,
    MarketMakerConfig,
    OrderFlowConfig,
    SimulationConfig,
)
from market_making_simulator.metrics import summarize_simulation
from market_making_simulator.simulator import Simulator


class ScenarioBehaviorTest(unittest.TestCase):
    def test_zero_volatility_random_flow_earns_spread(self) -> None:
        config = SimulationConfig(
            name="zero_vol_spread_capture",
            market=MarketConfig(n_steps=3_000, sigma=0.0, random_seed=11),
            fair_value=FairValueConfig(model="perfect"),
            market_maker=MarketMakerConfig(
                base_half_spread=0.05,
                min_half_spread=0.05,
                volatility_multiplier=0.0,
                inventory_spread_penalty=0.0,
                skew_coefficient=0.0,
                max_inventory=500,
                max_allowed_drawdown=-10_000.0,
            ),
            order_flow=OrderFlowConfig(
                prob_no_trade=0.20,
                prob_uninformed=0.80,
                prob_informed=0.0,
            ),
        )
        results = Simulator(config).run()
        summary = summarize_simulation(results, max_inventory_limit=config.market_maker.max_inventory)
        self.assertGreater(summary["total_pnl"], 50.0)
        self.assertAlmostEqual(summary["total_pnl"], summary["total_spread_capture"], places=8)

    def test_high_informed_flow_with_stale_quotes_deteriorates_pnl(self) -> None:
        neutral = SimulationConfig(
            name="neutral",
            market=MarketConfig(n_steps=4_000, sigma=0.04, random_seed=17),
            fair_value=FairValueConfig(model="perfect"),
            market_maker=MarketMakerConfig(
                base_half_spread=0.025,
                min_half_spread=0.01,
                volatility_multiplier=0.0,
                inventory_spread_penalty=0.0,
                skew_coefficient=0.0,
                max_inventory=200,
                max_allowed_drawdown=-10_000.0,
            ),
            order_flow=OrderFlowConfig(
                prob_no_trade=0.30,
                prob_uninformed=0.70,
                prob_informed=0.0,
            ),
        )
        adverse = SimulationConfig(
            name="adverse",
            market=MarketConfig(n_steps=4_000, sigma=0.04, random_seed=17),
            fair_value=FairValueConfig(model="stale", latency=8),
            market_maker=neutral.market_maker,
            order_flow=OrderFlowConfig(
                prob_no_trade=0.30,
                prob_uninformed=0.25,
                prob_informed=0.45,
            ),
        )
        neutral_summary = summarize_simulation(
            Simulator(neutral).run(),
            max_inventory_limit=neutral.market_maker.max_inventory,
        )
        adverse_summary = summarize_simulation(
            Simulator(adverse).run(),
            max_inventory_limit=adverse.market_maker.max_inventory,
        )
        self.assertLess(adverse_summary["total_pnl"], neutral_summary["total_pnl"] * 0.5)
        self.assertGreater(adverse_summary["average_adverse_selection"], 0.0)


if __name__ == "__main__":
    unittest.main()
