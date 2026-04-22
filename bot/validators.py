"""
Input validation helpers for CLI arguments.

Raises ValueError with a human-readable message on bad input; the CLI layer
catches these and prints a friendly error.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}


def validate_symbol(symbol: str) -> str:
    """Binance symbols are upper-case alphanumeric, e.g. 'BTCUSDT'."""
    if not symbol:
        raise ValueError("symbol must not be empty")
    s = symbol.strip().upper()
    if not s.isalnum():
        raise ValueError(
            f"symbol '{symbol}' is invalid — use alphanumeric characters only "
            "(e.g. BTCUSDT)"
        )
    return s


def validate_side(side: str) -> str:
    s = (side or "").strip().upper()
    if s not in VALID_SIDES:
        raise ValueError(f"side must be one of {sorted(VALID_SIDES)}, got '{side}'")
    return s


def validate_order_type(order_type: str) -> str:
    t = (order_type or "").strip().upper().replace("-", "_")
    if t not in VALID_ORDER_TYPES:
        raise ValueError(
            f"order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'"
        )
    return t


def _positive_decimal(raw: str | float | int, field: str) -> Decimal:
    try:
        value = Decimal(str(raw))
    except (InvalidOperation, TypeError):
        raise ValueError(f"{field} must be a number, got '{raw}'")
    if value <= 0:
        raise ValueError(f"{field} must be greater than zero, got {value}")
    return value


def validate_quantity(quantity: str | float | int) -> Decimal:
    return _positive_decimal(quantity, "quantity")


def validate_price(price: str | float | int | None, required: bool) -> Decimal | None:
    """Price is required for LIMIT and STOP_LIMIT; optional for MARKET."""
    if price is None or price == "":
        if required:
            raise ValueError("price is required for LIMIT and STOP_LIMIT orders")
        return None
    return _positive_decimal(price, "price")


def validate_stop_price(
    stop_price: str | float | int | None, required: bool
) -> Decimal | None:
    if stop_price is None or stop_price == "":
        if required:
            raise ValueError("stop-price is required for STOP_LIMIT orders")
        return None
    return _positive_decimal(stop_price, "stop-price")
