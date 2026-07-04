"""
bot

A modular, dependency-light client for placing orders on the Binance
Futures Testnet (USDT-M) via hand-rolled REST calls (no python-binance).

Modules:
    client:          Network & authentication layer (HMAC signing, HTTP transport).
    orders:          Business logic layer for constructing order payloads.
    validators:      Pydantic-based validation of order requests.
    logging_config:  Rotating file logging setup.
"""

from bot import client, logging_config, orders, validators

__version__: str = "1.0.0"

__all__ = ["client", "orders", "validators", "logging_config", "__version__"]
