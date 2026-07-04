"""
bot/client.py

Network & Authentication Layer.

Single Responsibility:
    This module is solely responsible for secure, authenticated
    communication with the Binance Futures Testnet REST API. It owns:
      - Loading and validating API credentials from environment variables.
      - Generating HMAC SHA256 request signatures.
      - Timestamping requests.
      - Sending signed HTTP requests and normalizing error handling.

No order-construction (business) logic and no user-facing presentation
logic belongs in this file -- see orders.py and cli.py respectively.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

from bot.logging_config import get_logger

load_dotenv()

logger = get_logger(__name__)

BASE_URL: str = "https://testnet.binancefuture.com"
DEFAULT_RECV_WINDOW_MS: int = 5000
REQUEST_TIMEOUT_SECONDS: int = 10

_session = requests.Session()


class BinanceAPIError(Exception):
    """Raised when the Binance API responds with a non-successful status."""

    def __init__(self, status_code: int, code: Optional[int], message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {status_code} (code={code}): {message}")


class MissingCredentialsError(Exception):
    """Raised when BINANCE_API_KEY / BINANCE_API_SECRET are not configured."""


def _load_credentials() -> Tuple[str, str]:
    """Load API key and secret from environment variables.

    Returns:
        A tuple of (api_key, api_secret).

    Raises:
        MissingCredentialsError: If either variable is unset or empty.
    """
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        raise MissingCredentialsError(
            "BINANCE_API_KEY and BINANCE_API_SECRET must be set as environment "
            "variables (e.g. via a .env file). See README.md for setup steps."
        )
    return api_key, api_secret


def _get_timestamp_ms() -> int:
    """Return the current Unix timestamp in milliseconds, as Binance expects."""
    return int(time.time() * 1000)


def _sign_payload(payload: Dict[str, Any], api_secret: str) -> str:
    """Generate the HMAC SHA256 signature Binance requires for signed endpoints.

    Binance computes the signature over the *exact* query string that will
    be transmitted, using the API secret as the HMAC key. The same
    dictionary ordering must be used both here and when the request is
    actually sent, or the signature will be rejected.

    Args:
        payload: Request parameters, excluding the "signature" key itself.
        api_secret: The user's Binance API secret.

    Returns:
        The hex-encoded HMAC SHA256 signature.
    """
    query_string = urlencode(payload, doseq=True)
    signature = hmac.new(
        key=api_secret.encode("utf-8"),
        msg=query_string.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).hexdigest()
    return signature


def _redact(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Return a copy of a payload dict that is safe to write to logs.

    The signature is a one-time derived value (not itself a secret that
    grants access on its own after the request completes), but it is
    still redacted defensively. Raw API keys/secrets are never placed
    into `payload` and therefore never reach this function at all.
    """
    redacted = dict(payload)
    if "signature" in redacted:
        redacted["signature"] = "***REDACTED***"
    return redacted


def send_signed_request(
    method: str,
    endpoint: str,
    payload: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Send an authenticated, signed request to the Binance Futures Testnet.

    Args:
        method: HTTP method, e.g. "GET", "POST", "DELETE".
        endpoint: API path, e.g. "/fapi/v1/order".
        payload: Request parameters, excluding "timestamp"/"signature"
            (those are added automatically).

    Returns:
        The parsed JSON response body.

    Raises:
        MissingCredentialsError: If API credentials are not configured.
        BinanceAPIError: If Binance returns a non-2xx response.
        requests.RequestException: For network-level failures.
    """
    api_key, api_secret = _load_credentials()

    params: Dict[str, Any] = dict(payload or {})
    params["timestamp"] = _get_timestamp_ms()
    params.setdefault("recvWindow", DEFAULT_RECV_WINDOW_MS)
    params["signature"] = _sign_payload(params, api_secret)

    url = f"{BASE_URL}{endpoint}"
    headers = {"X-MBX-APIKEY": api_key}

    logger.info("Sending %s %s | params=%s", method, endpoint, _redact(params))

    try:
        response = _session.request(
            method=method.upper(),
            url=url,
            params=params,
            headers=headers,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException:
        logger.exception("Network error while calling %s %s", method, endpoint)
        raise

    return _handle_response(response, method, endpoint)


def _handle_response(
    response: requests.Response, method: str, endpoint: str
) -> Dict[str, Any]:
    """Parse a Binance HTTP response, raising BinanceAPIError on failure.

    Args:
        response: The raw `requests.Response` object.
        method: HTTP method used, for logging context.
        endpoint: API path used, for logging context.

    Returns:
        The parsed JSON response body on success.

    Raises:
        BinanceAPIError: If the HTTP status indicates failure.
    """
    try:
        body: Dict[str, Any] = response.json()
    except ValueError:
        body = {}

    if not response.ok:
        error_code = body.get("code")
        error_msg = body.get("msg", response.text)
        logger.error(
            "Request failed: %s %s -> HTTP %s | code=%s msg=%s",
            method, endpoint, response.status_code, error_code, error_msg,
        )
        raise BinanceAPIError(response.status_code, error_code, error_msg)

    logger.info(
        "Request succeeded: %s %s -> HTTP %s", method, endpoint, response.status_code
    )
    return body
