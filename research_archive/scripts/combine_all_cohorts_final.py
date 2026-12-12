import pandas as pd
import numpy as np

# Load the original 89 trades under the locked strategy
from test_hybrid_st_and_low import trades_dict
df_prev = trades_dict['max_st_low10'].copy()

# Load OOS 3 trades
df_oos3 = pd.read_csv("new_strategy/oos3_trade_breakdown.csv")
df_oos3['dataset'] = 'OOS 3 (Late 2025)'

# Combine
common_cols = ['symbol', 'name', 'dataset', 'entry_date', 'entry_price', 'peak_gain_pct', 'exit_date', 'exit_price', 'exit_reason', 'hold_days', 'pnl_pct', 'is_winner']

# Ensure name exists in df_prev
mb_master = pd.read_csv("new_strategy/master_mainboard_ipo_trades.csv")
name_map = dict(zip(mb_master['symbol'], mb_master['name']))
df_prev['name'] = df_prev['symbol'].map(name_map).fillna(df_prev['symbol'])
df_prev['is_winner'] = df_prev['pnl_pct'] > 0

combined = pd.concat([df_prev[common_cols], df_oos3[common_cols]], ignore_index=True)
combined['entry_date_dt'] = pd.to_datetime(combined['entry_date'])
combined = combined.sort_values('entry_date_dt').reset_index(drop=True)
combined.drop(columns=['entry_date_dt'], inplace=True)

# Save master 124 trade ledger
combined.to_csv("new_strategy/master_all_124_ipo_trades.csv", index=False)

def get_stats(df, label):
    n = len(df)
    w = df[df['is_winner']]
    l = df[~df['is_winner']]
    wr = len(w) / n * 100.0 if n > 0 else 0
    aw = w['pnl_pct'].mean() if len(w) > 0 else 0
    al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
    payoff = aw / al if al > 0 else np.nan
    sum_w = w['pnl_pct'].sum()
    sum_l = abs(l['pnl_pct'].sum())
    pf = sum_w / sum_l if sum_l > 0 else np.nan
    net = df['pnl_pct'].sum()
    days = df['hold_days'].mean()
    return {
        'Cohort': label,
        'N': n,
        'WinRate': f"{wr:.1f}%",
        'AvgWin': f"+{aw:.1f}%",
        'AvgLoss': f"-{al:.1f}%",
        'Payoff': f"{payoff:.2f}x",
        'PF': f"{pf:.2f}",
        'NetPnL': f"{net:+.1f}%",
        'AvgHold': f"{days:.1f}d"
    }

cohorts = [
    ("IS Dev (2021-2023)", combined[combined['dataset'] == 'IS (Dev)']),
    ("OOS 1 (2024 H1)", combined[combined['dataset'] == 'OOS 1']),
    ("OOS 2 (2024 H2-2025 H1)", combined[combined['dataset'] == 'OOS 2 (New)']),
    ("OOS 3 (2025 H2)", combined[combined['dataset'] == 'OOS 3 (Late 2025)']),
    ("COMBINED (ALL 124 TRADES)", combined)
]

summary_rows = [get_stats(sub, name) for name, sub in cohorts]
res_df = pd.DataFrame(summary_rows)

print("=" * 115)
print("COMPREHENSIVE STRATEGY AUDIT ACROSS ALL 4 COHORTS (124 MAINBOARD TRADES)")
print("Strategy: Opening Week Friday Close Breakout + max(ST 3.0, 10-Day Low) Exit + 15% Hard SL")
print("=" * 115)
print(res_df.to_string(index=False))
print("=" * 115)
