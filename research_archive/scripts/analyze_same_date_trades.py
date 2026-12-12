"""
Analyze Same-Date Trade Clustering:
Do trades taken on the exact same Monday entry date produce the same outcome (all win together or all lose together)?
"""
import os
import pandas as pd
import numpy as np

WORKSPACE = r"c:\Users\ASAD\Desktop\v42"
f_brk = os.path.join(WORKSPACE, "new_strategy", "finalist_breakout_low.csv")
df = pd.read_csv(f_brk)

# Group by entry_date
date_groups = df.groupby('entry_date')

clusters = []

for entry_date, group in date_groups:
    n = len(group)
    wins = (group['pnl_pct'] > 0).sum()
    losses = (group['pnl_pct'] <= 0).sum()
    win_rate = (wins / n) * 100.0
    avg_pnl = group['pnl_pct'].mean()
    stocks = group[['name', 'symbol', 'pnl_pct', 'peak_gain_pct']].to_dict('records')
    
    # Classify outcome uniformity
    if wins == n:
        outcome = "ALL WON (100% Win)"
    elif losses == n:
        outcome = "ALL LOST (0% Win)"
    else:
        outcome = "MIXED (Divergent)"
        
    clusters.append({
        "entry_date": entry_date,
        "n_trades": n,
        "wins": wins,
        "losses": losses,
        "win_rate": win_rate,
        "avg_pnl": avg_pnl,
        "outcome": outcome,
        "stocks": stocks
    })

cdf = pd.DataFrame(clusters)

print("=" * 110)
print("SAME-DATE ENTRY ANALYSIS: DO TRADES ENTERED ON THE SAME MONDAY SHARE THE SAME RESULT?")
print("=" * 110)

# Summary of cluster uniformity
multi_trade_dates = cdf[cdf['n_trades'] > 1]
single_trade_dates = cdf[cdf['n_trades'] == 1]

all_won_cnt = (multi_trade_dates['wins'] == multi_trade_dates['n_trades']).sum()
all_lost_cnt = (multi_trade_dates['losses'] == multi_trade_dates['n_trades']).sum()
mixed_cnt = ((multi_trade_dates['wins'] > 0) & (multi_trade_dates['losses'] > 0)).sum()

print(f"\nTotal Unique Entry Dates: {len(cdf)}")
print(f"Dates with Single Trade:   {len(single_trade_dates)}")
print(f"Dates with Multiple Trades: {len(multi_trade_dates)}")
print(f"  - Dates where ALL trades WON:  {all_won_cnt} ({all_won_cnt/len(multi_trade_dates)*100:.1f}%)")
print(f"  - Dates where ALL trades LOST: {all_lost_cnt} ({all_lost_cnt/len(multi_trade_dates)*100:.1f}%)")
print(f"  - Dates with MIXED results:    {mixed_cnt} ({mixed_cnt/len(multi_trade_dates)*100:.1f}%)")

print("\n" + "=" * 125)
print("DETAILED BREAKDOWN OF ALL MULTI-TRADE DATES")
print("=" * 125)
print(f"{'Entry Date':<12} | {'Trades':>6} | {'W / L':>7} | {'Win%':>6} | {'Avg P&L%':>9} | {'Outcome Verdict':<20} | {'Stocks & Individual P&L'}")
print("-" * 125)

for _, c in multi_trade_dates.sort_values('entry_date').iterrows():
    stocks_str = ", ".join([f"{s['symbol']} ({s['pnl_pct']:+.1f}%)" for s in c['stocks']])
    wl_str = f"{c['wins']}/{c['losses']}"
    print(f"{c['entry_date']:<12} | {c['n_trades']:>6} | {wl_str:>7} | {c['win_rate']:>5.1f}% | {c['avg_pnl']:>+8.2f}% | {c['outcome']:<20} | {stocks_str}")

print("\n" + "=" * 125)
print("DEEP DIVE: NOTABLE SAME-DAY CLUSTERS")
print("=" * 125)

# Detailed inspection of key clusters
for _, c in multi_trade_dates[multi_trade_dates['n_trades'] >= 3].sort_values('entry_date').iterrows():
    print(f"\n--- Entry Date: {c['entry_date']} ({c['n_trades']} Trades Entered Simultaneously) ---")
    print(f"Summary: {c['wins']} Wins, {c['losses']} Losses (Avg Return: {c['avg_pnl']:+.2f}%)")
    for s in c['stocks']:
        status = "WIN " if s['pnl_pct'] > 0 else "LOSS"
        print(f"  * {s['name'][:25]:<25} ({s['symbol']:<13}) -> {status}: P&L = {s['pnl_pct']:>+7.2f}% | Peak Run-up = {s['peak_gain_pct']:>+7.2f}%")
