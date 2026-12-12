import os
import pandas as pd
import numpy as np

# Load daily data and weekly data for all Mainboard stocks
mb_master = pd.read_csv("new_strategy/master_mainboard_ipo_trades.csv")
pending = pd.read_csv("new_strategy/new_stocks_pending.csv")
mainboard_syms = list(dict.fromkeys(list(mb_master['symbol']) + list(pending['symbol'])))

from test_daily_timeframe import daily_data, find_daily_breakout
from production_strategy_engine import simulate_ipo_trade, calculate_supertrend

hybrid_trades = []

for sym in daily_data:
    df_d = daily_data[sym]
    # Check daily breakout above Opening Week High (first 5 days high)
    bo = find_daily_breakout(df_d, ref_mode="week1")
    if not bo:
        continue
        
    # Build weekly dataframe
    df_d_copy = df_d.copy()
    df_d_copy['dt'] = pd.to_datetime(df_d_copy['date_str'])
    df_d_copy['week_start'] = df_d_copy['dt'].dt.to_period('W-SUN').apply(lambda r: r.start_time)
    weekly_bars = []
    for w_start, grp in df_d_copy.groupby('week_start'):
        weekly_bars.append({
            'date': grp['date_str'].iloc[0],
            'open': grp['open'].iloc[0],
            'high': grp['high'].max(),
            'low': grp['low'].min(),
            'close': grp['close'].iloc[-1],
            'volume': grp['volume'].sum()
        })
    df_w = pd.DataFrame(weekly_bars).sort_values('date').reset_index(drop=True)
    
    # Simulate trade: Entry on the exact DAILY date of breakout + 1, Exit on WEEKLY HWM / Supertrend
    entry_dt = bo['entry_date']
    entry_p = bo['entry_price']
    
    # Run weekly simulation with exact daily entry
    res = simulate_ipo_trade(df_w, df_d, entry_dt, entry_p, raw_initial_stop=bo['signal_low'],
                             cap_threshold=50.0, giveback_pct=20.0, max_hard_sl_pct=15.0)
    if res:
        res['symbol'] = sym
        hybrid_trades.append(res)

hdf = pd.DataFrame(hybrid_trades)
w = hdf[hdf['pnl_pct'] > 0]
l = hdf[hdf['pnl_pct'] <= 0]
n = len(hdf)
wr = len(w) / n * 100.0
aw = w['pnl_pct'].mean()
al = abs(l['pnl_pct'].mean())
pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum())
net = hdf['pnl_pct'].sum()
exp = (wr / 100.0 * aw) - ((1.0 - wr / 100.0) * al)

print("=" * 100)
print("HYBRID TIMEFRAME MODEL (DAILY ENTRY + WEEKLY HWM/ST EXIT)")
print("=" * 100)
print(f"Trades: {n} | Win Rate: {wr:.1f}% ({len(w)}W / {len(l)}L)")
print(f"Avg Win: +{aw:.1f}% | Avg Loss: -{al:.1f}% | Payoff: {aw/al:.2f}x")
print(f"Profit Factor: {pf:.2f} | Expectancy: +{exp:.2f}% | Net PnL: {net:+.1f}%")
print()
print("Top 10 Winners in Hybrid Model:")
print(hdf.sort_values(by='pnl_pct', ascending=False)[['symbol', 'entry_date', 'peak_gain_pct', 'pnl_pct', 'hold_weeks', 'exit_reason']].head(10).to_string(index=False))

