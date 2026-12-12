import pandas as pd
import numpy as np

oos_df = pd.read_csv("new_strategy/oos_trades.csv")
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")

print("=" * 80)
print("IN-SAMPLE vs OUT-OF-SAMPLE PROFIT FACTOR ANATOMY")
print("=" * 80)

def decompose_pf(df, name):
    wins = df[df['pnl_pct'] > 0]
    losses = df[df['pnl_pct'] <= 0]
    n = len(df)
    n_w = len(wins)
    n_l = len(losses)
    wr = n_w / n * 100
    sum_w = wins['pnl_pct'].sum()
    sum_l = abs(losses['pnl_pct'].sum())
    avg_w = wins['pnl_pct'].mean()
    avg_l = abs(losses['pnl_pct'].mean())
    pf = sum_w / sum_l
    print(f"\n[{name}] Total Trades: {n}")
    print(f"  Wins: {n_w} ({wr:.1f}%), Losses: {n_l} ({100-wr:.1f}%)")
    print(f"  Gross Gains  : +{sum_w:.1f}% (Avg Win: +{avg_w:.1f}%)")
    print(f"  Gross Losses : -{sum_l:.1f}% (Avg Loss: -{avg_l:.1f}%)")
    print(f"  Profit Factor: {pf:.2f} (+{sum_w:.1f}% / {sum_l:.1f}%)")
    print(f"  Net Arithmetic Return: +{sum_w - sum_l:.1f}% across {n} trades")

decompose_pf(is_df, "IN-SAMPLE (Nov 2023 - Mar 2024)")
decompose_pf(oos_df, "OUT-OF-SAMPLE (Mar 2024 - Oct 2024)")

# Time breakdown for OOS trades (by entry month)
oos_df['entry_month'] = pd.to_datetime(oos_df['entry_date']).dt.to_period('M')
print("\n" + "=" * 80)
print("OOS PERFORMANCE BROKEN DOWN BY ENTRY MONTH:")
print("=" * 80)
for m, g in oos_df.groupby('entry_month'):
    wins = g[g['pnl_pct'] > 0]
    losses = g[g['pnl_pct'] <= 0]
    wr = len(wins) / len(g) * 100
    sum_w = wins['pnl_pct'].sum()
    sum_l = abs(losses['pnl_pct'].sum())
    pf = sum_w / sum_l if sum_l > 0 else 99
    net = sum_w - sum_l
    print(f"Month: {m} | Trades: {len(g):2d} | Win Rate: {wr:5.1f}% ({len(wins)}W/{len(losses)}L) | Net PnL: {net:+7.1f}% | PF: {pf:4.2f}")
