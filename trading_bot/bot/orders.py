"""Order placement logic for Binance Futures Testnet."""

from bot.client import BinanceClient


def place_market_order(client: BinanceClient, symbol: str, side: str, quantity: float):
    """Place a MARKET order."""
    return client.place_order(
        symbol=symbol.upper(),
        side=side.upper(),
        type="MARKET",
        quantity=quantity,
        newOrderRespType="RESULT",  # Get full response immediately
    )


def place_limit_order(client: BinanceClient, symbol: str, side: str, quantity: float, price: float):
    """Place a LIMIT order with GTC time-in-force."""
    return client.place_order(
        symbol=symbol.upper(),
        side=side.upper(),
        type="LIMIT",
        timeInForce="GTC",
        quantity=quantity,
        price=str(price),
    )


def place_stop_order(client: BinanceClient, symbol: str, side: str, quantity: float, stop_price: float, price=None):
    """Place a STOP order. If price is given, uses STOP (stop-limit); otherwise STOP_MARKET."""
    params = {
        "symbol": symbol.upper(),
        "side": side.upper(),
        "quantity": quantity,
        "stopPrice": str(stop_price),
    }

    if price is not None and price > 0:
        params["type"] = "STOP"
        params["timeInForce"] = "GTC"
        params["price"] = str(price)
    else:
        params["type"] = "STOP_MARKET"

    return client.place_order(**params)
