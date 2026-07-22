"""Validation and normalisation for CLI order requests."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from .exceptions import ValidationError

VALID_SIDES = frozenset({"BUY", "SELL"})
VALID_ORDER_TYPES = frozenset({"MARKET", "LIMIT"})


@dataclass(frozen=True)
class OrderRequest:
    """A validated request ready to be sent to the order service."""

    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Decimal | None = None


def _positive_decimal(value: str | Decimal, field_name: str) -> Decimal:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError) as error:
        raise ValidationError(f"{field_name} must be a valid number.") from error
    if not number.is_finite() or number <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")
    return number


def validate_order_request(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None,
) -> OrderRequest:
    """Validate required CLI inputs independent of the network."""
    normalized_symbol = symbol.strip().upper()
    normalized_side = side.strip().upper()
    normalized_type = order_type.strip().upper()

    if not normalized_symbol or not normalized_symbol.isalnum():
        raise ValidationError(
            "symbol must be a non-empty alphanumeric value, e.g. BTCUSDT."
        )
    if normalized_side not in VALID_SIDES:
        raise ValidationError("side must be BUY or SELL.")
    if normalized_type not in VALID_ORDER_TYPES:
        raise ValidationError("order type must be MARKET or LIMIT.")

    parsed_quantity = _positive_decimal(quantity, "quantity")
    if normalized_type == "LIMIT" and price is None:
        raise ValidationError("price is required for a LIMIT order.")
    if normalized_type == "MARKET" and price is not None:
        raise ValidationError("price must not be supplied for a MARKET order.")

    parsed_price = _positive_decimal(price, "price") if price is not None else None
    return OrderRequest(
        symbol=normalized_symbol,
        side=normalized_side,
        order_type=normalized_type,
        quantity=parsed_quantity,
        price=parsed_price,
    )
