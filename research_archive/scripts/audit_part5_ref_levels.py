import yfinance as yf
import pandas as pd
import os

symbols = ["POLYCAB.NS", "AFFLE.NS", "IRCTC.NS", "HAL.NS", "METROPOLIS.NS"]

print("=== SPOT CHECKING 5 WEEK-1 FRIDAY CLOSES AGAINST SPLITS & CORPORATE ACTIONS ===")

for sym in symbols:
    ticker = yf.Ticker(sym)
    df_raw = ticker.history(period="max", auto_adjust=False)
    df_adj = ticker.history(period="max", auto_adjust=True)
    splits = ticker.splits
    
    first_date_raw = df_raw.index[0]
    first_fri_raw = None
    for d in df_raw.index:
        if d.weekday() == 4:
            first_fri_raw = d
            break
        elif (d - first_date_raw).days >= 7:
            first_fri_raw = df_raw.index[df_raw.index <= d][-1]
            break
            
    cached_path = None
    for p in [f"new_strategy/cohort2019_2020_cache/{sym}.csv", f"new_strategy/bear2018_cache/{sym}.csv"]:
        if os.path.exists(p):
            cached_path = p
            break
            
    cached_ref = "N/A"
    if cached_path:
        cdf = pd.read_csv(cached_path, index_col=0, parse_dates=True)
        col = 'Close' if 'Close' in cdf.columns else 'close'
        for d in cdf.index:
            if d.weekday() == 4:
                cached_ref = f"{cdf.loc[d, col]:.2f} on {d.strftime('%Y-%m-%d')}"
                break
                
    raw_close = df_raw.loc[first_fri_raw, 'Close'] if first_fri_raw in df_raw.index else None
    adj_close = df_adj.loc[first_fri_raw, 'Close'] if first_fri_raw in df_adj.index else None
    
    print(f"\nStock: {sym}")
    print(f"  Listing Date: {first_date_raw.strftime('%Y-%m-%d')}")
    print(f"  First Friday Date: {first_fri_raw.strftime('%Y-%m-%d')}")
    print(f"  Exchange Record Raw Close: Rs {raw_close:.2f}")
    print(f"  Split-Adjusted Close: Rs {adj_close:.2f}")
    print(f"  Strategy Cached Ref Level: {cached_ref}")
    
    split_info = splits[splits.index > first_date_raw]
    if len(split_info) > 0:
        print(f"  Subsequent Corporate Splits: {dict(split_info)}")
    else:
        print("  No subsequent stock splits.")
