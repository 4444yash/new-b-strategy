import os
import pandas as pd
import numpy as np

# Load precomputed daily data and breakout data
from test_daily_timeframe import daily_data, find_daily_breakout, add_daily_indicators
from production_strategy_engine import calculate_supertrend

# Load master mainboard dataset to get weekly entries
mb_master = pd.read_csv("new_strategy/master_mainboard_ipo_trades.csv")

# Ensure daily indicators are added
for sym in daily_data:
    if 'st_3.0' not in daily_data[sym].columns:
        daily_data[sym] = add_daily_indicators(daily_data[sym])

def get_stats(trades, label=""):
    if not trades:
        return f"{label:<45} | Trades: 0"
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
    avg_days = df['hold_days'].mean() if 'hold_days' in df else 0
    return f"{label:<48} | {n:<5} | {wr:5.1f}% | +{aw:5.1f}% | -{al:5.1f}% | {pf:4.2f} | +{exp:4.2f}% | {net:+8.1f}% | {avg_days:5.1f}d"

# ==============================================================================
# TEST 1: Daily Breakout Entry + Daily Supertrend Exit (+/- HWM Giveback Cap)
# ==============================================================================
# Daily breakout above Opening Week (Days 1-5) High
daily_bos = {}
for sym, df in daily_data.items():
    bo = find_daily_breakout(df, ref_mode="week1")
    if bo:
        daily_bos[sym] = bo

def sim_test1(df, bo, st_mult=3.0, use_hwm=False, hard_sl_pct=15.0):
    entry_idx = bo['entry_idx']
    entry_p = bo['entry_price']
    entry_dt = bo['entry_date']
    
    hard_sl = entry_p * (1.0 - hard_sl_pct / 100.0)
    cur_stop = hard_sl
    peak_p = entry_p
    
    is_exited = False
    exit_p = 0.0
    exit_dt = ""
    exit_reason = ""
    
    for k in range(entry_idx, len(df)):
        bar = df.iloc[k]
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        
        if d_h > peak_p:
            peak_p = d_h
            
        gain = (peak_p - entry_p) / entry_p * 100.0
        
        # Hard stop intraday / open gap
        if bar['date_str'] > entry_dt and d_o <= cur_stop:
            is_exited = True
            exit_p = d_o
            exit_dt = bar['date_str']
            exit_reason = "Hard SL (Gap)"
            hold_days = k - entry_idx
            break
        if d_l <= cur_stop:
            is_exited = True
            exit_p = cur_stop
            exit_dt = bar['date_str']
            exit_reason = "Hard SL (Intraday)"
            hold_days = k - entry_idx
            break
            
        # Daily Supertrend stop
        tsl = float(bar[f'st_{st_mult}'])
        cand_stop = max(cur_stop, tsl)
        
        if use_hwm and gain >= 50.0:
            hwm_stop = peak_p * 0.80
            cand_stop = max(cand_stop, hwm_stop)
            
        if d_c < cand_stop:
            is_exited = True
            exit_p = d_c
            exit_dt = bar['date_str']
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
    return {'pnl_pct': pnl, 'hold_days': hold_days}

# ==============================================================================
# TEST 2: Weekly Breakout Entry (Open Week High) + Daily Supertrend Exit
# ==============================================================================
def sim_test2(df, sym, entry_dt, entry_p, st_mult=3.0, use_hwm=False, hard_sl_pct=15.0):
    match_e = df[df['date_str'] >= entry_dt]
    if len(match_e) == 0:
        return None
    entry_idx = match_e.index[0]
    
    hard_sl = entry_p * (1.0 - hard_sl_pct / 100.0)
    cur_stop = hard_sl
    peak_p = entry_p
    
    is_exited = False
    exit_p = 0.0
    exit_dt = ""
    exit_reason = ""
    
    for k in range(entry_idx, len(df)):
        bar = df.iloc[k]
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        
        if d_h > peak_p:
            peak_p = d_h
            
        gain = (peak_p - entry_p) / entry_p * 100.0
        
        # Hard stop
        if bar['date_str'] > entry_dt and d_o <= cur_stop:
            is_exited = True
            exit_p = d_o
            exit_dt = bar['date_str']
            exit_reason = "Hard SL (Gap)"
            hold_days = k - entry_idx
            break
        if d_l <= cur_stop:
            is_exited = True
            exit_p = cur_stop
            exit_dt = bar['date_str']
            exit_reason = "Hard SL (Intraday)"
            hold_days = k - entry_idx
            break
            
        # Daily Supertrend stop
        tsl = float(bar[f'st_{st_mult}'])
        cand_stop = max(cur_stop, tsl)
        
        if use_hwm and gain >= 50.0:
            hwm_stop = peak_p * 0.80
            cand_stop = max(cand_stop, hwm_stop)
            
        if d_c < cand_stop:
            is_exited = True
            exit_p = d_c
            exit_dt = bar['date_str']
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
    return {'pnl_pct': pnl, 'hold_days': hold_days}

# ==============================================================================
# TEST 3: 5% Base SL and 5% Trail SL below Daily Low
# ==============================================================================
def sim_test3(df, entry_idx, entry_p, entry_dt):
    # Base SL: 5% below entry price
    base_sl = entry_p * 0.95
    cur_stop = base_sl
    peak_p = entry_p
    
    is_exited = False
    exit_p = 0.0
    exit_dt = ""
    exit_reason = ""
    
    for k in range(entry_idx, len(df)):
        bar = df.iloc[k]
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        
        if d_h > peak_p:
            peak_p = d_h
            
        # Check if stop hit (gap down or intraday)
        if bar['date_str'] > entry_dt and d_o <= cur_stop:
            is_exited = True
            exit_p = d_o
            exit_dt = bar['date_str']
            exit_reason = "Stop Hit (Open Gap)"
            hold_days = k - entry_idx
            break
            
        if d_l <= cur_stop:
            is_exited = True
            exit_p = cur_stop
            exit_dt = bar['date_str']
            exit_reason = "Stop Hit (Intraday)"
            hold_days = k - entry_idx
            break
            
        # Update trailing stop: 5% below previous daily low
        # Stop only moves UP (ratchet)
        trail_level = d_l * 0.95
        cur_stop = max(cur_stop, trail_level)
        
    if not is_exited:
        last_b = df.iloc[-1]
        exit_p = float(last_b['close'])
        exit_dt = last_b['date_str']
        exit_reason = "Still Open"
        hold_days = len(df) - 1 - entry_idx
        
    pnl = (exit_p - entry_p) / entry_p * 100.0
    return {'pnl_pct': pnl, 'hold_days': hold_days}

print("=" * 115)
print("AUDITING THE 3 REQUESTED EXPERIMENTS ACROSS MAINBOARD IPOS")
print("=" * 115)
print(f"{'Strategy Variant':<48} | {'N':<5} | {'WinRate':<7} | {'AvgWin':<7} | {'AvgLoss':<7} | {'PF':<5} | {'Exp':<7} | {'Net PnL':<8} | {'AvgDays':<7}")
print("-" * 115)

# 1. Daily Breakout Entry + Daily Supertrend
t1_st3 = [sim_test1(daily_data[s], bo, st_mult=3.0, use_hwm=False) for s, bo in daily_bos.items()]
t1_st2 = [sim_test1(daily_data[s], bo, st_mult=2.0, use_hwm=False) for s, bo in daily_bos.items()]
t1_st3_hwm = [sim_test1(daily_data[s], bo, st_mult=3.0, use_hwm=True) for s, bo in daily_bos.items()]

print(get_stats(t1_st3, "1A. Daily BO Entry + Daily ST(10, 3.0)"))
print(get_stats(t1_st2, "1B. Daily BO Entry + Daily ST(10, 2.0)"))
print(get_stats(t1_st3_hwm, "1C. Daily BO Entry + Daily ST(10, 3.0) + HWM 20%"))
print("-" * 115)

# 2. Weekly Breakout Entry (Opening Week) + Daily Supertrend
t2_st3 = []
t2_st2 = []
t2_st3_hwm = []
for _, r in mb_master.iterrows():
    s = r['symbol']
    if s in daily_data:
        res3 = sim_test2(daily_data[s], s, r['entry_date'], float(r['entry_price']), st_mult=3.0, use_hwm=False)
        res2 = sim_test2(daily_data[s], s, r['entry_date'], float(r['entry_price']), st_mult=2.0, use_hwm=False)
        resh = sim_test2(daily_data[s], s, r['entry_date'], float(r['entry_price']), st_mult=3.0, use_hwm=True)
        if res3: t2_st3.append(res3)
        if res2: t2_st2.append(res2)
        if resh: t2_st3_hwm.append(resh)

print(get_stats(t2_st3, "2A. Weekly Breakout Entry + Daily ST(10, 3.0)"))
print(get_stats(t2_st2, "2B. Weekly Breakout Entry + Daily ST(10, 2.0)"))
print(get_stats(t2_st3_hwm, "2C. Weekly Breakout Entry + Daily ST 3.0 + HWM 20%"))
print("-" * 115)

# 3. 5% Base SL + 5% Trail SL below Daily Low
t3_daily_bo = []
for s, bo in daily_bos.items():
    res = sim_test3(daily_data[s], bo['entry_idx'], bo['entry_price'], bo['entry_date'])
    if res: t3_daily_bo.append(res)

t3_weekly_bo = []
for _, r in mb_master.iterrows():
    s = r['symbol']
    if s in daily_data:
        df = daily_data[s]
        match_e = df[df['date_str'] >= r['entry_date']]
        if len(match_e) > 0:
            res = sim_test3(df, match_e.index[0], float(r['entry_price']), r['entry_date'])
            if res: t3_weekly_bo.append(res)

print(get_stats(t3_daily_bo, "3A. Daily BO Entry + 5% Base SL & 5% Daily Low Trail"))
print(get_stats(t3_weekly_bo, "3B. Weekly BO Entry + 5% Base SL & 5% Daily Low Trail"))
print("=" * 115)

