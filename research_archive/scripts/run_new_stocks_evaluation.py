import yfinance as yf
import pandas as pd
import numpy as np
import os
import sys

sys.path.insert(0, 'new_strategy')
from production_strategy_engine import simulate_ipo_trade

# Load listed stocks
stocks_df = pd.read_csv("new_strategy/new_stocks_status.csv")
listed = stocks_df[stocks_df['status'] == 'LISTED'].copy()

# Exclude VISHAL.NS if it is old 2019 data (Vishal Retail instead of Vishal Mega Mart IPO)
listed = listed[listed['symbol'] != 'VISHAL.NS'].reset_index(drop=True)

print(f"Total Listed IPOs to evaluate: {len(listed)}")

os.makedirs("new_strategy/new_ipo_cache", exist_ok=True)

eval_results = []
breakout_trades = []

for _, r in listed.iterrows():
    sym = r['symbol']
    name = r['name']
    
    # Download daily history
    try:
        t = yf.Ticker(sym)
        df_d = t.history(period='max')
        if len(df_d) < 5:
            continue
    except Exception as e:
        continue
        
    df_d = df_d.reset_index()
    # Normalize columns
    df_d.columns = [c.lower() for c in df_d.columns]
    df_d['date_str'] = pd.to_datetime(df_d['date']).dt.strftime('%Y-%m-%d')
    df_d = df_d.sort_values('date_str').reset_index(drop=True)
    df_d.to_csv(f"new_strategy/new_ipo_cache/{sym}_daily.csv", index=False)
    
    # Resample to weekly
    df_d['dt'] = pd.to_datetime(df_d['date_str'])
    df_d['week_start'] = df_d['dt'].dt.to_period('W-SUN').apply(lambda r: r.start_time)
    
    weekly_bars = []
    for w_start, grp in df_d.groupby('week_start'):
        weekly_bars.append({
            'date': grp['date_str'].iloc[0], # First trading day of week (Monday or holiday Tuesday)
            'open': grp['open'].iloc[0],
            'high': grp['high'].max(),
            'low': grp['low'].min(),
            'close': grp['close'].iloc[-1],
            'volume': grp['volume'].sum()
        })
    df_w = pd.DataFrame(weekly_bars).sort_values('date').reset_index(drop=True)
    df_w.to_csv(f"new_strategy/new_ipo_cache/{sym}_weekly.csv", index=False)
    
    if len(df_w) < 2:
        continue
        
    # Opening week parameters
    op_w = df_w.iloc[0]
    op_high = float(op_w['high'])
    op_low = float(op_w['low'])
    listing_date = op_w['date']
    
    # Check for breakouts above Opening Week High
    has_breakout = False
    signal_idx = None
    
    for i in range(1, len(df_w)):
        w = df_w.iloc[i]
        w_open = float(w['open'])
        w_close = float(w['close'])
        w_low = float(w['low'])
        
        # Must close above Opening Week High
        if w_close > op_high:
            # Check 20% body rule
            body_size = w_close - w_open
            if body_size > 0:
                body_above = (w_close - op_high) / body_size
            else:
                body_above = 0.0
                
            if body_above >= 0.20:
                has_breakout = True
                signal_idx = i
                break
                
    if not has_breakout or signal_idx + 1 >= len(df_w):
        # Either no breakout or breakout occurred on the current in-progress week
        last_c = df_w.iloc[-1]['close']
        dist_to_ath = (last_c - op_high) / op_high * 100.0
        eval_results.append({
            'symbol': sym,
            'name': name,
            'listing_date': listing_date,
            'op_week_high': round(op_high, 2),
            'op_week_low': round(op_low, 2),
            'last_close': round(last_c, 2),
            'dist_to_breakout_pct': round(dist_to_ath, 2),
            'status': 'NO BREAKOUT YET' if not has_breakout else 'BREAKOUT PENDING ENTRY'
        })
    else:
        sig_w = df_w.iloc[signal_idx]
        entry_w = df_w.iloc[signal_idx + 1]
        entry_dt = entry_w['date']
        entry_p = float(entry_w['open'])
        raw_stop = float(sig_w['low'])
        
        # Simulate trade with frozen production engine
        trade_res = simulate_ipo_trade(df_w, df_d, entry_dt, entry_p, raw_initial_stop=raw_stop,
                                       cap_threshold=50.0, giveback_pct=20.0, max_hard_sl_pct=15.0)
        
        if trade_res:
            trade_res['symbol'] = sym
            trade_res['name'] = name
            trade_res['signal_date'] = sig_w['date']
            trade_res['op_week_high'] = round(op_high, 2)
            breakout_trades.append(trade_res)

b_df = pd.DataFrame(breakout_trades)
no_b_df = pd.DataFrame(eval_results)

b_df.to_csv("new_strategy/new_stocks_breakout_trades.csv", index=False)
no_b_df.to_csv("new_strategy/new_stocks_pending.csv", index=False)

print("=" * 115)
print(f"NEW STOCKS EVALUATION COMPLETE: {len(b_df)} BREAKOUT TRADES TRIGGERED | {len(no_b_df)} AWAITING BREAKOUT")
print("=" * 115)

if len(b_df) > 0:
    print("TRIGGERED TRADES SUMMARY:")
    print(b_df[['symbol', 'name', 'signal_date', 'entry_date', 'entry_price', 'peak_gain_pct', 'pnl_pct', 'hold_weeks', 'exit_reason']].to_string(index=False))
    print()
    wins = b_df[b_df['pnl_pct'] > 0]
    losses = b_df[b_df['pnl_pct'] <= 0]
    wr = len(wins) / len(b_df) * 100.0
    net = b_df['pnl_pct'].sum()
    print(f"Win Rate: {wr:.1f}% ({len(wins)}W / {len(losses)}L) | Net PnL: {net:+.1f}%")
print()

print(f"STOCKS AWAITING BREAKOUT ({len(no_b_df)} stocks):")
print(no_b_df[['symbol', 'name', 'listing_date', 'op_week_high', 'last_close', 'dist_to_breakout_pct', 'status']].to_string(index=False))

