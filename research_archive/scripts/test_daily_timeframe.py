import os
import pandas as pd
import numpy as np
import glob

# Collect all 95 Mainboard symbols
mb_master = pd.read_csv("new_strategy/master_mainboard_ipo_trades.csv")
pending = pd.read_csv("new_strategy/new_stocks_pending.csv")

mainboard_syms = list(dict.fromkeys(list(mb_master['symbol']) + list(pending['symbol'])))

# Load daily data for all
DAILY_CACHE = "new_strategy/daily_cache"
NEW_IPO_CACHE = "new_strategy/new_ipo_cache"

daily_data = {}
for sym in mainboard_syms:
    p1 = os.path.join(DAILY_CACHE, f"{sym}.csv")
    p2 = os.path.join(NEW_IPO_CACHE, f"{sym}_daily.csv")
    path = p1 if os.path.exists(p1) else (p2 if os.path.exists(p2) else None)
    if not path:
        continue
    df = pd.read_csv(path)
    df.columns = [c.lower() for c in df.columns]
    df['date_str'] = pd.to_datetime(df['date']).dt.strftime('%Y-%m-%d')
    df = df.sort_values('date_str').reset_index(drop=True)
    if len(df) >= 10:
        daily_data[sym] = df

def add_daily_indicators(df):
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
    df['tr'] = tr
    df['atr10'] = pd.Series(tr).rolling(10, min_periods=1).mean().values
    
    for mult in [1.5, 2.0, 2.5, 3.0]:
        basic_lower = (high + low) / 2.0 - (mult * df['atr10'].values)
        final_lower = np.zeros(n)
        for k in range(n):
            if k == 0:
                final_lower[k] = basic_lower[k]
            else:
                if basic_lower[k] > final_lower[k-1] or close[k-1] < final_lower[k-1]:
                    final_lower[k] = basic_lower[k]
                else:
                    final_lower[k] = final_lower[k-1]
        df[f'st_{mult}'] = final_lower
        
    df['ema10'] = df['close'].ewm(span=10, adjust=False).mean()
    df['ema20'] = df['close'].ewm(span=20, adjust=False).mean()
    df['low5'] = df['low'].shift(1).rolling(5, min_periods=1).min()
    df['low10'] = df['low'].shift(1).rolling(10, min_periods=1).min()
    
    return df

for sym in daily_data:
    daily_data[sym] = add_daily_indicators(daily_data[sym])

def find_daily_breakout(df, ref_mode="day1"):
    """
    ref_mode:
      - 'day1': Listing Day High (df.iloc[0]['high'])
      - 'week1': First 5 Days High (df.iloc[0:min(5, len(df))]['high'].max())
    """
    if ref_mode == "day1":
        ref_high = float(df.iloc[0]['high'])
        start_bar = 1
    else:
        if len(df) < 6:
            return None
        ref_high = float(df.iloc[0:5]['high'].max())
        start_bar = 5
        
    for i in range(start_bar, len(df) - 1):
        bar = df.iloc[i]
        c = float(bar['close'])
        o = float(bar['open'])
        l = float(bar['low'])
        
        if c > ref_high and c > o:
            body = c - o
            if body > 0 and (c - ref_high) / body >= 0.20:
                entry_bar = df.iloc[i + 1]
                return {
                    'signal_idx': i,
                    'signal_date': bar['date_str'],
                    'signal_low': l,
                    'ref_high': ref_high,
                    'entry_idx': i + 1,
                    'entry_date': entry_bar['date_str'],
                    'entry_price': float(entry_bar['open'])
                }
    return None

def simulate_daily_trade(df, bo_info, exit_model="st_3.0", hard_sl_pct=15.0, **params):
    entry_idx = bo_info['entry_idx']
    entry_price = bo_info['entry_price']
    entry_dt = bo_info['entry_date']
    
    hard_sl = entry_price * (1.0 - hard_sl_pct / 100.0)
    raw_stop = bo_info['signal_low']
    active_stop = max(raw_stop, hard_sl)
    cur_stop = active_stop
    peak_price = entry_price
    
    is_exited = False
    exit_price = 0.0
    exit_date = ""
    exit_reason = ""
    hold_days = 0
    
    for k in range(entry_idx, len(df)):
        bar = df.iloc[k]
        d_dt = bar['date_str']
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        
        if d_h > peak_price:
            peak_price = d_h
            
        current_gain_pct = (peak_price - entry_price) / entry_price * 100.0
        
        # 1. Intraday / Gap hard stop check
        if d_dt > entry_dt and d_o <= active_stop:
            is_exited = True
            exit_price = d_o
            exit_date = d_dt
            exit_reason = "SL Hit (Open Gap)"
            hold_days = k - entry_idx
            break
            
        if d_l <= active_stop:
            is_exited = True
            exit_price = active_stop
            exit_date = d_dt
            exit_reason = "SL Hit (Intraday Cap)"
            hold_days = k - entry_idx
            break
            
        # 2. Daily Close Trailing Stop Evaluation
        if exit_model == "st_3.0":
            tsl = float(bar['st_3.0'])
            candidate_stop = max(cur_stop, tsl)
            
        elif exit_model == "st_2.5":
            tsl = float(bar['st_2.5'])
            candidate_stop = max(cur_stop, tsl)
            
        elif exit_model == "st_2.0":
            tsl = float(bar['st_2.0'])
            candidate_stop = max(cur_stop, tsl)
            
        elif exit_model == "st_1.5":
            tsl = float(bar['st_1.5'])
            candidate_stop = max(cur_stop, tsl)
            
        elif exit_model == "ladder_st":
            if current_gain_pct >= 50.0:
                tsl = float(bar['st_1.5'])
            elif current_gain_pct >= 25.0:
                tsl = float(bar['st_2.0'])
            else:
                tsl = float(bar['st_3.0'])
            candidate_stop = max(cur_stop, tsl)
            
        elif exit_model == "breakeven_st":
            be_trig = params.get('be_trig', 20.0)
            tsl = float(bar['st_3.0'])
            candidate_stop = max(cur_stop, tsl)
            if current_gain_pct >= be_trig:
                candidate_stop = max(candidate_stop, entry_price * 1.01)
                
        elif exit_model == "hwm_giveback":
            min_gain = params.get('min_gain', 30.0)
            gb_pct = params.get('giveback_pct', 15.0)
            tsl = float(bar['st_3.0'])
            candidate_stop = max(cur_stop, tsl)
            if current_gain_pct >= min_gain:
                hwm_stop = peak_price * (1.0 - gb_pct / 100.0)
                candidate_stop = max(candidate_stop, hwm_stop)
                
        elif exit_model == "ema20":
            candidate_stop = float(bar['ema20'])
            
        elif exit_model == "ema10":
            candidate_stop = float(bar['ema10'])
            
        elif exit_model == "donchian_low10":
            candidate_stop = float(bar['low10'])
            
        elif exit_model == "donchian_low5":
            candidate_stop = float(bar['low5'])
            
        # Daily Close Check
        if d_c < candidate_stop:
            is_exited = True
            exit_price = d_c
            exit_date = d_dt
            exit_reason = f"Trail Exit ({exit_model})"
            hold_days = k - entry_idx
            break
        else:
            cur_stop = max(cur_stop, candidate_stop)
            active_stop = max(active_stop, cur_stop)
            
    if not is_exited:
        last_b = df.iloc[-1]
        exit_price = float(last_b['close'])
        exit_date = last_b['date_str']
        exit_reason = "Still Open"
        hold_days = len(df) - 1 - entry_idx
        
    pnl_pct = (exit_price - entry_price) / entry_price * 100.0
    peak_gain_pct = (peak_price - entry_price) / entry_price * 100.0
    
    return {
        'entry_date': entry_dt,
        'entry_price': entry_price,
        'peak_gain_pct': peak_gain_pct,
        'exit_date': exit_date,
        'exit_price': exit_price,
        'exit_reason': exit_reason,
        'hold_days': hold_days,
        'pnl_pct': pnl_pct
    }

def get_stats(trades):
    if not trades:
        return {}
    df = pd.DataFrame(trades)
    n = len(df)
    w = df[df['pnl_pct'] > 0]
    l = df[df['pnl_pct'] <= 0]
    wr = len(w) / n * 100.0
    aw = w['pnl_pct'].mean() if len(w) > 0 else 0
    al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 else np.nan
    net = df['pnl_pct'].sum()
    exp = (wr / 100.0 * aw) - ((1.0 - wr / 100.0) * al)
    avg_days = df['hold_days'].mean()
    return {'n': n, 'wr': wr, 'aw': aw, 'al': al, 'pf': pf, 'net': net, 'exp': exp, 'days': avg_days}

# Run Experiment Suite across both Reference Level Modes
for ref_mode, ref_name in [("day1", "Listing Day (Day 1) High"), ("week1", "Opening Week (Days 1-5) High")]:
    print("=" * 115)
    print(f"DAILY TIMEFRAME RESEARCH: BREAKOUT LEVEL = {ref_name.upper()}")
    print("=" * 115)
    
    # 1. Identify breakouts
    valid_bo = {}
    for sym, df in daily_data.items():
        bo = find_daily_breakout(df, ref_mode=ref_mode)
        if bo:
            valid_bo[sym] = bo
            
    print(f"Total Mainboard Stocks Analyzed: {len(daily_data)}")
    print(f"Stocks Triggering Daily Breakout: {len(valid_bo)}")
    print()
    
    # Candidate Daily Exit Models
    models = [
        ("1. Baseline: Daily ST (10, 3.0) + 15% Cap", "st_3.0", 15.0, {}),
        ("2. Static: Daily ST (10, 2.5) + 15% Cap", "st_2.5", 15.0, {}),
        ("3. Static: Daily ST (10, 2.0) + 15% Cap", "st_2.0", 15.0, {}),
        ("4. Static: Daily ST (10, 1.5) + 15% Cap", "st_1.5", 15.0, {}),
        ("5. Ladder Daily ST (3.0 -> 2.0 at +25% -> 1.5 at +50%)", "ladder_st", 15.0, {}),
        ("6. Breakeven at +20% + Daily ST 3.0", "breakeven_st", 15.0, {"be_trig": 20.0}),
        ("7. Breakeven at +15% + Daily ST 3.0", "breakeven_st", 15.0, {"be_trig": 15.0}),
        ("8. HWM Giveback: Max 15% DD after +30%", "hwm_giveback", 15.0, {"min_gain": 30.0, "giveback_pct": 15.0}),
        ("9. HWM Giveback: Max 20% DD after +50%", "hwm_giveback", 15.0, {"min_gain": 50.0, "giveback_pct": 20.0}),
        ("10. Daily 20 EMA Close Trail + 15% Cap", "ema20", 15.0, {}),
        ("11. Daily 10 EMA Close Trail + 15% Cap", "ema10", 15.0, {}),
        ("12. Trailing 10-Day Lowest Low + 15% Cap", "donchian_low10", 15.0, {}),
        ("13. Trailing 5-Day Lowest Low + 15% Cap", "donchian_low5", 15.0, {}),
        ("14. Tighter SL: Daily ST 3.0 + 10% Hard Cap", "st_3.0", 10.0, {}),
        ("15. Tighter SL: HWM (15% at 30g) + 10% Hard Cap", "hwm_giveback", 10.0, {"min_gain": 30.0, "giveback_pct": 15.0}),
    ]
    
    print(f"{'Exit Strategy Configuration':<50} | {'Trades':<6} | {'Win Rate':<9} | {'Avg Win':<8} | {'Avg Loss':<8} | {'PF':<5} | {'Exp':<7} | {'Net PnL':<9} | {'Avg Days':<8}")
    print("-" * 125)
    
    for name, mtype, sl_cap, p in models:
        t_list = []
        for sym, bo in valid_bo.items():
            df = daily_data[sym]
            res = simulate_daily_trade(df, bo, exit_model=mtype, hard_sl_pct=sl_cap, **p)
            if res:
                res['symbol'] = sym
                t_list.append(res)
        st = get_stats(t_list)
        print(f"{name:<50} | {st['n']:<6} | {st['wr']:5.1f}%   | +{st['aw']:5.1f}% | -{st['al']:5.1f}% | {st['pf']:4.2f}| +{st['exp']:4.1f}% | {st['net']:+8.1f}% | {st['days']:5.1f}d")
    print()
