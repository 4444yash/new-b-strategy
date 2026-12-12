import os
import pandas as pd
import numpy as np

# Load trades metadata
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")
is_df['dataset'] = 'Dev'
oos_df['dataset'] = 'OOS'
pooled = pd.concat([is_df, oos_df], ignore_index=True)

DAILY_CACHE = "new_strategy/daily_cache"
WEEKLY_DEV = "new_strategy/data_cache"
WEEKLY_OOS = "new_strategy/oos_data_cache"

def load_data(sym):
    # Weekly data for Supertrend
    p1 = os.path.join(WEEKLY_DEV, f"{sym}.csv")
    p2 = os.path.join(WEEKLY_OOS, f"{sym}.csv")
    w_path = p1 if os.path.exists(p1) else (p2 if os.path.exists(p2) else None)
    if not w_path:
        return None, None
    df_w = pd.read_csv(w_path)
    df_w['date_str'] = pd.to_datetime(df_w['date']).dt.strftime('%Y-%m-%d')
    df_w = df_w.sort_values('date_str').reset_index(drop=True)
    
    # ATR10 on weekly
    high = df_w['high'].values
    low = df_w['low'].values
    close = df_w['close'].values
    n = len(df_w)
    tr = np.zeros(n)
    for k in range(n):
        if k == 0:
            tr[k] = high[k] - low[k]
        else:
            tr[k] = max(high[k] - low[k], abs(high[k] - close[k-1]), abs(low[k] - close[k-1]))
    df_w['tr'] = tr
    df_w['atr10'] = df_w['tr'].rolling(window=10, min_periods=1).mean()
    
    # Daily data
    d_path = os.path.join(DAILY_CACHE, f"{sym}.csv")
    if not os.path.exists(d_path):
        return None, None
    df_d = pd.read_csv(d_path)
    df_d['date_str'] = pd.to_datetime(df_d['date']).dt.strftime('%Y-%m-%d')
    df_d = df_d.sort_values('date_str').reset_index(drop=True)
    
    return df_w, df_d

def simulate_daily_execution(sym, entry_dt, entry_price, raw_initial_stop, cap_pct=None, tsl_daily=False):
    """
    Simulates realistic daily stop execution.
    - Entry at Monday Open (entry_price).
    - Initial stop: max(raw_initial_stop, entry_price * (1 - cap_pct/100)) if cap_pct else raw_initial_stop.
    - Daily check:
        - If daily Open <= active_stop: exit at Open (gap through).
        - Else if daily Low <= active_stop: exit at active_stop (cap / stop level hit intraday).
    - At end of each week (Friday close):
        - Weekly Supertrend computed: (H_w + L_w)/2 - 3 * ATR10_w.
        - Stop ratchets: active_stop = max(active_stop, tsl_w).
        - If tsl_daily is False: Friday close check (if Close_w <= active_stop -> exit at Close_w).
    """
    df_w, df_d = load_data(sym)
    if df_w is None or df_d is None:
        return None
        
    match_entry_w = df_w[df_w['date_str'] == entry_dt]
    if len(match_entry_w) == 0:
        return None
    w_entry_idx = match_entry_w.index[0]
    
    # Initial stop level
    if cap_pct is not None:
        capped_stop = entry_price * (1.0 - cap_pct / 100.0)
        active_stop = max(raw_initial_stop, capped_stop)
    else:
        active_stop = raw_initial_stop
        
    cur_stop = active_stop
    peak_price = entry_price
    peak_date = entry_dt
    
    is_exited = False
    exit_price = 0.0
    exit_date = ""
    exit_reason = ""
    hold_days = 0
    
    # Iterate through weekly bars from entry week onwards
    for w_idx in range(w_entry_idx, len(df_w)):
        w_row = df_w.iloc[w_idx]
        w_dt = w_row['date_str']
        
        # Next week's Monday date (to delimit daily bars of week w_idx)
        if w_idx + 1 < len(df_w):
            next_w_dt = df_w.iloc[w_idx + 1]['date_str']
            w_daily_bars = df_d[(df_d['date_str'] >= w_dt) & (df_d['date_str'] < next_w_dt)].copy()
        else:
            w_daily_bars = df_d[df_d['date_str'] >= w_dt].copy()
            
        if len(w_daily_bars) == 0:
            # Fallback if daily bar missing for that week
            continue
            
        # Check daily bars within this week
        for d_idx, d_row in w_daily_bars.iterrows():
            d_dt = d_row['date_str']
            d_o = float(d_row['open'])
            d_h = float(d_row['high'])
            d_l = float(d_row['low'])
            d_c = float(d_row['close'])
            
            if d_h > peak_price:
                peak_price = d_h
                peak_date = d_dt
                
            # If this is the entry bar itself, we entered at entry_price
            # Check gap down at Open
            # Note: On the very first day, entry happens at open, so open cannot gap below stop relative to holding.
            # But from day 2 onwards (or if daily open is below stop):
            if d_dt > entry_dt and d_o <= cur_stop:
                is_exited = True
                exit_price = d_o
                exit_date = d_dt
                exit_reason = "SL Hit (Open Gap)"
                break
                
            # Check intraday breach: Low <= cur_stop
            if d_l <= cur_stop:
                is_exited = True
                exit_price = cur_stop
                exit_date = d_dt
                exit_reason = "SL Hit (Intraday at Stop)"
                break
                
        if is_exited:
            break
            
        # If survived the week, compute weekly Supertrend at Friday close
        w_h = float(w_row['high'])
        w_l = float(w_row['low'])
        w_c = float(w_row['close'])
        w_atr = float(w_row['atr10'])
        
        w_tsl = (w_h + w_l) / 2.0 - (3.0 * w_atr)
        new_stop = max(cur_stop, w_tsl)
        
        # Friday close check for trailing stop
        if w_c <= new_stop:
            is_exited = True
            exit_price = w_c
            exit_date = w_row['date_str']
            exit_reason = "TSL Hit (Friday Close)"
            break
        else:
            cur_stop = new_stop
            
    if not is_exited:
        last_r = df_d.iloc[-1]
        exit_price = float(last_r['close'])
        exit_date = last_r['date_str']
        exit_reason = "Still Open"
        
    pnl_pct = (exit_price - entry_price) / entry_price * 100.0
    peak_gain_pct = (peak_price - entry_price) / entry_price * 100.0
    
    return {
        "symbol": sym,
        "entry_date": entry_dt,
        "entry_price": entry_price,
        "initial_stop": active_stop,
        "exit_date": exit_date,
        "exit_price": exit_price,
        "pnl_pct": pnl_pct,
        "peak_gain_pct": peak_gain_pct,
        "exit_reason": exit_reason
    }

if __name__ == "__main__":
    print("Testing single trade: ACCENTMIC.NS")
    res = simulate_daily_execution('ACCENTMIC.NS', '2024-01-08', 330.938, 283.378, cap_pct=15)
    print("Result:", res)
