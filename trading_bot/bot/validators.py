"""Input validation for order parameters."""

from typing import Optional


class ValidationError(Exception):
    pass


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP"}


def validate_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
) -> None:
    """Validate order parameters before sending to exchange."""
    if not symbol or not symbol.strip():
        raise ValidationError("Symbol must not be empty.")

    if side.upper() not in VALID_SIDES:
        raise ValidationError(f"Invalid side '{side}'. Must be BUY or SELL.")

    if order_type.upper() not in VALID_ORDER_TYPES:
        raise ValidationError(f"Invalid order type '{order_type}'. Must be MARKET, LIMIT, or STOP.")

    if quantity is None or quantity <= 0:
        raise ValidationError(f"Quantity must be > 0. Received: {quantity}.")

    otype = order_type.upper()
    if otype == "LIMIT" and (price is None or price <= 0):
        raise ValidationError("Price (> 0) is required for LIMIT orders.")

    if otype == "STOP" and (stop_price is None or stop_price <= 0):
        raise ValidationError("Stop price (> 0) is required for STOP orders.")
