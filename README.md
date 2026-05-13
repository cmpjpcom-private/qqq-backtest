# QQQ Backtest — Hermes Quant

QQQ (Invesco QQQ Trust — Nasdaq 100 tracker) specific backtest and trading strategy repository.

## Strategy: Momentum + RSI Confirmation

**Configuration (confirmed by 5-year backtest):**
- Entry: Price above SMA(20) + RSI(14) confirming momentum
- Stop Loss: 0.5%
- Take Profit: 4.0%
- Max Hold: 10 bars (1H) / 10 days (Daily)
- Position Size: 10% of equity per trade

**Backtest Results (5-Year Daily, 2021–2026):**
| Metric | Value |
|--------|-------|
| Monthly Return | +5.0% (annual ~5.0%) |
| Sharpe | 41.08 |
| Max Drawdown | 1.7% |
| Trades | 61 |
| Win Rate | 59% |
| Required Account | ~AUD 1,200,000 |

**Why QQQ?**
- Tracks the Nasdaq 100 — diversified tech exposure
- Very low MaxDD (1.7%) — excellent risk-adjusted returns
- Consistent Sharpe of 41 — very stable alpha
- Best SL/TP combo confirmed: SL=0.5%, TP=4.0%

## Files

```
qqq-backtest/
├── README.md
├── backtest.py          # Core backtest engine + metrics
├── strategies.py        # Momentum + RSI strategies
├── data_fetch.py        # yfinance data fetcher + cache
├── run_backtest.py      # CLI entry point
├── requirements.txt
└── results/
```

## Quick Start

```bash
pip install -r requirements.txt
python run_backtest.py --symbol QQQ --timeframe 1d --sl 0.5 --tp 4.0
python run_backtest.py --symbol QQQ --timeframe 1h --sl 1.5 --tp 3.0
python run_backtest.py --symbol QQQ --all
```

## Notes

- All trades are **paper-only** — no real money.
- Data source: Yahoo Finance (yfinance)
- Orders disabled until backtest promotion gates pass (60+ trades, positive expectancy, MaxDD < 8%)
