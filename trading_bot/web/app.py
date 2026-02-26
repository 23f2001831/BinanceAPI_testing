"""Flask web UI for trading bot."""

from flask import Flask, render_template, request, jsonify
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.client import BinanceClient, BinanceClientError
from bot.orders import place_market_order, place_limit_order, place_stop_order
from bot.signals import get_signal
from bot.validators import validate_order_params, ValidationError
from bot.logging_config import setup_logging

app = Flask(__name__)
logger = setup_logging()


# ============================================================================
# Pages
# ============================================================================

@app.route("/")
def index():
    return render_template("index.html")


# ============================================================================
# API Endpoints
# ============================================================================

@app.route("/api/balance")
def api_balance():
    try:
        logger.info("Web API: Fetching balance")
        client = BinanceClient()
        balances = client.get_all_balances()
        return jsonify({"success": True, **balances})
    except BinanceClientError as e:
        logger.error(f"Web API: Balance error - {e}")
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/price/<symbol>")
def api_price(symbol):
    try:
        logger.info(f"Web API: Fetching price for {symbol.upper()}")
        client = BinanceClient()
        price = client.get_symbol_price(symbol.upper())
        return jsonify({"success": True, "symbol": symbol.upper(), "price": price})
    except BinanceClientError as e:
        logger.error(f"Web API: Price error for {symbol} - {e}")
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/signal", methods=["POST"])
def api_signal():
    data = request.json
    symbol = data.get("symbol", "BTCUSDT").upper()
    interval = data.get("interval", "1h")
    
    try:
        logger.info(f"Web API: Generating signal for {symbol} ({interval})")
        result = get_signal(symbol, interval)
        return jsonify({"success": True, **result})
    except Exception as e:
        logger.error(f"Web API: Signal error for {symbol} - {e}")
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/order", methods=["POST"])
def api_order():
    data = request.json
    symbol = data.get("symbol", "").upper()
    side = data.get("side", "").upper()
    order_type = data.get("type", "").upper()
    quantity = float(data.get("quantity", 0))
    price = float(data.get("price")) if data.get("price") else None
    stop_price = float(data.get("stopPrice")) if data.get("stopPrice") else None

    # Validate
    try:
        validate_order_params(symbol, side, order_type, quantity, price, stop_price)
    except ValidationError as e:
        return jsonify({"success": False, "error": str(e)})

    # Execute
    try:
        logger.info(f"Web API: Placing {order_type} order - {side} {quantity} {symbol}")
        client = BinanceClient()
        
        if order_type == "MARKET":
            resp = place_market_order(client, symbol, side, quantity)
        elif order_type == "LIMIT":
            resp = place_limit_order(client, symbol, side, quantity, price)
        elif order_type == "STOP":
            resp = place_stop_order(client, symbol, side, quantity, stop_price, price)
        else:
            return jsonify({"success": False, "error": f"Unknown order type: {order_type}"})

        logger.info(f"Web API: Order placed successfully - ID {resp.get('orderId')}")
        return jsonify({
            "success": True,
            "orderId": resp.get("orderId"),
            "status": resp.get("status"),
            "executedQty": resp.get("executedQty"),
            "avgPrice": resp.get("avgPrice"),
        })
    except BinanceClientError as e:
        logger.error(f"Web API: Order error - {e}")
        return jsonify({"success": False, "error": str(e)})


if __name__ == "__main__":
    logger.info("Starting Flask web server")
    print("\n" + "="*50)
    print("  TRADING BOT WEB UI")
    print("  http://127.0.0.1:5000")
    print("="*50 + "\n")
    app.run(debug=True, port=5000)
