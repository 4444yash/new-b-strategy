import pandas as pd
import json
import os
import sys

sys.path.append('new_strategy')

WORKSPACE = r"c:\Users\ASAD\Desktop\v42"

print("=" * 80)
print("1. CHECKING FIRST-BREAKOUT FINALISTS")
print("=" * 80)
for label, fname in [
    ("Breakout Candle Low", "finalist_breakout_low.csv"),
    ("Opening-Week Low + 5%", "finalist_opw_plus5.csv"),
    ("Option B", "option_b_trades.csv"),
    ("First Breakout (Baseline)", "first_breakout_trades.csv")
]:
    p = os.path.join(WORKSPACE, "new_strategy", fname)
    if os.path.exists(p):
        df = pd.read_csv(p)
        open_trades = df[df['is_closed'] == False]
        print(f"{label:<30}: {len(open_trades)} active trades out of {len(df)} total")
        if len(open_trades) > 0:
            print(open_trades[['name', 'symbol', 'entry_date', 'entry_price', 'peak_price', 'peak_gain_pct', 'pnl_pct']])

print("\n" + "=" * 80)
print("2. CHECKING MULTI-BREAKOUT LEDGER (Are any stocks currently in a trade?)")
print("=" * 80)
from backtest_ipo_breakout import run_full_backtest
df_all = run_full_backtest(min_body_pct=20.0, entry_mode='next_open', first_only=False)
open_all = df_all[df_all['is_closed'] == False]
print(f"Total currently open trades across all 79 IPO stocks: {len(open_all)}")
if len(open_all) > 0:
    cols = ['name', 'symbol', 'entry_date', 'entry_price', 'exit_price', 'pnl_pct', 'peak_price', 'peak_gain_pct', 'hold_weeks']
    print(open_all[cols].to_string())

print("\n" + "=" * 80)
print("3. CHECKING ROOT ACTIVE_TRADES.JSON (Daily Scanner Active Trades)")
print("=" * 80)
root_at = os.path.join(WORKSPACE, "active_trades.json")
if os.path.exists(root_at):
    with open(root_at, "r", encoding="utf-8") as f:
        at_data = json.load(f)
    print(f"Active trades in root scanner: {len(at_data)}")
    for t in at_data:
        print(f"  {t.get('symbol')}: Entry={t.get('entry_price')}, Stop={t.get('current_stop')}, PnL={t.get('pnl_pct')}%")
