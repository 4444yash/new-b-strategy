import os
import json
import yfinance as yf
import pandas as pd

WORKSPACE = r"c:\Users\ASAD\Desktop\v42"
OOS_CACHE_DIR = os.path.join(WORKSPACE, "new_strategy", "oos_data_cache")

manifest_path = os.path.join(WORKSPACE, "new_strategy", "oos_manifest.json")
with open(manifest_path, "r", encoding="utf-8") as f:
    manifest = json.load(f)

# Tickers to remove because they were older existing companies or FPOs:
to_remove = ["IDEA.NS", "CREATIVE.BO", "SAHAJ.NS", "MACH.BO", "ADITYA.BO", "DECCAN.BO", "SARTELE.NS"]
manifest["resolved"] = [x for x in manifest["resolved"] if x["ticker"] not in to_remove]

# Delete their CSVs
for t in to_remove:
    p = os.path.join(OOS_CACHE_DIR, f"{t}.csv")
    if os.path.exists(p):
        os.remove(p)

# Fetch true symbols for CGRAPHICS and SAHAJSOLAR
new_fixes = [
    (9, "Creative Graphics Solutions India Limited", "CGRAPHICS.NS"),
    (57, "Sahaj Solar Limited", "SAHAJSOLAR.NS")
]

for num, name, ticker in new_fixes:
    t = yf.Ticker(ticker)
    df = t.history(start="2024-01-01", interval="1wk")
    if len(df) >= 2:
        df = df.reset_index()
        df.columns = [c.lower() for c in df.columns]
        date_col = 'date' if 'date' in df.columns else df.columns[0]
        df.rename(columns={date_col: 'date'}, inplace=True)
        df = df[['date', 'open', 'high', 'low', 'close', 'volume']]
        csv_path = os.path.join(OOS_CACHE_DIR, f"{ticker}.csv")
        df.to_csv(csv_path, index=False)
        manifest["resolved"].append({"num": num, "name": name, "ticker": ticker, "bars": len(df)})
        print(f"Fixed: {name} -> {ticker} ({len(df)} bars, First: {df['date'].iloc[0]})")

manifest["resolved"] = sorted(manifest["resolved"], key=lambda x: x["num"])

with open(manifest_path, "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)

print(f"\nFinal Verified OOS Stocks: {len(manifest['resolved'])}")
