import os
import json
import pandas as pd

MANIFEST = "new_strategy/oos_manifest.json"
with open(MANIFEST, "r", encoding="utf-8") as f:
    m = json.load(f)

for item in m["resolved"]:
    tkr = item["ticker"]
    fpath = os.path.join("new_strategy", "oos_data_cache", f"{tkr}.csv")
    df = pd.read_csv(fpath)
    first_dt = df["date"].iloc[0][:10]
    last_dt = df["date"].iloc[-1][:10]
    print(f"{item['num']:03d} | {item['name'][:28]:<28} | {tkr:<15} | First: {first_dt} | Last: {last_dt} | Bars: {len(df)}")
