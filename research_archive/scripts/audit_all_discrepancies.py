import os
import pandas as pd
import numpy as np

# Load daily data
from test_daily_timeframe import daily_data, add_daily_indicators
from production_strategy_engine import calculate_supertrend

# Ensure indicators
for sym in daily_data:
    if 'st_3.0' not in daily_data[sym].columns:
        daily_data[sym] = add_daily_indicators(daily_data[sym])

# Prepare weekly alignment info
stock_levels = {}
for sym, df in daily_data.items():
    df_copy = df.copy()
    df_copy['dt'] = pd.to_datetime(df_copy['date_str'])
    df_copy['week_period'] = df_copy['dt'].dt.to_period('W-FRI')
    first_week = df_copy['week_period'].iloc[0]
    w1_df = df_copy[df_copy['week_period'] == first_week]
    w1_end_idx = w1_df.index[-1]
    
    op_week_high = float(w1_df['high'].max())
    op_week_close = float(w1_df.iloc[-1]['close'])
    
    # First 5 trading days
    first_5_df = df.iloc[0:min(5, len(df))]
    first_5_high = float(first_5_df['high'].max())
    
    stock_levels[sym] = {
        'w1_end_idx': w1_end_idx,
        'first_5_high': first_5_high,
        'op_week_high': op_week_high,
        'op_week_close': op_week_close,
        'friday_date': w1_df.iloc[-1]['date_str']
    }

def find_bo(df, sym, ref_type="first_5_high"):
    info = stock_levels[sym]
    if ref_type == "first_5_high":
        if len(df) < 6: return None
        ref_level = info['first_5_high']
        start_idx = 5
    elif ref_type == "op_week_high":
        start_idx = info['w1_end_idx'] + 1
        ref_level = info['op_week_high']
    elif ref_type == "op_week_close":
        start_idx = info['w1_end_idx'] + 1
        ref_level = info['op_week_close']
        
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

def simulate_engine(df, bo, initial_stop_mode="hard_15", trail_mode="close_only", st_mult=3.0):
    """
    initial_stop_mode:
      - 'hard_15': entry_p * 0.85
      - 'signal_low_clamp': max(signal_low, entry_p * 0.85)
      
    trail_mode:
      - 'close_only': ST exit evaluated strictly on daily close (c < st). Intraday exit ONLY if low <= hard_15.
      - 'intraday_tsl': ST level becomes intraday trailing stop (if low <= st, exit intraday).
    """
    entry_idx = bo['entry_idx']
    entry_p = bo['entry_price']
    entry_dt = bo['entry_date']
    
    hard_sl = entry_p * 0.85
    if initial_stop_mode == "signal_low_clamp":
        cur_initial_stop = max(bo['signal_low'], hard_sl)
    else:
        cur_initial_stop = hard_sl
        
    peak_p = entry_p
    is_exited = False
    exit_p = 0.0
    exit_dt = ""
    exit_reason = ""
    hold_days = 0
    
    # We maintain trailing stop
    cur_tsl = cur_initial_stop
    
    for k in range(entry_idx, len(df)):
        bar = df.iloc[k]
        d_dt = bar['date_str']
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        
        if d_h > peak_p:
            peak_p = d_h
            
        st_val = float(bar[f'st_{st_mult}'])
        
        if trail_mode == "close_only":
            # Intraday check ONLY against initial hard stop
            if d_dt > entry_dt and d_o <= cur_initial_stop:
                is_exited = True
                exit_p = d_o
                exit_dt = d_dt
                exit_reason = "Hard SL (Gap)"
                hold_days = k - entry_idx
                break
            if d_l <= cur_initial_stop:
                is_exited = True
                exit_p = cur_initial_stop
                exit_dt = d_dt
                exit_reason = "Hard SL (Intraday)"
                hold_days = k - entry_idx
                break
                
            # Close check against Supertrend
            if d_c < st_val:
                is_exited = True
                exit_p = d_c
                exit_dt = d_dt
                exit_reason = f"Daily ST {st_mult} Close Exit"
                hold_days = k - entry_idx
                break
                
        elif trail_mode == "intraday_tsl":
            # Intraday check against the active trailing stop (cur_tsl)
            if d_dt > entry_dt and d_o <= cur_tsl:
                is_exited = True
                exit_p = d_o
                exit_dt = d_dt
                exit_reason = "TSL (Gap)"
                hold_days = k - entry_idx
                break
            if d_l <= cur_tsl:
                is_exited = True
                exit_p = cur_tsl
                exit_dt = d_dt
                exit_reason = "TSL (Intraday)"
                hold_days = k - entry_idx
                break
                
            # Daily close check against Supertrend
            cand_stop = max(cur_tsl, st_val)
            if d_c < cand_stop:
                is_exited = True
                exit_p = d_c
                exit_dt = d_dt
                exit_reason = f"Daily ST {st_mult} Close Exit"
                hold_days = k - entry_idx
                break
            else:
                cur_tsl = max(cur_tsl, cand_stop)
                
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
        'exit_reason': exit_reason,
        'hold_days': hold_days,
        'pnl_pct': pnl
    }

def run_suite():
    ref_types = [
        ("First 5 Trading Days High", "first_5_high"),
        ("Opening Week (Fri) High", "op_week_high"),
        ("Opening Week Friday Close", "op_week_close")
    ]
    
    stop_combos = [
        ("Hard 15% Only + Close ST Exit", "hard_15", "close_only"),
        ("Signal Low Clamp + Close ST Exit", "signal_low_clamp", "close_only"),
        ("Hard 15% Only + Intraday TSL", "hard_15", "intraday_tsl"),
        ("Signal Low Clamp + Intraday TSL", "signal_low_clamp", "intraday_tsl"),
    ]
    
    print("=" * 130)
    print(f"{'Breakout Definition':<26} | {'Stop Model':<34} | {'N':<3} | {'WR':<6} | {'AvgWin':<7} | {'AvgLoss':<8} | {'PF':<5} | {'Net PnL':<9} | {'Days'}")
    print("=" * 130)
    
    for ref_label, ref_type in ref_types:
        bos = {}
        for sym, df in daily_data.items():
            b = find_bo(df, sym, ref_type=ref_type)
            if b:
                bos[sym] = b
                
        for stop_label, init_mode, trail_mode in stop_combos:
            trades = []
            for sym, b in bos.items():
                res = simulate_engine(daily_data[sym], b, initial_stop_mode=init_mode, trail_mode=trail_mode, st_mult=3.0)
                trades.append(res)
                
            tdf = pd.DataFrame(trades)
            n = len(tdf)
            w = tdf[tdf['pnl_pct'] > 0]
            l = tdf[tdf['pnl_pct'] <= 0]
            wr = len(w) / n * 100.0 if n > 0 else 0
            aw = w['pnl_pct'].mean() if len(w) > 0 else 0
            al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
            pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 else np.nan
            net = tdf['pnl_pct'].sum()
            days = tdf['hold_days'].mean()
            
            print(f"{ref_label:<26} | {stop_label:<34} | {n:<3} | {wr:5.1f}% | +{aw:5.1f}% | -{al:5.1f}% | {pf:4.2f} | {net:+8.1f}% | {days:4.1f}d")
        print("-" * 130)

if __name__ == "__main__":
    run_suite()

