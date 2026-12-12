import sys
sys.path.append('new_strategy')
import pandas as pd
import numpy as np
from combine_all_5_cohorts import all_daily_data, all_bos

master = pd.read_csv('new_strategy/master_160_with_filters.csv')

vols_data = []
for idx, r in master.iterrows():
    sym = r['symbol']
    df = all_daily_data[sym]
    bo = all_bos[sym]
    bo_idx = bo['signal_idx']  # 0-indexed: index 5 means 6th trading day
    
    day1_vol = float(df['volume'].iloc[0])
    bo_vol = float(df['volume'].iloc[bo_idx])
    
    # Prior volumes strictly excluding Day 1 (Days 2 to bo_idx-1)
    if bo_idx > 1:
        ex_day1 = df['volume'].iloc[1:bo_idx]
        avg_ex_day1 = float(ex_day1.mean())
    else:
        avg_ex_day1 = day1_vol
        
    prev_day_vol = float(df['volume'].iloc[bo_idx - 1])
    
    # Last 3 days before breakout
    prior_3d = df['volume'].iloc[max(1, bo_idx-3):bo_idx]
    avg_prior_3d = float(prior_3d.mean()) if len(prior_3d) > 0 else prev_day_vol
    
    vols_data.append({
        'symbol': sym,
        'bo_idx': bo_idx,
        'day1_vol': day1_vol,
        'bo_vol': bo_vol,
        'prev_day_vol': prev_day_vol,
        'ratio_to_prev_day': bo_vol / prev_day_vol if prev_day_vol > 0 else 1.0,
        'ratio_ex_day1': bo_vol / avg_ex_day1 if avg_ex_day1 > 0 else 1.0,
        'ratio_to_3d': bo_vol / avg_prior_3d if avg_prior_3d > 0 else 1.0,
        'day1_multiple': day1_vol / avg_ex_day1 if avg_ex_day1 > 0 else 1.0,
        'pnl_pct': r['pnl_pct'],
        'cohort': r['cohort'],
        'is_winner': r['pnl_pct'] > 0
    })

vdf = pd.DataFrame(vols_data)

print("=" * 100)
print("DAY 1 LISTING VOLUME DISTORTION ANALYSIS")
print("=" * 100)
print(f"Total Trades Analyzed: {len(vdf)}")
print(f"Trades breaking out in Week 2 (Days 6-10): {len(vdf[vdf['bo_idx'] <= 9])} ({len(vdf[vdf['bo_idx'] <= 9])/len(vdf)*100:.1f}%)")
print(f"Day 1 Volume vs Subsequent Days Average: Median = {vdf['day1_multiple'].median():.1f}x | Mean = {vdf['day1_multiple'].mean():.1f}x")
print("=" * 100)

def evaluate_subset(df, label):
    n = len(df)
    if n == 0:
        return f"{label:<52} | N=  0 | WR=  0.0% | PF=  nan | Net=   +0.0%"
    w = df[df['pnl_pct'] > 0]
    l = df[df['pnl_pct'] <= 0]
    wr = len(w) / n * 100.0
    aw = w['pnl_pct'].mean() if len(w) > 0 else 0
    al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 and abs(l['pnl_pct'].sum()) > 0 else np.nan
    net = df['pnl_pct'].sum()
    return f"{label:<52} | N={n:3d} | WR={wr:5.1f}% | PF={pf:5.2f} | Net={net:+8.1f}% | AvgW={aw:+6.1f}% | AvgL=-{al:5.1f}%"

print("\n" + "=" * 115)
print("CLEAN VOLUME TEST 1: RATIO TO PREVIOUS DAY (Volume[t] / Volume[t-1])")
print("=" * 115)
print(evaluate_subset(vdf, "Baseline (All 160 Trades)"))
print(evaluate_subset(vdf[vdf['ratio_to_prev_day'] >= 1.0], "Breakout Volume >= Previous Day Volume (Vol Expansion)"))
print(evaluate_subset(vdf[vdf['ratio_to_prev_day'] < 1.0], "Breakout Volume < Previous Day Volume (Vol Contraction)"))
print("-" * 115)
print(evaluate_subset(vdf[vdf['ratio_to_prev_day'] >= 1.5], "Breakout Volume >= 1.5x Previous Day Volume"))
print(evaluate_subset(vdf[vdf['ratio_to_prev_day'] < 1.5], "Breakout Volume < 1.5x Previous Day Volume"))
print("-" * 115)
print(evaluate_subset(vdf[vdf['ratio_to_prev_day'] >= 2.0], "Breakout Volume >= 2.0x Previous Day Volume (Surge)"))
print(evaluate_subset(vdf[vdf['ratio_to_prev_day'] < 2.0], "Breakout Volume < 2.0x Previous Day Volume"))

print("\n" + "=" * 115)
print("CLEAN VOLUME TEST 2: RATIO EXCLUDING DAY 1 (Baseline = Days 2 to t-1)")
print("=" * 115)
print(evaluate_subset(vdf[vdf['ratio_ex_day1'] >= 1.0], "Breakout Vol >= Average of Prior Days (Excl Day 1)"))
print(evaluate_subset(vdf[vdf['ratio_ex_day1'] < 1.0], "Breakout Vol < Average of Prior Days (Excl Day 1)"))
print("-" * 115)
print(evaluate_subset(vdf[vdf['ratio_ex_day1'] >= 1.5], "Breakout Vol >= 1.5x Average (Excl Day 1)"))
print(evaluate_subset(vdf[vdf['ratio_ex_day1'] < 1.5], "Breakout Vol < 1.5x Average (Excl Day 1)"))
print("-" * 115)
print(evaluate_subset(vdf[vdf['ratio_ex_day1'] >= 2.0], "Breakout Vol >= 2.0x Average (Excl Day 1)"))
print(evaluate_subset(vdf[vdf['ratio_ex_day1'] < 2.0], "Breakout Vol < 2.0x Average (Excl Day 1)"))

print("\n" + "=" * 115)
print("CLEAN VOLUME TEST 3: RATIO TO RECENT 3-DAY AVERAGE (Excl Day 1)")
print("=" * 115)
print(evaluate_subset(vdf[vdf['ratio_to_3d'] >= 1.0], "Breakout Vol >= 3-Day Prior Average"))
print(evaluate_subset(vdf[vdf['ratio_to_3d'] < 1.0], "Breakout Vol < 3-Day Prior Average"))
print("-" * 115)
print(evaluate_subset(vdf[vdf['ratio_to_3d'] >= 1.5], "Breakout Vol >= 1.5x 3-Day Prior Average"))
print(evaluate_subset(vdf[vdf['ratio_to_3d'] < 1.5], "Breakout Vol < 1.5x 3-Day Prior Average"))

print("\n" + "=" * 115)
print("COHORT BREAKDOWN FOR: Breakout Volume >= Previous Day Volume (Vol Expansion)")
print("=" * 115)
for cohort in sorted(vdf['cohort'].unique()):
    c_df = vdf[vdf['cohort'] == cohort]
    print(f"\nCohort: {cohort}")
    print(evaluate_subset(c_df, f"  Baseline (N={len(c_df)})"))
    print(evaluate_subset(c_df[c_df['ratio_to_prev_day'] >= 1.0], f"  Pass: Vol >= Prev Day"))
    print(evaluate_subset(c_df[c_df['ratio_to_prev_day'] < 1.0], f"  Blocked: Vol < Prev Day"))

