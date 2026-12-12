import os
import yfinance as yf
import pandas as pd

# 1. Check cached CSV
csv_path = "new_strategy/data_cache/MVKAGRO.NS.csv"
if os.path.exists(csv_path):
    df_cache = pd.read_csv(csv_path)
    print("=== MVKAGRO.NS FROM CACHE ===")
    print("First 5 rows:")
    print(df_cache.head())
    print("\nBar 0 OHLC:")
    print(df_cache.iloc[0])
else:
    print("MVKAGRO.NS not found in cache")

# 2. Check Yahoo Finance live info, actions, splits
print("\n=== YFINANCE METADATA & ACTIONS ===")
t = yf.Ticker("MVKAGRO.NS")
print("Splits:")
print(t.splits)
print("Dividends:")
print(t.dividends)
try:
    print("History with auto_adjust=False:")
    raw_df = t.history(start="2024-01-01", interval="1wk", auto_adjust=False)
    print(raw_df.head())
except Exception as e:
    print("Error fetching raw:", e)

# 3. Check trade record from finalist_breakout_low.csv
trades_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
mvk_trade = trades_df[trades_df['symbol'] == 'MVKAGRO.NS']
print("\n=== MVKAGRO.NS TRADE IN FINALIST FILE ===")
print(mvk_trade.to_dict(orient='records'))
