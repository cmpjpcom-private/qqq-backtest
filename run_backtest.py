#!/usr/bin/env python3
"""
QQQ Backtest CLI.

Usage:
    python run_backtest.py --symbol QQQ --timeframe 1d --sl 0.5 --tp 4.0
    python run_backtest.py --symbol QQQ --timeframe 1h --sl 1.5 --tp 3.0
    python run_backtest.py --symbol QQQ --strategy macd_rsi
    python run_backtest.py --symbol QQQ --all
"""
import argparse
import json
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

from backtest import backtest_discrete, feasibility_required_account
from strategies import (
    make_momentum_v0_signal,
    make_macd_signal,
    make_rsi_momentum_signal,
    make_macd_rsi_confirmed_signal,
)
from data_fetch import fetch_bars


STRATEGIES = {
    "momentum_v0":    make_momentum_v0_signal(20, 5),
    "macd_12_26":     make_macd_signal(12, 26),
    "macd_8_17":      make_macd_signal(8, 17),
    "rsi_momentum":   make_rsi_momentum_signal(14, 30, 20),
    "macd_rsi":       make_macd_rsi_confirmed_signal(8, 17, 14),
}

INTERVAL_MONTHS = {
    "1h":  3,
    "1d":  60,
    "1wk": 120,
}


def print_metrics(bt: dict, target_monthly: float = 500.0):
    req = feasibility_required_account(target_monthly, bt['monthly'])
    req_str = f"AUD {req:,.0f}" if req else "N/A"
    print(f"  Trades:     {bt['trades']}")
    print(f"  Total:      {bt['total']:+.2f}%")
    print(f"  Monthly:    {bt['monthly']:+.2f}%")
    print(f"  Sharpe:     {bt['sharpe']:.2f}")
    print(f"  MaxDD:      {bt['mdd']:.2f}%")
    print(f"  Win Rate:   {bt['winrate']:.1f}%")
    print(f"  Req. Acct:  {req_str}")


def run_single(
    symbol: str, interval: str,
    sl: float, tp: float,
    strategy_name: str,
    max_hold: int, cooldown: int,
    target_monthly: float = 500.0,
    force_refresh: bool = False,
):
    bars = fetch_bars(symbol, interval, INTERVAL_MONTHS.get(interval, 60), force_refresh=force_refresh)
    signal_fn = STRATEGIES[strategy_name]

    print(f"\n{'='*60}")
    print(f"QQQ Backtest — {interval} | {strategy_name} | SL={sl}% TP={tp}%")
    print(f"Bars: {len(bars)} | {bars[0]['timestamp'][:10]} → {bars[-1]['timestamp'][:10]}")
    print("-" * 60)

    bt = backtest_discrete(bars, signal_fn, sl, tp, max_hold, cooldown)
    print_metrics(bt, target_monthly)

    out = {
        "symbol": symbol, "interval": interval,
        "strategy": strategy_name,
        "sl": sl, "tp": tp,
        "max_hold": max_hold, "cooldown": cooldown,
        **bt,
        "required_account_aud": feasibility_required_account(target_monthly, bt['monthly']),
        "timestamp": datetime.now().isoformat(),
    }
    results_dir = Path("results")
    results_dir.mkdir(exist_ok=True)
    fname = results_dir / f"{symbol}_{interval}_{strategy_name}_sl{sl}_tp{tp}.json"
    fname.write_text(json.dumps(out, indent=2))
    print(f"  → Saved: {fname.name}")
    return out


def run_all(symbol: str, interval: str, target_monthly: float = 500.0):
    bars = fetch_bars(symbol, interval, INTERVAL_MONTHS.get(interval, 60))

    configs = [
        ("momentum_v0",   0.5, 4.0, 20, 5),
        ("momentum_v0",   1.5, 3.0, 20, 5),
        ("macd_12_26",    0.5, 4.0, 20, 5),
        ("macd_12_26",    1.0, 3.0, 20, 5),
        ("macd_8_17",     0.5, 4.0, 20, 5),
        ("macd_8_17",     2.0, 4.0, 20, 5),
        ("rsi_momentum",  0.5, 4.0, 20, 5),
        ("macd_rsi",      0.5, 4.0, 20, 5),
        ("macd_rsi",      1.0, 3.0, 20, 5),
    ]

    results = []
    print(f"\n{'='*80}")
    print(f"QQQ — Full Grid Search | {interval}")
    print(f"{'Strategy':<16} {'SL':>5} {'TP':>5} {'Trades':>6} {'Total%':>8} {'Mo%':>7} {'Sharpe':>7} {'MaxDD%':>7} {'WR%':>6}")
    print("-" * 80)

    for strat_name, sl, tp, max_hold, cooldown in configs:
        signal_fn = STRATEGIES[strat_name]
        bt = backtest_discrete(bars, signal_fn, sl, tp, max_hold, cooldown)
        if bt['trades'] == 0:
            continue
        results.append({
            "strategy": strat_name, "sl": sl, "tp": tp,
            "max_hold": max_hold, "cooldown": cooldown, **bt,
            "required_account": feasibility_required_account(target_monthly, bt['monthly']),
        })
        print(f"  {strat_name:<14} {sl:>5} {tp:>5} {bt['trades']:>6} {bt['total']:>8.2f} {bt['monthly']:>7.2f} {bt['sharpe']:>7.2f} {bt['mdd']:>7.2f} {bt['winrate']:>6.1f}")

    results.sort(key=lambda x: x['monthly'], reverse=True)

    results_dir = Path("results")
    results_dir.mkdir(exist_ok=True)
    out_file = results_dir / f"{symbol}_{interval}_all_configs.json"
    out_file.write_text(json.dumps(results, indent=2))
    print(f"\n→ Top result: {results[0]['strategy']} SL={results[0]['sl']}% TP={results[0]['tp']}% | Monthly={results[0]['monthly']:+.2f}%")
    print(f"→ Saved {len(results)} configs to: {out_file.name}")
    return results


def main():
    parser = argparse.ArgumentParser(description="QQQ Backtest")
    parser.add_argument("--symbol",    default="QQQ")
    parser.add_argument("--timeframe", default="1d", choices=["1h", "1d", "1wk"])
    parser.add_argument("--strategy",  default="momentum_v0", choices=list(STRATEGIES.keys()))
    parser.add_argument("--sl",         type=float, default=0.5)
    parser.add_argument("--tp",         type=float, default=4.0)
    parser.add_argument("--max-hold",   type=int, default=20)
    parser.add_argument("--cooldown",   type=int, default=5)
    parser.add_argument("--target",     type=float, default=500.0)
    parser.add_argument("--all",        action="store_true")
    parser.add_argument("--refresh",    action="store_true")
    args = parser.parse_args()

    if args.all:
        run_all(args.symbol, args.timeframe, args.target)
    else:
        run_single(
            args.symbol, args.timeframe,
            args.sl, args.tp,
            args.strategy,
            args.max_hold, args.cooldown,
            args.target, args.refresh,
        )


if __name__ == "__main__":
    main()
