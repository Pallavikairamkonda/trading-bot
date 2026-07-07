"""
CLI entry point for the trading bot.

Usage:
    python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
    python -m bot.cli --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
    python -m bot.cli --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.01 \\
        --price 61000 --stop-price 60500

Credentials can be passed via --api-key/--api-secret or the
BINANCE_API_KEY / BINANCE_API_SECRET environment variables.

Add --dry-run to simulate an order without calling the live API (useful for
testing the CLI, validation, and logging without needing testnet credentials).
"""

import argparse
import os
import sys

from .logging_config import setup_logging
from .client import BinanceFuturesClient, BinanceClientError
from .orders import OrderService
from .validators import ValidationError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Simplified trading bot for Binance USDT-M Futures Testnet.",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument(
        "--side", required=True, type=str.upper, choices=["BUY", "SELL"],
    )
    parser.add_argument(
        "--type", dest="order_type", required=True, type=str.upper,
        choices=["MARKET", "LIMIT", "STOP_LIMIT"],
        help="Order type. STOP_LIMIT is a bonus order type.",
    )
    parser.add_argument("--quantity", required=True, help="Order quantity")
    parser.add_argument("--price", help="Limit price (required for LIMIT / STOP_LIMIT)")
    parser.add_argument(
        "--stop-price", dest="stop_price", help="Stop trigger price (required for STOP_LIMIT)"
    )
    parser.add_argument(
        "--api-key", default=os.environ.get("BINANCE_API_KEY"),
        help="Defaults to the BINANCE_API_KEY environment variable",
    )
    parser.add_argument(
        "--api-secret", default=os.environ.get("BINANCE_API_SECRET"),
        help="Defaults to the BINANCE_API_SECRET environment variable",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Simulate the order locally instead of calling the live testnet API",
    )
    parser.add_argument("--log-file", default=None, help="Custom path for the log file")
    return parser


def _print_summary(args: argparse.Namespace) -> None:
    print("=" * 60)
    print("ORDER REQUEST SUMMARY")
    print("=" * 60)
    print(f"Symbol      : {args.symbol.upper()}")
    print(f"Side        : {args.side}")
    print(f"Type        : {args.order_type}")
    print(f"Quantity    : {args.quantity}")
    print(f"Price       : {args.price if args.price else '-'}")
    print(f"Stop Price  : {args.stop_price if args.stop_price else '-'}")
    print(f"Mode        : {'DRY-RUN (simulated, no live call)' if args.dry_run else 'LIVE (testnet)'}")
    print("=" * 60)


def _print_response(response: dict) -> None:
    print("\nORDER RESPONSE")
    print("-" * 60)
    print(f"Order ID     : {response.get('orderId')}")
    print(f"Status       : {response.get('status')}")
    print(f"Executed Qty : {response.get('executedQty', '-')}")
    print(f"Avg Price    : {response.get('avgPrice', '-')}")
    print("-" * 60)


def main(argv=None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    logger = setup_logging(log_file=args.log_file)

    _print_summary(args)

    try:
        client = BinanceFuturesClient(args.api_key, args.api_secret, dry_run=args.dry_run)
        service = OrderService(client)
        _, response = service.place_order(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        print(f"\n❌ Invalid input: {exc}")
        logger.warning("CLI exiting due to validation error: %s", exc)
        sys.exit(1)
    except BinanceClientError as exc:
        print(f"\n❌ Order failed: {exc}")
        sys.exit(1)
    except Exception as exc:  # unexpected / unhandled errors
        print(f"\n❌ Unexpected error: {exc}")
        logger.exception("Unexpected error in CLI")
        sys.exit(1)

    _print_response(response)
    print("✅ Order placed successfully.\n")


if __name__ == "__main__":
    main()
