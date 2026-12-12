import pandas as pd
import numpy as np
from test_trailing_stop_suite import simulate_with_trail, daily_data, bos

# 1. Compare Baseline ST 3.0 vs Breakeven at +20% + ST 3.0 trade-by-trade
trades_base = []
trades_be = []

for sym, b in bos.items():
    t_base = simulate_with_trail(daily_data[sym], b, trail_model="st_3.0")
    t_be = simulate_with_trail(daily_data[sym], b, trail_model="breakeven_at_20_st3")
    trades_base.append(t_base)
    trades_be.append(t_be)

df_base = pd.DataFrame(trades_base).set_index('symbol')
df_be = pd.DataFrame(trades_be).set_index('symbol')

diff_trades = []
for sym in df_base.index:
    pnl_base = df_base.loc[sym, 'pnl_pct']
    pnl_be = df_be.loc[sym, 'pnl_pct']
    if abs(pnl_base - pnl_be) > 0.01:
        diff_trades.append({
            'symbol': sym,
            'entry_date': df_base.loc[sym, 'entry_date'],
            'peak_gain': df_base.loc[sym, 'peak_gain_pct'],
            'pnl_base': pnl_base,
            'pnl_be': pnl_be,
            'diff': pnl_be - pnl_base,
            'exit_date_base': df_base.loc[sym, 'exit_date'],
            'exit_date_be': df_be.loc[sym, 'exit_date']
        })

df_diff = pd.DataFrame(diff_trades)
print("=" * 90)
print("TRADES ALTERED BY THE BREAKEVEN AT +20% RATCHET")
print("=" * 90)
print(df_diff.to_string(index=False))
print("-" * 90)
print(f"Total Trades Altered: {len(df_diff)}")
print(f"Net Difference: {df_diff['diff'].sum():+.2f}%")

# 2. Portfolio Collision Analysis:
# Track all entry dates and see where collisions happen
df_all = pd.DataFrame(trades_be)
df_all['entry_date'] = pd.to_datetime(df_all['entry_date'])
date_counts = df_all['entry_date'].value_counts()
collisions = date_counts[date_counts > 1]

print("\n" + "=" * 90)
print("SAME-DAY ENTRY COLLISIONS AUDIT (Days with > 1 Breakout)")
print("=" * 90)
for dt, count in collisions.sort_index().items():
    syms = df_all[df_all['entry_date'] == dt]['symbol'].tolist()
    print(f"Date: {dt.strftime('%Y-%m-%d')} | Triggers: {count} stocks | Symbols: {', '.join(syms)}")

