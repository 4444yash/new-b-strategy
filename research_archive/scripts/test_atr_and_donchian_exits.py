import os
import pandas as pd
import numpy as np

# Load daily data for all 160 stocks
from combine_all_5_cohorts import all_daily_data, cohort_map, name_map
from production_strategy_engine import find_friday_close_breakout

print(f"Total Stocks Loaded: {len(all_daily_data)}")

# Calculate ATR(5) and Donchian Channel Lows (3, 5, 7 days)
def enrich_daily_indicators(df):
    df = df.copy().reset_index(drop=True)
    high = df['high']
    low = df['low']
    close = df['close']
    close_prev = close.shift(1)
    
    tr = pd.concat([
        high - low,
        (high - close_prev).abs(),
        (low - close_prev).abs()
    ], axis=1).max(axis=1)
    
    df['tr'] = tr
    # Fast ATR for freshly listed IPOs
    df['atr5'] = tr.rolling(5, min_periods=1).mean()
    df['atr7'] = tr.rolling(7, min_periods=1).mean()
    
    # Donchian channel lowest lows (shifted by 1 so we don't look ahead at today's low)
    df['low3'] = low.shift(1).rolling(3, min_periods=1).min()
    df['low5'] = low.shift(1).rolling(5, min_periods=1).min()
    df['low7'] = low.shift(1).rolling(7, min_periods=1).min()
    df['low10'] = low.shift(1).rolling(10, min_periods=1).min()
    
    return df

# Find Friday Close Breakout
valid_bos = {}
enriched_data = {}

for sym, df in all_daily_data.items():
    df_en = enrich_daily_indicators(df)
    bo = find_friday_close_breakout(df_en)
    if bo:
        bo['symbol'] = sym
        valid_bos[sym] = bo
        enriched_data[sym] = df_en

print(f"Total Friday Close Breakouts Triggered: {len(valid_bos)} out of {len(all_daily_data)}")

# Simulation Engine for ATR Stop + Donchian Channel Trail
def simulate_atr_donchian(df, bo, atr_mult=2.0, trail_col='low5', use_chandelier=False):
    entry_idx = bo['entry_idx']
    entry_p = bo['entry_price']
    entry_dt = bo['entry_date']
    
    # Get ATR on signal candle (breakout day)
    bo_bar = df.iloc[bo['signal_idx']]
    atr_val = float(bo_bar['atr5'])
    if pd.isna(atr_val) or atr_val <= 0:
        atr_val = entry_p * 0.03 # fallback
        
    initial_sl = entry_p - (atr_mult * atr_val)
    initial_sl_pct = (initial_sl - entry_p) / entry_p * 100.0
    
    peak_high = entry_p
    active_sl = initial_sl
    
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
            
        # 1. Intraday Hard SL check (Initial ATR stop)
        if d_dt > entry_dt and d_o <= initial_sl:
            pnl = (d_o - entry_p) / entry_p * 100.0
            return {'exit_date': d_dt, 'exit_price': d_o, 'exit_reason': 'ATR Initial SL (Gap)', 'hold_days': hold, 'pnl_pct': pnl}
        if d_l <= initial_sl:
            pnl = (initial_sl - entry_p) / entry_p * 100.0
            return {'exit_date': d_dt, 'exit_price': initial_sl, 'exit_reason': 'ATR Initial SL', 'hold_days': hold, 'pnl_pct': pnl}
            
        # 2. Donchian Trail Check (Close-based)
        trail_level = float(bar[trail_col])
        if use_chandelier:
            # Chandelier: Highest High - k * ATR
            cur_atr = float(bar['atr5'])
            chand_level = peak_high - (atr_mult * cur_atr)
            trail_level = max(trail_level, chand_level)
            
        if hold > 1 and d_c < trail_level:
            pnl = (d_c - entry_p) / entry_p * 100.0
            return {'exit_date': d_dt, 'exit_price': d_c, 'exit_reason': f'Donchian Exit ({trail_col})', 'hold_days': hold, 'pnl_pct': pnl}
            
    # Still open at end of data
    last_bar = df.iloc[-1]
    pnl = (float(last_bar['close']) - entry_p) / entry_p * 100.0
    return {'exit_date': last_bar['date_str'], 'exit_price': float(last_bar['close']), 'exit_reason': 'End of Data', 'hold_days': len(df)-entry_idx, 'pnl_pct': pnl}

# Suite of ATR & Donchian Models to Test
models = [
    ("Model 1: 1.5x ATR Stop + Trailing 3-Day Low", 1.5, 'low3', False),
    ("Model 2: 2.0x ATR Stop + Trailing 3-Day Low", 2.0, 'low3', False),
    ("Model 3: 1.5x ATR Stop + Trailing 5-Day Low", 1.5, 'low5', False),
    ("Model 4: 2.0x ATR Stop + Trailing 5-Day Low (Sweet Spot)", 2.0, 'low5', False),
    ("Model 5: 2.5x ATR Stop + Trailing 5-Day Low", 2.5, 'low5', False),
    ("Model 6: 2.0x ATR Stop + Trailing 7-Day Low", 2.0, 'low7', False),
    ("Model 7: 2.0x ATR Stop + Chandelier + 5-Day Low", 2.0, 'low5', True)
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

results_dict = {}

for m_label, atr_m, trail_c, use_ch in models:
    trades = []
    for sym, bo in valid_bos.items():
        df = enriched_data[sym]
        res = simulate_atr_donchian(df, bo, atr_mult=atr_m, trail_col=trail_c, use_chandelier=use_ch)
        res['symbol'] = sym
        res['cohort'] = cohort_map.get(sym, 'Unknown')
        trades.append(res)
    df_m = pd.DataFrame(trades)
    results_dict[m_label] = df_m

print("\n" + "=" * 135)
print("MASTER COMPARISON: DYNAMIC ATR STOPS & DONCHIAN EXITS (ALL 160 TRADES)")
print("=" * 135)
print(f"{'Exit Strategy Configuration':<52} | {'N':<3} | {'WR':<5} | {'AvgWin':<7} | {'AvgLoss':<7} | {'Payoff':<6} | {'PF':<5} | {'Net PnL':<8} | {'AvgHold'}")
print("-" * 135)

for m_label, _, _, _ in models:
    df_m = results_dict[m_label]
    n, wr, aw, al, payoff, pf, net, hold = evaluate_df(df_m)
    print(f"{m_label:<52} | {n:3d} | {wr:4.1f}% | {aw:+6.1f}% | -{al:5.1f}% | {payoff:5.2f}x | {pf:5.2f} | {net:+7.1f}% | {hold:4.1f}d")

print("\n" + "=" * 135)
print("DETAILED COHORT-BY-COHORT BREAKDOWN ACROSS ALL 5 COHORTS")
print("=" * 135)

for m_label, _, _, _ in models:
    df_m = results_dict[m_label]
    print(f"\n>>> CONFIGURATION: {m_label}")
    print(f"{'Cohort':<28} | {'N':<3} | {'WR':<5} | {'AvgWin':<7} | {'AvgLoss':<7} | {'PF':<5} | {'Net PnL':<8} | {'AvgHold'}")
    print("-" * 105)
    for c_name in cohort_order:
        c_df = df_m[df_m['cohort'] == c_name]
        n, wr, aw, al, payoff, pf, net, hold = evaluate_df(c_df)
        print(f"{c_name:<28} | {n:3d} | {wr:4.1f}% | {aw:+6.1f}% | -{al:5.1f}% | {pf:5.2f} | {net:+7.1f}% | {hold:4.1f}d")

