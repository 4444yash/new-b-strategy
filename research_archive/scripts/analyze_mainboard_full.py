import pandas as pd
import numpy as np
import os
import sys

sys.path.insert(0, 'new_strategy')
from test_profit_capture_models import DATA_MEMORY, simulate_profit_model, get_stats

mb_df = pd.read_csv("new_strategy/mainboard_trades_audit.csv")
daily_cache = 'new_strategy/daily_cache'

# 1. Check Circuit Reality on Entry for Mainboard
circuit_checks = []
for _, r in mb_df.iterrows():
    sym = r['symbol']
    e_dt = r['entry_date']
    d_path = os.path.join(daily_cache, f'{sym}.csv')
    if not os.path.exists(d_path):
        continue
    df_d = pd.read_csv(d_path)
    df_d['date_str'] = pd.to_datetime(df_d['date']).dt.strftime('%Y-%m-%d')
    df_d = df_d.sort_values('date_str').reset_index(drop=True)
    match_e = df_d[df_d['date_str'] >= e_dt]
    if len(match_e) == 0:
        continue
    e_idx = match_e.index[0]
    e_bar = df_d.iloc[e_idx]
    
    prev_c = float(df_d.iloc[e_idx - 1]['close']) if e_idx > 0 else float(e_bar['open'])
    open_pct = (float(e_bar['open']) - prev_c) / prev_c * 100.0
    day_pct = (float(e_bar['close']) - prev_c) / prev_c * 100.0
    is_flat_uc = (float(e_bar['high']) == float(e_bar['low']) and day_pct >= 4.5)
    
    circuit_checks.append({
        'symbol': sym,
        'entry_date': e_dt,
        'open_pct': round(open_pct, 2),
        'day_pct': round(day_pct, 2),
        'is_flat_uc': is_flat_uc,
        'vol': int(e_bar['volume']) if 'volume' in e_bar and pd.notnull(e_bar['volume']) else 0
    })

cc_df = pd.DataFrame(circuit_checks)
print("=" * 90)
print(f"MAINBOARD CIRCUIT AUDIT: {len(cc_df)} trades")
print(f"Trades with flat Upper Circuit on Entry: {len(cc_df[cc_df['is_flat_uc']])}")
print("=" * 90)

# 2. Performance Breakdown across Dev (IS) and OOS for Mainboard
dev_mb = mb_df[mb_df['dataset'] == 'Dev (IS)']
oos_mb = mb_df[mb_df['dataset'] == 'OOS']

def print_metrics(df_sub, name):
    n = len(df_sub)
    w = df_sub[df_sub['ladder_pnl_pct'] > 0]
    l = df_sub[df_sub['ladder_pnl_pct'] <= 0]
    wr = len(w) / n * 100.0
    avg_w = w['ladder_pnl_pct'].mean() if len(w) > 0 else 0
    avg_l = abs(l['ladder_pnl_pct'].mean()) if len(l) > 0 else 0
    pf = w['ladder_pnl_pct'].sum() / abs(l['ladder_pnl_pct'].sum()) if len(l) > 0 else np.nan
    net = df_sub['ladder_pnl_pct'].sum()
    exp = (wr / 100.0 * avg_w) - ((1.0 - wr / 100.0) * avg_l)
    print(f"{name:<25} | N={n:<2} | Wins={len(w):<2} | Loss={len(l):<2} | WinRate={wr:5.1f}% | AvgWin=+{avg_w:5.1f}% | AvgLoss=-{avg_l:5.1f}% | PF={pf:4.2f} | Exp=+{exp:5.2f}% | Net={net:+7.1f}%")

print("MAINBOARD PERFORMANCE LEDGER (FROZEN LADDER SUPERTREND):")
print("-" * 115)
print_metrics(mb_df, "All Mainboard")
print_metrics(dev_mb, "Dev / In-Sample (IS)")
print_metrics(oos_mb, "Out-of-Sample (OOS)")
print("-" * 115)
print()

# 3. List of All Winners and All Losers
winners = mb_df[mb_df['ladder_pnl_pct'] > 0].sort_values(by='ladder_pnl_pct', ascending=False)
losers = mb_df[mb_df['ladder_pnl_pct'] <= 0].sort_values(by='ladder_pnl_pct', ascending=True)

print(f"ALL MAINBOARD WINNERS ({len(winners)} trades):")
print(winners[['symbol', 'dataset', 'entry_date', 'entry_price', 'peak_gain_pct', 'ladder_pnl_pct', 'ladder_reason']].to_string(index=False))
print()
print(f"ALL MAINBOARD LOSERS ({len(losers)} trades) - Top 15 Worst:")
print(losers[['symbol', 'dataset', 'entry_date', 'entry_price', 'peak_gain_pct', 'ladder_pnl_pct', 'ladder_reason']].head(15).to_string(index=False))

