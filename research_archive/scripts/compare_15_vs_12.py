import sys
sys.path.append("new_strategy")
import pandas as pd
from run_daily_cap_sweep import simulate_trade, pooled

c15_trades = [simulate_trade(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), cap_pct=15, daily_rule_mode='initial_only') for _, r in pooled.iterrows()]
c12_trades = [simulate_trade(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), cap_pct=12, daily_rule_mode='initial_only') for _, r in pooled.iterrows()]

diffs = []
for t15, t12 in zip(c15_trades, c12_trades):
    if abs(t15['pnl_pct'] - t12['pnl_pct']) > 0.01 or t15['exit_date'] != t12['exit_date']:
        diffs.append({
            'symbol': t15['symbol'],
            'c15_exit': t15['exit_date'],
            'c15_pnl': round(t15['pnl_pct'], 2),
            'c15_reason': t15['exit_reason'],
            'c12_exit': t12['exit_date'],
            'c12_pnl': round(t12['pnl_pct'], 2),
            'c12_reason': t12['exit_reason'],
            'delta_pnl': round(t12['pnl_pct'] - t15['pnl_pct'], 2)
        })

df_diffs = pd.DataFrame(diffs)
print(f"Total trades differing between 15% and 12% cap: {len(df_diffs)}")
print(df_diffs.to_string())
df_diffs.to_csv("new_strategy/diff_15_vs_12.csv", index=False)
