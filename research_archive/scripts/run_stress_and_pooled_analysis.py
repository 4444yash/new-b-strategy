import os
import pandas as pd
import numpy as np

is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")

# Standardize columns for pooling
cols = ['symbol', 'name', 'entry_date', 'entry_price', 'exit_date', 'exit_price', 
        'pnl_pct', 'peak_gain_pct', 'hold_weeks', 'exit_reason', 'is_closed']

# Ensure is_closed and peak_gain_pct are present
for df in [is_df, oos_df]:
    if 'is_closed' not in df.columns:
        df['is_closed'] = df['exit_reason'] != 'Still Open'
    if 'peak_gain_pct' not in df.columns and 'peak_price' in df.columns:
        df['peak_gain_pct'] = (df['peak_price'] - df['entry_price']) / df['entry_price'] * 100.0

is_df['dataset'] = 'Dev (In-Sample)'
oos_df['dataset'] = 'OOS (Out-of-Sample)'

pooled_df = pd.concat([is_df[cols + ['dataset']], oos_df[cols + ['dataset']]], ignore_index=True)
pooled_df['entry_dt'] = pd.to_datetime(pooled_df['entry_date'])
pooled_df['exit_dt'] = pd.to_datetime(pooled_df['exit_date'])
pooled_df['entry_year'] = pooled_df['entry_dt'].dt.year
pooled_df['exit_year'] = pooled_df['exit_dt'].dt.year

print(f"Pooled Total Trades: {len(pooled_df)} (Dev: {len(is_df)}, OOS: {len(oos_df)})")

# ==============================================================================
# PART 1: OOS REMOVAL TESTS (WITH 0%, 1%, 2% ROUND TRIP FRICTION)
# ==============================================================================
print("\n" + "=" * 95)
print("PART 1: OOS REMOVAL TESTS (TOP 3 & TOP 5 WINNERS) UNDER 0%, 1%, 2% FRICTION")
print("=" * 95)

def calc_scenario_stats(trades_pnl, friction=0.0):
    adjusted_pnl = trades_pnl - friction
    n = len(adjusted_pnl)
    wins = adjusted_pnl[adjusted_pnl > 0]
    losses = adjusted_pnl[adjusted_pnl <= 0]
    n_w = len(wins)
    n_l = len(losses)
    wr = n_w / n * 100.0 if n > 0 else 0
    avg_w = wins.mean() if n_w > 0 else 0.0
    avg_l = abs(losses.mean()) if n_l > 0 else 0.0
    payoff = avg_w / avg_l if avg_l > 0 else np.nan
    sum_w = wins.sum()
    sum_l = abs(losses.sum())
    pf = sum_w / sum_l if sum_l > 0 else np.nan
    exp = (wr / 100.0 * avg_w) - ((1.0 - wr / 100.0) * avg_l)
    net_sum = adjusted_pnl.sum()

    # Sequential compounding 20%
    eq = 100.0
    for p in adjusted_pnl:
        eq *= (1.0 + 0.20 * (p / 100.0))
    comp = eq - 100.0

    return {
        "n": n, "n_w": n_w, "n_l": n_l, "wr": wr,
        "avg_w": avg_w, "avg_l": avg_l, "payoff": payoff,
        "pf": pf, "exp": exp, "net_sum": net_sum, "comp": comp
    }

oos_sorted = oos_df.sort_values('pnl_pct', ascending=False).reset_index(drop=True)
top_winners_oos = oos_sorted.head(5)[['symbol', 'name', 'pnl_pct', 'peak_gain_pct', 'hold_weeks']]
print("\nOOS Top 5 Winners Being Truncated:")
for idx, r in top_winners_oos.iterrows():
    print(f"  #{idx+1}: {r['symbol']:<15} | Realized PnL: +{r['pnl_pct']:.1f}% | Peak MFE: +{r['peak_gain_pct']:.1f}% | Hold: {r['hold_weeks']} wks")

results_oos = []
for friction in [0.0, 1.0, 2.0]:
    for scenario_name, subset in [
        ("All 61 Trades (Full)", oos_sorted['pnl_pct']),
        ("Remove Top 3 Winners (58 Trades)", oos_sorted['pnl_pct'].iloc[3:]),
        ("Remove Top 5 Winners (56 Trades)", oos_sorted['pnl_pct'].iloc[5:])
    ]:
        st = calc_scenario_stats(subset, friction=friction)
        st["friction"] = f"{friction:.1f}%"
        st["scenario"] = scenario_name
        results_oos.append(st)

res_df = pd.DataFrame(results_oos)
print("\n" + "-" * 95)
print(f"{'Friction':<10} | {'Scenario':<34} | {'Win Rate':<10} | {'Avg Win':<9} | {'Avg Loss':<9} | {'PF':<6} | {'Expectancy':<10} | {'Net Sum':<10}")
print("-" * 95)
for _, r in res_df.iterrows():
    print(f"{r['friction']:<10} | {r['scenario']:<34} | {r['wr']:5.1f}%     | +{r['avg_w']:5.1f}%  | -{r['avg_l']:5.1f}%  | {r['pf']:5.2f}| +{r['exp']:5.2f}%    | {r['net_sum']:+8.1f}%")

# ==============================================================================
# PART 2: POOLED DEV + OOS (118 TRADES) DISTRIBUTION
# ==============================================================================
print("\n" + "=" * 95)
print("PART 2: POOLED DATASET (118 TRADES: DEV + OOS) OVERALL DISTRIBUTION")
print("=" * 95)

pooled_results = []
for friction in [0.0, 1.0, 2.0]:
    for sc_name, subset in [
        ("All 118 Trades (Full)", pooled_df['pnl_pct']),
        ("Remove Top 3 Winners (115 Trades)", pooled_df.sort_values('pnl_pct', ascending=False)['pnl_pct'].iloc[3:]),
        ("Remove Top 5 Winners (113 Trades)", pooled_df.sort_values('pnl_pct', ascending=False)['pnl_pct'].iloc[5:])
    ]:
        pst = calc_scenario_stats(subset, friction=friction)
        pst["friction"] = f"{friction:.1f}%"
        pst["scenario"] = sc_name
        pooled_results.append(pst)

pres_df = pd.DataFrame(pooled_results)
print(f"{'Friction':<10} | {'Scenario':<34} | {'Win Rate':<10} | {'Avg Win':<9} | {'Avg Loss':<9} | {'PF':<6} | {'Expectancy':<10} | {'Net Sum':<10}")
print("-" * 95)
for _, r in pres_df.iterrows():
    print(f"{r['friction']:<10} | {r['scenario']:<34} | {r['wr']:5.1f}%     | +{r['avg_w']:5.1f}%  | -{r['avg_l']:5.1f}%  | {r['pf']:5.2f}| +{r['exp']:5.2f}%    | {r['net_sum']:+8.1f}%")

# ==============================================================================
# PART 3: YEARLY BREAKDOWN (ENTRY YEAR & EXIT YEAR)
# ==============================================================================
print("\n" + "=" * 95)
print("PART 3: YEARLY BREAKDOWN ACROSS ALL 118 TRADES")
print("=" * 95)

print("\n--- A. BROKEN DOWN BY ENTRY YEAR (When the Breakout Triggered) ---")
print(f"{'Entry Year':<12} | {'Trades':<8} | {'Wins':<6} | {'Losses':<8} | {'Win Rate':<10} | {'Avg Win':<9} | {'Avg Loss':<9} | {'PF':<6} | {'Net PnL':<10}")
print("-" * 95)
for yr, g in pooled_df.groupby('entry_year'):
    w = g[g['pnl_pct'] > 0]
    l = g[g['pnl_pct'] <= 0]
    wr = len(w) / len(g) * 100
    aw = w['pnl_pct'].mean() if len(w) > 0 else 0
    al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 else 99
    net = g['pnl_pct'].sum()
    print(f"{yr:<12} | {len(g):<8} | {len(w):<6} | {len(l):<8} | {wr:5.1f}%     | +{aw:5.1f}%  | -{al:5.1f}%  | {pf:5.2f}| {net:+8.1f}%")

print("\n--- B. BROKEN DOWN BY EXIT YEAR (When Realized PnL Was Banked) ---")
print(f"{'Exit Year':<12} | {'Trades':<8} | {'Wins':<6} | {'Losses':<8} | {'Win Rate':<10} | {'Avg Win':<9} | {'Avg Loss':<9} | {'PF':<6} | {'Net PnL':<10}")
print("-" * 95)
for yr, g in pooled_df.groupby('exit_year'):
    w = g[g['pnl_pct'] > 0]
    l = g[g['pnl_pct'] <= 0]
    wr = len(w) / len(g) * 100
    aw = w['pnl_pct'].mean() if len(w) > 0 else 0
    al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 else 99
    net = g['pnl_pct'].sum()
    print(f"{yr:<12} | {len(g):<8} | {len(w):<6} | {len(l):<8} | {wr:5.1f}%     | +{aw:5.1f}%  | -{al:5.1f}%  | {pf:5.2f}| {net:+8.1f}%")

# Detailed analysis of 2025 and 2026 entry tickers
print("\n" + "=" * 95)
print("PART 4: RESOLUTION OF 2025-2026 TICKER ENTRIES")
print("=" * 95)
late_entries = pooled_df[pooled_df['entry_year'] >= 2025]
for _, r in late_entries.iterrows():
    print(f"Ticker: {r['symbol']:<12} | Name: {r['name']:<35} | Entry: {r['entry_date']} | Exit: {r['exit_date']} | PnL: {r['pnl_pct']:+6.1f}% | Hold: {r['hold_weeks']} wks")
