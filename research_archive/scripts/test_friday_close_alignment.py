import os
import pandas as pd
import numpy as np

# Load daily data
import sys
sys.path.insert(0, 'new_strategy')
from test_daily_timeframe import daily_data, add_daily_indicators

# Define the exact Opening Week ending at Friday close for every stock
stock_levels = {}

for sym, df in daily_data.items():
    df_copy = df.copy()
    df_copy['dt'] = pd.to_datetime(df_copy['date_str'])
    
    # Find the index of the first Friday (or weekend transition)
    w1_end_idx = None
    for i in range(len(df_copy)):
        if df_copy.iloc[i]['dt'].weekday() == 4: # Friday
            w1_end_idx = i
            break
        elif i > 0 and df_copy.iloc[i]['dt'].weekday() < df_copy.iloc[i-1]['dt'].weekday():
            w1_end_idx = i - 1
            break
            
    if w1_end_idx is None:
        w1_end_idx = min(4, len(df_copy) - 1)
        
    w1_df = df_copy.iloc[0:w1_end_idx + 1]
    op_week_high = float(w1_df['high'].max())
    op_week_close = float(w1_df.iloc[-1]['close'])
    
    stock_levels[sym] = {
        'w1_end_idx': w1_end_idx,
        'friday_date': w1_df.iloc[-1]['date_str'],
        'op_week_high': op_week_high,
        'op_week_close': op_week_close
    }

def find_breakout_exact(df, sym, use_level="high"):
    info = stock_levels[sym]
    start_idx = info['w1_end_idx'] + 1 # Start scanning from Monday following the Friday close
    ref_level = info['op_week_high'] if use_level == "high" else info['op_week_close']
    
    for i in range(start_idx, len(df) - 1):
        bar = df.iloc[i]
        c = float(bar['close'])
        o = float(bar['open'])
        l = float(bar['low'])
        
        if c > ref_level and c > o:
            body = c - o
            if body > 0 and (c - ref_level) / body >= 0.20:
                entry_bar = df.iloc[i + 1]
                return {
                    'symbol': sym,
                    'signal_idx': i,
                    'signal_date': bar['date_str'],
                    'signal_low': l,
                    'ref_level': ref_level,
                    'entry_idx': i + 1,
                    'entry_date': entry_bar['date_str'],
                    'entry_price': float(entry_bar['open'])
                }
    return None

def simulate_trade(df, bo, st_mult=3.0, hard_sl_pct=15.0):
    entry_idx = bo['entry_idx']
    entry_p = bo['entry_price']
    entry_dt = bo['entry_date']
    
    hard_sl = entry_p * (1.0 - hard_sl_pct / 100.0)
    cur_stop = max(bo['signal_low'], hard_sl)
    peak_p = entry_p
    
    is_exited = False
    exit_p = 0.0
    exit_dt = ""
    exit_reason = ""
    hold_days = 0
    
    for k in range(entry_idx, len(df)):
        bar = df.iloc[k]
        d_dt = bar['date_str']
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        
        if d_h > peak_p:
            peak_p = d_h
            
        # Hard SL check
        if d_dt > entry_dt and d_o <= cur_stop:
            is_exited = True
            exit_p = d_o
            exit_dt = d_dt
            exit_reason = "Hard SL (Gap)"
            hold_days = k - entry_idx
            break
        if d_l <= cur_stop:
            is_exited = True
            exit_p = cur_stop
            exit_dt = d_dt
            exit_reason = "Hard SL (Intraday)"
            hold_days = k - entry_idx
            break
            
        # Daily ST stop
        tsl = float(bar[f'st_{st_mult}'])
        cand_stop = max(cur_stop, tsl)
        
        if d_c < cand_stop:
            is_exited = True
            exit_p = d_c
            exit_dt = d_dt
            exit_reason = f"Daily ST {st_mult} Exit"
            hold_days = k - entry_idx
            break
        else:
            cur_stop = max(cur_stop, cand_stop)
            
    if not is_exited:
        last_b = df.iloc[-1]
        exit_p = float(last_b['close'])
        exit_dt = last_b['date_str']
        exit_reason = "Still Open"
        hold_days = len(df) - 1 - entry_idx
        
    pnl = (exit_p - entry_p) / entry_p * 100.0
    return {
        'symbol': bo['symbol'],
        'entry_date': entry_dt,
        'entry_price': entry_p,
        'peak_gain_pct': (peak_p - entry_p) / entry_p * 100.0,
        'exit_date': exit_dt,
        'exit_price': exit_p,
        'hold_days': hold_days,
        'pnl_pct': pnl
    }

def print_stats(trades, label):
    if not trades:
        print(f"{label}: 0 trades")
        return
    df = pd.DataFrame(trades)
    n = len(df)
    w = df[df['pnl_pct'] > 0]
    l = df[df['pnl_pct'] <= 0]
    wr = len(w) / n * 100.0
    aw = w['pnl_pct'].mean() if len(w) > 0 else 0
    al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 else np.nan
    net = df['pnl_pct'].sum()
    days = df['hold_days'].mean()
    print(f"{label:<48} | N={n:<2} | WR={wr:5.1f}% | AvgW=+{aw:5.1f}% | AvgL=-{al:5.1f}% | PF={pf:4.2f} | Net={net:+8.1f}% | Hold={days:5.1f}d")

print("=" * 115)
print("AUDIT: OPENING WEEK HIGH (ESTABLISHED AT FRIDAY CLOSE) vs OPENING WEEK FRIDAY CLOSE")
print("=" * 115)

# Case 1: Breakout above Opening Week High (Friday established)
bo_high = [find_breakout_exact(daily_data[s], s, use_level="high") for s in daily_data]
bo_high = [b for b in bo_high if b]
t_high_st3 = [simulate_trade(daily_data[b['symbol']], b, st_mult=3.0) for b in bo_high]
t_high_st2 = [simulate_trade(daily_data[b['symbol']], b, st_mult=2.0) for b in bo_high]

# Case 2: Breakout above Opening Week Friday Close
bo_close = [find_breakout_exact(daily_data[s], s, use_level="close") for s in daily_data]
bo_close = [b for b in bo_close if b]
t_close_st3 = [simulate_trade(daily_data[b['symbol']], b, st_mult=3.0) for b in bo_close]
t_close_st2 = [simulate_trade(daily_data[b['symbol']], b, st_mult=2.0) for b in bo_close]

print_stats(t_high_st3, "Case 1A. Breakout of Wk1 High + Daily ST 3.0")
print_stats(t_high_st2, "Case 1B. Breakout of Wk1 High + Daily ST 2.0")
print("-" * 115)
print_stats(t_close_st3, "Case 2A. Breakout of Wk1 Friday Close + Daily ST 3.0")
print_stats(t_close_st2, "Case 2B. Breakout of Wk1 Friday Close + Daily ST 2.0")
print("=" * 115)

