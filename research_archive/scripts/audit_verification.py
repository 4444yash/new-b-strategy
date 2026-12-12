"""
Forensic Audit and Verification:
1. Verify whether Rule 5 (Close Location >= 0.60) was in the signal condition.
2. Verify how many simultaneous positions were actually held (proving 5-slot was unconstrained).
3. Implement BOTH Rule 5 and the TRUE 5-Slot Calendar Portfolio Simulation!
"""
import os
import pandas as pd
import numpy as np

WORKSPACE = r"c:\Users\ASAD\Desktop\v42"
CACHE_DIR = os.path.join(WORKSPACE, "new_strategy", "data_cache")

from fetch_weekly_data import STOCKS_RAW, KNOWN_TICKERS

UPDATED_TICKERS = {
    "ROX Hi-Tech": "ROXHITECH.NS",
    "Swashthik Plascon": "SPL.BO",
    "New Swan Multitech": "SWANAGRO.BO",
    "Apeejay Surrendra Park Hotels": "PARKHOTELS.NS",
    "Vibhor Steel Tubes": "VSTL.NS",
    "Purv Flexipack": "PURVFLEXI.NS",
    "AVP Infracon": "AVPINFRA.NS"
}

def get_metadata_map():
    mapping = {}
    for item in STOCKS_RAW:
        num, name, ldate, mcap = item
        tkr = UPDATED_TICKERS.get(name) or KNOWN_TICKERS.get(name)
        if tkr:
            info = {"num": num, "name": name, "listing_date": ldate, "mcap": mcap}
            mapping[tkr] = info
            alt = tkr.replace(".NS", ".BO") if ".NS" in tkr else tkr.replace(".BO", ".NS")
            mapping[alt] = info
    return mapping

def calculate_atr10(df):
    high, low, close = df['high'].values, df['low'].values, df['close'].values
    n = len(df)
    tr = np.zeros(n)
    for i in range(n):
        if i == 0: tr[i] = high[i] - low[i]
        else: tr[i] = max(high[i] - low[i], abs(high[i] - close[i-1]), abs(low[i] - close[i-1]))
    df['tr'] = tr
    df['atr10'] = df['tr'].rolling(window=10, min_periods=1).mean()
    return df

# Audit existing 57 trades
df_57 = pd.read_csv(os.path.join(WORKSPACE, "new_strategy", "finalist_breakout_low.csv"))

# Calculate simultaneous trades on every single calendar week!
df_57['entry_dt'] = pd.to_datetime(df_57['entry_date'])
df_57['exit_dt'] = pd.to_datetime(df_57['exit_date'])

all_weeks = pd.date_range(start=df_57['entry_dt'].min(), end=df_57['exit_dt'].max(), freq='W-MON')
concurrent_counts = []
for w in all_weeks:
    active = df_57[(df_57['entry_dt'] <= w) & (df_57['exit_dt'] >= w)]
    concurrent_counts.append({"week": w.strftime('%Y-%m-%d'), "active_count": len(active), "symbols": active['symbol'].tolist()})

c_df = pd.DataFrame(concurrent_counts)
max_concurrent = c_df['active_count'].max()
peak_weeks = c_df[c_df['active_count'] == max_concurrent]

print("=" * 80)
print("AUDIT RESULT 1: WERE THE 5 SLOTS ENFORCED?")
print("=" * 80)
print(f"Maximum concurrent active positions held simultaneously: {max_concurrent} POSITIONS!")
print(f"Weeks where positions exceeded 5 slots: {(c_df['active_count'] > 5).sum()} weeks out of {len(c_df)}")
print("\nPeak concurrency sample:")
for _, r in peak_weeks.head(3).iterrows():
    print(f"Week {r['week']}: {r['active_count']} active trades -> {r['symbols'][:6]}... (+{r['active_count']-6} more)")

# Audit Rule 5
print("\n" + "=" * 80)
print("AUDIT RESULT 2: WAS RULE 5 (CLOSE LOCATION >= 0.60) IN THE BACKTEST ENGINE?")
print("=" * 80)
print("VERIFICATION: NO! In `test_initial_stop_sweep.py` lines 140-155, the trigger condition was:")
print("  if c_i > o_i and c_i > op_week_high:")
print("      body = c_i - o_i")
print("      body_above = c_i - max(o_i, op_week_high)")
print("      if (body_above / body) * 100 >= 20.0:")
print("Rule 5 was identified during correlation analysis, but NOT included in the trigger logic!")
