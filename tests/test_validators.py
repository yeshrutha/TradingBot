"""Focused regression tests for offline input validation."""

import unittest

from bot.exceptions import ValidationError
from bot.validators import validate_order_request


class ValidatorTests(unittest.TestCase):
    def test_limit_order_is_normalized(self) -> None:
        order = validate_order_request("btcusdt", "buy", "limit", "0.001", "60000")
        self.assertEqual(order.symbol, "BTCUSDT")
        self.assertEqual(order.side, "BUY")
        self.assertEqual(order.order_type, "LIMIT")
        self.assertEqual(str(order.price), "60000")

    def test_limit_order_needs_price(self) -> None:
        with self.assertRaisesRegex(ValidationError, "price is required"):
            validate_order_request("BTCUSDT", "BUY", "LIMIT", "0.001", None)

    def test_negative_quantity_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValidationError, "quantity must be greater"):
            validate_order_request("BTCUSDT", "BUY", "MARKET", "-1", None)

    def test_invalid_side_and_order_type_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValidationError, "side must be"):
            validate_order_request("BTCUSDT", "HOLD", "MARKET", "1", None)
        with self.assertRaisesRegex(ValidationError, "order type must be"):
            validate_order_request("BTCUSDT", "BUY", "STOP", "1", None)


if __name__ == "__main__":
    unittest.main()
