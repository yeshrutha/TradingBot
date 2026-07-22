"""Binance Futures Testnet trading bot package."""

# Keep package import lightweight so validation utilities can be used without
# importing HTTP dependencies. The client and service are imported directly
# from ``bot.client`` and ``bot.orders`` by application code.
