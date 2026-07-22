"""Business logic for validating exchange rules and placing orders."""

import logging
from decimal import Decimal
from typing import Any

from .client import BinanceFuturesTestnetClient
from .exceptions import ValidationError
from .validators import OrderRequest


class OrderService:
    """Place a validated order after checking Testnet exchange metadata."""

    def __init__(
        self, client: BinanceFuturesTestnetClient, logger: logging.Logger
    ) -> None:
        self.client = client
        self.logger = logger

    def place_order(self, order: OrderRequest) -> dict[str, Any]:
        """Validate the instrument's rules and submit the futures order."""
        symbol_info = self._symbol_info(order.symbol)
        self._validate_exchange_filters(order, symbol_info)
        payload = {
            "symbol": order.symbol,
            "side": order.side,
            "type": order.order_type,
            "quantity": self._decimal_text(order.quantity),
            "newOrderRespType": "RESULT",
        }
        if order.order_type == "LIMIT":
            payload.update(
                {"timeInForce": "GTC", "price": self._decimal_text(order.price)}
            )
        response = self.client.create_order(payload)
        self.logger.info(
            "Order placed successfully",
            extra={
                "context": {"order_id": response.get("orderId"), "symbol": order.symbol}
            },
        )
        return response

    def _symbol_info(self, symbol: str) -> dict[str, Any]:
        metadata = self.client.get_exchange_info()
        for item in metadata.get("symbols", []):
            if item.get("symbol") == symbol:
                if item.get("status") != "TRADING":
                    raise ValidationError(
                        f"symbol {symbol} is not currently tradable on Testnet."
                    )
                return item
        raise ValidationError(
            f"Invalid symbol: {symbol} is not listed on Binance Futures Testnet."
        )

    def _validate_exchange_filters(
        self, order: OrderRequest, symbol_info: dict[str, Any]
    ) -> None:
        filters = {item["filterType"]: item for item in symbol_info.get("filters", [])}
        lot_filter = filters.get("LOT_SIZE", {})
        self._validate_increment(
            order.quantity, lot_filter.get("stepSize"), "quantity", order.symbol
        )
        self._validate_range(
            order.quantity,
            lot_filter.get("minQty"),
            lot_filter.get("maxQty"),
            "quantity",
        )
        if order.price is not None:
            price_filter = filters.get("PRICE_FILTER", {})
            self._validate_increment(
                order.price, price_filter.get("tickSize"), "price", order.symbol
            )
            self._validate_range(
                order.price,
                price_filter.get("minPrice"),
                price_filter.get("maxPrice"),
                "price",
            )

    @staticmethod
    def _validate_increment(
        value: Decimal, increment: str | None, field: str, symbol: str
    ) -> None:
        if increment and Decimal(increment) != 0 and value % Decimal(increment) != 0:
            raise ValidationError(
                f"{field} must match {symbol}'s increment of {increment}."
            )

    @staticmethod
    def _validate_range(
        value: Decimal, minimum: str | None, maximum: str | None, field: str
    ) -> None:
        if minimum and value < Decimal(minimum):
            raise ValidationError(f"{field} must be at least {minimum}.")
        if maximum and value > Decimal(maximum):
            raise ValidationError(f"{field} must not exceed {maximum}.")

    @staticmethod
    def _decimal_text(value: Decimal | None) -> str:
        if value is None:
            raise ValueError("A decimal value is required.")
        return format(value, "f")
