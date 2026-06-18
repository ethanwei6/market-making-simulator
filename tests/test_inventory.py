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
from market_making_simulator.simulator import Simulator


class InventorySimulationTest(unittest.TestCase):
    def test_no_trades_leave_cash_and_inventory_unchanged(self) -> None:
        config = SimulationConfig(
            market=MarketConfig(n_steps=50, sigma=0.0, random_seed=3),
            fair_value=FairValueConfig(model="perfect"),
            market_maker=MarketMakerConfig(),
            order_flow=OrderFlowConfig(prob_no_trade=1.0, prob_uninformed=0.0, prob_informed=0.0),
        )
        results = Simulator(config).run()
        self.assertTrue((results["inventory"] == 0).all())
        self.assertTrue((results["cash"] == 0.0).all())
        self.assertTrue((results["mtm_value"] == 0.0).all())

    def test_inventory_limit_is_respected(self) -> None:
        config = SimulationConfig(
            market=MarketConfig(n_steps=1_000, sigma=0.02, random_seed=9),
            fair_value=FairValueConfig(model="perfect"),
            market_maker=MarketMakerConfig(max_inventory=3),
            order_flow=OrderFlowConfig(prob_no_trade=0.0, prob_uninformed=1.0, prob_informed=0.0),
        )
        results = Simulator(config).run()
        self.assertLessEqual(results["inventory"].abs().max(), 3)


if __name__ == "__main__":
    unittest.main()

