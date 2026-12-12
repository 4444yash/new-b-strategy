import pandas as pd
import numpy as np
import sys
sys.path.append('new_strategy')
from test_7pct_hardcap_exit_suite import suite_results, evaluate_df, cohort_order

# 1. Get 160 trades for ST (10, 2.0) + 7% SL
st2_160 = suite_results['11. 7% SL + Daily Supertrend (10, 2.0)'].copy()

# 2. Load OOS 5 trades
oos5_df = pd.read_csv('new_strategy/oos5_trade_breakdown.csv')
oos5_df['cohort'] = '6. OOS 5 (2026 Mid-Late)'

# Combine
all_df = pd.concat([st2_160, oos5_df], ignore_index=True)
all_df.to_csv('new_strategy/master_all_188_ipo_trades.csv', index=False)

all_cohorts = cohort_order + ['6. OOS 5 (2026 Mid-Late)']

print("=" * 125)
print("ALL 6 COHORTS SCORECARD: SUPERTREND (10, 2.0) + 7% HARD STOP LOSS (188 TOTAL TRADES)")
print("=" * 125)
print(f"{'Cohort':<28} | {'N':<3} | {'WR':<6} | {'AvgWin':<7} | {'AvgLoss':<7} | {'Payoff':<6} | {'PF':<5} | {'Net PnL':<8} | {'AvgHold'}")
print("-" * 125)

for c in all_cohorts:
    cdf = all_df[all_df['cohort'] == c]
    n, wr, aw, al, payoff, pf, net, hold = evaluate_df(cdf)
    print(f"{c:<28} | {n:3d} | {wr:5.1f}% | {aw:+6.1f}% | -{al:5.1f}% | {payoff:5.2f}x | {pf:5.2f} | {net:+7.1f}% | {hold:4.1f}d")

print("=" * 125)
n, wr, aw, al, payoff, pf, net, hold = evaluate_df(all_df)
print(f"{'MASTER COMBINED (ALL 188)':<28} | {n:3d} | {wr:5.1f}% | {aw:+6.1f}% | -{al:5.1f}% | {payoff:5.2f}x | {pf:5.2f} | {net:+7.1f}% | {hold:4.1f}d")
print("=" * 125)

# Also compare 5 EMA vs ST 2.0 vs 5-Day Low across all 6 cohorts!
ema5_160 = suite_results['2. 7% SL + Daily 5 EMA Close Trail'].copy()
# OOS 5 for 5 EMA
from run_oos5_evaluation import model_results
ema5_oos5 = model_results["Daily 5 EMA Close + 7% SL"]['df'].copy()
ema5_oos5['cohort'] = '6. OOS 5 (2026 Mid-Late)'
all_ema5 = pd.concat([ema5_160, ema5_oos5], ignore_index=True)

low5_160 = suite_results['7. 7% SL + Trailing 5-Day Lowest Low'].copy()
low5_oos5 = model_results["Trailing 5-Day Low + 7% SL"]['df'].copy()
low5_oos5['cohort'] = '6. OOS 5 (2026 Mid-Late)'
all_low5 = pd.concat([low5_160, low5_oos5], ignore_index=True)

print("\n" + "=" * 125)
print("CROSS-MODEL COMPARISON ACROSS ALL 188 TRADES (6 COHORTS):")
print("=" * 125)
print(f"{'Model Configuration':<36} | {'N':<3} | {'WR':<6} | {'AvgWin':<7} | {'AvgLoss':<7} | {'Payoff':<6} | {'PF':<5} | {'Net PnL':<8} | {'AvgHold'}")
print("-" * 125)
for name, mdf in [
    ("Supertrend (10, 2.0) + 7% SL", all_df),
    ("Daily 5 EMA Close + 7% SL", all_ema5),
    ("Trailing 5-Day Lowest Low + 7% SL", all_low5)
]:
    n, wr, aw, al, payoff, pf, net, hold = evaluate_df(mdf)
    print(f"{name:<36} | {n:3d} | {wr:5.1f}% | {aw:+6.1f}% | -{al:5.1f}% | {payoff:5.2f}x | {pf:5.2f} | {net:+7.1f}% | {hold:4.1f}d")
print("=" * 125)

