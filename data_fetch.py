"""
Data fetching for QQQ backtest.
Uses yfinance to fetch and cache OHLCV data.
"""
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional

try:
    import yfinance as yf
    YFINANCE_AVAILABLE = True
except ImportError:
    YFINANCE_AVAILABLE = False


DEFAULT_CACHE_DIR = Path("data/cache")
DEFAULT_CACHE_DIR.mkdir(parents=True, exist_ok=True)


def fetch_bars(
    symbol: str,
    interval: str = "1d",
    months: int = 60,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    force_refresh: bool = False,
) -> list[dict]:
    """
    Fetch OHLCV bars for symbol via yfinance.

    Args:
        symbol: ticker symbol (e.g. 'QQQ')
        interval: '1d', '1h', '1wk'
        months: lookback period in months
        cache_dir: where to cache JSON files
        force_refresh: bypass cache

    Returns:
        list of OHLCV dicts with keys: open, high, low, close, volume, timestamp
    """
    cache_file = cache_dir / f"{symbol}_{interval}_{months}mo.json"

    if not force_refresh and cache_file.exists():
        data = json.loads(cache_file.read_text())
        print(f"[data_fetch] Loaded {len(data)} bars from cache: {cache_file.name}")
        return data

    if not YFINANCE_AVAILABLE:
        raise RuntimeError("yfinance not installed: pip install yfinance")

    end = datetime.now()
    start = end - timedelta(days=months * 30)

    ticker = yf.Ticker(symbol)
    df = ticker.history(start=start, end=end, interval=interval, auto_adjust=True)

    if df.empty:
        raise ValueError(f"No data returned for {symbol} on {interval}")

    bars = []
    for ts, row in df.iterrows():
        bars.append({
            "timestamp": str(ts),
            "open": float(row["Open"]),
            "high": float(row["High"]),
            "low": float(row["Low"]),
            "close": float(row["Close"]),
            "volume": int(row["Volume"]),
        })

    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(bars, indent=2))
    print(f"[data_fetch] Fetched {len(bars)} bars for {symbol} ({interval}), cached to {cache_file.name}")

    return bars


def clear_cache(symbol: str = None, cache_dir: Path = DEFAULT_CACHE_DIR):
    """Delete cached data files."""
    if symbol:
        for f in cache_dir.glob(f"{symbol}_*.json"):
            f.unlink()
            print(f"[data_fetch] Cleared: {f.name}")
    else:
        for f in cache_dir.glob("*.json"):
            f.unlink()
        print("[data_fetch] Cleared all cache")
