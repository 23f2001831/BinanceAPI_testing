"""Binance Futures Testnet client wrapper."""

import logging
import os

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException
from dotenv import load_dotenv
from requests.exceptions import RequestException

FUTURES_TESTNET_URL = "https://testnet.binancefuture.com"

logger = logging.getLogger("trading_bot.client")


class BinanceClientError(Exception):
    pass


class BinanceClient:
    """Wrapper for Binance Futures Testnet API."""

    def __init__(self):
        load_dotenv()
        api_key = os.getenv("API_KEY")
        api_secret = os.getenv("API_SECRET")

        if not api_key or not api_secret:
            raise BinanceClientError("API_KEY and API_SECRET must be set in .env file.")

        self._client = Client(api_key, api_secret, testnet=True)
        self._client.FUTURES_URL = FUTURES_TESTNET_URL
        
        # Set position mode to one-way (easier for beginners)
        try:
            self._client.futures_change_position_mode(dualSidePosition=False)
        except Exception:
            pass  # Already in one-way mode or not supported
        
        logger.info("BinanceClient initialised (Futures Testnet)")

    def get_account_balance(self):
        """Get available USDT balance."""
        try:
            account = self._client.futures_account()
            for asset in account.get("assets", []):
                if asset["asset"] == "USDT":
                    return float(asset["availableBalance"])
            return 0.0
        except Exception as exc:
            logger.error("Failed to get balance: %s", exc)
            raise BinanceClientError(f"Failed to get balance: {exc}") from exc

    def get_all_balances(self):
        """Get all USDT balance types."""
        try:
            account = self._client.futures_account()
            for asset in account.get("assets", []):
                if asset["asset"] == "USDT":
                    return {
                        "available": float(asset.get("availableBalance", 0)),
                        "wallet": float(asset.get("walletBalance", 0)),
                        "margin": float(asset.get("marginBalance", 0)),
                    }
            return {"available": 0.0, "wallet": 0.0, "margin": 0.0}
        except Exception as exc:
            logger.error("Failed to get balances: %s", exc)
            raise BinanceClientError(f"Failed to get balances: {exc}") from exc

    def get_symbol_price(self, symbol):
        """Get current price for a symbol."""
        try:
            ticker = self._client.futures_symbol_ticker(symbol=symbol)
            return float(ticker["price"])
        except Exception as exc:
            logger.error("Failed to get price for %s: %s", symbol, exc)
            raise BinanceClientError(f"Failed to get price: {exc}") from exc

    def place_order(self, **params):
        """Place a futures order and return the response dict."""
        logger.info("Placing order: %s", params)

        try:
            response = self._client.futures_create_order(**params)
            logger.info("Order response: %s", response)
            return response

        except (BinanceAPIException, BinanceOrderException) as exc:
            logger.error("Binance error: %s", exc, exc_info=True)
            raise BinanceClientError(f"Binance error: {exc.message}") from exc

        except RequestException as exc:
            logger.error("Network error: %s", exc, exc_info=True)
            raise BinanceClientError(f"Network error: {exc}") from exc

        except Exception as exc:
            logger.error("Unexpected error: %s", exc, exc_info=True)
            raise BinanceClientError(f"Unexpected error: {exc}") from exc
