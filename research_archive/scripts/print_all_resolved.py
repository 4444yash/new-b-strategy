import json
import pandas as pd

with open("new_strategy/oos_manifest.json", "r") as f:
    m = json.load(f)

for item in m["resolved"]:
    print(f"{item['num']:03d} | {item['name']:<45} | {item['ticker']}")
