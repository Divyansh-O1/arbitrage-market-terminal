import unittest

from arbitrage import evaluate_route


class FakeExchange:
    def amount_to_precision(self, symbol, amount):
        return f"{amount:.3f}"


def make_book(exchange_id, name, bids, asks, limits=None):
    return {
        "exchange_id": exchange_id,
        "exchange": name,
        "symbol": "BTC/USDT",
        "bids": bids,
        "asks": asks,
        "market_limits": limits or {},
    }


class ArbitrageTests(unittest.TestCase):
    def setUp(self):
        self.clients = {"buy": FakeExchange(), "sell": FakeExchange()}
        self.buy = make_book("buy", "BuyVenue", [[99, 5]], [[100, 5]])
        self.sell = make_book("sell", "SellVenue", [[103, 5]], [[104, 5]])

    def test_profitable_route_respects_capital_including_buy_fee(self):
        route, reason = evaluate_route(self.buy, self.sell, 250, self.clients, 0.01, 0.01)
        self.assertIsNone(reason)
        self.assertIsNotNone(route)
        self.assertLessEqual(route["total_cost"], 250 + 1e-7)
        self.assertGreater(route["net_profit"], 0)

    def test_same_exchange_is_rejected(self):
        same = dict(self.sell, exchange_id="buy")
        route, reason = evaluate_route(self.buy, same, 250, self.clients, 0.001, 0.001)
        self.assertIsNone(route)
        self.assertEqual(reason, "same venue")

    def test_missing_adapter_is_rejected(self):
        route, reason = evaluate_route(self.buy, self.sell, 250, {}, 0.001, 0.001)
        self.assertIsNone(route)
        self.assertEqual(reason, "exchange adapter unavailable")

    def test_budget_below_minimum_notional_is_rejected(self):
        self.buy["market_limits"] = {"cost": {"min": 200}}
        route, reason = evaluate_route(self.buy, self.sell, 100, self.clients, 0.001, 0.001)
        self.assertIsNone(route)
        self.assertIn("minimum notional", reason)

    def test_insufficient_sell_depth_is_rejected(self):
        thin_sell = make_book(
            "sell", "SellVenue", [[103, 0.001]], [[104, 5]],
            {"amount": {"min": 0.01}},
        )
        route, reason = evaluate_route(self.buy, thin_sell, 250, self.clients, 0.001, 0.001)
        self.assertIsNone(route)
        self.assertEqual(reason, "sell venue below minimum amount")


if __name__ == "__main__":
    unittest.main()
