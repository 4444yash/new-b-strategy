import pandas as pd

df = pd.read_csv("new_strategy/oos_trades.csv")
print("=" * 80)
print(f"ALL 61 OOS TRADES - TOP 10 WINNERS:")
print("=" * 80)
top_winners = df.sort_values("pnl_pct", ascending=False).head(10)
for idx, r in top_winners.iterrows():
    print(f"{r['symbol']:<15} | Entry: {r['entry_date']} @ {r['entry_price']:7.2f} | Exit: {r['exit_date']} @ {r['exit_price']:7.2f} | PnL: {r['pnl_pct']:+6.1f}% | Peak: {r['peak_gain_pct']:+6.1f}% | Weeks: {r['hold_weeks']:2.0f} | {r['exit_reason']}")

print("\n" + "=" * 80)
print(f"ALL 61 OOS TRADES - WORST 10 LOSSES:")
print("=" * 80)
worst_losers = df.sort_values("pnl_pct", ascending=True).head(10)
for idx, r in worst_losers.iterrows():
    print(f"{r['symbol']:<15} | Entry: {r['entry_date']} @ {r['entry_price']:7.2f} | Exit: {r['exit_date']} @ {r['exit_price']:7.2f} | PnL: {r['pnl_pct']:+6.1f}% | Peak: {r['peak_gain_pct']:+6.1f}% | Weeks: {r['hold_weeks']:2.0f} | {r['exit_reason']}")

print("\n" + "=" * 80)
print("5-SLOT EXECUTED TRADES (CHRONOLOGICAL):")
print("=" * 80)
df5 = pd.read_csv("new_strategy/oos_5slot_trades.csv")
for idx, r in df5.iterrows():
    print(f"{r['symbol']:<15} | Entry: {r['entry_date']} @ {r['entry_price']:7.2f} | Exit: {r['exit_date']} @ {r['exit_price']:7.2f} | PnL: {r['pnl_pct']:+6.1f}% | Peak: {r['peak_gain_pct']:+6.1f}% | {r['exit_reason']}")

print("\n" + "=" * 80)
print("OPEN TRADES:")
print("=" * 80)
open_tr = df[df['is_closed'] == False]
for idx, r in open_tr.iterrows():
    print(f"{r['symbol']:<15} | Entry: {r['entry_date']} @ {r['entry_price']:7.2f} | Last: {r['exit_date']} @ {r['exit_price']:7.2f} | PnL: {r['pnl_pct']:+6.1f}% | Peak: {r['peak_gain_pct']:+6.1f}%")
