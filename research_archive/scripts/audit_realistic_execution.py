import pandas as pd
import numpy as np
import os

df_is = pd.read_csv('new_strategy/finalist_breakout_low.csv')
df_oos = pd.read_csv('new_strategy/oos_trades.csv')
df_is['dataset'] = 'Dev'
df_oos['dataset'] = 'OOS'
pooled = pd.concat([df_is, df_oos], ignore_index=True)

daily_cache = 'new_strategy/daily_cache'

# Check Mainboard vs SME
# In India, SME symbols on NSE often have SME indicators or are on EMERGE. On BSE, SME codes are 54xxxx.
# Let's check mcap or symbol characteristics.
# Also let's check realistic entry: if entry day is locked UC (open == high and chg >= 4.5%), when is the first day with an open circuit (high > low and high > open)?

realistic_trades = []

for _, r in pooled.iterrows():
    sym = r['symbol']
    e_dt = r['entry_date']
    orig_ep = float(r['entry_price'])
    orig_pnl = float(r['pnl_pct'])
    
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
    
    # Check circuit status on entry day and subsequent days
    entry_filled_idx = None
    days_delayed = 0
    
    for k in range(e_idx, min(e_idx + 30, len(df_d))):
        bar = df_d.iloc[k]
        o = float(bar['open'])
        h = float(bar['high'])
        l = float(bar['low'])
        c = float(bar['close'])
        
        # Check if locked upper circuit (cannot buy at open or intraday)
        # In Indian markets, a locked upper circuit has high == low, or open == high and no volume/sellers
        is_locked_uc = (h == l) or (o == h and (k > 0 and (c - float(df_d.iloc[k-1]['close'])) / float(df_d.iloc[k-1]['close']) >= 0.045))
        
        if not is_locked_uc:
            entry_filled_idx = k
            break
        else:
            days_delayed += 1
            
    if entry_filled_idx is None:
        # Never unlocked within 30 days
        entry_filled_idx = e_idx
        
    actual_fill_bar = df_d.iloc[entry_filled_idx]
    actual_fill_price = float(actual_fill_bar['open'])
    actual_fill_date = actual_fill_bar['date_str']
    
    # Slippage / price jump due to circuit lock
    circuit_slippage_pct = (actual_fill_price - orig_ep) / orig_ep * 100.0
    
    mcap = r.get('mcap', np.nan)
    
    realistic_trades.append({
        'symbol': sym,
        'signal_date': r['signal_date'],
        'backtest_entry_date': e_dt,
        'backtest_entry_price': orig_ep,
        'actual_fill_date': actual_fill_date,
        'actual_fill_price': actual_fill_price,
        'days_delayed': days_delayed,
        'circuit_slippage_pct': round(circuit_slippage_pct, 2),
        'orig_pnl': round(orig_pnl, 2),
        'mcap': mcap,
        'dataset': r['dataset']
    })

res_df = pd.DataFrame(realistic_trades)

print("=" * 90)
print("CIRCUIT REALITY AUDIT: CAN YOU ACTUALLY GET FILLED AT BACKTEST PRICES?")
print("=" * 90)
delayed_trades = res_df[res_df['days_delayed'] > 0]
print(f"Total Trades: {len(res_df)}")
print(f"Trades locked in UC on entry day (IMPOSSIBLE to enter at backtest open): {len(delayed_trades)} ({len(delayed_trades)/len(res_df)*100:.1f}%)")
print()
print("Top trades where backtest bought at the bottom, but stock was locked in UC for days:")
print(delayed_trades.sort_values(by='circuit_slippage_pct', ascending=False)[['symbol', 'backtest_entry_price', 'actual_fill_price', 'days_delayed', 'circuit_slippage_pct', 'orig_pnl']].head(15).to_string(index=False))
print()
print(f"Average slippage on circuit-locked stocks: +{delayed_trades['circuit_slippage_pct'].mean():.1f}% worse entry price!")

