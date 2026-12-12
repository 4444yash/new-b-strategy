import os
import pandas as pd
import numpy as np

# Load daily data for all 160 stocks
from combine_all_5_cohorts import all_daily_data, cohort_map, name_map
from production_strategy_engine import find_friday_close_breakout, calculate_supertrend

print(f"Total Stocks Loaded: {len(all_daily_data)}")

# Prepare indicators for each stock
def add_indicators(df):
    df = df.copy().reset_index(drop=True)
    c = df['close']
    l = df['low']
    h = df['high']
    
    # EMAs
    df['ema5'] = c.ewm(span=5, adjust=False).mean()
    df['ema9'] = c.ewm(span=9, adjust=False).mean()
    df['ema10'] = c.ewm(span=10, adjust=False).mean()
    df['ema20'] = c.ewm(span=20, adjust=False).mean()
    
    # Donchian Lows (shifted by 1)
    df['low3'] = l.shift(1).rolling(3, min_periods=1).min()
    df['low5'] = l.shift(1).rolling(5, min_periods=1).min()
    df['low7'] = l.shift(1).rolling(7, min_periods=1).min()
    df['low10'] = l.shift(1).rolling(10, min_periods=1).min()
    
    # Supertrends
    for mult in [1.5, 2.0, 2.5, 3.0]:
        df[f'st_{mult}'] = calculate_supertrend(df, period=10, multiplier=mult)
        
    return df

enriched_stocks = {}
valid_bos = {}

for sym, df in all_daily_data.items():
    df_en = add_indicators(df)
    bo = find_friday_close_breakout(df_en)
    if bo:
        bo['symbol'] = sym
        valid_bos[sym] = bo
        enriched_stocks[sym] = df_en

print(f"Total Friday Close Breakouts Triggered: {len(valid_bos)}")

# Flexible Simulation Engine anchored by 7% Hard Stop
def simulate_7pct_exit(df, bo, exit_type="st_3.0", hwm_dd=None, hwm_thresh=10.0, be_thresh=None):
    entry_idx = bo['entry_idx']
    entry_p = bo['entry_price']
    entry_dt = bo['entry_date']
    
    hard_sl = entry_p * 0.93  # Strict 7% Hard Stop
    peak_high = entry_p
    be_active = False
    
    for k in range(entry_idx, len(df)):
        hold = k - entry_idx + 1
        bar = df.iloc[k]
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        d_dt = bar['date_str']
        
        if d_h > peak_high:
            peak_high = d_h
            
        peak_gain_pct = (peak_high - entry_p) / entry_p * 100.0
        
        # Check Breakeven activation
        if be_thresh is not None and peak_gain_pct >= be_thresh:
            be_active = True
            
        # Active stop floor
        effective_sl = entry_p if be_active else hard_sl
        
        # 1. Hard SL / Breakeven Stop Check (Intraday)
        if d_dt > entry_dt and d_o <= effective_sl:
            pnl = (d_o - entry_p) / entry_p * 100.0
            reason = "Breakeven Stop (Gap)" if be_active else "Hard SL 7% (Gap)"
            return {'exit_date': d_dt, 'exit_price': d_o, 'exit_reason': reason, 'hold_days': hold, 'pnl_pct': pnl}
        if d_l <= effective_sl:
            pnl = (effective_sl - entry_p) / entry_p * 100.0
            reason = "Breakeven Stop" if be_active else "Hard SL 7%"
            return {'exit_date': d_dt, 'exit_price': effective_sl, 'exit_reason': reason, 'hold_days': hold, 'pnl_pct': pnl}
            
        # 2. High-Water Mark Giveback Exit (if enabled)
        if hwm_dd is not None and peak_gain_pct >= hwm_thresh:
            hwm_exit_p = peak_high * (1.0 - hwm_dd / 100.0)
            if d_o <= hwm_exit_p:
                pnl = (d_o - entry_p) / entry_p * 100.0
                return {'exit_date': d_dt, 'exit_price': d_o, 'exit_reason': f"HWM Giveback {hwm_dd}% (Gap)", 'hold_days': hold, 'pnl_pct': pnl}
            if d_l <= hwm_exit_p:
                pnl = (hwm_exit_p - entry_p) / entry_p * 100.0
                return {'exit_date': d_dt, 'exit_price': hwm_exit_p, 'exit_reason': f"HWM Giveback {hwm_dd}%", 'hold_days': hold, 'pnl_pct': pnl}
                
        # 3. Close-based Indicator Exits (evaluated on close after hold >= 1)
        if hold > 1:
            should_exit = False
            exit_reason = ""
            
            if exit_type == "ema5":
                if d_c < float(bar['ema5']):
                    should_exit, exit_reason = True, "5 EMA Close"
            elif exit_type == "ema9":
                if d_c < float(bar['ema9']):
                    should_exit, exit_reason = True, "9 EMA Close"
            elif exit_type == "ema10":
                if d_c < float(bar['ema10']):
                    should_exit, exit_reason = True, "10 EMA Close"
            elif exit_type == "ema20":
                if d_c < float(bar['ema20']):
                    should_exit, exit_reason = True, "20 EMA Close"
            elif exit_type == "low3":
                if d_c < float(bar['low3']):
                    should_exit, exit_reason = True, "3-Day Low Close"
            elif exit_type == "low5":
                if d_c < float(bar['low5']):
                    should_exit, exit_reason = True, "5-Day Low Close"
            elif exit_type == "low7":
                if d_c < float(bar['low7']):
                    should_exit, exit_reason = True, "7-Day Low Close"
            elif exit_type == "low10":
                if d_c < float(bar['low10']):
                    should_exit, exit_reason = True, "10-Day Low Close"
            elif exit_type == "st_1.5":
                if d_c < float(bar['st_1.5']):
                    should_exit, exit_reason = True, "Supertrend 1.5 Close"
            elif exit_type == "st_2.0":
                if d_c < float(bar['st_2.0']):
                    should_exit, exit_reason = True, "Supertrend 2.0 Close"
            elif exit_type == "st_2.5":
                if d_c < float(bar['st_2.5']):
                    should_exit, exit_reason = True, "Supertrend 2.5 Close"
            elif exit_type == "st_3.0":
                if d_c < float(bar['st_3.0']):
                    should_exit, exit_reason = True, "Supertrend 3.0 Close"
            elif exit_type == "max_st2_low5":
                level = max(float(bar['st_2.0']), float(bar['low5']))
                if d_c < level:
                    should_exit, exit_reason = True, "max(ST 2.0, Low 5) Close"
            elif exit_type == "max_st3_low5":
                level = max(float(bar['st_3.0']), float(bar['low5']))
                if d_c < level:
                    should_exit, exit_reason = True, "max(ST 3.0, Low 5) Close"
            elif exit_type == "max_st3_low10":
                level = max(float(bar['st_3.0']), float(bar['low10']))
                if d_c < level:
                    should_exit, exit_reason = True, "max(ST 3.0, Low 10) Close"
            elif exit_type == "hard_sl_only_max20d":
                if hold >= 20:
                    should_exit, exit_reason = True, "Max 20-Day Time Exit"
                    
            if should_exit:
                pnl = (d_c - entry_p) / entry_p * 100.0
                return {'exit_date': d_dt, 'exit_price': d_c, 'exit_reason': exit_reason, 'hold_days': hold, 'pnl_pct': pnl}
                
    last_bar = df.iloc[-1]
    pnl = (float(last_bar['close']) - entry_p) / entry_p * 100.0
    return {'exit_date': last_bar['date_str'], 'exit_price': float(last_bar['close']), 'exit_reason': 'End of Data', 'hold_days': len(df)-entry_idx, 'pnl_pct': pnl}

# Define the Suite of Exit Models to Explore on Top of 7% Hard Stop
exit_configs = [
    # Baseline
    ("1. Pure 7% Hard Stop Only (Max 20d Hold)", "hard_sl_only_max20d", None, 10.0, None),
    
    # Moving Average Family
    ("2. 7% SL + Daily 5 EMA Close Trail", "ema5", None, 10.0, None),
    ("3. 7% SL + Daily 9 EMA Close Trail", "ema9", None, 10.0, None),
    ("4. 7% SL + Daily 10 EMA Close Trail", "ema10", None, 10.0, None),
    ("5. 7% SL + Daily 20 EMA Close Trail", "ema20", None, 10.0, None),
    
    # Donchian Lowest Low Family
    ("6. 7% SL + Trailing 3-Day Lowest Low", "low3", None, 10.0, None),
    ("7. 7% SL + Trailing 5-Day Lowest Low", "low5", None, 10.0, None),
    ("8. 7% SL + Trailing 7-Day Lowest Low", "low7", None, 10.0, None),
    ("9. 7% SL + Trailing 10-Day Lowest Low", "low10", None, 10.0, None),
    
    # Supertrend Family
    ("10. 7% SL + Daily Supertrend (10, 1.5)", "st_1.5", None, 10.0, None),
    ("11. 7% SL + Daily Supertrend (10, 2.0)", "st_2.0", None, 10.0, None),
    ("12. 7% SL + Daily Supertrend (10, 2.5)", "st_2.5", None, 10.0, None),
    ("13. 7% SL + Daily Supertrend (10, 3.0)", "st_3.0", None, 10.0, None),
    
    # Peak Giveback (HWM) Family
    ("14. 7% SL + Max 7% Giveback after +10% Peak", "low5", 7.0, 10.0, None),
    ("15. 7% SL + Max 10% Giveback after +15% Peak", "low5", 10.0, 15.0, None),
    
    # Breakeven Ratchet Family
    ("16. 7% SL + Breakeven @ +10% + Trailing 5-Day Low", "low5", None, 10.0, 10.0),
    ("17. 7% SL + Breakeven @ +15% + Trailing 5-Day Low", "low5", None, 10.0, 15.0),
    ("18. 7% SL + Breakeven @ +10% + ST 3.0 Close", "st_3.0", None, 10.0, 10.0),
    
    # Hybrid Combos
    ("19. 7% SL + max(ST 2.0, 5-Day Low)", "max_st2_low5", None, 10.0, None),
    ("20. 7% SL + max(ST 3.0, 5-Day Low)", "max_st3_low5", None, 10.0, None),
    ("21. 7% SL + max(ST 3.0, 10-Day Low)", "max_st3_low10", None, 10.0, None)
]

cohort_order = [
    '1. IS Dev (2021-2023)',
    '2. OOS 1 (2024 H1)',
    '3. OOS 2 (2024 H2-2025 H1)',
    '4. OOS 3 (2025 H2-2026)',
    '5. OOS 4 (Late 2025-2026)'
]

def evaluate_df(df):
    n = len(df)
    if n == 0:
        return 0, 0, 0, 0, 0, 0, 0, 0
    w = df[df['pnl_pct'] > 0]
    l = df[df['pnl_pct'] <= 0]
    wr = len(w) / n * 100.0
    aw = w['pnl_pct'].mean() if len(w) > 0 else 0
    al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
    payoff = aw / al if al > 0 else np.nan
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 and abs(l['pnl_pct'].sum()) > 0 else np.nan
    net = df['pnl_pct'].sum()
    hold = df['hold_days'].mean()
    return n, wr, aw, al, payoff, pf, net, hold

suite_results = {}

for label, ext, h_dd, h_th, be_th in exit_configs:
    trades = []
    for sym, bo in valid_bos.items():
        df = enriched_stocks[sym]
        res = simulate_7pct_exit(df, bo, exit_type=ext, hwm_dd=h_dd, hwm_thresh=h_th, be_thresh=be_th)
        res['symbol'] = sym
        res['cohort'] = cohort_map.get(sym, 'Unknown')
        trades.append(res)
    df_res = pd.DataFrame(trades)
    suite_results[label] = df_res

print("\n" + "=" * 140)
print("COMPREHENSIVE 7% HARD STOP EXIT SUITE: COMBINED SUMMARY (ALL 160 TRADES)")
print("=" * 140)
print(f"{'Exit Strategy Configuration':<52} | {'N':<3} | {'WR':<5} | {'AvgWin':<7} | {'AvgLoss':<7} | {'Payoff':<6} | {'PF':<5} | {'Net PnL':<8} | {'AvgHold'}")
print("-" * 140)

for label, _, _, _, _ in exit_configs:
    df_m = suite_results[label]
    n, wr, aw, al, payoff, pf, net, hold = evaluate_df(df_m)
    print(f"{label:<52} | {n:3d} | {wr:4.1f}% | {aw:+6.1f}% | -{al:5.1f}% | {payoff:5.2f}x | {pf:5.2f} | {net:+7.1f}% | {hold:4.1f}d")

print("\n" + "=" * 140)
print("COHORT BREAKDOWN (IS DEV / OOS 1 / OOS 2 / OOS 3 / OOS 4) FOR TOP CONFIGURATIONS")
print("=" * 140)

top_models = [
    "7. 7% SL + Trailing 5-Day Lowest Low",
    "9. 7% SL + Trailing 10-Day Lowest Low",
    "11. 7% SL + Daily Supertrend (10, 2.0)",
    "13. 7% SL + Daily Supertrend (10, 3.0)",
    "16. 7% SL + Breakeven @ +10% + Trailing 5-Day Low",
    "20. 7% SL + max(ST 3.0, 5-Day Low)",
    "21. 7% SL + max(ST 3.0, 10-Day Low)"
]

for label in top_models:
    df_m = suite_results[label]
    print(f"\n>>> CONFIGURATION: {label}")
    print(f"{'Cohort':<28} | {'N':<3} | {'WR':<5} | {'AvgWin':<7} | {'AvgLoss':<7} | {'PF':<5} | {'Net PnL':<8} | {'AvgHold'}")
    print("-" * 105)
    for c_name in cohort_order:
        c_df = df_m[df_m['cohort'] == c_name]
        n, wr, aw, al, payoff, pf, net, hold = evaluate_df(c_df)
        print(f"{c_name:<28} | {n:3d} | {wr:4.1f}% | {aw:+6.1f}% | -{al:5.1f}% | {pf:5.2f} | {net:+7.1f}% | {hold:4.1f}d")

