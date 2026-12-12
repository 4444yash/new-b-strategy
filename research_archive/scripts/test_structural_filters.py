import os
import pandas as pd
import numpy as np
import yfinance as yf

# Download Nifty Smallcap 250 (or Nifty 50) weekly data to test the Market Regime filter
nifty = yf.Ticker("^NSEI").history(start="2023-10-01", interval="1wk")
nifty = nifty.reset_index()
nifty['date_str'] = pd.to_datetime(nifty['Date']).dt.strftime('%Y-%m-%d')
nifty['nifty_sma20'] = nifty['Close'].rolling(window=20).mean()
nifty['nifty_trend'] = nifty['Close'] > nifty['nifty_sma20']
nifty_map = dict(zip(nifty['date_str'], nifty['nifty_trend']))

# Load the enriched trades from our previous script
from analyze_winners_vs_losers import edf

edf['entry_date_str'] = pd.to_datetime(edf['entry_date']).dt.strftime('%Y-%m-%d')

# Map Nifty regime to entry week
edf['nifty_bullish'] = edf['entry_date_str'].map(nifty_map).fillna(True)

# 1. Test Monday Gap: (entry_price - signal_close) / signal_close * 100
edf['monday_gap_pct'] = (edf['entry_price'] - edf['signal_close']) / edf['signal_close'] * 100.0

print("=" * 80)
print("1. MONDAY ENTRY GAP % VS PERFORMANCE")
print("=" * 80)
edf['gap_bucket'] = pd.cut(edf['monday_gap_pct'], bins=[-100, -2, 2, 5, 10, 100], labels=['Gap Down (<-2%)', 'Flat (-2% to +2%)', 'Small Gap (+2% to +5%)', 'Large Gap (+5% to +10%)', 'Extreme Chase (>+10%)'])
for b, g in edf.groupby('gap_bucket'):
    w = g[g['is_winner']]
    l = g[~g['is_winner']]
    wr = len(w) / len(g) * 100 if len(g) > 0 else 0
    sum_w = w['pnl_pct'].sum()
    sum_l = abs(l['pnl_pct'].sum())
    pf = sum_w / sum_l if sum_l > 0 else 99
    print(f"Gap: {str(b):<24} | N: {len(g):2d} | Win Rate: {wr:5.1f}% ({len(w)}W/{len(l)}L) | Avg PnL: {g['pnl_pct'].mean():+6.1f}% | PF: {pf:5.2f}")

print("\n" + "=" * 80)
print("2. MARKET REGIME FILTER: NIFTY ABOVE 20-WEEK SMA AT ENTRY")
print("=" * 80)
for r, g in edf.groupby('nifty_bullish'):
    w = g[g['is_winner']]
    l = g[~g['is_winner']]
    wr = len(w) / len(g) * 100 if len(g) > 0 else 0
    sum_w = w['pnl_pct'].sum()
    sum_l = abs(l['pnl_pct'].sum())
    pf = sum_w / sum_l if sum_l > 0 else 99
    label = "Nifty Bullish (Above 20-wk SMA)" if r else "Nifty Bearish/Correction (Below 20-wk SMA)"
    print(f"{label:<42} | N: {len(g):2d} | Win Rate: {wr:5.1f}% ({len(w)}W/{len(l)}L) | Avg PnL: {g['pnl_pct'].mean():+6.1f}% | PF: {pf:5.2f}")

print("\n" + "=" * 80)
print("3. ANCHOR LOCK-IN WINDOW FILTER (WEEKS 6 TO 12 AVOIDANCE)")
print("=" * 80)
edf['is_lockin_window'] = edf['base_weeks'].between(6, 12)
for r, g in edf.groupby('is_lockin_window'):
    w = g[g['is_winner']]
    l = g[~g['is_winner']]
    wr = len(w) / len(g) * 100 if len(g) > 0 else 0
    sum_w = w['pnl_pct'].sum()
    sum_l = abs(l['pnl_pct'].sum())
    pf = sum_w / sum_l if sum_l > 0 else 99
    label = "Lock-in Window (Weeks 6-12)" if r else "Outside Lock-in Window (<6 wks or >12 wks)"
    print(f"{label:<42} | N: {len(g):2d} | Win Rate: {wr:5.1f}% ({len(w)}W/{len(l)}L) | Avg PnL: {g['pnl_pct'].mean():+6.1f}% | PF: {pf:5.2f}")
