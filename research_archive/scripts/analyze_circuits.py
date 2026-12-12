import pandas as pd
import numpy as np
import os

df_is = pd.read_csv('new_strategy/finalist_breakout_low.csv')
df_oos = pd.read_csv('new_strategy/oos_trades.csv')
df_is['dataset'] = 'Dev'
df_oos['dataset'] = 'OOS'
pooled = pd.concat([df_is, df_oos], ignore_index=True)

daily_cache = 'new_strategy/daily_cache'

circuit_stats = []

for _, r in pooled.iterrows():
    sym = r['symbol']
    e_dt = r['entry_date']
    d_path = os.path.join(daily_cache, f'{sym}.csv')
    if not os.path.exists(d_path):
        continue
    df_d = pd.read_csv(d_path)
    df_d['date_str'] = pd.to_datetime(df_d['date']).dt.strftime('%Y-%m-%d')
    df_d = df_d.sort_values('date_str').reset_index(drop=True)
    
    # Find entry day
    match_e = df_d[df_d['date_str'] == e_dt]
    if len(match_e) == 0:
        match_e = df_d[df_d['date_str'] >= e_dt]
        if len(match_e) == 0:
            continue
    e_idx = match_e.index[0]
    e_bar = df_d.iloc[e_idx]
    
    if e_idx > 0:
        prev_c = float(df_d.iloc[e_idx - 1]['close'])
        pct_change = (float(e_bar['close']) - prev_c) / prev_c * 100.0
        open_pct = (float(e_bar['open']) - prev_c) / prev_c * 100.0
    else:
        prev_c = float(e_bar['open'])
        pct_change = 0.0
        open_pct = 0.0
        
    is_flat_uc = (float(e_bar['high']) == float(e_bar['low'])) and (pct_change >= 4.5)
    is_open_high_uc = (float(e_bar['open']) == float(e_bar['high'])) and (open_pct >= 4.5)
    
    consec_uc = 0
    for k in range(e_idx, min(e_idx + 10, len(df_d))):
        bar_k = df_d.iloc[k]
        if k > 0:
            p_c = float(df_d.iloc[k-1]['close'])
            chg = (float(bar_k['close']) - p_c) / p_c * 100.0
            if (float(bar_k['high']) == float(bar_k['low'])) and (chg >= 4.5):
                consec_uc += 1
            elif (float(bar_k['open']) == float(bar_k['high'])) and (chg >= 4.5):
                consec_uc += 1
            else:
                break
        else:
            break
            
    circuit_stats.append({
        'symbol': sym,
        'entry_date': e_bar['date_str'],
        'open_pct': round(open_pct, 2),
        'day_pct': round(pct_change, 2),
        'is_flat_uc': is_flat_uc,
        'is_open_high_uc': is_open_high_uc,
        'consec_uc': consec_uc,
        'vol': int(e_bar['volume']) if 'volume' in e_bar and pd.notnull(e_bar['volume']) else 0,
        'mcap': r.get('mcap', 0),
        'dataset': r['dataset'],
        'pnl': r.get('pnl_pct', 0)
    })

cs_df = pd.DataFrame(circuit_stats)
print(f"Total Analyzed: {len(cs_df)}")
print(f"Trades where entry day opened at UC / Open=High with +4.5%+: {len(cs_df[cs_df['is_open_high_uc']])}")
print(f"Trades where entry day was flat UC (High==Low): {len(cs_df[cs_df['is_flat_uc']])}")
print(f"Trades with 2+ consecutive locked UC days right at entry: {len(cs_df[cs_df['consec_uc'] >= 2])}")
print()
print("Circuit-locked or gap-up UC entries:")
locked = cs_df[cs_df['is_open_high_uc'] | (cs_df['consec_uc'] >= 1)]
print(locked[['symbol', 'entry_date', 'open_pct', 'day_pct', 'consec_uc', 'mcap', 'pnl']].to_string())

