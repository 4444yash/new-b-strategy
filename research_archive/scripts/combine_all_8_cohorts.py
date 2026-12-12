import pandas as pd
import numpy as np

# Load 207 master
m207 = pd.read_csv('new_strategy/master_all_207_ipo_trades.csv')

# Load 2021 trades
c2021 = pd.read_csv('new_strategy/cohort2021_trade_breakdown.csv')
c2021['cohort'] = '0.5. IPO Frenzy (2021-2022)'

all_8 = pd.concat([m207, c2021], ignore_index=True)
all_8['entry_dt'] = pd.to_datetime(all_8['entry_date'])
all_8['exit_dt'] = pd.to_datetime(all_8['exit_date'])
all_8 = all_8.sort_values('entry_dt').reset_index(drop=True)
all_8.to_csv('new_strategy/master_all_260_ipo_trades.csv', index=False)

cohort_list = [
    '0. Bear Market (2018-2019)',
    '0.5. IPO Frenzy (2021-2022)',
    '1. IS Dev (2021-2023)',
    '2. OOS 1 (2024 H1)',
    '3. OOS 2 (2024 H2-2025 H1)',
    '4. OOS 3 (2025 H2-2026)',
    '5. OOS 4 (Late 2025-2026)',
    '6. OOS 5 (2026 Mid-Late)'
]

def eval_df(df):
    n = len(df)
    w = df[df['pnl_pct'] > 0]
    l = df[df['pnl_pct'] <= 0]
    wr = len(w) / n * 100.0 if n > 0 else 0
    aw = w['pnl_pct'].mean() if len(w) > 0 else 0
    al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
    payoff = aw / al if al > 0 else np.nan
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 and abs(l['pnl_pct'].sum()) > 0 else np.nan
    net = df['pnl_pct'].sum()
    hold = df['hold_days'].mean()
    return n, wr, aw, al, payoff, pf, net, hold

print("=" * 125)
print("COMPREHENSIVE 8-COHORT SCORECARD: SUPERTREND (10, 2.0) + 7% HARD STOP (260 TOTAL TRADES)")
print("=" * 125)
print(f"{'Cohort / Market Regime':<32} | {'N':<3} | {'WR':<6} | {'AvgWin':<7} | {'AvgLoss':<7} | {'Payoff':<6} | {'PF':<5} | {'Net PnL':<8} | {'AvgHold'}")
print("-" * 125)

for c in cohort_list:
    cdf = all_8[all_8['cohort'] == c]
    n, wr, aw, al, payoff, pf, net, hold = eval_df(cdf)
    print(f"{c:<32} | {n:3d} | {wr:5.1f}% | {aw:+6.1f}% | -{al:5.1f}% | {payoff:5.2f}x | {pf:5.2f} | {net:+7.1f}% | {hold:4.1f}d")

print("=" * 125)
n, wr, aw, al, payoff, pf, net, hold = eval_df(all_8)
print(f"{'MASTER COMBINED (260 TRADES)':<32} | {n:3d} | {wr:5.1f}% | {aw:+6.1f}% | -{al:5.1f}% | {payoff:5.2f}x | {pf:5.2f} | {net:+7.1f}% | {hold:4.1f}d")
print("=" * 125)

