"""
PRODUCTION IPO BREAKOUT STRATEGY ENGINE
========================================
Strategy Code: MB-IPO-W1-CLOSE-HYBRID-ST-LOW10
Status: FROZEN FINAL SPECIFICATION

Core Mechanics:
1. Universe: Mainboard Indian IPOs only.
2. Reference Anchor: Closing Price of the First Trading Week (Friday Close).
3. Breakout Signal: First daily bar from Week 2 onward that closes above the Friday Close,
   with >= 20% of its real candle body above that reference line.
4. Entry: Market Open of the next trading day.
5. Risk Management: Initial 15% Hard SL below Entry Price (tested on intraday touch/open gap).
6. Trailing Stop Engine: Evaluated on DAILY CLOSE as:
   active_stop = max(Daily Supertrend(10, 3.0), Trailing 10-Day Lowest Low)
   If daily close < active_stop -> Exit on close.
"""

import os
import pandas as pd
import numpy as np

def calculate_supertrend(df, period=10, multiplier=3.0):
    high = df['high'].values
    low = df['low'].values
    close = df['close'].values
    n = len(df)
    
    tr = np.zeros(n)
    for k in range(n):
        if k == 0:
            tr[k] = high[k] - low[k]
        else:
            tr[k] = max(high[k] - low[k], abs(high[k] - close[k-1]), abs(low[k] - close[k-1]))
    atr = pd.Series(tr).rolling(window=period, min_periods=1).mean().values
    
    basic_lower = (high + low) / 2.0 - (multiplier * atr)
    
    final_lower = np.zeros(n)
    for k in range(n):
        if k == 0:
            final_lower[k] = basic_lower[k]
        else:
            if basic_lower[k] > final_lower[k-1] or close[k-1] < final_lower[k-1]:
                final_lower[k] = basic_lower[k]
            else:
                final_lower[k] = final_lower[k-1]
                
    return final_lower

def prepare_stock_daily_data(df):
    """Adds Supertrend 3.0 and Trailing 10-Day Lowest Low."""
    df = df.copy()
    if 'st_3.0' not in df.columns:
        df['st_3.0'] = calculate_supertrend(df, period=10, multiplier=3.0)
    if 'low10' not in df.columns:
        df['low10'] = df['low'].shift(1).rolling(10, min_periods=1).min()
    return df

def find_friday_close_breakout(df):
    """
    Finds the first breakout above Opening Week Friday Close.
    Requires >= 20% candle body above reference price.
    """
    df_copy = df.copy()
    date_col = 'date' if 'date' in df_copy.columns else 'date_str'
    df_copy['dt'] = pd.to_datetime(df_copy[date_col])
    df_copy['week_period'] = df_copy['dt'].dt.to_period('W-FRI')
    
    first_week = df_copy['week_period'].iloc[0]
    w1_df = df_copy[df_copy['week_period'] == first_week]
    w1_end_idx = w1_df.index[-1]
    
    ref_level = float(w1_df.iloc[-1]['close'])
    start_idx = w1_end_idx + 1 # Scan from Monday of Week 2
    
    for i in range(start_idx, len(df_copy) - 1):
        bar = df_copy.iloc[i]
        c = float(bar['close'])
        o = float(bar['open'])
        l = float(bar['low'])
        
        if c > ref_level and c > o:
            body = c - o
            if body > 0 and (c - ref_level) / body >= 0.20:
                entry_bar = df_copy.iloc[i + 1]
                return {
                    'signal_idx': i,
                    'signal_date': str(bar[date_col])[:10],
                    'ref_level': ref_level,
                    'entry_idx': i + 1,
                    'entry_date': str(entry_bar[date_col])[:10],
                    'entry_price': float(entry_bar['open'])
                }
    return None

def execute_locked_strategy(df, bo, hard_sl_pct=15.0):
    """
    Executes the frozen final strategy on a single stock DataFrame.
    """
    entry_idx = bo['entry_idx']
    entry_p = bo['entry_price']
    entry_dt = bo['entry_date']
    
    hard_sl = entry_p * (1.0 - hard_sl_pct / 100.0)
    peak_p = entry_p
    trough_p = entry_p
    
    is_exited = False
    exit_p = 0.0
    exit_dt = ""
    exit_reason = ""
    hold_days = 0
    
    date_col = 'date' if 'date' in df.columns else 'date_str'
    
    for k in range(entry_idx, len(df)):
        bar = df.iloc[k]
        d_dt = str(bar[date_col])[:10]
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        
        if d_h > peak_p:
            peak_p = d_h
        if d_l < trough_p:
            trough_p = d_l
            
        # 1. Hard SL check
        if d_dt > entry_dt and d_o <= hard_sl:
            is_exited = True
            exit_p = d_o
            exit_dt = d_dt
            exit_reason = "Hard SL (Gap)"
            hold_days = k - entry_idx
            break
        if d_l <= hard_sl:
            is_exited = True
            exit_p = hard_sl
            exit_dt = d_dt
            exit_reason = "Hard SL (Intraday)"
            hold_days = k - entry_idx
            break
            
        # 2. Hybrid Trailing Stop check on Daily Close
        st_val = float(bar['st_3.0'])
        low10 = float(bar['low10'])
        active_stop = max(st_val, low10)
        
        if d_c < active_stop:
            is_exited = True
            exit_p = d_c
            exit_dt = d_dt
            exit_reason = "Hybrid Trail (ST 3.0 / 10-Day Low)"
            hold_days = k - entry_idx
            break
            
    if not is_exited:
        last_b = df.iloc[-1]
        exit_p = float(last_b['close'])
        exit_dt = str(last_b[date_col])[:10]
        exit_reason = "Still Open (Active)"
        hold_days = len(df) - 1 - entry_idx
        
    pnl = (exit_p - entry_p) / entry_p * 100.0
    peak_gain = (peak_p - entry_p) / entry_p * 100.0
    mae = (trough_p - entry_p) / entry_p * 100.0
    
    return {
        'entry_date': entry_dt,
        'entry_price': round(entry_p, 2),
        'peak_price': round(peak_p, 2),
        'peak_gain_pct': round(peak_gain, 2),
        'mae_pct': round(mae, 2),
        'exit_date': exit_dt,
        'exit_price': round(exit_p, 2),
        'exit_reason': exit_reason,
        'hold_days': hold_days,
        'pnl_pct': round(pnl, 2),
        'is_winner': pnl > 0
    }
