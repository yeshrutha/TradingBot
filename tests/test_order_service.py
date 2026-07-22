"""Offline tests for exchange validation and order payload construction."""

import logging
import unittest
from typing import Any

from bot.exceptions import ValidationError
from bot.orders import OrderService
from bot.validators import validate_order_request


class FakeClient:
    """Capture client calls without making an HTTP request."""

    def __init__(self) -> None:
        self.submitted_params: dict[str, str] | None = None

    def get_exchange_info(self) -> dict[str, Any]:
        return {
            "symbols": [
                {
                    "symbol": "BTCUSDT",
                    "status": "TRADING",
                    "filters": [
                        {
                            "filterType": "LOT_SIZE",
                            "minQty": "0.001",
                            "maxQty": "100",
                            "stepSize": "0.001",
                        },
                        {
                            "filterType": "PRICE_FILTER",
                            "minPrice": "1",
                            "maxPrice": "1000000",
                            "tickSize": "0.10",
                        },
                    ],
                }
            ]
        }

    def create_order(self, params: dict[str, str]) -> dict[str, Any]:
        self.submitted_params = params
        return {"orderId": 1, "status": "NEW", "executedQty": "0", "avgPrice": "0"}


class OrderServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = FakeClient()
        self.service = OrderService(
            self.client, logging.getLogger("test_order_service")
        )

    def test_market_order_payload_does_not_include_limit_fields(self) -> None:
        order = validate_order_request("BTCUSDT", "BUY", "MARKET", "0.001", None)
        self.service.place_order(order)
        self.assertEqual(self.client.submitted_params["type"], "MARKET")
        self.assertNotIn("price", self.client.submitted_params)
        self.assertNotIn("timeInForce", self.client.submitted_params)

    def test_limit_order_payload_includes_price_and_gtc(self) -> None:
        order = validate_order_request("BTCUSDT", "SELL", "LIMIT", "0.001", "60000.10")
        self.service.place_order(order)
        self.assertEqual(self.client.submitted_params["price"], "60000.10")
        self.assertEqual(self.client.submitted_params["timeInForce"], "GTC")

    def test_invalid_symbol_is_rejected_before_order_submission(self) -> None:
        order = validate_order_request("ETHUSDT", "BUY", "MARKET", "0.001", None)
        with self.assertRaisesRegex(ValidationError, "Invalid symbol"):
            self.service.place_order(order)
        self.assertIsNone(self.client.submitted_params)


if __name__ == "__main__":
    unittest.main()
