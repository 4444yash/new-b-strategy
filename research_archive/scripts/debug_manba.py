import pandas as pd

df = pd.read_csv("new_strategy/oos_data_cache/MANBA.NS.csv")
print("=== MANBA.NS BARS ===")
print(df.to_string())

# Run the single stock backtest on MANBA.NS to see step by step
from backtest_oos import backtest_oos_stock, calculate_atr10

meta = {"num": 117, "ticker": "MANBA.NS", "name": "Manba Finance Limited"}
trades = backtest_oos_stock(df, meta)
print("\n=== GENERATED TRADES FOR MANBA.NS ===")
for t in trades:
    print(t)
