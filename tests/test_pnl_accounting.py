from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from market_making_simulator.accounting import apply_trade, compute_mtm_value


class PnlAccountingTest(unittest.TestCase):
    def test_customer_sell_decreases_cash_and_increases_inventory(self) -> None:
        cash, inventory, trade_price = apply_trade(
            cash=0.0,
            inventory=0,
            order="customer_sell",
            bid=99.0,
            ask=101.0,
        )
        self.assertEqual(cash, -99.0)
        self.assertEqual(inventory, 1)
        self.assertEqual(trade_price, 99.0)
        self.assertEqual(compute_mtm_value(cash, inventory, 100.0), 1.0)

    def test_customer_buy_increases_cash_and_decreases_inventory(self) -> None:
        cash, inventory, trade_price = apply_trade(
            cash=-99.0,
            inventory=1,
            order="customer_buy",
            bid=99.0,
            ask=101.0,
        )
        self.assertEqual(cash, 2.0)
        self.assertEqual(inventory, 0)
        self.assertEqual(trade_price, 101.0)
        self.assertEqual(compute_mtm_value(cash, inventory, 100.0), 2.0)

    def test_mark_to_market_uses_cash_plus_inventory_times_fair_value(self) -> None:
        self.assertEqual(compute_mtm_value(cash=-250.0, inventory=3, fair_value=101.5), 54.5)


if __name__ == "__main__":
    unittest.main()

