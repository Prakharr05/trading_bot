"""
Order placement logic.

This module contains order-type-specific functions that build the correct
parameter dict for Binance Futures and delegate to the client wrapper. The
CLI layer calls these rather than building API params directly, so validation
rules and required-field combinations live in one place.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from .client import BasicBinanceFuturesClient
from .logging_config import get_logger

log = get_logger("orders")


def _fmt(value: Decimal | float | int | None) -> str | None:
    """Format numeric values as plain strings (no scientific notation)."""
    if value is None:
        return None
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    return str(value)


def place_market_order(
    client: BasicBinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
) -> dict[str, Any]:
    """
    Send a MARKET order on Binance Futures (USDT-M).

    MARKET orders fill at the current best price; no price field is sent.
    """
    log.info("Building MARKET order: %s %s qty=%s", side, symbol, quantity)
    return client.place_order(
        symbol=symbol,
        side=side,
        type="MARKET",
        quantity=_fmt(quantity),
    )


def place_limit_order(
    client: BasicBinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    price: Decimal,
    time_in_force: str = "GTC",
) -> dict[str, Any]:
    """
    Send a LIMIT order.

    Binance requires `timeInForce` for LIMIT orders; GTC (Good-Till-Cancel)
    is the sensible default.
    """
    log.info(
        "Building LIMIT order: %s %s qty=%s price=%s tif=%s",
        side, symbol, quantity, price, time_in_force,
    )
    return client.place_order(
        symbol=symbol,
        side=side,
        type="LIMIT",
        quantity=_fmt(quantity),
        price=_fmt(price),
        timeInForce=time_in_force,
    )


def place_stop_limit_order(
    client: BasicBinanceFuturesClient,
    symbol: str,
    side: str,
    quantity: Decimal,
    price: Decimal,
    stop_price: Decimal,
    time_in_force: str = "GTC",
) -> dict[str, Any]:
    """
    Send a STOP-LIMIT order (BONUS).

    On Binance Futures this is order type 'STOP' with both `price` and
    `stopPrice`: once the market hits `stopPrice` the order becomes a
    regular limit order at `price`.
    """
    log.info(
        "Building STOP_LIMIT order: %s %s qty=%s price=%s stopPrice=%s tif=%s",
        side, symbol, quantity, price, stop_price, time_in_force,
    )
    return client.place_order(
        symbol=symbol,
        side=side,
        type="STOP",
        quantity=_fmt(quantity),
        price=_fmt(price),
        stopPrice=_fmt(stop_price),
        timeInForce=time_in_force,
    )


# ----------------------------------------------------------------- dispatcher

def place_order(
    client: BasicBinanceFuturesClient,
    *,
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Decimal | None = None,
    stop_price: Decimal | None = None,
) -> dict[str, Any]:
    """Dispatch to the correct order function based on order_type."""
    if order_type == "MARKET":
        return place_market_order(client, symbol, side, quantity)
    if order_type == "LIMIT":
        assert price is not None, "price is required for LIMIT (validated in CLI)"
        return place_limit_order(client, symbol, side, quantity, price)
    if order_type == "STOP_LIMIT":
        assert price is not None and stop_price is not None, (
            "price and stop_price are required for STOP_LIMIT (validated in CLI)"
        )
        return place_stop_limit_order(client, symbol, side, quantity, price, stop_price)
    raise ValueError(f"Unsupported order type: {order_type}")
