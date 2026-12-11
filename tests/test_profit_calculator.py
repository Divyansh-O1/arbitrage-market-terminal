import unittest

from profit_calculator import calculate_execution, calculate_net_profit, max_quantity_for_quote


class ProfitCalculatorTests(unittest.TestCase):
    def test_walks_multiple_order_book_levels(self):
        result = calculate_execution([[100, 1, 7], [102, 2, 4]], 2)
        self.assertAlmostEqual(result["value"], 202)
        self.assertAlmostEqual(result["average_price"], 101)

    def test_rejects_insufficient_depth(self):
        self.assertIsNone(calculate_execution([[100, 0.5]], 1))

    def test_quote_budget_walks_asks(self):
        quantity = max_quantity_for_quote([[100, 1], [110, 2]], 150)
        self.assertAlmostEqual(quantity, 1 + 50 / 110)

    def test_fee_and_net_profit_math(self):
        result = calculate_net_profit(100, 103, 0.01, 0.01)
        self.assertAlmostEqual(result["buy_fee"], 1)
        self.assertAlmostEqual(result["sell_fee"], 1.03)
        self.assertAlmostEqual(result["net_profit"], 0.97)

    def test_invalid_fee_is_rejected(self):
        with self.assertRaises(ValueError):
            calculate_net_profit(100, 101, 1.2, 0.001)


if __name__ == "__main__":
    unittest.main()
