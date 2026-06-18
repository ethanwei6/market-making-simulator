from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from market_making_simulator.config import MarketMakerConfig
from market_making_simulator.market_maker import MarketMaker


class QuoteLogicTest(unittest.TestCase):
    def test_bid_is_below_ask(self) -> None:
        maker = MarketMaker(MarketMakerConfig())
        quote = maker.make_quotes(100.0, inventory=0)
        self.assertIsNotNone(quote.bid)
        self.assertIsNotNone(quote.ask)
        self.assertLess(quote.bid, quote.ask)

    def test_positive_inventory_shifts_quotes_downward(self) -> None:
        maker = MarketMaker(
            MarketMakerConfig(inventory_spread_penalty=0.0, skew_coefficient=0.01)
        )
        flat = maker.make_quotes(100.0, inventory=0)
        long = maker.make_quotes(100.0, inventory=10)
        self.assertLess(long.bid, flat.bid)
        self.assertLess(long.ask, flat.ask)

    def test_negative_inventory_shifts_quotes_upward(self) -> None:
        maker = MarketMaker(
            MarketMakerConfig(inventory_spread_penalty=0.0, skew_coefficient=0.01)
        )
        flat = maker.make_quotes(100.0, inventory=0)
        short = maker.make_quotes(100.0, inventory=-10)
        self.assertGreater(short.bid, flat.bid)
        self.assertGreater(short.ask, flat.ask)

    def test_inventory_limit_disables_correct_side(self) -> None:
        maker = MarketMaker(MarketMakerConfig(max_inventory=5))
        long = maker.make_quotes(100.0, inventory=5)
        short = maker.make_quotes(100.0, inventory=-5)
        self.assertIsNone(long.bid)
        self.assertIsNotNone(long.ask)
        self.assertIsNotNone(short.bid)
        self.assertIsNone(short.ask)


if __name__ == "__main__":
    unittest.main()

