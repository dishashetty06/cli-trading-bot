"""
bot/validators.py

Validation Layer.

Single Responsibility:
    Define and enforce data-integrity rules for order requests using
    Pydantic v2. No network calls or payload-shaping for the Binance API
    happen here -- only validation of user-supplied input before it is
    ever handed off to the business logic layer (see orders.py).
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

OrderSide = Literal["BUY", "SELL"]
OrderType = Literal["MARKET", "LIMIT", "STOP_MARKET"]
TimeInForce = Literal["GTC", "IOC", "FOK", "GTX"]


class OrderRequest(BaseModel):
    """A validated representation of a futures order prior to submission.

    Attributes:
        symbol: Trading pair symbol, e.g. "BTCUSDT". Normalized to uppercase.
        side: Order direction, either "BUY" or "SELL".
        order_type: One of "MARKET", "LIMIT", or "STOP_MARKET".
        quantity: Order quantity in base-asset units. Must be positive.
        price: Limit price. Required for LIMIT orders, forbidden otherwise.
        stop_price: Trigger price. Required for STOP_MARKET orders,
            forbidden otherwise.
        time_in_force: Time-in-force policy, only meaningful for LIMIT
            orders. Defaults to "GTC".
    """

    symbol: str = Field(..., min_length=2, description="Trading pair, e.g. BTCUSDT")
    side: OrderSide
    order_type: OrderType
    quantity: float = Field(..., gt=0, description="Order quantity, must be positive")
    price: Optional[float] = Field(default=None, gt=0)
    stop_price: Optional[float] = Field(default=None, gt=0)
    time_in_force: TimeInForce = "GTC"

    @field_validator("symbol")
    @classmethod
    def _normalize_symbol(cls, value: str) -> str:
        """Uppercase and strip the symbol, ensuring it is alphanumeric."""
        cleaned = value.strip().upper()
        if not cleaned.isalnum():
            raise ValueError("symbol must be alphanumeric, e.g. 'BTCUSDT'")
        return cleaned

    @model_validator(mode="after")
    def _validate_type_specific_fields(self) -> "OrderRequest":
        """Ensure price/stop_price are supplied only where the order type requires them."""
        if self.order_type == "LIMIT" and self.price is None:
            raise ValueError("price is required for LIMIT orders")
        if self.order_type != "LIMIT" and self.price is not None:
            raise ValueError("price is only valid for LIMIT orders")

        if self.order_type == "STOP_MARKET" and self.stop_price is None:
            raise ValueError("stop_price is required for STOP_MARKET orders")
        if self.order_type != "STOP_MARKET" and self.stop_price is not None:
            raise ValueError("stop_price is only valid for STOP_MARKET orders")

        return self
