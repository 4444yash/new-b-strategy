import os
import pandas as pd
import numpy as np

# Load in-sample 5-slot trades
is_trades_file = "new_strategy/true_5slot_trades.csv"
oos_trades_file = "new_strategy/oos_trades.csv"
oos_5slot_file = "new_strategy/oos_5slot_trades.csv"
oos_10slot_file = "new_strategy/oos_10slot_trades.csv"

is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv(oos_trades_file)
oos_5df = pd.read_csv(oos_5slot_file)
oos_10df = pd.read_csv(oos_10slot_file)

print("=" * 90)
print(f"{'METRIC':<35} | {'IN-SAMPLE (79 Stocks)':<22} | {'OUT-OF-SAMPLE (84 Stocks)':<22}")
print("=" * 90)

def get_stats(df):
    n = len(df)
    wins = df[df['pnl_pct'] > 0]
    losses = df[df['pnl_pct'] <= 0]
    wr = len(wins) / n * 100.0 if n > 0 else 0
    avg_w = wins['pnl_pct'].mean() if len(wins) > 0 else 0
    avg_l = abs(losses['pnl_pct'].mean()) if len(losses) > 0 else 0
    payoff = avg_w / avg_l if avg_l > 0 else 0
    pf = wins['pnl_pct'].sum() / abs(losses['pnl_pct'].sum()) if len(losses) > 0 else 0
    exp = (wr/100.0 * avg_w) - ((1.0 - wr/100.0) * avg_l)
    peak = df['peak_gain_pct'].mean() if 'peak_gain_pct' in df.columns else 0
    return n, len(wins), len(losses), wr, avg_w, avg_l, payoff, pf, exp, peak

is_n, is_w, is_l, is_wr, is_aw, is_al, is_po, is_pf, is_exp, is_pk = get_stats(is_df)
oos_n, oos_w, oos_l, oos_wr, oos_aw, oos_al, oos_po, oos_pf, oos_exp, oos_pk = get_stats(oos_df)

print(f"{'Candidate Breakout Signals':<35} | {is_n:<22} | {oos_n:<22}")
print(f"{'Win Rate (Unconstrained)':<35} | {is_wr:6.2f}% ({is_w}W / {is_l}L)     | {oos_wr:6.2f}% ({oos_w}W / {oos_l}L)")
print(f"{'Average Win':<35} | +{is_aw:6.2f}%               | +{oos_aw:6.2f}%")
print(f"{'Average Loss':<35} | -{is_al:6.2f}%               | -{oos_al:6.2f}%")
print(f"{'Payoff Ratio (Win/Loss)':<35} | 1:{is_po:4.2f}                 | 1:{oos_po:4.2f}")
print(f"{'Profit Factor (Unconstrained)':<35} | {is_pf:6.2f}                 | {oos_pf:6.2f}")
print(f"{'Trade Expectancy':<35} | +{is_exp:6.2f}%               | +{oos_exp:6.2f}%")
print(f"{'Average Peak Run-Up (MFE)':<35} | +{is_pk:6.2f}%              | +{oos_pk:6.2f}%")
print("-" * 90)

# 5-Slot Portfolio Metrics
# In-Sample 5-slot results from earlier audit:
# Executed: 13, Skipped: 44, WR: 46.2%, Avg Win: +101.9%, Avg Loss: -13.0%, PF: 7.87, Compounded: +141.5%, Max DD: -7.8%
print(f"{'5-Slot Executed Trades':<35} | {'13':<22} | {len(oos_5df):<22}")
print(f"{'5-Slot Skipped (Capacity Locked)':<35} | {'44':<22} | {'49':<22}")

s5_n, s5_w, s5_l, s5_wr, s5_aw, s5_al, s5_po, s5_pf, s5_exp, _ = get_stats(oos_5df)
print(f"{'5-Slot Win Rate':<35} | {'46.15% (6W / 7L)':<22} | {s5_wr:6.2f}% ({s5_w}W / {s5_l}L)")
print(f"{'5-Slot Average Win':<35} | {'+101.93%':<22} | +{s5_aw:6.2f}%")
print(f"{'5-Slot Average Loss':<35} | {'-13.01%':<22} | -{s5_al:6.2f}%")
print(f"{'5-Slot Profit Factor':<35} | {'7.87':<22} | {s5_pf:6.2f}")
print(f"{'5-Slot Compounded Return (10L)':<35} | {'+141.50%':<22} | {'+44.17%':<22}")
print(f"{'5-Slot Portfolio Max Drawdown':<35} | {'-7.80%':<22} | {'-11.95%':<22}")
print("-" * 90)

# 10-Slot Portfolio Metrics
s10_n, s10_w, s10_losses, s10_wr, s10_aw, s10_al, s10_po, s10_pf, s10_exp, _ = get_stats(oos_10df)
print(f"{'10-Slot Executed Trades':<35} | {'N/A':<22} | {len(oos_10df):<22}")
print(f"{'10-Slot Win Rate':<35} | {'N/A':<22} | {s10_wr:6.2f}% ({s10_w}W / {s10_losses}L)")
print(f"{'10-Slot Average Win':<35} | {'N/A':<22} | +{s10_aw:6.2f}%")
print(f"{'10-Slot Average Loss':<35} | {'N/A':<22} | -{s10_al:6.2f}%")
print(f"{'10-Slot Profit Factor':<35} | {'N/A':<22} | {s10_pf:6.2f}")
print(f"{'10-Slot Compounded Return (10L)':<35} | {'N/A':<22} | {'+34.52%':<22}")
print(f"{'10-Slot Portfolio Max Drawdown':<35} | {'N/A':<22} | {'-12.74%':<22}")
print("=" * 90)
