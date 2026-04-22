"""
Minimal Binance USDT-M Futures Testnet REST client.

Only implements what the bot needs: signed order placement. Everything is
logged — full request parameters, full response body, and errors with
tracebacks — to the configured trading_bot logger.

Docs: https://binance-docs.github.io/apidocs/futures/en/
"""
from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any
from urllib.parse import urlencode

import requests

from .logging_config import get_logger

log = get_logger("client")

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"
RECV_WINDOW = 5000
REQUEST_TIMEOUT = 10  # seconds


class BinanceAPIError(Exception):
    """Raised for non-2xx responses or error payloads from Binance."""

    def __init__(self, message: str, code: int | None = None, http_status: int | None = None):
        super().__init__(message)
        self.code = code
        self.http_status = http_status


class BasicBinanceFuturesClient:
    """
    Thin wrapper around Binance Futures Testnet REST endpoints.

    Parameters
    ----------
    api_key, api_secret : credentials from testnet.binancefuture.com
    base_url            : API base URL (override only for mocking in tests)
    """

    def __init__(self, api_key: str, api_secret: str, base_url: str = DEFAULT_BASE_URL):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must both be provided")
        self.api_key = api_key
        self.api_secret = api_secret.encode("utf-8")
        self.base_url = base_url.rstrip("/")

        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # ------------------------------------------------------------------ utils

    def _sign(self, query_string: str) -> str:
        return hmac.new(self.api_secret, query_string.encode("utf-8"), hashlib.sha256).hexdigest()

    def _signed_request(self, method: str, path: str, params: dict[str, Any]) -> dict:
        """Send a signed request and return the parsed JSON body."""
        params = {k: v for k, v in params.items() if v is not None}
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = RECV_WINDOW

        query = urlencode(params, doseq=True)
        signature = self._sign(query)
        url = f"{self.base_url}{path}?{query}&signature={signature}"

        # Do NOT log the signature or api_key.
        log.debug("REQUEST %s %s params=%s", method, path, params)

        try:
            response = self.session.request(method, url, timeout=REQUEST_TIMEOUT)
        except requests.Timeout as exc:
            log.error("Request to %s timed out after %ss", path, REQUEST_TIMEOUT)
            raise BinanceAPIError(f"Request timed out: {exc}") from exc
        except requests.RequestException as exc:
            log.error("Network error on %s: %s", path, exc)
            raise BinanceAPIError(f"Network error: {exc}") from exc

        # Parse JSON safely — Binance always returns JSON, even on errors.
        try:
            body = response.json()
        except ValueError:
            log.error("Non-JSON response (status %s): %s", response.status_code, response.text[:500])
            raise BinanceAPIError(
                f"Non-JSON response (status {response.status_code})",
                http_status=response.status_code,
            )

        log.debug("RESPONSE %s %s status=%s body=%s", method, path, response.status_code, body)

        if response.status_code >= 400 or (isinstance(body, dict) and body.get("code", 0) < 0):
            code = body.get("code") if isinstance(body, dict) else None
            msg = body.get("msg") if isinstance(body, dict) else str(body)
            log.error("Binance API error on %s — code=%s msg=%s", path, code, msg)
            raise BinanceAPIError(msg or "Unknown API error", code=code, http_status=response.status_code)

        return body

    # ------------------------------------------------------------------ public

    def ping(self) -> bool:
        """Unsigned connectivity check — useful as a sanity test."""
        try:
            r = self.session.get(f"{self.base_url}/fapi/v1/ping", timeout=REQUEST_TIMEOUT)
            r.raise_for_status()
            log.info("Ping OK — testnet reachable at %s", self.base_url)
            return True
        except requests.RequestException as exc:
            log.error("Ping failed: %s", exc)
            return False

    def place_order(self, **params: Any) -> dict:
        """
        POST /fapi/v1/order — place a futures order.

        Caller is responsible for supplying the correct parameters for the
        order type (symbol, side, type, quantity, price, timeInForce,
        stopPrice, etc.). See orders.py.
        """
        log.info(
            "Placing order — symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
            params.get("symbol"),
            params.get("side"),
            params.get("type"),
            params.get("quantity"),
            params.get("price"),
            params.get("stopPrice"),
        )
        result = self._signed_request("POST", "/fapi/v1/order", params)
        log.info(
            "Order accepted — orderId=%s status=%s executedQty=%s avgPrice=%s",
            result.get("orderId"),
            result.get("status"),
            result.get("executedQty"),
            result.get("avgPrice"),
        )
        return result
