"""Small signed REST client restricted to Binance USDT-M Futures Testnet."""

import hashlib
import hmac
import json
import logging
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .exceptions import ApiError, AuthenticationError, ConfigurationError, NetworkError

TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceFuturesTestnetClient:
    """Call Binance Futures Testnet REST endpoints with HMAC SHA-256 signing."""

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
        timeout_seconds: float = 15.0,
        logger: logging.Logger | None = None,
    ) -> None:
        if not api_key or not api_secret:
            raise ConfigurationError(
                "BINANCE_API_KEY and BINANCE_API_SECRET must be set in your "
                "environment."
            )
        if base_url.rstrip("/") != TESTNET_BASE_URL:
            raise ConfigurationError(
                "Only Binance Futures Testnet is permitted: " + TESTNET_BASE_URL
            )
        if timeout_seconds <= 0:
            raise ConfigurationError(
                "REQUEST_TIMEOUT_SECONDS must be greater than zero."
            )
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = TESTNET_BASE_URL
        self.timeout_seconds = timeout_seconds
        self.logger = logger or logging.getLogger("trading_bot")

    def get_exchange_info(self) -> dict[str, Any]:
        """Return public exchange metadata used for symbol and filter validation."""
        return self._request("GET", "/fapi/v1/exchangeInfo", signed=False)

    def create_order(self, params: dict[str, str]) -> dict[str, Any]:
        """Create a signed new order request."""
        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, str] | None = None,
        signed: bool = False,
    ) -> dict[str, Any]:
        request_params = dict(params or {})
        if signed:
            request_params["timestamp"] = str(int(time.time() * 1000))
            query = urlencode(request_params)
            request_params["signature"] = hmac.new(
                self.api_secret.encode("utf-8"), query.encode("utf-8"), hashlib.sha256
            ).hexdigest()

        safe_params = {
            key: value for key, value in request_params.items() if key != "signature"
        }
        self.logger.info(
            "Binance API request",
            extra={"context": {"method": method, "path": path, "params": safe_params}},
        )
        url = f"{self.base_url}{path}"
        if method == "GET" and request_params:
            url = f"{url}?{urlencode(request_params)}"
        encoded_body = (
            urlencode(request_params).encode("utf-8") if method != "GET" else None
        )
        request = Request(
            url,
            data=encoded_body,
            method=method,
            headers={
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                status_code = response.status
                raw_body = response.read().decode("utf-8")
        except HTTPError as error:
            status_code = error.code
            raw_body = error.read().decode("utf-8", errors="replace")
        except (URLError, TimeoutError, OSError) as error:
            self.logger.error("Network failure", exc_info=True)
            raise NetworkError(
                f"Could not reach Binance Futures Testnet: {error}"
            ) from error

        try:
            body = json.loads(raw_body)
        except json.JSONDecodeError:
            body = {"raw_response": raw_body[:1000]}

        self.logger.info(
            "Binance API response",
            extra={"context": {"status_code": status_code, "response": body}},
        )
        if 200 <= status_code < 300:
            return body

        message = str(body.get("msg", "Unexpected Binance response"))
        if status_code in (401, 403) or "api-key" in message.lower():
            raise AuthenticationError(f"Authentication failed: {message}")
        raise ApiError(f"Binance API error ({status_code}): {message}", status_code)
