"""
Core backtest engine for QQQ strategy.
Implements discrete bar-by-bar backtesting with SL/TP/exit logic.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
import math


@dataclass(frozen=True)
class BacktestMetrics:
    total_return_pct: float
    monthly_return_pct: float
    sharpe: float
    max_drawdown_pct: float
    trades: int
    wins: int
    losses: int
    winrate_pct: float
    required_account_aud: float | None


def max_drawdown(equity: list[float]) -> float:
    """Calculate max drawdown from equity curve."""
    peak = equity[0] if equity else 0.0
    worst = 0.0
    for x in equity:
        peak = max(peak, x)
        if peak:
            worst = max(worst, (peak - x) / peak * 100.0)
    return worst


def backtest_discrete(
    bars: list[dict],
    signal_fn,
    stop_loss_pct: float,
    take_profit_pct: float,
    max_hold_bars: int = 20,
    cooldown_bars: int = 5,
    position_size_pct: float = 10.0,
) -> dict:
    """
    Discrete bar-by-bar backtest.
    One trade at a time, cooldown between trades.

    Args:
        bars: OHLCV bars with 'open','high','low','close','volume'
        signal_fn: callable(closes: list[float], idx: int) -> 1 or None
        stop_loss_pct: stop loss % (e.g. 0.5)
        take_profit_pct: take profit % (e.g. 4.0)
        max_hold_bars: exit after N bars if no SL/TP hit
        cooldown_bars: bars to wait after close before new entry
        position_size_pct: fraction of equity per trade (default 10%)

    Returns:
        dict with metrics + equity curve
    """
    if len(bars) < 30:
        return _empty_result()

    closes = [b['close'] for b in bars]
    equity = [1.0]
    returns = []
    wins = 0
    losses = 0
    in_position = False
    entry_bar = 0
    entry_price = 0.0
    cooldown_remaining = 0

    for i in range(20, len(bars) - 1):
        current_price = closes[i]

        if in_position:
            sl_price = entry_price * (1 - stop_loss_pct / 100)
            tp_price = entry_price * (1 + take_profit_pct / 100)
            high = bars[i].get('high', current_price)
            low = bars[i].get('low', current_price)
            held = i - entry_bar

            exit_price = None
            exit_reason = None

            if low <= sl_price:
                exit_price = sl_price
                exit_reason = 'sl'
            elif high >= tp_price:
                exit_price = tp_price
                exit_reason = 'tp'
            elif held >= max_hold_bars:
                exit_price = current_price
                exit_reason = 'timeout'

            if exit_price is not None:
                ret = (exit_price - entry_price) / entry_price
                position_return = ret * (position_size_pct / 100)
                returns.append(position_return)
                equity.append(equity[-1] * (1 + position_return))
                in_position = False
                cooldown_remaining = cooldown_bars
                if ret > 0:
                    wins += 1
                else:
                    losses += 1
            else:
                equity.append(equity[-1])
        else:
            equity.append(equity[-1])
            if cooldown_remaining > 0:
                cooldown_remaining -= 1
                continue

            signal = signal_fn(closes, i)
            if signal == 1 and not in_position:
                in_position = True
                entry_bar = i
                entry_price = current_price

    if not returns:
        return _empty_result()

    return _compute_metrics(returns, equity, wins, losses)


def _empty_result() -> dict:
    return {
        'trades': 0, 'total': 0.0, 'monthly': 0.0, 'sharpe': 0.0,
        'mdd': 0.0, 'returns': [], 'wins': 0, 'losses': 0,
        'winrate': 0.0, 'equity': [1.0],
    }


def _compute_metrics(returns: list[float], equity: list[float], wins: int, losses: int) -> dict:
    total = (equity[-1] - 1) * 100
    n = len(returns)
    monthly = total if n <= 21 else ((equity[-1] ** (21.0 / max(1, n))) - 1) * 100
    avg = sum(returns) / n
    var = sum((r - avg) ** 2 for r in returns) / max(1, n - 1)
    sharpe = (avg / math.sqrt(var) * math.sqrt(252)) if var > 0 else 0.0
    mdd = max_drawdown(equity)
    return {
        'trades': n,
        'total': round(total, 2),
        'monthly': round(monthly, 2),
        'sharpe': round(sharpe, 2),
        'mdd': round(mdd, 2),
        'returns': returns,
        'wins': wins,
        'losses': losses,
        'winrate': round(wins / n * 100, 1) if n else 0.0,
        'equity': equity,
    }


def feasibility_required_account(target_monthly_aud: float, monthly_return_pct: float) -> float | None:
    if monthly_return_pct <= 0:
        return None
    return target_monthly_aud / (monthly_return_pct / 100.0)
