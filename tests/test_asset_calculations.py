import unittest
from datetime import date, timedelta

from utils.asset_calculations import (
    calculate_maturity_value,
    is_interest_bearing_asset,
    is_stock_asset,
)


class AssetCalculationsTests(unittest.TestCase):
    def test_simple_interest_uses_invested_days_and_is_default(self):
        start = date(2025, 1, 1)
        end = start + timedelta(days=365)

        value = calculate_maturity_value(1000, 10, start, end)

        self.assertAlmostEqual(value, 1100)

    def test_compound_interest_can_be_enabled(self):
        start = date(2025, 1, 1)
        end = start + timedelta(days=365)

        value = calculate_maturity_value(1000, 10, start, end, compound_interest=True)

        self.assertAlmostEqual(value, 1000 * (1 + 0.10 / 4) ** 4)

    def test_days_before_investment_do_not_add_interest(self):
        start = date(2025, 1, 2)
        end = date(2025, 1, 1)

        self.assertEqual(calculate_maturity_value(1000, 10, start, end), 1000)

    def test_asset_type_detection_handles_labels_and_abbreviations(self):
        self.assertTrue(is_interest_bearing_asset("Fixed Deposit (FD)"))
        self.assertTrue(is_interest_bearing_asset("RD"))
        self.assertTrue(is_stock_asset("Stocks / Equity"))
        self.assertFalse(is_interest_bearing_asset("Stocks / Equity"))


if __name__ == "__main__":
    unittest.main()
