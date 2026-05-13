"""
QQQ-specific trading strategies.
"""
from __future__ import annotations
from typing import Optional
import math


def sma(values: list[float], n: int) -> Optional[float]:
    if len(values) < n:
        return None
    return sum(values[-n:]) / n


def pct_change(old: float, new: float) -> float:
    if old == 0:
        return 0.0
    return (new - old) / old


def ema(values: list[float], n: int) -> float:
    k = 2.0 / (n + 1)
    result = values[0]
    for v in values[1:]:
        result = v * k + result * (1 - k)
    return result


def rsi(prices: list[float], period: int = 14) -> Optional[float]:
    if len(prices) < period + 1:
        return None
    deltas = [prices[i] - prices[i - 1] for i in range(1, len(prices))]
    gains = [d for d in deltas[-period:] if d > 0]
    losses = [-d for d in deltas[-period:] if d < 0]
    avg_gain = sum(gains) / period if gains else 0.0
    avg_loss = sum(losses) / period if losses else 0.0
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


def macd(prices: list[float], fast: int = 12, slow: int = 26) -> Optional[float]:
    if len(prices) < slow + 1:
        return None
    ema_fast = ema(prices, fast)
    ema_slow = ema(prices, slow)
    return ema_fast - ema_slow


def bollinger_bands(prices: list[float], period: int = 20, num_std: float = 2.0):
    if len(prices) < period:
        return None, None, None
    avg = sma(prices, period)
    std = math.sqrt(sum((p - avg) ** 2 for p in prices[-period:]) / period)
    upper = avg + num_std * std
    lower = avg - num_std * std
    return upper, avg, lower


# ── Strategy Factories ────────────────────────────────────────────────────────


def make_momentum_v0_signal(lookback: int = 20, mom_period: int = 5):
    """
    Momentum strategy: price above SMA(lookback) with positive 5-bar momentum.
    Best for QQQ's steady uptrend environment.
    """
    def signal(closes: list[float], idx: int) -> Optional[int]:
        if len(closes) < lookback + 1:
            return None
        avg = sma(closes, lookback)
        if avg is None or closes[-1] <= avg:
            return None
        mom = pct_change(closes[-(mom_period + 1)], closes[-1])
        score = mom * 100
        return 1 if score > 0 else None
    return signal


def make_macd_signal(fast: int = 12, slow: int = 26):
    """
    MACD momentum: buy when MACD line crosses above signal.
    MACD(12,26) + histogram confirmation.
    """
    def signal(closes: list[float], idx: int) -> Optional[int]:
        if len(closes) < slow + 1:
            return None
        macd_val = macd(closes, fast, slow)
        if macd_val is None:
            return None
        # MACD positive = bullish momentum
        return 1 if macd_val > 0 else None
    return signal


def make_rsi_momentum_signal(rsi_period: int = 14, oversold: float = 30, lookback: int = 20):
    """
    RSI momentum confirmation: price above SMA(20) AND RSI < oversold.
    Entry when RSI recovers from oversold = pullback entry.
    """
    def signal(closes: list[float], idx: int) -> Optional[int]:
        if len(closes) < max(rsi_period, lookback) + 1:
            return None
        avg = sma(closes, lookback)
        r = rsi(closes, rsi_period)
        if avg is None or r is None:
            return None
        # In uptrend
        if closes[-1] <= avg:
            return None
        # RSI recovering from oversold (30-40 range = pullback entry)
        if r < oversold or (30 < r < 40):
            return 1
        return None
    return signal


def make_macd_rsi_confirmed_signal(fast: int = 8, slow: int = 17, rsi_period: int = 14):
    """
    MACD + RSI confirmation: MACD bullish AND RSI not overbought.
    Best for QQQ: combines trend (MACD) with timing (RSI).
    """
    def signal(closes: list[float], idx: int) -> Optional[int]:
        if len(closes) < slow + 1:
            return None
        macd_val = macd(closes, fast, slow)
        r = rsi(closes, rsi_period)
        if macd_val is None or r is None:
            return None
        # MACD bullish and RSI not overbought
        if macd_val > 0 and r < 70:
            return 1
        return None
    return signal
