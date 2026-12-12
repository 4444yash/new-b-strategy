import os
import json
import pandas as pd

MANIFEST = "new_strategy/oos_manifest.json"
with open(MANIFEST, "r", encoding="utf-8") as f:
    m = json.load(f)

print(f"Total resolved in manifest: {len(m['resolved'])}")

# Check any stock whose first date is 2024-01-01
jan_stocks = []
for item in m["resolved"]:
    tkr = item["ticker"]
    fpath = os.path.join("new_strategy", "oos_data_cache", f"{tkr}.csv")
    df = pd.read_csv(fpath)
    first_dt = df["date"].iloc[0][:10]
    if first_dt == "2024-01-01":
        jan_stocks.append((item["num"], item["name"], tkr, len(df)))

print(f"Stocks with first date = 2024-01-01 ({len(jan_stocks)} stocks):")
for s in jan_stocks:
    print(s)
