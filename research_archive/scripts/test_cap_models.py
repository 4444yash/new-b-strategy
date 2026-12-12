"""
Comprehensive Testing of 12%, 15%, and 20% Caps across all 118 trades (Dev + OOS).

We test:
METHOD 1: Hard Stop-Loss Cap:
  Initial stop is capped at max(Breakout Low, Entry * (1 - Cap%)).
  If price hits the capped stop on Monday open gap or Friday close, exit occurs at the cap!
  Also checks if any of the 41 winners get prematurely stopped out by a tighter initial stop!

METHOD 2: Breakout Selection Filter:
  Only take trades where Planned Risk (distance to breakout low) <= Cap%.
  Trades with wide breakout candles (> Cap%) are skipped.
"""

import os
import pandas as pd
import numpy as np

# Load the full pooled trades
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")

is_df['dataset'] = 'Dev'
oos_df['dataset'] = 'OOS'
pooled = pd.concat([is_df, oos_df], ignore_index=True)

# Function to re-simulate a trade with a modified stop formula
def simulate_trade_with_stop(sym, entry_dt, exit_dt, entry_price, initial_stop, cap_pct=None, method="hard_cap"):
    p1 = os.path.join("new_strategy", "data_cache", f"{sym}.csv")
    p2 = os.path.join("new_strategy", "oos_data_cache", f"{sym}.csv")
    csv_path = p1 if os.path.exists(p1) else (p2 if os.path.exists(p2) else None)
    if not csv_path:
        return None
        
    df_bars = pd.read_csv(csv_path)
    df_bars['date_str'] = pd.to_datetime(df_bars['date']).dt.strftime('%Y-%m-%d')
    df_bars = df_bars.sort_values('date_str').reset_index(drop=True)
    
    # Calculate ATR10
    high = df_bars['high'].values
    low = df_bars['low'].values
    close = df_bars['close'].values
    n = len(df_bars)
    tr = np.zeros(n)
    for k in range(n):
        if k == 0:
            tr[k] = high[k] - low[k]
        else:
            tr[k] = max(high[k] - low[k], abs(high[k] - close[k-1]), abs(low[k] - close[k-1]))
    df_bars['tr'] = tr
    df_bars['atr10'] = df_bars['tr'].rolling(window=10, min_periods=1).mean()
    
    match_entry = df_bars[df_bars['date_str'] == entry_dt]
    if len(match_entry) == 0:
        return None
    entry_idx = match_entry.index[0]
    
    # Define active initial stop based on cap
    if cap_pct is not None:
        capped_stop_level = entry_price * (1.0 - cap_pct / 100.0)
        active_stop = max(initial_stop, capped_stop_level)
    else:
        active_stop = initial_stop
        
    cur_stop = active_stop
    peak_price = entry_price
    
    is_exited = False
    exit_price = 0.0
    exit_date = ""
    exit_reason = ""
    hold_weeks = 0
    
    for i in range(entry_idx, len(df_bars)):
        row = df_bars.iloc[i]
        b_dt = row['date_str']
        o_i = float(row['open'])
        h_i = float(row['high'])
        l_i = float(row['low'])
        c_i = float(row['close'])
        atr_i = float(row['atr10'])
        
        if h_i > peak_price:
            peak_price = h_i
            
        # 1. Monday Open Gap-down check
        if o_i <= cur_stop:
            is_exited = True
            exit_price = o_i
            exit_date = b_dt
            exit_reason = "SL Hit (Open Gap)"
            hold_weeks = i - entry_idx
            break
            
        # 2. Ratchet Supertrend
        tsl_level = (h_i + l_i) / 2.0 - (3.0 * atr_i)
        new_stop = max(cur_stop, tsl_level)
        
        # 3. Friday Close check
        if c_i <= new_stop:
            is_exited = True
            exit_price = c_i
            exit_date = b_dt
            exit_reason = "SL/TSL Hit (Close)"
            hold_weeks = i - entry_idx
            break
        else:
            cur_stop = new_stop
            
    if not is_exited:
        last_r = df_bars.iloc[-1]
        exit_price = float(last_r['close'])
        exit_date = last_r['date_str']
        exit_reason = "Still Open"
        hold_weeks = len(df_bars) - 1 - entry_idx
        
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
        "hold_weeks": hold_weeks,
        "exit_reason": exit_reason
    }

# Run simulations across all 118 trades
print("=" * 95)
print("RUNNING CAP SIMULATIONS ON ALL 118 TRADES (DEV + OOS)")
print("=" * 95)

def get_performance_summary(trades_list):
    df = pd.DataFrame(trades_list)
    n = len(df)
    if n == 0:
        return {}
    wins = df[df['pnl_pct'] > 0]
    losses = df[df['pnl_pct'] <= 0]
    n_w = len(wins)
    n_l = len(losses)
    wr = n_w / n * 100.0
    avg_w = wins['pnl_pct'].mean() if n_w > 0 else 0.0
    avg_l = abs(losses['pnl_pct'].mean()) if n_l > 0 else 0.0
    payoff = avg_w / avg_l if avg_l > 0 else np.nan
    sum_w = wins['pnl_pct'].sum()
    sum_l = abs(losses['pnl_pct'].sum())
    pf = sum_w / sum_l if sum_l > 0 else np.nan
    exp = (wr / 100.0 * avg_w) - ((1.0 - wr / 100.0) * avg_l)
    net_sum = df['pnl_pct'].sum()
    
    return {
        "n": n, "wins": n_w, "losses": n_l, "wr": wr,
        "avg_w": avg_w, "avg_l": avg_l, "payoff": payoff,
        "pf": pf, "exp": exp, "net_sum": net_sum
    }

# Baseline (No Cap - Frozen Finalist 1)
baseline_trades = []
for _, r in pooled.iterrows():
    res = simulate_trade_with_stop(r['symbol'], r['entry_date'], r['exit_date'], float(r['entry_price']), float(r['initial_stop']), cap_pct=None)
    if res:
        baseline_trades.append(res)

base_stats = get_performance_summary(baseline_trades)

# Test Method 1: Hard Capped Initial Stop at 12%, 15%, 20%
hard_cap_results = {}
for cap in [20, 15, 12]:
    tr_list = []
    for _, r in pooled.iterrows():
        res = simulate_trade_with_stop(r['symbol'], r['entry_date'], r['exit_date'], float(r['entry_price']), float(r['initial_stop']), cap_pct=cap)
        if res:
            tr_list.append(res)
    hard_cap_results[cap] = (get_performance_summary(tr_list), tr_list)

# Test Method 2: Trade Selection Filter (Only take trades where distance to low <= Cap%)
filter_results = {}
for cap in [20, 15, 12]:
    filtered_tr = []
    for t in baseline_trades:
        # Match original planned risk
        m = pooled[(pooled['symbol'] == t['symbol']) & (pooled['entry_date'] == t['entry_date'])]
        if len(m) > 0:
            planned_risk = abs(float(m['initial_stop_pct'].iloc[0]))
            if planned_risk <= cap:
                filtered_tr.append(t)
    filter_results[cap] = get_performance_summary(filtered_tr)

print("\n--- RESULTS: METHOD 1 - HARD STOP-LOSS CAP (TIGHTEN STOP IF DISTANCE > CAP) ---")
print(f"{'Cap Model':<26} | {'Trades':<8} | {'Win Rate':<10} | {'Avg Win':<9} | {'Avg Loss':<9} | {'PF':<6} | {'Expectancy':<10} | {'Net PnL':<10}")
print("-" * 95)
print(f"{'Baseline (No Cap)':<26} | {base_stats['n']:<8} | {base_stats['wr']:5.1f}%     | +{base_stats['avg_w']:5.1f}%  | -{base_stats['avg_l']:5.1f}%  | {base_stats['pf']:5.2f}| +{base_stats['exp']:5.2f}%    | {base_stats['net_sum']:+8.1f}%")
for cap in [20, 15, 12]:
    st = hard_cap_results[cap][0]
    print(f"{f'Hard Cap at {cap}%':<26} | {st['n']:<8} | {st['wr']:5.1f}%     | +{st['avg_w']:5.1f}%  | -{st['avg_l']:5.1f}%  | {st['pf']:5.2f}| +{st['exp']:5.2f}%    | {st['net_sum']:+8.1f}%")

print("\n--- RESULTS: METHOD 2 - SELECTION FILTER (SKIP BREAKOUT IF PLANNED RISK > CAP) ---")
print(f"{'Cap Model':<26} | {'Trades':<8} | {'Win Rate':<10} | {'Avg Win':<9} | {'Avg Loss':<9} | {'PF':<6} | {'Expectancy':<10} | {'Net PnL':<10}")
print("-" * 95)
print(f"{'Baseline (No Filter)':<26} | {base_stats['n']:<8} | {base_stats['wr']:5.1f}%     | +{base_stats['avg_w']:5.1f}%  | -{base_stats['avg_l']:5.1f}%  | {base_stats['pf']:5.2f}| +{base_stats['exp']:5.2f}%    | {base_stats['net_sum']:+8.1f}%")
for cap in [20, 15, 12]:
    st = filter_results[cap]
    print(f"{f'Filter: Planned Risk <= {cap}%':<26} | {st['n']:<8} | {st['wr']:5.1f}%     | +{st['avg_w']:5.1f}%  | -{st['avg_l']:5.1f}%  | {st['pf']:5.2f}| +{st['exp']:5.2f}%    | {st['net_sum']:+8.1f}%")

# Check impact on Top Winners
print("\n--- IMPACT OF HARD CAP (12%, 15%, 20%) ON TOP 5 WINNERS ---")
top5_syms = ['MVKAGRO.NS', 'TAC.NS', 'ZTECH.NS', 'AFCOM.BO', 'SJLOGISTIC.NS']
for sym in top5_syms:
    base_t = [t for t in baseline_trades if t['symbol'] == sym][0]
    c20_t = [t for t in hard_cap_results[20][1] if t['symbol'] == sym][0]
    c15_t = [t for t in hard_cap_results[15][1] if t['symbol'] == sym][0]
    c12_t = [t for t in hard_cap_results[12][1] if t['symbol'] == sym][0]
    print(f"{sym:<15} | Base PnL: {base_t['pnl_pct']:+6.1f}% | Cap 20%: {c20_t['pnl_pct']:+6.1f}% | Cap 15%: {c15_t['pnl_pct']:+6.1f}% | Cap 12%: {c12_t['pnl_pct']:+6.1f}%")

