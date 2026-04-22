"""
CLI entry point for the simplified Binance Futures Testnet trading bot.

Two ways to use it:

    # 1) Flag-based (scriptable / for CI):
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

    python cli.py --symbol BTCUSDT --side SELL --type LIMIT \
                  --quantity 0.01 --price 120000

    python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT \
                  --quantity 0.01 --price 118000 --stop-price 119000

    # 2) Interactive mode (enhanced UX — step-by-step prompts):
    python cli.py --interactive

Credentials are read from the environment (preferred) or from CLI flags:
    BINANCE_API_KEY, BINANCE_API_SECRET

Sensitive values are never logged.
"""
from __future__ import annotations

import argparse
import os
import sys
from decimal import Decimal
from typing import Any

from bot import orders, validators
from bot.client import BasicBinanceFuturesClient, BinanceAPIError
from bot.logging_config import get_logger, setup_logging


# --------------------------------------------------------------------- output

def _print_summary(params: dict[str, Any]) -> None:
    print("\n=== Order Request Summary ===")
    print(f"  Symbol     : {params['symbol']}")
    print(f"  Side       : {params['side']}")
    print(f"  Type       : {params['order_type']}")
    print(f"  Quantity   : {params['quantity']}")
    if params.get("price") is not None:
        print(f"  Price      : {params['price']}")
    if params.get("stop_price") is not None:
        print(f"  Stop Price : {params['stop_price']}")
    print("=============================\n")


def _print_response(response: dict[str, Any]) -> None:
    print("=== Order Response ===")
    print(f"  orderId     : {response.get('orderId')}")
    print(f"  status      : {response.get('status')}")
    print(f"  executedQty : {response.get('executedQty')}")
    print(f"  avgPrice    : {response.get('avgPrice', 'N/A')}")
    symbol = response.get("symbol")
    if symbol:
        print(f"  symbol      : {symbol}")
    print("======================\n")


# ----------------------------------------------------------- credential loading

def _load_credentials(args: argparse.Namespace) -> tuple[str, str]:
    api_key = args.api_key or os.getenv("BINANCE_API_KEY")
    api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET")
    if not api_key or not api_secret:
        print(
            "ERROR: missing API credentials. Set BINANCE_API_KEY and "
            "BINANCE_API_SECRET environment variables, or pass --api-key and "
            "--api-secret.",
            file=sys.stderr,
        )
        sys.exit(2)
    return api_key, api_secret


# --------------------------------------------------------------- interactive UX

def _prompt(label: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default else ""
    while True:
        raw = input(f"{label}{suffix}: ").strip()
        if raw:
            return raw
        if default is not None:
            return default
        print("  (value required)")


def _interactive_collect() -> dict[str, Any]:
    """Menu-driven prompt flow for users who don't want to remember flags."""
    print("\n=== Binance Futures Testnet — Trading Bot (interactive) ===\n")

    symbol = validators.validate_symbol(_prompt("Symbol", "BTCUSDT"))

    print("\nSide:  1) BUY   2) SELL")
    side_choice = _prompt("Choose 1 or 2", "1")
    side = validators.validate_side("BUY" if side_choice.strip() == "1" else "SELL")

    print("\nOrder type:  1) MARKET   2) LIMIT   3) STOP_LIMIT")
    type_choice = _prompt("Choose 1, 2 or 3", "1").strip()
    order_type = validators.validate_order_type(
        {"1": "MARKET", "2": "LIMIT", "3": "STOP_LIMIT"}.get(type_choice, type_choice)
    )

    quantity = validators.validate_quantity(_prompt("Quantity"))

    price = None
    stop_price = None
    if order_type in {"LIMIT", "STOP_LIMIT"}:
        price = validators.validate_price(_prompt("Limit price"), required=True)
    if order_type == "STOP_LIMIT":
        stop_price = validators.validate_stop_price(_prompt("Stop trigger price"), required=True)

    return {
        "symbol": symbol,
        "side": side,
        "order_type": order_type,
        "quantity": quantity,
        "price": price,
        "stop_price": stop_price,
    }


# -------------------------------------------------------------------- argparse

def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Simplified Binance Futures Testnet trading bot.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--symbol", help="Trading symbol, e.g. BTCUSDT")
    p.add_argument("--side", choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    p.add_argument(
        "--type",
        dest="order_type",
        choices=["MARKET", "LIMIT", "STOP_LIMIT", "market", "limit", "stop_limit"],
        help="Order type",
    )
    p.add_argument("--quantity", help="Order quantity (e.g. 0.01)")
    p.add_argument("--price", help="Limit price (required for LIMIT and STOP_LIMIT)")
    p.add_argument("--stop-price", dest="stop_price", help="Stop trigger price (STOP_LIMIT only)")
    p.add_argument("--api-key", help="Binance Testnet API key (or set BINANCE_API_KEY)")
    p.add_argument("--api-secret", help="Binance Testnet API secret (or set BINANCE_API_SECRET)")
    p.add_argument(
        "--interactive", "-i", action="store_true",
        help="Run in interactive menu mode (enhanced UX)",
    )
    p.add_argument(
        "--dry-run", action="store_true",
        help="Validate input and log, but don't send the order to Binance",
    )
    return p


def _collect_from_args(args: argparse.Namespace) -> dict[str, Any]:
    if not (args.symbol and args.side and args.order_type and args.quantity):
        raise SystemExit(
            "ERROR: --symbol, --side, --type, and --quantity are required "
            "in flag mode. Use --interactive for guided input."
        )
    order_type = validators.validate_order_type(args.order_type)
    return {
        "symbol": validators.validate_symbol(args.symbol),
        "side": validators.validate_side(args.side),
        "order_type": order_type,
        "quantity": validators.validate_quantity(args.quantity),
        "price": validators.validate_price(
            args.price, required=order_type in {"LIMIT", "STOP_LIMIT"}
        ),
        "stop_price": validators.validate_stop_price(
            args.stop_price, required=order_type == "STOP_LIMIT"
        ),
    }


# -------------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> int:
    log = setup_logging()
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        params = _interactive_collect() if args.interactive else _collect_from_args(args)
    except ValueError as exc:
        print(f"ERROR: invalid input — {exc}", file=sys.stderr)
        log.error("Validation failed: %s", exc)
        return 2

    _print_summary(params)

    if args.dry_run:
        log.info("Dry-run — skipping order placement.")
        print("Dry-run complete — no order sent.")
        return 0

    api_key, api_secret = _load_credentials(args)
    client = BasicBinanceFuturesClient(api_key=api_key, api_secret=api_secret)

    if not client.ping():
        print("ERROR: cannot reach Binance Futures Testnet — check your connection.", file=sys.stderr)
        return 3

    try:
        response = orders.place_order(client, **params)
    except BinanceAPIError as exc:
        log.error("Order rejected by Binance: %s (code=%s)", exc, exc.code)
        print(f"\nFAILURE: order rejected — {exc} (code={exc.code})", file=sys.stderr)
        return 1
    except Exception as exc:  # defensive — unexpected bugs shouldn't crash silently
        log.exception("Unexpected error placing order")
        print(f"\nFAILURE: unexpected error — {exc}", file=sys.stderr)
        return 1

    _print_response(response)
    print("SUCCESS: order placed on Binance Futures Testnet.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
