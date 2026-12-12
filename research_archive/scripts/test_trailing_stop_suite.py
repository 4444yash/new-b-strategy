import os
import pandas as pd
import numpy as np

# Load daily data from audit_all_discrepancies
from audit_all_discrepancies import daily_data, stock_levels, find_bo
from production_strategy_engine import calculate_supertrend

# Load master ledger for cohort mapping
mb_master = pd.read_csv("new_strategy/master_mainboard_ipo_trades.csv")
cohort_map = dict(zip(mb_master['symbol'], mb_master['dataset']))

def add_comprehensive_indicators(df):
    df = df.copy()
    
    # 1. EMAs
    df['ema9'] = df['close'].ewm(span=9, adjust=False).mean()
    df['ema10'] = df['close'].ewm(span=10, adjust=False).mean()
    df['ema20'] = df['close'].ewm(span=20, adjust=False).mean()
    df['ema21'] = df['close'].ewm(span=21, adjust=False).mean()
    df['sma20'] = df['close'].rolling(20, min_periods=1).mean()
    
    # 2. ATR 14
    high = df['high']
    low = df['low']
    close_prev = df['close'].shift(1)
    tr = pd.concat([
        high - low,
        (high - close_prev).abs(),
        (low - close_prev).abs()
    ], axis=1).max(axis=1)
    df['tr'] = tr
    df['atr14'] = tr.rolling(14, min_periods=1).mean()
    df['atr20'] = tr.rolling(20, min_periods=1).mean()
    
    # 3. Donchian Channel Lows (shifted by 1 so we don't look ahead on today's low)
    df['low3'] = df['low'].shift(1).rolling(3, min_periods=1).min()
    df['low5'] = df['low'].shift(1).rolling(5, min_periods=1).min()
    df['low10'] = df['low'].shift(1).rolling(10, min_periods=1).min()
    df['low20'] = df['low'].shift(1).rolling(20, min_periods=1).min()
    
    # 4. Supertrend variants
    for mult in [1.5, 2.0, 2.5, 3.0, 3.5]:
        col = f'st_{mult}'
        if col not in df.columns:
            st_series = calculate_supertrend(df, period=10, multiplier=mult)
            df[col] = st_series
            
    # ST(7, 3.0)
    df['st_7_3'] = calculate_supertrend(df, period=7, multiplier=3.0)
    
    # 5. Chandelier Exit: Highest High of last 14 days - 3 * ATR14
    df['hh14'] = df['high'].shift(1).rolling(14, min_periods=1).max()
    df['chandelier_3atr'] = df['hh14'] - 3.0 * df['atr14']
    df['chandelier_2.5atr'] = df['hh14'] - 2.5 * df['atr14']
    
    return df

# Compute indicators for all stocks
for sym in daily_data:
    daily_data[sym] = add_comprehensive_indicators(daily_data[sym])

# Find all breakout trades for Opening Week Friday Close
bos = {}
for sym, df in daily_data.items():
    b = find_bo(df, sym, ref_type="op_week_close")
    if b:
        bos[sym] = b

print(f"Total Breakout Trades Ready for Trailing SL Sweep: {len(bos)}")

def simulate_with_trail(df, bo, trail_model, **kwargs):
    entry_idx = bo['entry_idx']
    entry_p = bo['entry_price']
    entry_dt = bo['entry_date']
    
    hard_sl = entry_p * 0.85
    peak_p = entry_p
    peak_close = entry_p
    
    is_exited = False
    exit_p = 0.0
    exit_dt = ""
    exit_reason = ""
    hold_days = 0
    
    # State for dynamic / ratcheting stops
    ratchet_stop = hard_sl
    
    for k in range(entry_idx, len(df)):
        bar = df.iloc[k]
        d_dt = bar['date_str']
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        
        if d_h > peak_p:
            peak_p = d_h
        if d_c > peak_close:
            peak_close = d_c
            
        gain_from_entry = (peak_p - entry_p) / entry_p * 100.0
        
        # 1. Intraday Hard Stop check (15%)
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
            
        # 2. Determine Trailing Stop Level for Daily Close Check
        trail_stop = hard_sl
        
        # --- A. Supertrend Variants ---
        if trail_model == "st_3.0":
            trail_stop = float(bar['st_3.0'])
        elif trail_model == "st_2.5":
            trail_stop = float(bar['st_2.5'])
        elif trail_model == "st_2.0":
            trail_stop = float(bar['st_2.0'])
        elif trail_model == "st_3.5":
            trail_stop = float(bar['st_3.5'])
        elif trail_model == "st_7_3":
            trail_stop = float(bar['st_7_3'])
            
        # --- B. Moving Average Trails (Daily Close < MA) ---
        elif trail_model == "ema9":
            trail_stop = float(bar['ema9'])
        elif trail_model == "ema10":
            trail_stop = float(bar['ema10'])
        elif trail_model == "ema20":
            trail_stop = float(bar['ema20'])
        elif trail_model == "sma20":
            trail_stop = float(bar['sma20'])
            
        # --- C. Donchian / Prior Low Channels ---
        elif trail_model == "low3":
            trail_stop = float(bar['low3'])
        elif trail_model == "low5":
            trail_stop = float(bar['low5'])
        elif trail_model == "low10":
            trail_stop = float(bar['low10'])
        elif trail_model == "low20":
            trail_stop = float(bar['low20'])
            
        # --- D. ATR & Chandelier Trails ---
        elif trail_model == "chandelier_3atr":
            # Highest high of 14d - 3*ATR
            c_stop = float(bar['chandelier_3atr'])
            ratchet_stop = max(ratchet_stop, c_stop)
            trail_stop = ratchet_stop
            
        elif trail_model == "chandelier_2.5atr":
            c_stop = float(bar['chandelier_2.5atr'])
            ratchet_stop = max(ratchet_stop, c_stop)
            trail_stop = ratchet_stop
            
        elif trail_model == "atr_ratchet_3.0":
            # Peak Close - 3.0 * ATR14 (Ratcheting upward only)
            cand = peak_close - 3.0 * float(bar['atr14'])
            ratchet_stop = max(ratchet_stop, cand)
            trail_stop = ratchet_stop
            
        elif trail_model == "atr_ratchet_2.5":
            cand = peak_close - 2.5 * float(bar['atr14'])
            ratchet_stop = max(ratchet_stop, cand)
            trail_stop = ratchet_stop
            
        # --- E. Logical / Structural Hybrid Trails ---
        elif trail_model == "breakeven_at_20_st3":
            # Baseline ST 3.0, but if gain >= 20%, stop cannot fall below Entry + 1%
            st_val = float(bar['st_3.0'])
            if gain_from_entry >= 20.0:
                trail_stop = max(st_val, entry_p * 1.01)
            else:
                trail_stop = st_val
                
        elif trail_model == "breakeven_at_15_st3":
            st_val = float(bar['st_3.0'])
            if gain_from_entry >= 15.0:
                trail_stop = max(st_val, entry_p * 1.01)
            else:
                trail_stop = st_val
                
        elif trail_model == "hwm_giveback_15":
            # When gain >= 30%, max 15% giveback from peak, combined with ST 3.0
            st_val = float(bar['st_3.0'])
            if gain_from_entry >= 30.0:
                hwm_level = peak_p * 0.85
                trail_stop = max(st_val, hwm_level)
            else:
                trail_stop = st_val
                
        elif trail_model == "hwm_giveback_20":
            # When gain >= 50%, max 20% giveback from peak, combined with ST 3.0
            st_val = float(bar['st_3.0'])
            if gain_from_entry >= 50.0:
                hwm_level = peak_p * 0.80
                trail_stop = max(st_val, hwm_level)
            else:
                trail_stop = st_val
                
        elif trail_model == "staged_ladder":
            # Stage 1 (<25% gain): Daily ST 3.0
            # Stage 2 (25% to 50% gain): Daily ST 2.0
            # Stage 3 (>50% gain): Daily ST 1.5 or 5-Day Low
            if gain_from_entry >= 50.0:
                trail_stop = float(bar['st_1.5'])
            elif gain_from_entry >= 25.0:
                trail_stop = float(bar['st_2.0'])
            else:
                trail_stop = float(bar['st_3.0'])
                
        elif trail_model == "st3_or_ema20":
            # Tightest of Supertrend 3.0 or 20 EMA
            trail_stop = max(float(bar['st_3.0']), float(bar['ema20']))
            
        elif trail_model == "st3_tighten_low5_after_30":
            # Normal ST 3.0, but once up +30%, trail below 5-day low
            if gain_from_entry >= 30.0:
                trail_stop = max(float(bar['st_3.0']), float(bar['low5']))
            else:
                trail_stop = float(bar['st_3.0'])
                
        # 3. Check Daily Close against Trailing Stop
        if d_c < trail_stop:
            is_exited = True
            exit_p = d_c
            exit_dt = d_dt
            exit_reason = f"Trail Exit ({trail_model})"
            hold_days = k - entry_idx
            break
            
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
        'pnl_pct': pnl,
        'dataset': cohort_map.get(bo['symbol'], 'OOS 2 (New)')
    }

def run_suite():
    models = [
        # 1. Baseline
        ("1. Baseline: Daily ST (10, 3.0)", "st_3.0"),
        
        # 2. Supertrend Multiplier Sensitivity
        ("2. Supertrend (10, 3.5) [Wider]", "st_3.5"),
        ("3. Supertrend (10, 2.5) [Moderate]", "st_2.5"),
        ("4. Supertrend (10, 2.0) [Tighter]", "st_2.0"),
        ("5. Supertrend (7, 3.0) [Faster Period]", "st_7_3"),
        
        # 3. Moving Average Trails
        ("6. Daily 20 EMA Close Trail", "ema20"),
        ("7. Daily 20 SMA Close Trail", "sma20"),
        ("8. Daily 10 EMA Close Trail", "ema10"),
        ("9. Daily 9 EMA Close Trail", "ema9"),
        
        # 4. Donchian / Low Channels
        ("10. Trailing 20-Day Low", "low20"),
        ("11. Trailing 10-Day Low", "low10"),
        ("12. Trailing 5-Day Low", "low5"),
        ("13. Trailing 3-Day Low", "low3"),
        
        # 5. ATR & Chandelier Volatility Trails
        ("14. Chandelier Exit (14d HH - 3.0*ATR)", "chandelier_3atr"),
        ("15. Chandelier Exit (14d HH - 2.5*ATR)", "chandelier_2.5atr"),
        ("16. ATR Ratchet Stop (Peak Close - 3.0*ATR)", "atr_ratchet_3.0"),
        ("17. ATR Ratchet Stop (Peak Close - 2.5*ATR)", "atr_ratchet_2.5"),
        
        # 6. Logical / Milestone / Hybrid Models
        ("18. Breakeven at +20% + ST 3.0", "breakeven_at_20_st3"),
        ("19. Breakeven at +15% + ST 3.0", "breakeven_at_15_st3"),
        ("20. HWM Giveback: Max 15% DD after +30%", "hwm_giveback_15"),
        ("21. HWM Giveback: Max 20% DD after +50%", "hwm_giveback_20"),
        ("22. Staged Ladder (ST 3.0 -> 2.0 at +25% -> 1.5 at +50%)", "staged_ladder"),
        ("23. ST 3.0 or 20 EMA (Tightest of Both)", "st3_or_ema20"),
        ("24. ST 3.0 + Tighten to 5-Day Low after +30%", "st3_tighten_low5_after_30")
    ]
    
    results = []
    
    for label, model_key in models:
        trades = []
        for sym, b in bos.items():
            t = simulate_with_trail(daily_data[sym], b, trail_model=model_key)
            trades.append(t)
            
        tdf = pd.DataFrame(trades)
        tdf['entry_date'] = pd.to_datetime(tdf['entry_date'])
        tdf = tdf.sort_values('entry_date').reset_index(drop=True)
        
        n = len(tdf)
        w = tdf[tdf['pnl_pct'] > 0]
        l = tdf[tdf['pnl_pct'] <= 0]
        wr = len(w) / n * 100.0 if n > 0 else 0
        aw = w['pnl_pct'].mean() if len(w) > 0 else 0
        al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
        payoff = aw / al if al > 0 else np.nan
        pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 else np.nan
        net = tdf['pnl_pct'].sum()
        days = tdf['hold_days'].mean()
        
        # Cumulative Drawdown
        tdf['cum_pnl'] = tdf['pnl_pct'].cumsum()
        tdf['hwm'] = tdf['cum_pnl'].cummax()
        tdf['dd'] = tdf['cum_pnl'] - tdf['hwm']
        max_dd = tdf['dd'].min()
        
        # Cohort Net PnL and PF
        cohort_pfs = []
        for c in ['IS (Dev)', 'OOS 1', 'OOS 2 (New)']:
            sub = tdf[tdf['dataset'] == c]
            if len(sub) > 0:
                sw = sub[sub['pnl_pct'] > 0]
                sl = sub[sub['pnl_pct'] <= 0]
                c_pf = sw['pnl_pct'].sum() / abs(sl['pnl_pct'].sum()) if len(sl) > 0 else np.nan
                c_net = sub['pnl_pct'].sum()
                cohort_pfs.append((c, c_pf, c_net))
                
        results.append({
            'label': label,
            'model_key': model_key,
            'n': n,
            'wr': wr,
            'aw': aw,
            'al': al,
            'payoff': payoff,
            'pf': pf,
            'net': net,
            'max_dd': max_dd,
            'days': days,
            'cohort_pfs': cohort_pfs
        })
        
    print("=" * 135)
    print(f"{'Trailing SL Model':<54} | {'WR':<5} | {'AvgWin':<7} | {'AvgLoss':<7} | {'Payoff':<6} | {'PF':<5} | {'Net PnL':<9} | {'MaxDD':<8} | {'Days'}")
    print("=" * 135)
    
    for r in results:
        print(f"{r['label']:<54} | {r['wr']:4.1f}% | +{r['aw']:5.1f}% | -{r['al']:5.1f}% | {r['payoff']:4.2f}x | {r['pf']:4.2f} | {r['net']:+8.1f}% | {r['max_dd']:7.1f}% | {r['days']:4.1f}d")
    print("=" * 135)
    
    # Save results to CSV for analysis
    res_df = pd.DataFrame(results)
    res_df.to_csv("new_strategy/trailing_stop_sweep_results.csv", index=False)
    print("Saved sweep results to new_strategy/trailing_stop_sweep_results.csv")

if __name__ == "__main__":
    run_suite()

