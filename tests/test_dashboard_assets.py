from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DashboardAssetsTest(unittest.TestCase):
    def test_dashboard_files_exist(self) -> None:
        for relative_path in [
            "dashboard/index.html",
            "dashboard/styles.css",
            "dashboard/simulator.js",
        ]:
            self.assertTrue((ROOT / relative_path).exists(), relative_path)

    def test_dashboard_exposes_core_controls(self) -> None:
        script = (ROOT / "dashboard" / "simulator.js").read_text(encoding="utf-8")
        for control_id in [
            "sigma",
            "baseHalfSpread",
            "skewCoefficient",
            "inventoryPenalty",
            "maxInventory",
            "latency",
            "probInformed",
            "probNoTrade",
        ]:
            self.assertIn(f'id: "{control_id}"', script)


if __name__ == "__main__":
    unittest.main()

