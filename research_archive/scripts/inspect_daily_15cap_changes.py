import os
import pandas as pd
from run_daily_cap_sweep import simulate_trade, pooled

daily_base = [simulate_trade(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), cap_pct=None, daily_rule_mode='initial_only') for _, r in pooled.iterrows()]
daily_c15 = [simulate_trade(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), cap_pct=15, daily_rule_mode='initial_only') for _, r in pooled.iterrows()]

diffs = []
for idx, r in pooled.iterrows():
    tb = daily_base[idx]
    tc = daily_c15[idx]
    if abs(tb['pnl_pct'] - tc['pnl_pct']) > 0.01 or tb['exit_date'] != tc['exit_date']:
        diffs.append({
            'symbol': r['symbol'],
            'dataset': r['dataset'],
            'entry_date': r['entry_date'],
            'entry_price': round(float(r['entry_price']), 2),
            'orig_stop': round(float(r['initial_stop']), 2),
            'orig_risk_pct': round(float(r['initial_stop_pct']), 2),
            'capped_stop': round(float(r['entry_price']) * 0.85, 2),
            'base_exit_date': tb['exit_date'],
            'base_exit_price': round(tb['exit_price'], 2),
            'base_pnl_pct': round(tb['pnl_pct'], 2),
            'base_exit_reason': tb['exit_reason'],
            'c15_exit_date': tc['exit_date'],
            'c15_exit_price': round(tc['exit_price'], 2),
            'c15_pnl_pct': round(tc['pnl_pct'], 2),
            'c15_exit_reason': tc['exit_reason'],
            'delta_pnl': round(tc['pnl_pct'] - tb['pnl_pct'], 2)
        })

df_diffs = pd.DataFrame(diffs)
print(f"Total trades changed under realistic daily 15% cap: {len(df_diffs)}")
df_diffs.to_csv("new_strategy/trades_changed_15cap_daily.csv", index=False)
print(df_diffs[['symbol', 'orig_risk_pct', 'base_exit_date', 'base_pnl_pct', 'c15_exit_date', 'c15_pnl_pct', 'delta_pnl']].to_string())
