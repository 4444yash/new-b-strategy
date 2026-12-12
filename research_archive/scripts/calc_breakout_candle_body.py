import os
import pandas as pd
import numpy as np

# Load our full audit of 118 trades with candle data
df = pd.read_csv("new_strategy/all_118_breakout_candles_tr.csv")

# Compute the body metrics
# 1. Body Absolute = abs(Close - Open)
# 2. Body Gain % = (Close - Open) / Open * 100
# 3. Body % of Range = abs(Close - Open) / (High - Low) * 100 (Candle Body Ratio / Fullness)
# 4. Upper Wick % of Range = (High - max(Open, Close)) / (High - Low) * 100
# 5. Lower Wick % of Range = (min(Open, Close) - Low) / (High - Low) * 100

df['body_abs'] = (df['close'] - df['open']).abs().round(2)
df['body_gain_pct'] = ((df['close'] - df['open']) / df['open'] * 100.0).round(2)
df['body_of_range_pct'] = np.where(df['hl_range'] > 0, (df['body_abs'] / df['hl_range'] * 100.0).round(2), 0.0)
df['upper_wick_pct'] = np.where(df['hl_range'] > 0, ((df['high'] - df[['open', 'close']].max(axis=1)) / df['hl_range'] * 100.0).round(2), 0.0)
df['lower_wick_pct'] = np.where(df['hl_range'] > 0, ((df[['open', 'close']].min(axis=1) - df['low']) / df['hl_range'] * 100.0).round(2), 0.0)

# Save to updated CSV
df.to_csv("new_strategy/all_118_breakout_candles_body.csv", index=False)

print("=" * 80)
print("BREAKOUT CANDLE BODY METRICS SUMMARY (ALL 118 TRADES)")
print("=" * 80)
print(f"Total Trades: {len(df)}")
print(f"Overall Average Body Gain %       : {df['body_gain_pct'].mean():.2f}% (Median: {df['body_gain_pct'].median():.2f}%)")
print(f"Overall Average Body % of Range   : {df['body_of_range_pct'].mean():.2f}% (Median: {df['body_of_range_pct'].median():.2f}%)")
print(f"Overall Average Upper Wick %      : {df['upper_wick_pct'].mean():.2f}%")
print(f"Overall Average Lower Wick %      : {df['lower_wick_pct'].mean():.2f}%")

winners = df[df['outcome'] == 'WIN']
losers = df[df['outcome'] == 'LOSS']

print("\n--- WINNERS (N = 40) ---")
print(f"Average Body Gain %     : {winners['body_gain_pct'].mean():.2f}% (Median: {winners['body_gain_pct'].median():.2f}%)")
print(f"Average Body % of Range : {winners['body_of_range_pct'].mean():.2f}% (Median: {winners['body_of_range_pct'].median():.2f}%)")
print(f"Average Upper Wick %    : {winners['upper_wick_pct'].mean():.2f}%")
print(f"Average Lower Wick %    : {winners['lower_wick_pct'].mean():.2f}%")

print("\n--- LOSERS (N = 78) ---")
print(f"Average Body Gain %     : {losers['body_gain_pct'].mean():.2f}% (Median: {losers['body_gain_pct'].median():.2f}%)")
print(f"Average Body % of Range : {losers['body_of_range_pct'].mean():.2f}% (Median: {losers['body_of_range_pct'].median():.2f}%)")
print(f"Average Upper Wick %    : {losers['upper_wick_pct'].mean():.2f}%")
print(f"Average Lower Wick %    : {losers['lower_wick_pct'].mean():.2f}%")

print("\n" + "=" * 80)
print("PERFORMANCE BY BODY % OF RANGE (CANDLE FULLNESS / CONVICTION)")
print("=" * 80)

bins_ratio = [0, 40, 60, 80, 100.1]
labels_ratio = ["Low Body (< 40% - Long Wicks)", "Moderate Body (40% - 60%)", "Strong Body (60% - 80%)", "Dominant Marubozu (> 80%)"]
df['ratio_tier'] = pd.cut(df['body_of_range_pct'], bins=bins_ratio, labels=labels_ratio, right=False)

for name, group in df.groupby('ratio_tier', observed=False):
    n = len(group)
    if n == 0:
        continue
    w = len(group[group['outcome'] == 'WIN'])
    l = len(group[group['outcome'] == 'LOSS'])
    wr = (w / n) * 100.0
    net_pnl = group['pnl_pct'].sum()
    avg_pnl = group['pnl_pct'].mean()
    print(f"{name:<35}: {n:>2} trades | WR: {wr:>5.1f}% ({w:>2}W / {l:>2}L) | Net PnL: {net_pnl:>+8.1f}% | Avg: {avg_pnl:>+6.2f}%")

print("\n" + "=" * 80)
print("PERFORMANCE BY BODY GAIN % (NET MOVE FROM OPEN TO CLOSE)")
print("=" * 80)

bins_gain = [-100, 5, 10, 20, 1000]
labels_gain = ["Sub-5% Body Gain", "5% to 10% Body Gain", "10% to 20% Body Gain", "20%+ Mega Body Gain"]
df['gain_tier'] = pd.cut(df['body_gain_pct'], bins=bins_gain, labels=labels_gain, right=False)

for name, group in df.groupby('gain_tier', observed=False):
    n = len(group)
    if n == 0:
        continue
    w = len(group[group['outcome'] == 'WIN'])
    l = len(group[group['outcome'] == 'LOSS'])
    wr = (w / n) * 100.0
    net_pnl = group['pnl_pct'].sum()
    avg_pnl = group['pnl_pct'].mean()
    print(f"{name:<35}: {n:>2} trades | WR: {wr:>5.1f}% ({w:>2}W / {l:>2}L) | Net PnL: {net_pnl:>+8.1f}% | Avg: {avg_pnl:>+6.2f}%")
