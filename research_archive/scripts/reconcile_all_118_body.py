import os
import pandas as pd
import numpy as np

# 1. Load source files
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")
audit_df = pd.read_csv("new_strategy/ladder_vs_base_full_audit.csv")

dev_cache = "new_strategy/data_cache"
oos_cache = "new_strategy/oos_data_cache"

# Combine IS and OOS
is_df['dataset'] = 'IS'
oos_df['dataset'] = 'OOS'

# Common columns to extract
cols_is = ['symbol', 'name', 'listing_date', 'signal_date', 'entry_date', 'entry_price', 'initial_stop', 'dataset']
cols_oos = ['symbol', 'name', 'listing_date', 'signal_date', 'entry_date', 'entry_price', 'initial_stop', 'dataset']

combined = pd.concat([is_df[cols_is], oos_df[cols_oos]], ignore_index=True)
assert len(combined) == 118, f"Expected 118 trades, got {len(combined)}"

# Merge with audit_df to get ladder_pnl_pct and outcome
audit_sub = audit_df[['symbol', 'entry_date', 'ladder_pnl_pct', 'ladder_reason']]
merged = pd.merge(combined, audit_sub, on=['symbol', 'entry_date'], how='inner')
assert len(merged) == 118, f"Expected 118 trades after merge with audit, got {len(merged)}"

merged['outcome'] = np.where(merged['ladder_pnl_pct'] > 0, 'WIN', 'LOSS')

# 2. Extract signal candle directly from weekly cache
records = []
for idx, row in merged.iterrows():
    sym = row['symbol']
    sig_dt = row['signal_date']
    dataset = row['dataset']
    
    # Try finding weekly CSV
    p_dev = os.path.join(dev_cache, f"{sym}.csv")
    p_oos = os.path.join(oos_cache, f"{sym}.csv")
    
    if os.path.exists(p_dev):
        w_path = p_dev
    elif os.path.exists(p_oos):
        w_path = p_oos
    else:
        raise FileNotFoundError(f"Could not find weekly CSV for {sym}")
        
    df_w = pd.read_csv(w_path)
    df_w['date_str'] = pd.to_datetime(df_w['date']).dt.strftime('%Y-%m-%d')
    df_w = df_w.sort_values('date_str').reset_index(drop=True)
    
    # Match the signal date
    match = df_w[df_w['date_str'] == sig_dt]
    if len(match) == 0:
        raise ValueError(f"Signal date {sig_dt} not found in {w_path} for {sym}")
        
    sig_row = match.iloc[0]
    bar_idx = match.index[0]
    
    s_open = float(sig_row['open'])
    s_high = float(sig_row['high'])
    s_low = float(sig_row['low'])
    s_close = float(sig_row['close'])
    
    # Previous close
    if bar_idx > 0:
        prev_close = float(df_w.iloc[bar_idx - 1]['close'])
    else:
        prev_close = s_open
        
    body_pts = s_close - s_open
    body_pct_open = (body_pts / s_open) * 100.0
    body_pct_close = (body_pts / s_close) * 100.0
    tr = max(s_high - s_low, abs(s_high - prev_close), abs(s_low - prev_close))
    tr_pct = (tr / prev_close) * 100.0
    
    records.append({
        'symbol': sym,
        'name': row['name'],
        'dataset': dataset,
        'signal_date': sig_dt,
        'entry_date': row['entry_date'],
        'open': round(s_open, 2),
        'high': round(s_high, 2),
        'low': round(s_low, 2),
        'close': round(s_close, 2),
        'prev_close': round(prev_close, 2),
        'body_pts': round(body_pts, 2),
        'body_pct_open': round(body_pct_open, 2),
        'body_pct_close': round(body_pct_close, 2),
        'true_range': round(tr, 2),
        'true_range_pct': round(tr_pct, 2),
        'outcome': row['outcome'],
        'ladder_pnl_pct': round(row['ladder_pnl_pct'], 2),
        'exit_reason': row['ladder_reason']
    })

reconciled_df = pd.DataFrame(records)
assert len(reconciled_df) == 118

reconciled_df.to_csv("new_strategy/reconciled_118_body.csv", index=False)
print("Reconciliation complete! Saved 118 trades to new_strategy/reconciled_118_body.csv")

# Print verification statistics
n_win = len(reconciled_df[reconciled_df['outcome'] == 'WIN'])
n_loss = len(reconciled_df[reconciled_df['outcome'] == 'LOSS'])
print(f"Total Trades: {len(reconciled_df)} | Wins: {n_win} ({(n_win/118)*100:.1f}%) | Losses: {n_loss}")
print(f"Overall Average Body % (vs Open): {reconciled_df['body_pct_open'].mean():.2f}%")
print(f"Overall Median Body % (vs Open) : {reconciled_df['body_pct_open'].median():.2f}%")
print(f"Winners Average Body % (vs Open): {reconciled_df[reconciled_df['outcome']=='WIN']['body_pct_open'].mean():.2f}%")
print(f"Losers Average Body % (vs Open) : {reconciled_df[reconciled_df['outcome']=='LOSS']['body_pct_open'].mean():.2f}%")
