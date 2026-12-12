import os
import yfinance as yf
import pandas as pd
import time

is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")
pooled = pd.concat([is_df, oos_df], ignore_index=True)

symbols = pooled['symbol'].unique().tolist()
cache_dir = "new_strategy/daily_cache"
os.makedirs(cache_dir, exist_ok=True)

print(f"Starting daily data download for {len(symbols)} symbols...")

success = 0
failed = []

for idx, sym in enumerate(symbols, 1):
    csv_file = os.path.join(cache_dir, f"{sym}.csv")
    if os.path.exists(csv_file):
        df = pd.read_csv(csv_file)
        if len(df) > 5:
            success += 1
            continue
            
    try:
        t = yf.Ticker(sym)
        df = t.history(start="2023-10-01", interval="1d")
        if len(df) >= 3:
            df = df.reset_index()
            df.columns = [c.lower() for c in df.columns]
            date_col = 'date' if 'date' in df.columns else df.columns[0]
            df.rename(columns={date_col: 'date'}, inplace=True)
            df = df[['date', 'open', 'high', 'low', 'close', 'volume']]
            df.to_csv(csv_file, index=False)
            success += 1
            if idx % 10 == 0 or idx == len(symbols):
                print(f"[{idx}/{len(symbols)}] Downloaded {sym}: {len(df)} daily bars")
        else:
            print(f"[{idx}/{len(symbols)}] FAILED/EMPTY: {sym}")
            failed.append(sym)
    except Exception as e:
        print(f"[{idx}/{len(symbols)}] ERROR {sym}: {e}")
        failed.append(sym)

print(f"\nDownload summary: {success}/{len(symbols)} successful, {len(failed)} failed.")
if failed:
    print("Failed symbols:", failed)
