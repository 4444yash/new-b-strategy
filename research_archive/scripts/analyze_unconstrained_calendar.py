import os
import pandas as pd
import numpy as np

oos_df = pd.read_csv("new_strategy/oos_trades.csv")
oos_df['entry_dt'] = pd.to_datetime(oos_df['entry_date'])
oos_df['exit_dt'] = pd.to_datetime(oos_df['exit_date'])

# 1. Arithmetic / Fixed-Capital Approach:
# Suppose an investor assigns Rs. 1,00,000 to every trade without limits (61 trades = Rs. 61,00,000 total capital deployed).
trade_allocation = 100000.0
total_pnl = 0.0
for _, r in oos_df.iterrows():
    pnl_rupees = trade_allocation * (r['pnl_pct'] / 100.0)
    total_pnl += pnl_rupees

print("=" * 80)
print("UNCONSTRAINED PORTFOLIO: ARITHMETIC / FIXED-CAPITAL PERSPECTIVE")
print("=" * 80)
print(f"Total Trades Taken        : {len(oos_df)}")
print(f"Fixed Allocation Per Trade: Rs. {trade_allocation:,.2f}")
print(f"Total Gross Gains Earned  : Rs. {trade_allocation * (oos_df[oos_df['pnl_pct'] > 0]['pnl_pct'].sum() / 100.0):,.2f}")
print(f"Total Gross Losses Paid   : Rs. {trade_allocation * (abs(oos_df[oos_df['pnl_pct'] <= 0]['pnl_pct'].sum()) / 100.0):,.2f}")
print(f"Net Profit Earned         : Rs. {total_pnl:,.2f}")
print(f"Net Return on Capital     : +{total_pnl / (len(oos_df) * trade_allocation) * 100:.2f}% (Average +{oos_df['pnl_pct'].mean():.2f}% per trade)")

# 2. Real Weekly Calendar Mark-To-Market Curve (No Slot Limits)
min_date = oos_df['entry_dt'].min()
max_date = oos_df['exit_dt'].max()
all_weeks = pd.date_range(start=min_date, end=max_date, freq='W-MON')

# For each week, calculate how many trades were open, and the cumulative realized PnL
weekly_summary = []
for w in all_weeks:
    # Open trades during week w
    open_trades = oos_df[(oos_df['entry_dt'] <= w) & (oos_df['exit_dt'] > w)]
    closed_trades = oos_df[oos_df['exit_dt'] <= w]
    realized_pnl = sum(trade_allocation * (r['pnl_pct'] / 100.0) for _, r in closed_trades.iterrows())
    weekly_summary.append({
        "week": w.strftime('%Y-%m-%d'),
        "open_count": len(open_trades),
        "closed_count": len(closed_trades),
        "cumulative_realized_pnl": realized_pnl
    })

wdf = pd.DataFrame(weekly_summary)
print("\n" + "=" * 80)
print("WEEKLY CONCURRENCY & CUMULATIVE REALIZED PnL OVER TIME:")
print("=" * 80)
# Sample every 8 weeks
sample_wdf = wdf.iloc[::8].copy()
if wdf.iloc[-1]['week'] != sample_wdf.iloc[-1]['week']:
    sample_wdf = pd.concat([sample_wdf, wdf.iloc[[-1]]])
print(sample_wdf.to_string(index=False))
