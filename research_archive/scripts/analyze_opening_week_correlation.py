"""
Correlation Analysis: Opening Week Characteristics vs Trade Outcome.
Analyzes whether listing week features predict winner vs loser breakouts.
"""
import os
import pandas as pd
import numpy as np

WORKSPACE = r"c:\Users\ASAD\Desktop\v42"
CACHE_DIR = os.path.join(WORKSPACE, "new_strategy", "data_cache")

# Load the 57 trades
df_trades = pd.read_csv(os.path.join(WORKSPACE, "new_strategy", "finalist_breakout_low.csv"))

features = []

for idx, row in df_trades.iterrows():
    tkr = row['symbol']
    fpath = os.path.join(CACHE_DIR, f"{tkr}.csv")
    if not os.path.exists(fpath):
        continue
    df = pd.read_csv(fpath).dropna(subset=['open', 'high', 'low', 'close'])
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date').reset_index(drop=True)
    
    # Align listing date if available
    ldate_str = row.get("listing_date")
    if pd.notna(ldate_str):
        try:
            ld = pd.to_datetime(ldate_str, format="%d %b %Y") - pd.Timedelta(days=6)
            df_f = df[df['date'] >= ld].reset_index(drop=True)
            if len(df_f) >= 2: df = df_f
        except Exception:
            pass
            
    # Bar 0 is Opening Week
    b0 = df.iloc[0]
    o0, h0, l0, c0, v0 = float(b0['open']), float(b0['high']), float(b0['low']), float(b0['close']), float(b0['volume'])
    
    # Opening week features
    op_return_pct = (c0 - o0) / o0 * 100.0 if o0 > 0 else 0.0
    op_is_bullish = 1 if c0 > o0 else 0
    op_range_pct = (h0 - l0) / l0 * 100.0 if l0 > 0 else 0.0
    op_close_loc = (c0 - l0) / (h0 - l0) if (h0 - l0) > 0 else 0.5  # 0 to 1 (near high vs near low)
    op_upper_wick_pct = (h0 - max(o0, c0)) / (h0 - l0) if (h0 - l0) > 0 else 0.0
    op_lower_wick_pct = (min(o0, c0) - l0) / (h0 - l0) if (h0 - l0) > 0 else 0.0
    op_body_pct = abs(c0 - o0) / (h0 - l0) if (h0 - l0) > 0 else 0.0
    
    # Breakout timing: weeks between listing and entry
    entry_d = pd.to_datetime(row['entry_date']).tz_localize(None) if pd.to_datetime(row['entry_date']).tzinfo else pd.to_datetime(row['entry_date'])
    listing_d = pd.to_datetime(df['date'].iloc[0]).tz_localize(None) if pd.to_datetime(df['date'].iloc[0]).tzinfo else pd.to_datetime(df['date'].iloc[0])
    weeks_to_breakout = (entry_d - listing_d).days // 7
    
    features.append({
        "symbol": tkr,
        "name": row['name'],
        "pnl_pct": row['pnl_pct'],
        "peak_gain_pct": row['peak_gain_pct'],
        "is_win": 1 if row['pnl_pct'] > 0 else 0,
        "mcap": row['mcap'],
        "op_return_pct": op_return_pct,
        "op_is_bullish": op_is_bullish,
        "op_range_pct": op_range_pct,
        "op_close_loc": op_close_loc,
        "op_upper_wick_pct": op_upper_wick_pct,
        "op_lower_wick_pct": op_lower_wick_pct,
        "op_body_pct": op_body_pct,
        "weeks_to_breakout": weeks_to_breakout,
        "entry_price": row['entry_price'],
        "op_week_high": h0,
        "breakout_expansion": (row['entry_price'] - h0) / h0 * 100.0  # gap beyond opening high
    })

fdf = pd.DataFrame(features)
fdf.to_csv(os.path.join(WORKSPACE, "new_strategy", "opening_week_correlation_data.csv"), index=False)

print("=" * 95)
print("OPENING WEEK CORRELATION & COHORT ANALYSIS (57 Trades)")
print("=" * 95)

# 1. Pearson and Spearman correlations with PnL% and Win/Loss
corr_cols = [
    ("op_return_pct", "Opening Week Return %"),
    ("op_is_bullish", "Opening Week is Green (1/0)"),
    ("op_range_pct", "Opening Week Range % (Volatility)"),
    ("op_close_loc", "Opening Week Close Location (0=Low, 1=High)"),
    ("op_upper_wick_pct", "Opening Week Upper Wick % (Selling Pressure)"),
    ("op_lower_wick_pct", "Opening Week Lower Wick % (Buying Tail)"),
    ("op_body_pct", "Opening Week Body % of Range"),
    ("weeks_to_breakout", "Base Duration (Weeks to Breakout)"),
    ("breakout_expansion", "Breakout Gap % above Op High"),
    ("mcap", "IPO Market Cap (Cr)")
]

print(f"{'Feature':<45} | {'Corr w/ PnL%':>12} | {'Corr w/ Win':>12} | {'Avg (Wins)':>11} | {'Avg (Losses)':>12}")
print("-" * 105)

wins = fdf[fdf['is_win'] == 1]
losses = fdf[fdf['is_win'] == 0]

for col, desc in corr_cols:
    corr_pnl = fdf[col].corr(fdf['pnl_pct'])
    corr_win = fdf[col].corr(fdf['is_win'])
    avg_w = wins[col].mean()
    avg_l = losses[col].mean()
    print(f"{desc:<45} | {corr_pnl:>+12.3f} | {corr_win:>+12.3f} | {avg_w:>11.2f} | {avg_l:>12.2f}")

print("\n" + "=" * 95)
print("COHORT BREAKDOWNS: WHERE THE BIG PATTERNS EMERGE")
print("=" * 95)

# Cohort 1: Green Listing Week vs Red Listing Week
print("\n--- 1. Bullish vs Bearish Opening Week ---")
for val, label in [(1, "Green Opening Week (Close > Open)"), (0, "Red Opening Week (Close < Open)")]:
    sub = fdf[fdf['op_is_bullish'] == val]
    w = sub[sub['is_win'] == 1]
    l = sub[sub['is_win'] == 0]
    wr = len(w) / len(sub) * 100 if len(sub) > 0 else 0
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 and l['pnl_pct'].sum() != 0 else 99
    print(f"{label:<40}: N={len(sub):>2} | Win%={wr:>5.1f}% | AvgWin={w['pnl_pct'].mean():>+6.1f}% | AvgLoss={l['pnl_pct'].mean():>-5.1f}% | PF={pf:>5.2f} | Exp={((wr/100*w['pnl_pct'].mean()) - ((1-wr/100)*abs(l['pnl_pct'].mean()))):>+6.2f}%")

# Cohort 2: Close Location in Opening Week (Finished in top 50% of bar vs bottom 50%)
print("\n--- 2. Close Location in Opening Week (Finish near High vs Low) ---")
for cond, label in [(fdf['op_close_loc'] >= 0.60, "Strong Finish (Closed in Top 40% of bar)"),
                    (fdf['op_close_loc'] < 0.60,  "Weak Finish (Closed in Lower 60% of bar)")]:
    sub = fdf[cond]
    w = sub[sub['is_win'] == 1]
    l = sub[sub['is_win'] == 0]
    wr = len(w) / len(sub) * 100 if len(sub) > 0 else 0
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 and l['pnl_pct'].sum() != 0 else 99
    exp = ((wr/100*w['pnl_pct'].mean()) - ((1-wr/100)*abs(l['pnl_pct'].mean()))) if len(w)>0 and len(l)>0 else 0
    print(f"{label:<42}: N={len(sub):>2} | Win%={wr:>5.1f}% | AvgWin={w['pnl_pct'].mean():>+6.1f}% | AvgLoss={l['pnl_pct'].mean():>-5.1f}% | PF={pf:>5.2f} | Exp={exp:>+6.2f}%")

# Cohort 3: Base Duration (Weeks to Breakout)
print("\n--- 3. Base Duration (Time to Breakout) ---")
bins = [
    (fdf['weeks_to_breakout'] <= 4, "Fast Breakout (Within 1-4 Weeks)"),
    ((fdf['weeks_to_breakout'] > 4) & (fdf['weeks_to_breakout'] <= 16), "Medium Base (5 to 16 Weeks)"),
    (fdf['weeks_to_breakout'] > 16, "Long Base (Over 16 Weeks / 4+ Months)")
]
for cond, label in bins:
    sub = fdf[cond]
    w = sub[sub['is_win'] == 1]
    l = sub[sub['is_win'] == 0]
    wr = len(w) / len(sub) * 100 if len(sub) > 0 else 0
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 and l['pnl_pct'].sum() != 0 else 99
    exp = ((wr/100*w['pnl_pct'].mean()) - ((1-wr/100)*abs(l['pnl_pct'].mean()))) if len(w)>0 and len(l)>0 else 0
    print(f"{label:<42}: N={len(sub):>2} | Win%={wr:>5.1f}% | AvgWin={w['pnl_pct'].mean():>+6.1f}% | AvgLoss={l['pnl_pct'].mean():>-5.1f}% | PF={pf:>5.2f} | Exp={exp:>+6.2f}%")

# Cohort 4: Opening Week Range (Tight consolidation vs Wild swing)
print("\n--- 4. Opening Week Range % (Listing Volatility) ---")
for cond, label in [(fdf['op_range_pct'] <= 35.0, "Controlled Listing Range (<= 35%)"),
                    (fdf['op_range_pct'] > 35.0,  "Wild Listing Range (> 35%)")]:
    sub = fdf[cond]
    w = sub[sub['is_win'] == 1]
    l = sub[sub['is_win'] == 0]
    wr = len(w) / len(sub) * 100 if len(sub) > 0 else 0
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 and l['pnl_pct'].sum() != 0 else 99
    exp = ((wr/100*w['pnl_pct'].mean()) - ((1-wr/100)*abs(l['pnl_pct'].mean()))) if len(w)>0 and len(l)>0 else 0
    print(f"{label:<42}: N={len(sub):>2} | Win%={wr:>5.1f}% | AvgWin={w['pnl_pct'].mean():>+6.1f}% | AvgLoss={l['pnl_pct'].mean():>-5.1f}% | PF={pf:>5.2f} | Exp={exp:>+6.2f}%")
