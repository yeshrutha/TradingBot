"""Offline CLI-output and no-side-effect tests."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from bot.cli import main, print_order_response


class CliTests(unittest.TestCase):
    def test_pending_order_omits_zero_average_price(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            print_order_response(
                {
                    "orderId": 1,
                    "status": "NEW",
                    "executedQty": "0",
                    "avgPrice": "0.00000000",
                }
            )
        self.assertNotIn("Average Price", output.getvalue())

    def test_dry_run_needs_no_credentials_or_network(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            log_file = Path(directory) / "dry-run.log"
            output = io.StringIO()
            with redirect_stdout(output):
                main(
                    [
                        "--symbol",
                        "BTCUSDT",
                        "--side",
                        "BUY",
                        "--type",
                        "MARKET",
                        "--quantity",
                        "0.001",
                        "--dry-run",
                        "--log-file",
                        str(log_file),
                    ]
                )
            self.assertIn("Dry run", output.getvalue())
            self.assertIn("Dry run completed", log_file.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
