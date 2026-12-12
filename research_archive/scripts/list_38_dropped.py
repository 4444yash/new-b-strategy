import json
import pandas as pd
from fetch_oos_weekly_data import OOS_STOCKS

with open("new_strategy/oos_manifest.json", "r") as f:
    m = json.load(f)

resolved_nums = {x["num"] for x in m["resolved"]}

dropped = []
for num, name in OOS_STOCKS:
    if num not in resolved_nums:
        dropped.append((num, name))

print(f"Total Dropped: {len(dropped)} / {len(OOS_STOCKS)}")
print("=" * 80)
for num, name in dropped:
    print(f"{num:03d} | {name}")
