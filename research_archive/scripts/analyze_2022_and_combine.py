import pandas as pd
import numpy as np

# Load 2022 breakdown
df2022 = pd.read_csv('new_strategy/cohort2022_trade_breakdown.csv')
print(f"=== 2022 COHORT RESULTS ===")
print(f"Total Trades: {len(df2022)}")
wins = df2022[df2022['pnl_pct'] > 0]
losses = df2022[df2022['pnl_pct'] <= 0]
wr = len(wins) / len(df2022) * 100
avg_w = wins['pnl_pct'].mean()
avg_l = losses['pnl_pct'].mean()
pf = wins['pnl_pct'].sum() / abs(losses['pnl_pct'].sum()) if len(losses) > 0 else np.nan
net = df2022['pnl_pct'].sum()
avg_h = df2022['hold_days'].mean()
print(f"Win Rate: {wr:.1f}% ({len(wins)}W / {len(losses)}L)")
print(f"Avg Win: +{avg_w:.1f}% | Avg Loss: {avg_l:.1f}%")
print(f"Payoff Ratio: {abs(avg_w/avg_l):.2f}x")
print(f"Profit Factor: {pf:.2f}")
print(f"Net Cumulative PnL: +{net:.1f}%")
print(f"Avg Hold Duration: {avg_h:.1f} days")
print(f"Earliest Entry: {df2022['entry_date'].min()} | Latest Exit: {df2022['exit_date'].max()}")

print("\n--- All Trades Breakdown ---")
for idx, r in df2022.sort_values(by='pnl_pct', ascending=False).iterrows():
    print(f"{r['symbol']:<15} | Entry: {r['entry_date']} ({r['entry_price']:.1f}) | Exit: {r['exit_date']} ({r['exit_price']:.1f}) | PnL: {r['pnl_pct']:+6.1f}% | Peak: +{r['peak_gain_pct']:5.1f}% | Hold: {r['hold_days']:2d}d | {r['exit_reason']}")

