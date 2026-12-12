import pandas as pd
import numpy as np
import os
import sys

sys.path.insert(0, 'new_strategy')
from test_profit_capture_models import DATA_MEMORY, simulate_profit_model, get_stats

df_is = pd.read_csv('new_strategy/finalist_breakout_low.csv')
df_oos = pd.read_csv('new_strategy/oos_trades.csv')
df_is['dataset'] = 'Dev'
df_oos['dataset'] = 'OOS'
pooled = pd.concat([df_is, df_oos], ignore_index=True)

daily_cache = 'new_strategy/daily_cache'

# Identify circuit locked at entry
results = []

for _, r in pooled.iterrows():
    sym = r['symbol']
    e_dt = r['entry_date']
    orig_ep = float(r['entry_price'])
    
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
    
    # Prior close
    prev_c = float(df_d.iloc[e_idx - 1]['close']) if e_idx > 0 else float(e_bar['open'])
    open_pct = (float(e_bar['open']) - prev_c) / prev_c * 100.0
    day_pct = (float(e_bar['close']) - prev_c) / prev_c * 100.0
    
    is_locked_uc = (float(e_bar['high']) == float(e_bar['low']) and day_pct >= 4.5) or (float(e_bar['open']) == float(e_bar['high']) and open_pct >= 4.5)
    
    # Check SME vs Mainboard
    # BSE SME or NSE SME usually have mcap < 500 Cr or .BO with small mcap
    # Also lot size in SME is typically 1000+ shares
    mcap = r.get('mcap', np.nan)
    is_micro_sme = (mcap < 500) if pd.notnull(mcap) else ('.BO' in sym or 'SM' in sym)
    
    # Base simulation
    base_res = simulate_profit_model(sym, e_dt, orig_ep, float(r['initial_stop']), model_type='ladder_multiplier', mult_low=3.0, mult_mid=2.0, mult_high=1.5)
    
    if base_res:
        results.append({
            'symbol': sym,
            'entry_date': e_dt,
            'is_locked_uc': is_locked_uc,
            'is_micro_sme': is_micro_sme,
            'mcap': mcap,
            'pnl_pct': base_res['pnl_pct'],
            'peak_gain_pct': base_res['peak_gain_pct'],
            'dataset': r['dataset']
        })

res_df = pd.DataFrame(results)

print("=" * 80)
print("REAL-WORLD EXECUTION AUDIT: UPPER CIRCUITS & MARKET CAP SEGMENTS")
print("=" * 80)

# Segment 1: All Trades (Theoretical backtest)
st_all = get_stats(results)
print(f"1. ALL TRADES (Theoretical Backtest): {st_all['n']} trades")
print(f"   Win Rate: {st_all['wr']:.1f}% | Avg Win: +{st_all['avg_w']:.1f}% | Avg Loss: -{st_all['avg_l']:.1f}% | PF: {st_all['pf']:.2f} | Net: {st_all['net_sum']:+.1f}%")
print()

# Segment 2: Filter out trades that opened locked at Upper Circuit (Skip UC Locks)
no_uc = [t for t in results if not t['is_locked_uc']]
st_no_uc = get_stats(no_uc)
print(f"2. EXCLUDING TRADES LOCKED AT UPPER CIRCUIT ON ENTRY (Realistic Liquidity): {st_no_uc['n']} trades")
print(f"   (Skipped {len(results) - len(no_uc)} un-fillable circuit-locked stocks)")
print(f"   Win Rate: {st_no_uc['wr']:.1f}% | Avg Win: +{st_no_uc['avg_w']:.1f}% | Avg Loss: -{st_no_uc['avg_l']:.1f}% | PF: {st_no_uc['pf']:.2f} | Net: {st_no_uc['net_sum']:+.1f}%")
print()

# Segment 3: Mainboard vs Micro/SME
mainboard = [t for t in results if not t['is_micro_sme']]
st_mb = get_stats(mainboard)
print(f"3. MAINBOARD STOCKS ONLY (Liquid, 1-share lot size, no SME trap): {st_mb['n']} trades")
print(f"   Win Rate: {st_mb['wr']:.1f}% | Avg Win: +{st_mb['avg_w']:.1f}% | Avg Loss: -{st_mb['avg_l']:.1f}% | PF: {st_mb['pf']:.2f} | Net: {st_mb['net_sum']:+.1f}%")
print()

# Segment 4: SME/Micro Stocks Only
sme_only = [t for t in results if t['is_micro_sme']]
st_sme = get_stats(sme_only)
print(f"4. MICRO / SME STOCKS ONLY: {st_sme['n']} trades")
print(f"   Win Rate: {st_sme['wr']:.1f}% | Avg Win: +{st_sme['avg_w']:.1f}% | Avg Loss: -{st_sme['avg_l']:.1f}% | PF: {st_sme['pf']:.2f} | Net: {st_sme['net_sum']:+.1f}%")

