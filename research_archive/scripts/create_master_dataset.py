import pandas as pd
import numpy as np
import os
import sys

sys.path.insert(0, 'new_strategy')
from test_profit_capture_models import simulate_profit_model, get_stats

# 1. Load Mainboard IS and OOS 1 trades
mb_57 = pd.read_csv("new_strategy/mainboard_trades_audit.csv")
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")
meta_1 = pd.concat([is_df[['symbol', 'name', 'listing_date']], oos_df[['symbol', 'name', 'listing_date']]]).drop_duplicates('symbol')
mb_57 = mb_57.merge(meta_1, on='symbol', how='left')

# Simulate IS & OOS 1 with finalized Giveback Cap (Max 20% DD after +50%)
trades_part1 = []
for _, r in mb_57.iterrows():
    sym = r['symbol']
    e_dt = r['entry_date']
    ep = float(r['entry_price'])
    stop = ep * 0.85
    
    res = simulate_profit_model(sym, e_dt, ep, stop, model_type='peak_giveback_cap', min_gain=50.0, giveback_pct=20.0)
    if res:
        dataset_label = 'IS (Dev)' if r['dataset'] == 'Dev (IS)' else 'OOS 1'
        trades_part1.append({
            'symbol': sym,
            'name': r['name'],
            'dataset': dataset_label,
            'listing_date': r['listing_date'] if pd.notnull(r['listing_date']) else '-',
            'signal_date': '-', # will fill if available
            'entry_date': res['entry_date'],
            'entry_price': round(res['entry_price'], 2),
            'peak_price': round(res['entry_price'] * (1.0 + res['peak_gain_pct'] / 100.0), 2),
            'peak_gain_pct': round(res['peak_gain_pct'], 2),
            'exit_date': res['exit_date'],
            'exit_price': round(res['exit_price'], 2),
            'exit_reason': res['exit_reason'],
            'hold_weeks': res['hold_weeks'],
            'pnl_pct': round(res['pnl_pct'], 2),
            'is_winner': res['pnl_pct'] > 0
        })

# Fill signal dates for IS and OOS 1
for item in trades_part1:
    sym = item['symbol']
    m_is = is_df[is_df['symbol'] == sym]
    if len(m_is) > 0:
        item['signal_date'] = m_is.iloc[0]['signal_date']
        item['listing_date'] = m_is.iloc[0]['listing_date']
    else:
        m_oos = oos_df[oos_df['symbol'] == sym]
        if len(m_oos) > 0:
            item['signal_date'] = m_oos.iloc[0]['signal_date']
            item['listing_date'] = m_oos.iloc[0]['listing_date']

# 2. Load OOS 2 trades
oos2_df = pd.read_csv("new_strategy/new_stocks_breakout_trades.csv")
trades_part2 = []
for _, r in oos2_df.iterrows():
    trades_part2.append({
        'symbol': r['symbol'],
        'name': r['name'],
        'dataset': 'OOS 2 (New)',
        'listing_date': '-', # can extract from weekly data
        'signal_date': r['signal_date'],
        'entry_date': r['entry_date'],
        'entry_price': round(float(r['entry_price']), 2),
        'peak_price': round(float(r['peak_price']), 2),
        'peak_gain_pct': round(float(r['peak_gain_pct']), 2),
        'exit_date': r['exit_date'],
        'exit_price': round(float(r['exit_price']), 2),
        'exit_reason': r['exit_reason'],
        'hold_weeks': int(r['hold_weeks']),
        'pnl_pct': round(float(r['pnl_pct']), 2),
        'is_winner': float(r['pnl_pct']) > 0
    })

# Fill listing dates for OOS 2 from weekly cache
for item in trades_part2:
    sym = item['symbol']
    p = f"new_strategy/new_ipo_cache/{sym}_weekly.csv"
    if os.path.exists(p):
        w_df = pd.read_csv(p)
        item['listing_date'] = w_df.iloc[0]['date']

# 3. Merge All Trades
all_trades = trades_part1 + trades_part2
master_df = pd.DataFrame(all_trades)
master_df = master_df.sort_values(by='entry_date').reset_index(drop=True)
master_df.to_csv("new_strategy/master_mainboard_ipo_trades.csv", index=False)

print("=" * 115)
print(f"MASTER MAINBOARD IPO DATASET CREATED: {len(master_df)} TOTAL TRADES")
print("=" * 115)
print(f"File saved to: new_strategy/master_mainboard_ipo_trades.csv")
print()

# Summary by Dataset Partition
print(f"{'Dataset Partition':<18} | {'Trades':<6} | {'Wins':<5} | {'Loss':<5} | {'Win Rate':<9} | {'Avg Win':<8} | {'Avg Loss':<8} | {'PF':<5} | {'Net PnL':<9}")
print("-" * 90)

for dset in ['IS (Dev)', 'OOS 1', 'OOS 2 (New)', 'All Mainboard']:
    if dset == 'All Mainboard':
        sub = master_df
    else:
        sub = master_df[master_df['dataset'] == dset]
        
    n = len(sub)
    w = sub[sub['is_winner']]
    l = sub[~sub['is_winner']]
    n_w = len(w)
    n_l = len(l)
    wr = n_w / n * 100.0 if n > 0 else 0
    aw = w['pnl_pct'].mean() if n_w > 0 else 0
    al = abs(l['pnl_pct'].mean()) if n_l > 0 else 0
    sum_w = w['pnl_pct'].sum() if n_w > 0 else 0
    sum_l = abs(l['pnl_pct'].sum()) if n_l > 0 else 0
    pf = sum_w / sum_l if sum_l > 0 else np.nan
    net = sub['pnl_pct'].sum()
    print(f"{dset:<18} | {n:<6} | {n_w:<5} | {n_l:<5} | {wr:5.1f}%   | +{aw:5.1f}% | -{al:5.1f}% | {pf:4.2f}| {net:+8.1f}%")

print("=" * 115)
print()
print("Top 10 Biggest Winners in Master Dataset:")
print(master_df.sort_values(by='pnl_pct', ascending=False)[['symbol', 'name', 'dataset', 'entry_date', 'peak_gain_pct', 'pnl_pct', 'hold_weeks', 'exit_reason']].head(10).to_string(index=False))

