import yfinance as yf
import pandas as pd
import numpy as np
import os

# Download Nifty 50 and Midcap 50
nifty = yf.Ticker('^NSEI').history(start='2023-01-01', interval='1d').reset_index()
midcap = yf.Ticker('^NSEMDCP50').history(start='2023-01-01', interval='1d').reset_index()

nifty['date_str'] = pd.to_datetime(nifty['Date']).dt.strftime('%Y-%m-%d')
midcap['date_str'] = pd.to_datetime(midcap['Date']).dt.strftime('%Y-%m-%d')

nifty.to_csv("new_strategy/daily_cache/nifty50.csv", index=False)
midcap.to_csv("new_strategy/daily_cache/midcap50.csv", index=False)

print(f"Downloaded Nifty 50: {len(nifty)} daily bars, Midcap 50: {len(midcap)} daily bars.")
