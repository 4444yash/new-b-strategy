import sys
import os
sys.path.append("new_strategy")
import pandas as pd
import numpy as np
from test_cap_models import simulate_trade_with_stop, pooled

diffs = []
for idx, r in pooled.iterrows():
    base = simulate_trade_with_stop(r['symbol'], r['entry_date'], r['exit_date'], float(r['entry_price']), float(r['initial_stop']), cap_pct=None)
    c15 = simulate_trade_with_stop(r['symbol'], r['entry_date'], r['exit_date'], float(r['entry_price']), float(r['initial_stop']), cap_pct=15)
    
    # Check if exit_date, exit_price, or pnl_pct changed
    if abs(base['pnl_pct'] - c15['pnl_pct']) > 0.01 or base['exit_date'] != c15['exit_date']:
        diffs.append({
            'symbol': r['symbol'],
            'dataset': r['dataset'],
            'entry_date': r['entry_date'],
            'entry_price': round(float(r['entry_price']), 2),
            'orig_stop': round(float(r['initial_stop']), 2),
            'orig_risk_pct': round(float(r['initial_stop_pct']), 2),
            'capped_stop': round(float(r['entry_price']) * 0.85, 2),
            'base_exit_date': base['exit_date'],
            'base_exit_price': round(base['exit_price'], 2),
            'base_pnl_pct': round(base['pnl_pct'], 2),
            'base_exit_reason': base['exit_reason'],
            'c15_exit_date': c15['exit_date'],
            'c15_exit_price': round(c15['exit_price'], 2),
            'c15_pnl_pct': round(c15['pnl_pct'], 2),
            'c15_exit_reason': c15['exit_reason'],
            'delta_pnl': round(c15['pnl_pct'] - base['pnl_pct'], 2)
        })

df_diffs = pd.DataFrame(diffs)
print(f"Total trades changed under previous 15% weekly cap: {len(df_diffs)}")
df_diffs.to_csv("new_strategy/trades_changed_15cap_weekly.csv", index=False)
print(df_diffs[['symbol', 'dataset', 'orig_risk_pct', 'base_exit_date', 'base_pnl_pct', 'c15_exit_date', 'c15_pnl_pct', 'delta_pnl']].to_string())
