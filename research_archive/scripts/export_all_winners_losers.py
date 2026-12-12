import os
import pandas as pd

is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")

cols = ['symbol', 'name', 'entry_date', 'entry_price', 'exit_date', 'exit_price', 
        'pnl_pct', 'peak_gain_pct', 'hold_weeks', 'exit_reason']

for df in [is_df, oos_df]:
    if 'peak_gain_pct' not in df.columns and 'peak_price' in df.columns:
        df['peak_gain_pct'] = (df['peak_price'] - df['entry_price']) / df['entry_price'] * 100.0

is_df['dataset'] = 'Dev'
oos_df['dataset'] = 'OOS'

pooled = pd.concat([is_df[cols + ['dataset']], oos_df[cols + ['dataset']]], ignore_index=True)

winners = pooled[pooled['pnl_pct'] > 0].sort_values('pnl_pct', ascending=False).reset_index(drop=True)
losers = pooled[pooled['pnl_pct'] <= 0].sort_values('pnl_pct', ascending=True).reset_index(drop=True)

print(f"Total Pooled Trades: {len(pooled)}")
print(f"Total Winners: {len(winners)}")
print(f"Total Losers: {len(losers)}")

# Save to CSV for persistent records
winners.to_csv("new_strategy/all_118_winners.csv", index=False)
losers.to_csv("new_strategy/all_118_losers.csv", index=False)

print("\nWINNERS SAMPLE (TOP 5):")
print(winners.head(5)[['symbol', 'name', 'pnl_pct', 'peak_gain_pct', 'hold_weeks']])

print("\nLOSERS SAMPLE (WORST 5):")
print(losers.head(5)[['symbol', 'name', 'pnl_pct', 'peak_gain_pct', 'hold_weeks']])
