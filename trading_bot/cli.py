#!/usr/bin/env python3
"""CLI for placing orders on Binance Futures Testnet."""

from typing import Optional
import typer

from bot.client import BinanceClient, BinanceClientError
from bot.logging_config import setup_logging
from bot.orders import place_limit_order, place_market_order, place_stop_order
from bot.signals import get_signal
from bot.validators import ValidationError, validate_order_params

app = typer.Typer(help="Binance Futures Testnet Trading Bot")

# ============================================================================
# Display Helpers
# ============================================================================

def clear_screen():
    print("\033[H\033[J", end="")


def print_header(title):
    print(f"\n{'='*50}")
    print(f"  {title}")
    print(f"{'='*50}\n")


def print_menu(options):
    for i, opt in enumerate(options, 1):
        print(f"  [{i}] {opt}")
    print()


def print_summary(symbol, side, order_type, quantity, price=None, stop_price=None, balance=None, notional=None):
    print(f"\n{'='*50}")
    print(f"  ORDER SUMMARY")
    print(f"{'='*50}")
    print(f"  Symbol   : {symbol}")
    print(f"  Side     : {side}")
    print(f"  Type     : {order_type}")
    print(f"  Quantity : {quantity}")
    if price:
        print(f"  Price    : {price}")
    if stop_price:
        print(f"  Stop     : {stop_price}")
    if notional:
        print(f"  Notional : ~${notional:,.2f} USDT")
    if balance is not None:
        print(f"  Balance  : ${balance:,.2f} USDT")
    print(f"{'='*50}\n")


def print_response(resp):
    status = resp.get('status', 'N/A')
    executed_qty = float(resp.get('executedQty', 0))
    
    print(f"\n{'-'*50}")
    print(f"  ORDER RESPONSE")
    print(f"{'-'*50}")
    print(f"  Order ID     : {resp.get('orderId', 'N/A')}")
    print(f"  Type         : {resp.get('type', 'N/A')}")
    print(f"  Status       : {status}")
    print(f"  Executed Qty : {resp.get('executedQty', 'N/A')}")
    print(f"  Avg Price    : {resp.get('avgPrice', 'N/A')}")
    print(f"{'-'*50}")
    
    # Explain status
    if status == 'NEW' and executed_qty == 0:
        typer.secho("\n  LIMIT order placed - waiting in order book", fg=typer.colors.YELLOW)
        typer.secho("    Use MARKET order for instant execution\n", fg=typer.colors.CYAN)
    elif status == 'FILLED':
        typer.secho("\n   Order fully executed!\n", fg=typer.colors.GREEN)
    elif status == 'PARTIALLY_FILLED':
        typer.secho("\n  Order partially filled\n", fg=typer.colors.YELLOW)
    else:
        print()


# ============================================================================
# Input Helpers with Validation
# ============================================================================

def prompt_choice(prompt_text, choices, allow_back=True):
    """Prompt user to select from choices. Returns selected value or None if back."""
    print_menu(choices)
    if allow_back:
        print("  [0] Back\n")
    
    while True:
        try:
            choice = input(f"{prompt_text}: ").strip()
            if choice == "0" and allow_back:
                return None
            idx = int(choice) - 1
            if 0 <= idx < len(choices):
                return choices[idx]
            typer.secho(f"  Invalid choice. Enter 1-{len(choices)}.", fg=typer.colors.RED)
        except ValueError:
            typer.secho("  Please enter a number.", fg=typer.colors.RED)


def prompt_float(prompt_text, min_val=0, allow_back=True):
    """Prompt for a float value with validation."""
    while True:
        try:
            val = input(f"{prompt_text}: ").strip()
            if val == "0" and allow_back:
                return None
            result = float(val)
            if result <= min_val:
                typer.secho(f"  Value must be greater than {min_val}.", fg=typer.colors.RED)
                continue
            return result
        except ValueError:
            typer.secho("  Please enter a valid number.", fg=typer.colors.RED)


def prompt_string(prompt_text, allow_back=True):
    """Prompt for a string value."""
    while True:
        val = input(f"{prompt_text}: ").strip().upper()
        if val == "0" and allow_back:
            return None
        if val:
            return val
        typer.secho("  Value cannot be empty.", fg=typer.colors.RED)


def prompt_confirm(prompt_text, default=True):
    """Prompt for yes/no confirmation."""
    suffix = "[Y/n]" if default else "[y/N]"
    val = input(f"{prompt_text} {suffix}: ").strip().lower()
    if not val:
        return default
    return val in ("y", "yes")


# ============================================================================
# Balance Check
# ============================================================================

def check_balance(client, symbol, quantity, price=None):
    try:
        balance = client.get_account_balance()
        current_price = price if price else client.get_symbol_price(symbol)
        notional = quantity * current_price
        is_sufficient = balance >= notional
        return balance, notional, is_sufficient
    except BinanceClientError:
        return None, None, True


# ============================================================================
# Order Execution
# ============================================================================

def execute_order(symbol, side, order_type, quantity, price=None, stop_price=None):
    """Execute the order with balance check and confirmation."""
    logger = setup_logging()

    # Validate
    try:
        validate_order_params(symbol, side, order_type, quantity, price, stop_price)
    except ValidationError as e:
        typer.secho(f"\n[VALIDATION ERROR] {e}", fg=typer.colors.RED)
        return False

    try:
        client = BinanceClient()

        # Check balance
        balance, notional, is_sufficient = check_balance(client, symbol, quantity, price)
        print_summary(symbol, side, order_type, quantity, price, stop_price, balance, notional)

        if not is_sufficient:
            typer.secho(f"[WARNING] Insufficient balance! Need ~${notional:,.2f}, have ${balance:,.2f}", fg=typer.colors.YELLOW)
            if not prompt_confirm("Proceed anyway?", default=False):
                typer.secho("Order cancelled.", fg=typer.colors.YELLOW)
                return False

        # Confirm order
        if not prompt_confirm("Place this order?"):
            typer.secho("Order cancelled.", fg=typer.colors.YELLOW)
            return False

        # Execute
        if order_type == "MARKET":
            resp = place_market_order(client, symbol, side, quantity)
        elif order_type == "LIMIT":
            resp = place_limit_order(client, symbol, side, quantity, price)
        elif order_type == "STOP":
            resp = place_stop_order(client, symbol, side, quantity, stop_price, price)
        else:
            typer.secho(f"[ERROR] Unsupported order type: {order_type}", fg=typer.colors.RED)
            return False

        print_response(resp)
        typer.secho("Order placed successfully!", fg=typer.colors.GREEN, bold=True)
        return True

    except BinanceClientError as e:
        typer.secho(f"\n[API ERROR] {e}", fg=typer.colors.RED)
        logger.error("Order failed: %s", e)
        return False
    except Exception as e:
        typer.secho(f"\n[ERROR] {e}", fg=typer.colors.RED)
        logger.error("Unexpected error: %s", e, exc_info=True)
        return False


# ============================================================================
# Interactive Order Flows
# ============================================================================

def flow_market_order():
    """Interactive flow for MARKET order."""
    print_header("MARKET ORDER")
    print("  Enter 0 at any prompt to go back\n")

    symbol = prompt_string("Enter symbol (e.g. BTCUSDT)")
    if not symbol:
        return

    side = prompt_choice("Select side", ["BUY", "SELL"])
    if not side:
        return

    quantity = prompt_float("Enter quantity")
    if not quantity:
        return

    execute_order(symbol, side, "MARKET", quantity)
    input("\nPress Enter to continue...")


def flow_limit_order():
    """Interactive flow for LIMIT order."""
    print_header("LIMIT ORDER")
    print("  Enter 0 at any prompt to go back\n")

    symbol = prompt_string("Enter symbol (e.g. BTCUSDT)")
    if not symbol:
        return

    side = prompt_choice("Select side", ["BUY", "SELL"])
    if not side:
        return

    quantity = prompt_float("Enter quantity")
    if not quantity:
        return

    price = prompt_float("Enter limit price")
    if not price:
        return

    execute_order(symbol, side, "LIMIT", quantity, price=price)
    input("\nPress Enter to continue...")


def flow_stop_order():
    """Interactive flow for STOP order (Stop-Market or Stop-Limit)."""
    print_header("STOP ORDER")
    print("  Enter 0 at any prompt to go back\n")

    symbol = prompt_string("Enter symbol (e.g. BTCUSDT)")
    if not symbol:
        return

    side = prompt_choice("Select side", ["BUY", "SELL"])
    if not side:
        return

    quantity = prompt_float("Enter quantity")
    if not quantity:
        return

    stop_price = prompt_float("Enter stop/trigger price")
    if not stop_price:
        return

    # Ask if user wants Stop-Limit or Stop-Market
    print("\n  Stop Order Type:")
    stop_type = prompt_choice("Select", ["STOP_MARKET (no limit price)", "STOP_LIMIT (with limit price)"])
    if not stop_type:
        return

    price = None
    if "STOP_LIMIT" in stop_type:
        price = prompt_float("Enter limit price")
        if not price:
            return

    execute_order(symbol, side, "STOP", quantity, price=price, stop_price=stop_price)
    input("\nPress Enter to continue...")


def flow_check_balance():
    """Check account balance."""
    print_header("ACCOUNT BALANCE")
    try:
        client = BinanceClient()
        balances = client.get_all_balances()
        print(f"  Available Balance : ${balances['available']:,.2f} USDT")
        print(f"  Wallet Balance    : ${balances['wallet']:,.2f} USDT")
        print(f"  Margin Balance    : ${balances['margin']:,.2f} USDT")
        print()
    except BinanceClientError as e:
        typer.secho(f"\n[ERROR] {e}", fg=typer.colors.RED)
    input("Press Enter to continue...")


def flow_ai_signal():
    """Get AI trading signal for a symbol."""
    print_header("AI TRADING SIGNAL")
    print("  Enter 0 to go back\n")

    symbol = prompt_string("Enter symbol (e.g. BTCUSDT)")
    if not symbol:
        return

    intervals = ["15m", "1h", "4h", "1d"]
    interval = prompt_choice("Select timeframe", intervals)
    if not interval:
        return

    print("\n  Analyzing...\n")

    try:
        result = get_signal(symbol, interval)

        # Signal color
        signal = result["signal"]
        if "BUY" in signal:
            color = typer.colors.GREEN
        elif "SELL" in signal:
            color = typer.colors.RED
        else:
            color = typer.colors.YELLOW

        print(f"{'='*50}")
        print(f"  AI SIGNAL ANALYSIS")
        print(f"{'='*50}")
        print(f"  Symbol    : {result['symbol']}")
        print(f"  Timeframe : {result['interval']}")
        print(f"  Price     : ${result['price']:,.2f}")
        print(f"{'='*50}")
        typer.secho(f"  SIGNAL    : {signal}", fg=color, bold=True)
        print(f"  Score     : {result['score']:+d}/100")
        print(f"{'='*50}")

        # Indicators
        ind = result["indicators"]
        print(f"\n  INDICATORS:")
        print(f"  RSI (14)      : {ind['rsi']}")
        print(f"  MACD          : {ind['macd']}")
        print(f"  MACD Signal   : {ind['macd_signal']}")
        print(f"  SMA 20        : {ind['sma_20']}")
        print(f"  SMA 50        : {ind['sma_50']}")
        print(f"  EMA 12        : {ind['ema_12']}")
        print(f"  Bollinger Up  : {ind['bb_upper']}")
        print(f"  Bollinger Low : {ind['bb_lower']}")

        # Reasons
        print(f"\n  ANALYSIS:")
        for reason in result["reasons"]:
            print(f"  - {reason}")
        print()

    except BinanceClientError as e:
        typer.secho(f"\n[ERROR] {e}", fg=typer.colors.RED)
    except Exception as e:
        typer.secho(f"\n[ERROR] {e}", fg=typer.colors.RED)

    input("Press Enter to continue...")


# ============================================================================
# Main Menu
# ============================================================================

def main_menu():
    """Main interactive menu loop."""
    setup_logging()

    while True:
        clear_screen()
        print_header("BINANCE FUTURES TESTNET - TRADING BOT")
        print("  Select an option:\n")
        print("  [1] Market Order")
        print("  [2] Limit Order")
        print("  [3] Stop Order (Stop-Market / Stop-Limit)")
        print("  [4] AI Signal (Technical Analysis)")
        print("  [5] Check Balance")
        print("  [6] Exit")
        print()

        choice = input("Enter choice: ").strip()

        if choice == "1":
            flow_market_order()
        elif choice == "2":
            flow_limit_order()
        elif choice == "3":
            flow_stop_order()
        elif choice == "4":
            flow_ai_signal()
        elif choice == "5":
            flow_check_balance()
        elif choice == "6":
            typer.secho("\nGoodbye!", fg=typer.colors.GREEN)
            break
        else:
            typer.secho("\nInvalid choice. Press Enter to try again.", fg=typer.colors.RED)
            input()


# ============================================================================
# Typer Commands
# ============================================================================

@app.command("interactive")
def interactive_mode():
    """Launch interactive menu mode."""
    main_menu()


@app.command("order")
def single_line_order(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair (e.g. BTCUSDT)"),
    side: str = typer.Option(..., "--side", help="BUY or SELL"),
    order_type: str = typer.Option(..., "--type", "-t", help="MARKET, LIMIT, or STOP"),
    quantity: float = typer.Option(..., "--quantity", "-q", help="Order quantity"),
    price: Optional[float] = typer.Option(None, "--price", "-p", help="Limit price"),
    stop_price: Optional[float] = typer.Option(None, "--stop-price", help="Stop price"),
):
    """Single-line order mode (for scripting)."""
    logger = setup_logging()
    symbol = symbol.upper().strip()
    side = side.upper().strip()
    order_type = order_type.upper().strip()

    try:
        validate_order_params(symbol, side, order_type, quantity, price, stop_price)
    except ValidationError as e:
        typer.secho(f"[VALIDATION ERROR] {e}", fg=typer.colors.RED)
        raise typer.Exit(1)

    try:
        client = BinanceClient()
        balance, notional, _ = check_balance(client, symbol, quantity, price)
        print_summary(symbol, side, order_type, quantity, price, stop_price, balance, notional)

        if order_type == "MARKET":
            resp = place_market_order(client, symbol, side, quantity)
        elif order_type == "LIMIT":
            resp = place_limit_order(client, symbol, side, quantity, price)
        elif order_type == "STOP":
            resp = place_stop_order(client, symbol, side, quantity, stop_price, price)
        else:
            raise typer.Exit(1)

        print_response(resp)
        typer.secho("Order placed successfully!", fg=typer.colors.GREEN, bold=True)

    except BinanceClientError as e:
        typer.secho(f"[API ERROR] {e}", fg=typer.colors.RED)
        logger.error("Order failed: %s", e)
        raise typer.Exit(1)


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    """Binance Futures Testnet Trading Bot."""
    if ctx.invoked_subcommand is None:
        main_menu()


if __name__ == "__main__":
    app()
