import os
import pandas as pd
import numpy as np

# Load pooled trades
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")

cols = ['symbol', 'name', 'entry_date', 'entry_price', 'exit_date', 'exit_price', 
        'pnl_pct', 'peak_gain_pct', 'hold_weeks', 'exit_reason', 'is_closed', 'initial_stop_pct']

for df in [is_df, oos_df]:
    if 'is_closed' not in df.columns:
        df['is_closed'] = df['exit_reason'] != 'Still Open'

is_df['dataset'] = 'Dev'
oos_df['dataset'] = 'OOS'

pooled = pd.concat([is_df, oos_df], ignore_index=True)

# Now, let's enrich each trade with market structure features from its weekly CSV:
# 1. Base duration (weeks from listing to breakout)
# 2. Breakout volume expansion (Breakout Volume / Avg Prior Volume)
# 3. Breakout candle range % ((High - Low) / Open)
# 4. Breakout close distance above listing high ((Close - ListingHigh) / ListingHigh)
# 5. Initial stop risk % (abs(initial_stop_pct))

enriched_trades = []
for idx, tr in pooled.iterrows():
    sym = tr['symbol']
    # Check both data_cache and oos_data_cache
    p1 = os.path.join("new_strategy", "data_cache", f"{sym}.csv")
    p2 = os.path.join("new_strategy", "oos_data_cache", f"{sym}.csv")
    csv_path = p1 if os.path.exists(p1) else (p2 if os.path.exists(p2) else None)
    
    if not csv_path:
        continue
        
    df_bars = pd.read_csv(csv_path)
    df_bars['date_str'] = pd.to_datetime(df_bars['date']).dt.strftime('%Y-%m-%d')
    
    # Find signal bar (week before entry_date)
    entry_dt = tr['entry_date']
    match_entry = df_bars[df_bars['date_str'] == entry_dt]
    if len(match_entry) == 0:
        continue
    entry_idx = match_entry.index[0]
    signal_idx = entry_idx - 1
    if signal_idx < 1:
        # Signal was bar 0? No, signal must be >= 1
        base_weeks = 1
    else:
        base_weeks = signal_idx
        
    sig_row = df_bars.iloc[signal_idx]
    sig_open = float(sig_row['open'])
    sig_high = float(sig_row['high'])
    sig_low = float(sig_row['low'])
    sig_close = float(sig_row['close'])
    sig_vol = float(sig_row['volume'])
    
    op_high = float(df_bars['high'].iloc[0])
    
    # Prior volume average
    if signal_idx > 1:
        prior_vols = df_bars['volume'].iloc[1:signal_idx].values
        prior_vol_mean = np.mean(prior_vols) if len(prior_vols) > 0 and np.mean(prior_vols) > 0 else sig_vol
    else:
        prior_vol_mean = float(df_bars['volume'].iloc[0])
        
    vol_ratio = (sig_vol / prior_vol_mean) if prior_vol_mean > 0 else 1.0
    candle_range_pct = (sig_high - sig_low) / sig_open * 100.0 if sig_open > 0 else 0.0
    breakout_extension_pct = (sig_close - op_high) / op_high * 100.0 if op_high > 0 else 0.0
    
    item = dict(tr)
    item['base_weeks'] = base_weeks
    item['vol_ratio'] = vol_ratio
    item['candle_range_pct'] = candle_range_pct
    item['breakout_extension_pct'] = breakout_extension_pct
    item['stop_dist_pct'] = abs(tr['initial_stop_pct'])
    item['is_winner'] = tr['pnl_pct'] > 0
    enriched_trades.append(item)

edf = pd.DataFrame(enriched_trades)
print(f"Total Enriched Trades Analyzed: {len(edf)}")

winners = edf[edf['is_winner'] == True]
losers = edf[edf['is_winner'] == False]

print("\n" + "=" * 90)
print(f"{'METRIC / DIMENSION':<35} | {'WINNERS (N=' + str(len(winners)) + ')':<22} | {'LOSERS (N=' + str(len(losers)) + ')':<22} | {'DIFFERENCE / SIGNAL'}")
print("=" * 90)

metrics_to_compare = [
    ("Base Duration (Weeks)", 'base_weeks'),
    ("Breakout Volume Ratio (vs Prior)", 'vol_ratio'),
    ("Breakout Candle Range %", 'candle_range_pct'),
    ("Close Extension above IPO High %", 'breakout_extension_pct'),
    ("Initial Stop Risk Distance %", 'stop_dist_pct'),
    ("Body Above IPO High %", 'body_above_pct'),
    ("Close Location in Range", 'close_loc')
]

for label, col in metrics_to_compare:
    w_mean = winners[col].mean()
    w_med = winners[col].median()
    l_mean = losers[col].mean()
    l_med = losers[col].median()
    diff = w_mean - l_mean
    print(f"{label:<35} | Mean: {w_mean:6.2f} (Med: {w_med:5.2f})| Mean: {l_mean:6.2f} (Med: {l_med:5.2f})| Diff: {diff:+6.2f}")

print("\n" + "=" * 90)
print("DEEP DIVE: BASE DURATION (WEEKS) VS WIN RATE & PROFIT FACTOR")
print("=" * 90)
edf['base_bucket'] = pd.cut(edf['base_weeks'], bins=[-1, 2, 5, 12, 26, 150], labels=['1-2 wks (Immediate)', '3-5 wks (Short)', '6-12 wks (Medium)', '13-26 wks (Stage-1)', '>26 wks (Deep Base)'])
for b, g in edf.groupby('base_bucket'):
    w = g[g['is_winner']]
    l = g[~g['is_winner']]
    wr = len(w) / len(g) * 100 if len(g) > 0 else 0
    sum_w = w['pnl_pct'].sum()
    sum_l = abs(l['pnl_pct'].sum())
    pf = sum_w / sum_l if sum_l > 0 else 99
    print(f"Bucket: {str(b):<22} | N: {len(g):2d} | Win Rate: {wr:5.1f}% ({len(w)}W/{len(l)}L) | Avg PnL: {g['pnl_pct'].mean():+6.1f}% | PF: {pf:5.2f}")

print("\n" + "=" * 90)
print("DEEP DIVE: VOLUME RATIO (EXPANSION) VS WIN RATE & PROFIT FACTOR")
print("=" * 90)
edf['vol_bucket'] = pd.cut(edf['vol_ratio'], bins=[0, 1.0, 2.0, 5.0, 1000], labels=['< 1.0x (Anemic)', '1.0x - 2.0x (Moderate)', '2.0x - 5.0x (Strong)', '> 5.0x (Surge)'])
for b, g in edf.groupby('vol_bucket'):
    w = g[g['is_winner']]
    l = g[~g['is_winner']]
    wr = len(w) / len(g) * 100 if len(g) > 0 else 0
    sum_w = w['pnl_pct'].sum()
    sum_l = abs(l['pnl_pct'].sum())
    pf = sum_w / sum_l if sum_l > 0 else 99
    print(f"Bucket: {str(b):<24} | N: {len(g):2d} | Win Rate: {wr:5.1f}% ({len(w)}W/{len(l)}L) | Avg PnL: {g['pnl_pct'].mean():+6.1f}% | PF: {pf:5.2f}")

print("\n" + "=" * 90)
print("DEEP DIVE: INITIAL STOP DISTANCE (%) VS PERFORMANCE")
print("=" * 90)
edf['stop_bucket'] = pd.cut(edf['stop_dist_pct'], bins=[0, 10, 15, 20, 100], labels=['<10% (Tight)', '10%-15% (Moderate)', '15%-20% (Wide)', '>20% (Deep)'])
for b, g in edf.groupby('stop_bucket'):
    w = g[g['is_winner']]
    l = g[~g['is_winner']]
    wr = len(w) / len(g) * 100 if len(g) > 0 else 0
    sum_w = w['pnl_pct'].sum()
    sum_l = abs(l['pnl_pct'].sum())
    pf = sum_w / sum_l if sum_l > 0 else 99
    print(f"Bucket: {str(b):<22} | N: {len(g):2d} | Win Rate: {wr:5.1f}% ({len(w)}W/{len(l)}L) | Avg PnL: {g['pnl_pct'].mean():+6.1f}% | PF: {pf:5.2f}")
