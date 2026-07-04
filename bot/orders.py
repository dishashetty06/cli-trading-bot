"""
bot/orders.py

Business Logic Layer.

Single Responsibility:
    Translate order intents into correctly-shaped Binance Futures API
    payloads and submit them via the client layer. This module knows
    *what* an order should look like on the wire; it does not know *how*
    requests are signed or transported (see client.py) and does not
    validate raw user input (see validators.py).
"""

from __future__ import annotations

from typing import Any, Dict

from bot.client import send_signed_request
from bot.logging_config import get_logger

logger = get_logger(__name__)

ORDER_ENDPOINT: str = "/fapi/v1/order"
ALGO_ORDER_ENDPOINT: str = "/fapi/v1/algoOrder"

def place_market_order(symbol: str, side: str, quantity: float) -> Dict[str, Any]:
    """Place a MARKET order.

    Args:
        symbol: Trading pair, e.g. "BTCUSDT".
        side: "BUY" or "SELL".
        quantity: Quantity of the base asset to trade.

    Returns:
        The Binance API response as a dictionary.
    """
    payload: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": quantity,
    }
    logger.info("Placing MARKET order: %s %s qty=%s", side, symbol, quantity)
    return send_signed_request("POST", ORDER_ENDPOINT, payload)


def place_limit_order(
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    time_in_force: str = "GTC",
) -> Dict[str, Any]:
    """Place a LIMIT order.

    Args:
        symbol: Trading pair, e.g. "BTCUSDT".
        side: "BUY" or "SELL".
        quantity: Quantity of the base asset to trade.
        price: Limit price.
        time_in_force: Time-in-force policy ("GTC", "IOC", "FOK", "GTX").

    Returns:
        The Binance API response as a dictionary.
    """
    payload: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "LIMIT",
        "quantity": quantity,
        "price": price,
        "timeInForce": time_in_force,
    }
    logger.info(
        "Placing LIMIT order: %s %s qty=%s price=%s tif=%s",
        side, symbol, quantity, price, time_in_force,
    )
    return send_signed_request("POST", ORDER_ENDPOINT, payload)


def place_stop_market_order(
    symbol: str,
    side: str,
    quantity: float,
    stop_price: float,
) -> Dict[str, Any]:
    """Place a STOP_MARKET order.

    Args:
        symbol: Trading pair, e.g. "BTCUSDT".
        side: "BUY" or "SELL".
        quantity: Quantity of the base asset to trade.
        stop_price: Trigger price at which the market order is activated.

    Returns:
        The Binance API response as a dictionary.
    """
    payload: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": "STOP_MARKET",
        "algoType": "CONDITIONAL",
        "quantity": quantity,
        "triggerPrice":stop_price,
    }
    logger.info(
        "Placing STOP_MARKET order: %s %s qty=%s stopPrice=%s",
        side, symbol, quantity, stop_price,
    )
    return send_signed_request("POST", ALGO_ORDER_ENDPOINT, payload)
