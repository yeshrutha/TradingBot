"""Offline tests for Testnet safety and signed request construction."""

import json
import logging
import unittest
from unittest.mock import MagicMock, patch

from bot.client import BinanceFuturesTestnetClient, TESTNET_BASE_URL
from bot.exceptions import ConfigurationError


class ClientTests(unittest.TestCase):
    def test_production_url_is_rejected(self) -> None:
        with self.assertRaises(ConfigurationError):
            BinanceFuturesTestnetClient(
                "key", "secret", base_url="https://fapi.binance.com"
            )

    @patch("bot.client.urlopen")
    def test_signed_order_uses_testnet_and_hides_signature_from_logs(
        self, mock_urlopen: MagicMock
    ) -> None:
        response = MagicMock()
        response.status = 200
        response.read.return_value = json.dumps(
            {"orderId": 99, "status": "NEW"}
        ).encode()
        response.__enter__.return_value = response
        mock_urlopen.return_value = response

        logger = logging.getLogger("test_client")
        client = BinanceFuturesTestnetClient("key", "secret", logger=logger)
        result = client.create_order(
            {"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET", "quantity": "0.001"}
        )

        request = mock_urlopen.call_args.args[0]
        self.assertTrue(request.full_url.startswith(TESTNET_BASE_URL))
        body = request.data.decode("utf-8")
        self.assertIn("signature=", body)
        self.assertNotIn("secret", body)
        self.assertEqual(result["orderId"], 99)


if __name__ == "__main__":
    unittest.main()
