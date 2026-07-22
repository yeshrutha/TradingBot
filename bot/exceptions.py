"""Domain-specific exceptions used by the trading bot."""


class TradingBotError(Exception):
    """Base exception for expected application errors."""


class ConfigurationError(TradingBotError):
    """Raised when required configuration is missing or invalid."""


class ValidationError(TradingBotError):
    """Raised when a command-line value is invalid."""


class NetworkError(TradingBotError):
    """Raised when Binance cannot be reached or times out."""


class AuthenticationError(TradingBotError):
    """Raised when Binance rejects the supplied API credentials."""


class ApiError(TradingBotError):
    """Raised for non-authentication Binance API errors."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
