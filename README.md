# Binance Futures Trading Bot

> Automated crypto futures trading with AI signals | Python + Flask + Binance API

Production-ready trading bot for Binance Futures Testnet featuring technical analysis, multiple order types, and both CLI/web interfaces.

![AI Demo](images/Screenshot%202026-02-26%20222020.png)

## ⚡ Features

- **Order Execution**: Market, Limit, Stop-Market, Stop-Limit orders
- **AI Trading Signals**: Technical analysis using RSI, MACD, Moving Averages, Bollinger Bands
- **Multi-Interface**: Interactive CLI menu + command-line args + web dashboard
- **Risk Management**: Pre-trade validation, balance checks, order confirmations
- **Production-Ready**: Logging, error handling, input validation, secure credentials

![Web Dashboard](images/Screenshot%202026-02-26%20222033.png)

## 🛠️ Tech Stack

| Technology | Purpose |
|------------|---------|
| **Python 3.8+** | Core language |
| **python-binance** | Binance API wrapper |
| **Typer** | CLI framework |
| **Flask** | Web framework |
| **NumPy** | Technical indicators |

## 🚀 Quick Start

`ash
# 1. Setup
git clone <repo>
cd trading_bot
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt

# 2. Configure API keys
cp .env.example .env
# Edit .env with your Binance Testnet API keys from https://testnet.binancefuture.com

# 3. Run
python cli.py              # Interactive CLI
python web/app.py          # Web UI at http://127.0.0.1:5000
`

## 📖 Usage

### Interactive CLI
`ash
python cli.py
`
Menu-driven interface with numbered options for placing orders, checking balance, and viewing AI signals.

![AI Signal Analysis](images/Screenshot%202026-02-26%20222049.png)

### Command-Line
`ash
# Market order
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Limit order
python cli.py order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000

# Stop order
python cli.py order --symbol BTCUSDT --side BUY --type STOP --quantity 0.01 --stop-price 61000 --price 61500
`

### Web Dashboard
`ash
python web/app.py  # Open http://127.0.0.1:5000
`
Real-time price monitoring, AI signals, order placement, and balance tracking.

## 🤖 AI Signal System

Scoring algorithm (-100 to +100) based on:
- **RSI**: Oversold/overbought conditions
- **MACD**: Momentum crossovers
- **Moving Averages**: Trend direction (SMA20/50, EMA12)
- **Bollinger Bands**: Volatility extremes

**Signals**: STRONG_BUY (+40+), BUY (+15 to +39), HOLD (-14 to +14), SELL (-15 to -39), STRONG_SELL (-40-)

## 📁 Project Structure

```
trading_bot/
├── bot/
│   ├── client.py          # Binance API wrapper
│   ├── orders.py          # Order placement
│   ├── signals.py         # AI signal generator
│   ├── validators.py      # Input validation
│   └── logging_config.py  # Logging setup
├── web/
│   ├── app.py             # Flask API
│   └── templates/index.html
├── logs/trading_bot.log
├── cli.py                 # CLI entry point
└── .env                   # API credentials
```

## 🎓 Skills Demonstrated

**Backend**: RESTful API integration, async data processing, error handling, secure credential management  
**Frontend**: Responsive web design, vanilla JS, real-time data updates  
**Software Engineering**: OOP, clean architecture, validation, logging, documentation  
**FinTech**: Crypto futures trading, technical analysis, risk management  
**DevOps**: Virtual environments, dependency management, environment-based config

## 🔧 Troubleshooting

| Issue | Solution |
|-------|----------|
| `APIError(code=-2015)` | Insufficient margin - reduce quantity or add testnet funds |
| `APIError(code=-2014)` | Invalid API keys - use Testnet credentials, not production |
| Orders show `NEW` not `FILLED` | LIMIT orders wait for price; MARKET should fill instantly |
| Web UI not loading | Ensure Flask running: `python web/app.py` on port 5000 |

## 📝 Logging

All activities logged to `logs/trading_bot.log` and console.

**Format**: `timestamp | level | module | message`

**Example**:
```
2026-02-26 22:11:29 | INFO | trading_bot.client | Placing order: {'symbol': 'BTCUSDT', 'side': 'BUY', 'type': 'MARKET'}
2026-02-26 22:11:36 | INFO | trading_bot.client | Order response: {'orderId': 12550706117, 'status': 'FILLED'}
```

## 🚧 Future Enhancements

- [ ] WebSocket streaming for real-time price updates
- [ ] LSTM/GRU ML models for price prediction
- [ ] Backtesting engine with historical data
- [ ] Database layer (PostgreSQL/SQLite) for order history
- [ ] Position management (view/close/modify open positions)
- [ ] Dockerization for easy deployment
- [ ] Unit tests with pytest

## ⚠️ Disclaimer

**For educational purposes only.** This is testnet software - not financial advice. Cryptocurrency trading involves substantial risk. Always DYOR and test thoroughly before any real trading.

## 📞 Contact

**Developer**: [Your Name]  
**LinkedIn**: [Your Profile]  
**GitHub**: [Your Profile]

---

<p align="center">Built with Python ❤️ | © 2024</p>
