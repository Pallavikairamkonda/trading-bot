"""
Thin wrapper around the Binance USDT-M Futures Testnet API.

This is the only module that talks to Binance. Keeping it isolated means:
- the CLI/order layers never need to know about python-binance internals
- it's easy to swap in a pure `requests` implementation later
- API request/response logging happens in exactly one place
"""

import logging
import random
import time
from typing import Optional, Dict, Any

logger = logging.getLogger("trading_bot")

FUTURES_TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised for API errors, auth errors, or network failures."""


class BinanceFuturesClient:
    """
    Wraps python-binance's Client for USDT-M Futures Testnet order placement.

    In dry_run mode, no network call is made and a realistic simulated
    response is returned instead. This is useful for local testing/demo
    (and for generating sample log output) without needing live credentials.
    """

    def __init__(self, api_key: Optional[str], api_secret: Optional[str], dry_run: bool = False):
        self.dry_run = dry_run
        self._client = None

        if self.dry_run:
            logger.info("Client initialized in DRY-RUN mode (no live API calls will be made).")
            return

        if not api_key or not api_secret:
            raise BinanceClientError(
                "API key/secret are required unless --dry-run is used. "
                "Set BINANCE_API_KEY / BINANCE_API_SECRET or pass --api-key/--api-secret."
            )

        try:
            from binance.client import Client
        except ImportError as exc:
            raise BinanceClientError(
                "python-binance is not installed. Run: pip install python-binance"
            ) from exc

        self._client = Client(api_key, api_secret, testnet=True)
        # python-binance's testnet=True already points spot endpoints at the
        # spot testnet; futures endpoints need to be pointed explicitly.
        self._client.FUTURES_URL = FUTURES_TESTNET_BASE_URL + "/fapi"
        logger.info("Client initialized against futures testnet: %s", FUTURES_TESTNET_BASE_URL)

    def create_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        """Place an order and return the raw response dict from Binance."""
        binance_type = "LIMIT" if order_type == "STOP_LIMIT" else order_type
        if order_type == "STOP_LIMIT":
            binance_type = "STOP"

        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": binance_type,
            "quantity": quantity,
        }
        if order_type in {"LIMIT", "STOP_LIMIT"}:
            params["price"] = price
            params["timeInForce"] = time_in_force
        if order_type == "STOP_LIMIT":
            params["stopPrice"] = stop_price

        logger.info("Sending order request -> %s", params)

        if self.dry_run:
            response = self._simulate_response(order_type, params)
            logger.info("[DRY-RUN] Simulated order response -> %s", response)
            return response

        try:
            response = self._client.futures_create_order(**params)
            logger.info("Order response received -> %s", response)
            return response
        except Exception as exc:  # covers BinanceAPIException, BinanceRequestException, network errors
            logger.error("Order request failed -> %s", exc)
            raise BinanceClientError(str(exc)) from exc

    @staticmethod
    def _simulate_response(order_type: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Build a realistic-looking response for --dry-run mode."""
        is_market = params["type"] == "MARKET"
        return {
            "orderId": random.randint(100000000, 999999999),
            "symbol": params["symbol"],
            "status": "FILLED" if is_market else "NEW",
            "side": params["side"],
            "type": params["type"],
            "origQty": str(params["quantity"]),
            "executedQty": str(params["quantity"]) if is_market else "0",
            "avgPrice": str(params.get("price", "0")) if is_market else "0",
            "price": str(params.get("price", "0")),
            "timeInForce": params.get("timeInForce", "GTC"),
            "updateTime": int(time.time() * 1000),
        }
