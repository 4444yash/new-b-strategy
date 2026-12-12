import os
import pandas as pd
import numpy as np

# Load daily data
from test_daily_timeframe import daily_data, add_daily_indicators

# Ensure daily indicators exist
for sym in daily_data:
    if 'st_3.0' not in daily_data[sym].columns:
        daily_data[sym] = add_daily_indicators(daily_data[sym])

print(f"Loaded daily data for {len(daily_data)} Mainboard stocks.")

def find_day1_breakout(df):
    """
    Breakout Level = Listing Day High (df.iloc[0]['high'])
    Scan from Day 2 onwards for a Daily Close > Listing Day High
    Condition:
      - c > ref_high
      - c > o (bullish candle)
      - (c - ref_high) / (c - o) >= 0.20 (20% body above Day 1 High)
    Entry: Next day Open
    """
    if len(df) < 3:
        return None
    ref_high = float(df.iloc[0]['high'])
    
    for i in range(1, len(df) - 1):
        bar = df.iloc[i]
        c = float(bar['close'])
        o = float(bar['open'])
        l = float(bar['low'])
        
        if c > ref_high and c > o:
            body = c - o
            if body > 0 and (c - ref_high) / body >= 0.20:
                entry_bar = df.iloc[i + 1]
                return {
                    'symbol': bar.get('symbol', ''),
                    'signal_idx': i,
                    'signal_date': bar['date_str'],
                    'signal_low': l,
                    'day1_high': ref_high,
                    'entry_idx': i + 1,
                    'entry_date': entry_bar['date_str'],
                    'entry_price': float(entry_bar['open']),
                    'bars_from_listing': i
                }
    return None

day1_bos = {}
for sym, df in daily_data.items():
    bo = find_day1_breakout(df)
    if bo:
        bo['symbol'] = sym
        day1_bos[sym] = bo

print(f"Total Mainboard Stocks analyzed: {len(daily_data)}")
print(f"Stocks triggering Breakout above Day 1 High: {len(day1_bos)}")

# ------------------------------------------------------------------------------
# SIMULATION ENGINE FOR DAY 1 BREAKOUTS
# ------------------------------------------------------------------------------
def simulate_day1_trade(df, bo, exit_type="daily_st", st_mult=3.0, use_hwm=False,
                        hwm_thresh=50.0, hwm_dd=20.0, hard_sl_pct=15.0, 
                        is_5pct_trail=False):
    entry_idx = bo['entry_idx']
    entry_p = bo['entry_price']
    entry_dt = bo['entry_date']
    
    if is_5pct_trail:
        # Strategy 3: 5% Base SL & 5% Trail SL below Daily Low
        cur_stop = entry_p * 0.95
    else:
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
            
        gain = (peak_p - entry_p) / entry_p * 100.0
        
        # Check Stop Hit (Gap or Intraday)
        if d_dt > entry_dt and d_o <= cur_stop:
            is_exited = True
            exit_p = d_o
            exit_dt = d_dt
            exit_reason = "Stop Hit (Open Gap)"
            hold_days = k - entry_idx
            break
            
        if d_l <= cur_stop:
            is_exited = True
            exit_p = cur_stop
            exit_dt = d_dt
            exit_reason = "Stop Hit (Intraday)"
            hold_days = k - entry_idx
            break
            
        # Update Stops for next bar
        if is_5pct_trail:
            # 5% trail below daily low
            trail_level = d_l * 0.95
            cur_stop = max(cur_stop, trail_level)
            
        elif exit_type == "daily_st":
            tsl = float(bar[f'st_{st_mult}'])
            cand_stop = max(cur_stop, tsl)
            if use_hwm and gain >= hwm_thresh:
                hwm_stop = peak_p * (1.0 - hwm_dd / 100.0)
                cand_stop = max(cand_stop, hwm_stop)
                
            if d_c < cand_stop:
                is_exited = True
                exit_p = d_c
                exit_dt = d_dt
                exit_reason = f"Daily ST {st_mult} Exit"
                hold_days = k - entry_idx
                break
            else:
                cur_stop = max(cur_stop, cand_stop)
                
        elif exit_type == "weekly_st":
            # Check Friday weekly close trail
            # (If it is a Friday bar or week boundary)
            pass
            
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

def get_stats(trades, label=""):
    if not trades:
        return f"{label:<52} | Trades: 0"
    df = pd.DataFrame(trades)
    n = len(df)
    w = df[df['pnl_pct'] > 0]
    l = df[df['pnl_pct'] <= 0]
    wr = len(w) / n * 100.0 if n > 0 else 0
    aw = w['pnl_pct'].mean() if len(w) > 0 else 0
    al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
    sum_w = w['pnl_pct'].sum() if len(w) > 0 else 0
    sum_l = abs(l['pnl_pct'].sum()) if len(l) > 0 else 0
    pf = sum_w / sum_l if sum_l > 0 else np.nan
    net = df['pnl_pct'].sum()
    exp = (wr / 100.0 * aw) - ((1.0 - wr / 100.0) * al)
    avg_days = df['hold_days'].mean()
    return f"{label:<52} | {n:<5} | {wr:5.1f}% | +{aw:5.1f}% | -{al:5.1f}% | {pf:4.2f} | +{exp:4.2f}% | {net:+8.1f}% | {avg_days:5.1f}d"

# ------------------------------------------------------------------------------
# EXPERIMENTS USING DAY 1 HIGH AS THE BREAKOUT LEVEL
# ------------------------------------------------------------------------------
print("=" * 125)
print("DAY 1 (OPENING DAY) HIGH BREAKOUT EXPERIMENTS ACROSS 95 MAINBOARD IPOS")
print("=" * 125)
print(f"{'Strategy Variant (Breakout Level = Day 1 High)':<52} | {'N':<5} | {'WinRate':<7} | {'AvgWin':<7} | {'AvgLoss':<7} | {'PF':<5} | {'Exp':<7} | {'Net PnL':<8} | {'AvgDays':<7}")
print("-" * 125)

# 1. Daily Supertrend Exits
t1_st3 = [simulate_day1_trade(daily_data[s], bo, exit_type="daily_st", st_mult=3.0, use_hwm=False) for s, bo in day1_bos.items()]
t1_st25 = [simulate_day1_trade(daily_data[s], bo, exit_type="daily_st", st_mult=2.5, use_hwm=False) for s, bo in day1_bos.items()]
t1_st2 = [simulate_day1_trade(daily_data[s], bo, exit_type="daily_st", st_mult=2.0, use_hwm=False) for s, bo in day1_bos.items()]
t1_st15 = [simulate_day1_trade(daily_data[s], bo, exit_type="daily_st", st_mult=1.5, use_hwm=False) for s, bo in day1_bos.items()]
t1_st3_hwm = [simulate_day1_trade(daily_data[s], bo, exit_type="daily_st", st_mult=3.0, use_hwm=True, hwm_thresh=50.0, hwm_dd=20.0) for s, bo in day1_bos.items()]

print(get_stats(t1_st3, "1A. Day 1 BO + Daily ST (10, 3.0) + 15% Cap"))
print(get_stats(t1_st25, "1B. Day 1 BO + Daily ST (10, 2.5) + 15% Cap"))
print(get_stats(t1_st2, "1C. Day 1 BO + Daily ST (10, 2.0) + 15% Cap"))
print(get_stats(t1_st15, "1D. Day 1 BO + Daily ST (10, 1.5) + 15% Cap"))
print(get_stats(t1_st3_hwm, "1E. Day 1 BO + Daily ST 3.0 + HWM 20% (after 50%g)"))
print("-" * 125)

# 2. Entry on Open Week (Breakouts occurring within the first 5 trading days) + Daily Supertrend
early_bos = {s: bo for s, bo in day1_bos.items() if bo['bars_from_listing'] <= 5}
t2_early_st3 = [simulate_day1_trade(daily_data[s], bo, exit_type="daily_st", st_mult=3.0, use_hwm=False) for s, bo in early_bos.items()]
t2_early_st2 = [simulate_day1_trade(daily_data[s], bo, exit_type="daily_st", st_mult=2.0, use_hwm=False) for s, bo in early_bos.items()]
t2_early_hwm = [simulate_day1_trade(daily_data[s], bo, exit_type="daily_st", st_mult=3.0, use_hwm=True, hwm_thresh=50.0, hwm_dd=20.0) for s, bo in early_bos.items()]

print(get_stats(t2_early_st3, "2A. Day 1 BO in Opening Week (Days 2-5) + Daily ST 3.0"))
print(get_stats(t2_early_st2, "2B. Day 1 BO in Opening Week (Days 2-5) + Daily ST 2.0"))
print(get_stats(t2_early_hwm, "2C. Day 1 BO in Opening Week (Days 2-5) + ST 3.0 + HWM 20%"))
print("-" * 125)

# 3. 5% Base SL and 5% Trail SL below Daily Low
t3_5pct = [simulate_day1_trade(daily_data[s], bo, is_5pct_trail=True) for s, bo in day1_bos.items()]
t3_5pct_early = [simulate_day1_trade(daily_data[s], bo, is_5pct_trail=True) for s, bo in early_bos.items()]

print(get_stats(t3_5pct, "3A. Day 1 BO (All) + 5% Base SL & 5% Daily Low Trail"))
print(get_stats(t3_5pct_early, "3B. Day 1 BO (Opening Week) + 5% Base SL & 5% Trail"))
print("=" * 125)

