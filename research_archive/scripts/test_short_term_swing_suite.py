import os
import pandas as pd
import numpy as np

# Load daily data for all 160 stocks
from combine_all_5_cohorts import all_daily_data, cohort_map, name_map
from production_strategy_engine import calculate_supertrend

print(f"Total Stocks Loaded: {len(all_daily_data)}")

# 1. Breakout Detectors for 3 Reference Levels
def find_breakout_for_level(df, level_type="friday_close"):
    df = df.copy().reset_index(drop=True)
    if len(df) < 6:
        return None
        
    df['dt'] = pd.to_datetime(df['date_str'])
    
    if level_type == "day1_high":
        ref_level = float(df['high'].iloc[0])
        start_idx = 1
    elif level_type == "day1_close":
        ref_level = float(df['close'].iloc[0])
        start_idx = 1
    elif level_type == "friday_close":
        df['week_period'] = df['dt'].dt.to_period('W-FRI')
        first_week = df['week_period'].iloc[0]
        w1_bars = df[df['week_period'] == first_week]
        ref_level = float(w1_bars['close'].iloc[-1])
        start_idx = len(w1_bars)
    else:
        raise ValueError(f"Unknown level_type: {level_type}")
        
    for i in range(start_idx, len(df)):
        bar = df.iloc[i]
        c = float(bar['close'])
        o = float(bar['open'])
        h = float(bar['high'])
        l = float(bar['low'])
        
        rng = h - l if h > l else 0.001
        body = c - o
        body_pct = (body / rng) * 100.0 if rng > 0 else 0
        
        # Valid bullish close breakout
        if c > ref_level and body_pct >= 20.0:
            if i + 1 < len(df):
                next_bar = df.iloc[i + 1]
                return {
                    'symbol': '',
                    'ref_level': ref_level,
                    'signal_idx': i,
                    'signal_date': bar['date_str'],
                    'entry_idx': i + 1,
                    'entry_date': next_bar['date_str'],
                    'entry_price': float(next_bar['open'])
                }
    return None

# 2. Simulation Engines for Option A & Option B
def simulate_option_a(df, bo, target_pct=12.0, sl_pct=7.0, max_hold_days=10):
    entry_idx = bo['entry_idx']
    entry_p = bo['entry_price']
    entry_dt = bo['entry_date']
    
    target_p = entry_p * (1.0 + target_pct / 100.0)
    hard_sl = entry_p * (1.0 - sl_pct / 100.0)
    
    for k in range(entry_idx, len(df)):
        hold = k - entry_idx + 1
        bar = df.iloc[k]
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        d_dt = bar['date_str']
        
        # Check gap open on exit
        if d_dt > entry_dt and d_o <= hard_sl:
            pnl = (d_o - entry_p) / entry_p * 100.0
            return {'exit_date': d_dt, 'exit_price': d_o, 'exit_reason': 'Hard SL (Gap)', 'hold_days': hold, 'pnl_pct': pnl}
        if d_l <= hard_sl:
            pnl = (hard_sl - entry_p) / entry_p * 100.0
            return {'exit_date': d_dt, 'exit_price': hard_sl, 'exit_reason': 'Hard SL', 'hold_days': hold, 'pnl_pct': pnl}
            
        # Check target
        if d_o >= target_p:
            pnl = (d_o - entry_p) / entry_p * 100.0
            return {'exit_date': d_dt, 'exit_price': d_o, 'exit_reason': 'Target (Gap)', 'hold_days': hold, 'pnl_pct': pnl}
        if d_h >= target_p:
            pnl = target_pct
            return {'exit_date': d_dt, 'exit_price': target_p, 'exit_reason': 'Target Hit', 'hold_days': hold, 'pnl_pct': pnl}
            
        # Time stop
        if hold >= max_hold_days:
            pnl = (d_c - entry_p) / entry_p * 100.0
            return {'exit_date': d_dt, 'exit_price': d_c, 'exit_reason': 'Time Stop (Day 10)', 'hold_days': hold, 'pnl_pct': pnl}
            
    # Still open at end of data
    last_bar = df.iloc[-1]
    pnl = (float(last_bar['close']) - entry_p) / entry_p * 100.0
    return {'exit_date': last_bar['date_str'], 'exit_price': float(last_bar['close']), 'exit_reason': 'End of Data', 'hold_days': len(df)-entry_idx, 'pnl_pct': pnl}

def simulate_option_b(df, bo, target1_pct=12.0, sl_pct=7.0, target2_pct=25.0, max_hold_t1=10, max_hold_runner=20):
    entry_idx = bo['entry_idx']
    entry_p = bo['entry_price']
    entry_dt = bo['entry_date']
    
    t1_p = entry_p * (1.0 + target1_pct / 100.0)
    hard_sl = entry_p * (1.0 - sl_pct / 100.0)
    
    t1_hit = False
    t1_pnl = 0.0
    t1_hold = 0
    t1_idx = 0
    
    # Phase 1: Wait for T1 or SL
    for k in range(entry_idx, len(df)):
        hold = k - entry_idx + 1
        bar = df.iloc[k]
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        d_dt = bar['date_str']
        
        # SL check
        if d_dt > entry_dt and d_o <= hard_sl:
            pnl = (d_o - entry_p) / entry_p * 100.0
            return {'exit_date': d_dt, 'exit_price': d_o, 'exit_reason': 'Hard SL (Full)', 'hold_days': hold, 'pnl_pct': pnl}
        if d_l <= hard_sl:
            pnl = (hard_sl - entry_p) / entry_p * 100.0
            return {'exit_date': d_dt, 'exit_price': hard_sl, 'exit_reason': 'Hard SL (Full)', 'hold_days': hold, 'pnl_pct': pnl}
            
        # Target 1 check
        if d_o >= t1_p:
            t1_hit = True
            t1_pnl = (d_o - entry_p) / entry_p * 100.0
            t1_idx = k
            t1_hold = hold
            break
        if d_h >= t1_p:
            t1_hit = True
            t1_pnl = target1_pct
            t1_idx = k
            t1_hold = hold
            break
            
        # Time stop if T1 not hit in max_hold_t1 days
        if hold >= max_hold_t1:
            pnl = (d_c - entry_p) / entry_p * 100.0
            return {'exit_date': d_dt, 'exit_price': d_c, 'exit_reason': 'Time Stop (Full)', 'hold_days': hold, 'pnl_pct': pnl}
            
    if not t1_hit:
        last_bar = df.iloc[-1]
        pnl = (float(last_bar['close']) - entry_p) / entry_p * 100.0
        return {'exit_date': last_bar['date_str'], 'exit_price': float(last_bar['close']), 'exit_reason': 'End of Data', 'hold_days': len(df)-entry_idx, 'pnl_pct': pnl}
        
    # Phase 2: T1 hit! Stop moved to Breakeven (entry_p) for remaining 50%
    # Runner exits at Target 2 (+25%) or Breakeven (entry_p) or Day max_hold_runner
    t2_p = entry_p * (1.0 + target2_pct / 100.0)
    be_sl = entry_p # Breakeven
    t2_pnl = 0.0
    runner_exit_reason = ""
    runner_hold = t1_hold
    
    for k in range(t1_idx + 1, len(df)):
        hold = k - entry_idx + 1
        bar = df.iloc[k]
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        d_dt = bar['date_str']
        
        # Check BE stop
        if d_o <= be_sl:
            t2_pnl = (d_o - entry_p) / entry_p * 100.0
            runner_exit_reason = "BE Stop (Gap)"
            runner_hold = hold
            break
        if d_l <= be_sl:
            t2_pnl = 0.0 # Exited at Breakeven
            runner_exit_reason = "BE Stop Hit"
            runner_hold = hold
            break
            
        # Check Target 2
        if d_o >= t2_p:
            t2_pnl = (d_o - entry_p) / entry_p * 100.0
            runner_exit_reason = "Target 2 (Gap)"
            runner_hold = hold
            break
        if d_h >= t2_p:
            t2_pnl = target2_pct
            runner_exit_reason = "Target 2 Hit"
            runner_hold = hold
            break
            
        # Time stop for runner
        if hold >= max_hold_runner:
            t2_pnl = (d_c - entry_p) / entry_p * 100.0
            runner_exit_reason = f"Time Stop (Day {max_hold_runner})"
            runner_hold = hold
            break
            
    if runner_exit_reason == "":
        last_bar = df.iloc[-1]
        t2_pnl = (float(last_bar['close']) - entry_p) / entry_p * 100.0
        runner_exit_reason = "End of Data"
        runner_hold = len(df)-entry_idx
        
    blended_pnl = 0.5 * t1_pnl + 0.5 * t2_pnl
    return {
        'exit_date': df.iloc[min(t1_idx + runner_hold, len(df)-1)]['date_str'],
        'exit_price': 0.0,
        'exit_reason': f"T1 (+{t1_pnl:.1f}%) & {runner_exit_reason} ({t2_pnl:+.1f}%)",
        'hold_days': runner_hold,
        'pnl_pct': blended_pnl
    }

print("Running Comprehensive Evaluation Across All 3 Breakout Levels & Swing Models...")

levels = [
    ("Week 1 Friday Close", "friday_close"),
    ("Day 1 (Listing Day) High", "day1_high"),
    ("Day 1 (Listing Day) Close", "day1_close")
]

models = [
    ("Opt A: Tgt +12%, SL -7%, Max 10d", "opt_a_12"),
    ("Opt A: Tgt +15%, SL -7%, Max 10d", "opt_a_15"),
    ("Opt B: 50% @ +12%, BE Stop, 50% @ +25%", "opt_b_12_25"),
    ("Opt B: 50% @ +15%, BE Stop, 50% @ +25%", "opt_b_15_25")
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
        return 0, 0, 0, 0, 0, 0, 0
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

master_results = {}

for lvl_name, lvl_type in levels:
    print(f"\nScanning Breakouts for: {lvl_name}...")
    level_bos = {}
    for sym, df in all_daily_data.items():
        bo = find_breakout_for_level(df, level_type=lvl_type)
        if bo:
            bo['symbol'] = sym
            level_bos[sym] = bo
            
    print(f"  -> Triggered {len(level_bos)} breakouts out of {len(all_daily_data)} stocks")
    
    for m_label, m_type in models:
        trades = []
        for sym, bo in level_bos.items():
            df = all_daily_data[sym]
            if m_type == "opt_a_12":
                res = simulate_option_a(df, bo, target_pct=12.0, sl_pct=7.0, max_hold_days=10)
            elif m_type == "opt_a_15":
                res = simulate_option_a(df, bo, target_pct=15.0, sl_pct=7.0, max_hold_days=10)
            elif m_type == "opt_b_12_25":
                res = simulate_option_b(df, bo, target1_pct=12.0, sl_pct=7.0, target2_pct=25.0, max_hold_t1=10, max_hold_runner=20)
            elif m_type == "opt_b_15_25":
                res = simulate_option_b(df, bo, target1_pct=15.0, sl_pct=7.0, target2_pct=25.0, max_hold_t1=10, max_hold_runner=20)
            
            res['symbol'] = sym
            res['cohort'] = cohort_map.get(sym, 'Unknown')
            trades.append(res)
            
        df_tr = pd.DataFrame(trades)
        master_results[(lvl_name, m_label)] = df_tr

print("\n" + "=" * 135)
print("MASTER COMPARISON: COMBINED PERFORMANCE ACROSS ALL 160 STOCKS")
print("=" * 135)
print(f"{'Breakout Level':<26} | {'Exit Strategy Model':<42} | {'N':<3} | {'WR':<5} | {'AvgWin':<7} | {'AvgLoss':<7} | {'PF':<5} | {'Net PnL':<8} | {'AvgHold'}")
print("-" * 135)

for (lvl_name, m_label), df_tr in master_results.items():
    n, wr, aw, al, payoff, pf, net, hold = evaluate_df(df_tr)
    print(f"{lvl_name:<26} | {m_label:<42} | {n:3d} | {wr:4.1f}% | {aw:+6.1f}% | -{al:5.1f}% | {pf:5.2f} | {net:+7.1f}% | {hold:4.1f}d")

print("\n" + "=" * 135)
print("DETAILED COHORT-BY-COHORT BREAKDOWN (IS DEV / OOS 1 / OOS 2 / OOS 3 / OOS 4)")
print("=" * 135)

for (lvl_name, m_label), df_tr in master_results.items():
    print(f"\n>>> LEVEL: {lvl_name} | MODEL: {m_label}")
    print(f"{'Cohort':<28} | {'N':<3} | {'WR':<5} | {'AvgWin':<7} | {'AvgLoss':<7} | {'PF':<5} | {'Net PnL':<8} | {'AvgHold'}")
    print("-" * 105)
    for c_name in cohort_order:
        c_df = df_tr[df_tr['cohort'] == c_name]
        n, wr, aw, al, payoff, pf, net, hold = evaluate_df(c_df)
        print(f"{c_name:<28} | {n:3d} | {wr:4.1f}% | {aw:+6.1f}% | -{al:5.1f}% | {pf:5.2f} | {net:+7.1f}% | {hold:4.1f}d")

