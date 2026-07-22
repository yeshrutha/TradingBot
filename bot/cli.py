"""Command-line interface for the Binance Futures Testnet bot."""

import argparse
import math
import os
import sys
from decimal import Decimal, InvalidOperation
from typing import Any, Sequence

from .client import BinanceFuturesTestnetClient
from .exceptions import (
    ApiError,
    AuthenticationError,
    ConfigurationError,
    NetworkError,
    ValidationError,
)
from .logging_config import close_logging, configure_logging
from .orders import OrderService
from .validators import OrderRequest, validate_order_request


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line parser."""
    parser = argparse.ArgumentParser(
        description="Place an order on Binance Futures Testnet (USDT-M)."
    )
    parser.add_argument("--symbol", required=True, help="Trading symbol, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, help="BUY or SELL")
    parser.add_argument(
        "--type", dest="order_type", required=True, help="MARKET or LIMIT"
    )
    parser.add_argument("--quantity", required=True, help="Positive order quantity")
    parser.add_argument("--price", help="Positive price; required for LIMIT only")
    parser.add_argument(
        "--log-file",
        default="run.log",
        help="Path to JSON-line log file (default: run.log)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and display the request without contacting Binance.",
    )
    return parser


def load_dotenv_file(path: str = ".env") -> None:
    """Load simple KEY=VALUE pairs without replacing existing environment values."""
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as env_file:
        for raw_line in env_file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", maxsplit=1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def get_timeout_seconds() -> float:
    """Read and validate the configured HTTP timeout."""
    try:
        timeout = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "15"))
    except ValueError as error:
        raise ConfigurationError(
            "REQUEST_TIMEOUT_SECONDS must be a valid number."
        ) from error
    if not math.isfinite(timeout) or timeout <= 0:
        raise ConfigurationError("REQUEST_TIMEOUT_SECONDS must be greater than zero.")
    return timeout


def print_request_summary(order: OrderRequest) -> None:
    """Print a concise, human-readable request summary."""
    print("\nOrder Summary")
    print("-" * 32)
    print(f"Symbol:   {order.symbol}")
    print(f"Side:     {order.side}")
    print(f"Type:     {order.order_type}")
    print(f"Quantity: {order.quantity}")
    if order.price is not None:
        print(f"Price:    {order.price}")


def print_order_response(response: dict[str, Any]) -> None:
    """Print response details required by the assignment."""
    print("\nOrder Response")
    print("-" * 32)
    print(f"Order ID:          {response.get('orderId', 'N/A')}")
    print(f"Status:            {response.get('status', 'N/A')}")
    print(f"Executed Quantity: {response.get('executedQty', '0')}")
    average_price = response.get("avgPrice")
    if _has_average_price(average_price):
        print(f"Average Price:     {average_price}")
    print("\nSuccess: Order was accepted by Binance Futures Testnet.")


def _has_average_price(value: Any) -> bool:
    """Return whether Binance supplied a non-zero average fill price."""
    if value in (None, ""):
        return False
    try:
        return Decimal(str(value)) != 0
    except (InvalidOperation, ValueError):
        return True


def main(argv: Sequence[str] | None = None) -> None:
    """Parse CLI arguments, validate them, and place one testnet order."""
    args = build_parser().parse_args(argv)
    logger = configure_logging(args.log_file)
    try:
        order = validate_order_request(
            args.symbol, args.side, args.order_type, args.quantity, args.price
        )
        print_request_summary(order)
        if args.dry_run:
            logger.info(
                "Dry run completed",
                extra={
                    "context": {
                        "symbol": order.symbol,
                        "side": order.side,
                        "order_type": order.order_type,
                    }
                },
            )
            print(
                "\nDry run: request validated; no Binance API call or order was made."
            )
            return
        load_dotenv_file()
        client = BinanceFuturesTestnetClient(
            api_key=os.getenv("BINANCE_API_KEY", ""),
            api_secret=os.getenv("BINANCE_API_SECRET", ""),
            base_url=os.getenv(
                "BINANCE_FUTURES_TESTNET_URL", "https://testnet.binancefuture.com"
            ),
            timeout_seconds=get_timeout_seconds(),
            logger=logger,
        )
        response = OrderService(client, logger).place_order(order)
        print_order_response(response)
    except (
        ValidationError,
        ConfigurationError,
        NetworkError,
        AuthenticationError,
        ApiError,
    ) as error:
        logger.error(
            "Order failed",
            extra={
                "context": {
                    "error_type": type(error).__name__,
                    "error": str(error),
                }
            },
        )
        print(f"\nFailure: {error}", file=sys.stderr)
        raise SystemExit(1) from error
    except (TypeError, ValueError) as error:
        logger.error("Configuration parsing failed", exc_info=True)
        print(f"\nFailure: Invalid configuration: {error}", file=sys.stderr)
        raise SystemExit(1) from error
    finally:
        close_logging(logger)
