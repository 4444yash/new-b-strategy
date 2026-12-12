import pandas as pd

df10 = pd.read_csv("new_strategy/oos_10slot_trades.csv")
print("=" * 80)
print("10-SLOT EXECUTED TRADES (CHRONOLOGICAL):")
print("=" * 80)
for idx, r in df10.iterrows():
    print(f"{r['symbol']:<15} | Entry: {r['entry_date']} @ {r['entry_price']:7.2f} | Exit: {r['exit_date']} @ {r['exit_price']:7.2f} | PnL: {r['pnl_pct']:+6.1f}% | Peak: {r['peak_gain_pct']:+6.1f}% | {r['exit_reason']}")
