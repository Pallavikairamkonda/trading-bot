"""
Order placement logic.

Sits between the CLI and the Binance client: validates input, logs a clear
summary of what's being requested, delegates to the client, and logs the
outcome. Keeping this separate from cli.py means the same order flow could
be reused from a script, test, or future web endpoint.
"""

import logging
from typing import Optional, Tuple, Dict, Any

from .validators import validate_order_request, ValidationError
from .client import BinanceFuturesClient, BinanceClientError

logger = logging.getLogger("trading_bot")


class OrderService:
    def __init__(self, client: BinanceFuturesClient):
        self.client = client

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity,
        price=None,
        stop_price=None,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Validate and place an order.

        Returns (normalized_request, raw_response).
        Raises ValidationError for bad input, BinanceClientError for API/network failures.
        """
        try:
            req = validate_order_request(symbol, side, order_type, quantity, price, stop_price)
        except ValidationError as exc:
            logger.warning("Validation failed for order request: %s", exc)
            raise

        logger.info(
            "Order request summary -> symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
            req["symbol"], req["side"], req["order_type"],
            req["quantity"], req["price"], req["stop_price"],
        )

        try:
            response = self.client.create_order(
                symbol=req["symbol"],
                side=req["side"],
                order_type=req["order_type"],
                quantity=req["quantity"],
                price=req["price"],
                stop_price=req["stop_price"],
            )
        except BinanceClientError as exc:
            logger.error("Order placement failed: %s", exc)
            raise

        logger.info(
            "Order placed successfully -> orderId=%s status=%s executedQty=%s avgPrice=%s",
            response.get("orderId"), response.get("status"),
            response.get("executedQty"), response.get("avgPrice"),
        )
        return req, response
