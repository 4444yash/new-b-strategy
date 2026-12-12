import pandas as pd
import numpy as np
import os
import sys

sys.path.insert(0, 'new_strategy')
from test_profit_capture_models import DATA_MEMORY, simulate_profit_model

mb_df = pd.read_csv("new_strategy/mainboard_trades_audit.csv")
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")
meta = pd.concat([is_df[['symbol', 'name']], oos_df[['symbol', 'name']]]).drop_duplicates('symbol')
mb_df = mb_df.merge(meta, on='symbol', how='left')

comparisons = []

for _, r in mb_df.iterrows():
    sym = r['symbol']
    e_dt = r['entry_date']
    ep = float(r['entry_price'])
    stop = ep * 0.85
    
    # Model 1: Ladder ST (3.0 -> 2.0 -> 1.5)
    ladder_res = simulate_profit_model(sym, e_dt, ep, stop, model_type='ladder_multiplier', mult_low=3.0, mult_mid=2.0, mult_high=1.5)
    
    # Model 2: Giveback Cap (Max 20% DD after +50%)
    cap20_res = simulate_profit_model(sym, e_dt, ep, stop, model_type='peak_giveback_cap', min_gain=50.0, giveback_pct=20.0)
    
    if ladder_res and cap20_res:
        peak = round(ladder_res['peak_gain_pct'], 1)
        l_pnl = round(ladder_res['pnl_pct'], 1)
        c_pnl = round(cap20_res['pnl_pct'], 1)
        delta = round(c_pnl - l_pnl, 1)
        
        comparisons.append({
            'symbol': sym,
            'name': r['name'],
            'dataset': r['dataset'],
            'entry_date': e_dt,
            'entry_price': ep,
            'peak_gain_pct': peak,
            'ladder_pnl': l_pnl,
            'ladder_exit': ladder_res['exit_date'],
            'ladder_reason': ladder_res['exit_reason'],
            'cap20_pnl': c_pnl,
            'cap20_exit': cap20_res['exit_date'],
            'cap20_reason': cap20_res['exit_reason'],
            'delta_pnl': delta
        })

comp_df = pd.DataFrame(comparisons)
comp_df.to_csv("new_strategy/mainboard_stockwise_changes.csv", index=False)

print("=" * 110)
print("MAINBOARD STOCK-BY-STOCK AUDIT: LADDER SUPERTREND vs 20% GIVEBACK CAP")
print("=" * 110)

changed = comp_df[comp_df['delta_pnl'] != 0].sort_values(by='delta_pnl', ascending=False)
unchanged = comp_df[comp_df['delta_pnl'] == 0]

print(f"Total Mainboard Stocks: {len(comp_df)}")
print(f"Stocks where results CHANGED: {len(changed)}")
print(f"Stocks where results remained UNCHANGED: {len(unchanged)}")
print()

print(f"--- TRADES WITH POSITIVE DELTA (Captured More Profit / Saved Loss): {len(changed[changed['delta_pnl'] > 0])} stocks ---")
pos = changed[changed['delta_pnl'] > 0].sort_values(by='delta_pnl', ascending=False)
print(pos[['symbol', 'name', 'dataset', 'peak_gain_pct', 'ladder_pnl', 'cap20_pnl', 'delta_pnl']].to_string(index=False))
print()

print(f"--- TRADES WITH NEGATIVE DELTA (Exited Earlier than Ladder): {len(changed[changed['delta_pnl'] < 0])} stocks ---")
neg = changed[changed['delta_pnl'] < 0].sort_values(by='delta_pnl', ascending=True)
print(neg[['symbol', 'name', 'dataset', 'peak_gain_pct', 'ladder_pnl', 'cap20_pnl', 'delta_pnl']].to_string(index=False))

