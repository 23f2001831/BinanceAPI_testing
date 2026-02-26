"""Lightweight AI trading signals using technical indicators."""

import numpy as np
from bot.client import BinanceClient, BinanceClientError


class SignalGenerator:
    """Generate trading signals from technical indicators."""

    def __init__(self, client: BinanceClient = None):
        self.client = client or BinanceClient()

    def get_klines(self, symbol, interval="1h", limit=100):
        """Fetch historical klines/candlestick data."""
        try:
            klines = self.client._client.futures_klines(
                symbol=symbol, interval=interval, limit=limit
            )
            closes = np.array([float(k[4]) for k in klines])
            highs = np.array([float(k[2]) for k in klines])
            lows = np.array([float(k[3]) for k in klines])
            volumes = np.array([float(k[5]) for k in klines])
            return closes, highs, lows, volumes
        except Exception as e:
            raise BinanceClientError(f"Failed to fetch klines: {e}")

    # ========================================================================
    # Technical Indicators
    # ========================================================================

    def sma(self, data, period):
        """Simple Moving Average."""
        if len(data) < period:
            return np.array([])
        return np.convolve(data, np.ones(period) / period, mode="valid")

    def ema(self, data, period):
        """Exponential Moving Average."""
        if len(data) < period:
            return np.array([])
        multiplier = 2 / (period + 1)
        ema_values = [np.mean(data[:period])]
        for price in data[period:]:
            ema_values.append((price - ema_values[-1]) * multiplier + ema_values[-1])
        return np.array(ema_values)

    def rsi(self, data, period=14):
        """Relative Strength Index (0-100)."""
        if len(data) < period + 1:
            return None
        deltas = np.diff(data)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)

        avg_gain = np.mean(gains[:period])
        avg_loss = np.mean(losses[:period])

        for i in range(period, len(gains)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period

        if avg_loss == 0:
            return 100
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))

    def macd(self, data, fast=12, slow=26, signal=9):
        """MACD (Moving Average Convergence Divergence)."""
        if len(data) < slow + signal:
            return None, None, None
        ema_fast = self.ema(data, fast)
        ema_slow = self.ema(data, slow)

        # Align arrays
        diff = len(ema_fast) - len(ema_slow)
        macd_line = ema_fast[diff:] - ema_slow
        signal_line = self.ema(macd_line, signal)

        # Align for histogram
        diff2 = len(macd_line) - len(signal_line)
        histogram = macd_line[diff2:] - signal_line

        return macd_line[-1], signal_line[-1], histogram[-1]

    def bollinger_bands(self, data, period=20, std_dev=2):
        """Bollinger Bands."""
        if len(data) < period:
            return None, None, None
        sma = np.mean(data[-period:])
        std = np.std(data[-period:])
        upper = sma + (std_dev * std)
        lower = sma - (std_dev * std)
        return upper, sma, lower

    # ========================================================================
    # Signal Generation
    # ========================================================================

    def analyze(self, symbol, interval="1h"):
        """Analyze symbol and return signal with reasoning."""
        closes, highs, lows, volumes = self.get_klines(symbol, interval, limit=100)
        current_price = closes[-1]

        # Calculate indicators
        rsi_val = self.rsi(closes)
        macd_line, signal_line, histogram = self.macd(closes)
        sma_20 = self.sma(closes, 20)[-1] if len(closes) >= 20 else None
        sma_50 = self.sma(closes, 50)[-1] if len(closes) >= 50 else None
        ema_12 = self.ema(closes, 12)[-1] if len(closes) >= 12 else None
        bb_upper, bb_mid, bb_lower = self.bollinger_bands(closes)

        # Score system (-100 to +100)
        score = 0
        reasons = []

        # RSI Analysis
        if rsi_val is not None:
            if rsi_val < 30:
                score += 25
                reasons.append(f"RSI oversold ({rsi_val:.1f})")
            elif rsi_val < 40:
                score += 10
                reasons.append(f"RSI low ({rsi_val:.1f})")
            elif rsi_val > 70:
                score -= 25
                reasons.append(f"RSI overbought ({rsi_val:.1f})")
            elif rsi_val > 60:
                score -= 10
                reasons.append(f"RSI high ({rsi_val:.1f})")

        # MACD Analysis
        if histogram is not None:
            if histogram > 0 and macd_line > signal_line:
                score += 20
                reasons.append("MACD bullish crossover")
            elif histogram < 0 and macd_line < signal_line:
                score -= 20
                reasons.append("MACD bearish crossover")

        # Moving Average Analysis
        if sma_20 and sma_50:
            if sma_20 > sma_50:
                score += 15
                reasons.append("SMA20 > SMA50 (uptrend)")
            else:
                score -= 15
                reasons.append("SMA20 < SMA50 (downtrend)")

        # Price vs EMA
        if ema_12:
            if current_price > ema_12:
                score += 10
                reasons.append("Price above EMA12")
            else:
                score -= 10
                reasons.append("Price below EMA12")

        # Bollinger Bands
        if bb_lower and bb_upper:
            if current_price <= bb_lower:
                score += 20
                reasons.append("Price at lower Bollinger Band")
            elif current_price >= bb_upper:
                score -= 20
                reasons.append("Price at upper Bollinger Band")

        # Determine signal
        if score >= 40:
            signal = "STRONG_BUY"
        elif score >= 15:
            signal = "BUY"
        elif score <= -40:
            signal = "STRONG_SELL"
        elif score <= -15:
            signal = "SELL"
        else:
            signal = "HOLD"

        return {
            "symbol": symbol,
            "interval": interval,
            "price": current_price,
            "signal": signal,
            "score": score,
            "reasons": reasons,
            "indicators": {
                "rsi": round(rsi_val, 2) if rsi_val else None,
                "macd": round(macd_line, 4) if macd_line else None,
                "macd_signal": round(signal_line, 4) if signal_line else None,
                "macd_histogram": round(histogram, 4) if histogram else None,
                "sma_20": round(sma_20, 2) if sma_20 else None,
                "sma_50": round(sma_50, 2) if sma_50 else None,
                "ema_12": round(ema_12, 2) if ema_12 else None,
                "bb_upper": round(bb_upper, 2) if bb_upper else None,
                "bb_lower": round(bb_lower, 2) if bb_lower else None,
            },
        }


def get_signal(symbol, interval="1h"):
    """Convenience function to get trading signal."""
    generator = SignalGenerator()
    return generator.analyze(symbol, interval)
