import yfinance as yf
import pandas as pd
import os

stocks = [
    {"name": "Xelpmoc Design and Tech Limited", "symbol": "XELPMOC.NS"},
    {"name": "Chalet Hotels Limited", "symbol": "CHALET.NS"},
    {"name": "MSTC Limited", "symbol": "MSTCLTD.NS"},
    {"name": "Rail Vikas Nigam Limited", "symbol": "RVNL.NS"},
    {"name": "Metropolis Healthcare Limited", "symbol": "METROPOLIS.NS"},
    {"name": "Polycab India Limited", "symbol": "POLYCAB.NS"},
    {"name": "Neogen Chemicals Limited", "symbol": "NEOGEN.NS"},
    {"name": "IndiaMART InterMESH Limited", "symbol": "INDIAMART.NS"},
    {"name": "Affle (India) Limited", "symbol": "AFFLE.NS"},
    {"name": "Spandana Sphoorty Financial Limited", "symbol": "SPANDANA.NS"},
    {"name": "Sterling and Wilson Solar Limited", "symbol": "SWSOLAR.NS"}, # or SWSOLAR
    {"name": "Indian Railway Catering and Tourism Corporation Limited", "symbol": "IRCTC.NS"},
    {"name": "Vishwaraj Sugar Industries Limited", "symbol": "VISHWARAJ.NS"},
    {"name": "CSB Bank Limited", "symbol": "CSBBANK.NS"},
    {"name": "Ujjivan Small Finance Bank Limited", "symbol": "UJJIVANSFB.NS"},
    {"name": "Prince Pipes and Fittings Limited", "symbol": "PRINCEPIPE.NS"},
    {"name": "SBI Cards and Payment Services Limited", "symbol": "SBICARD.NS"},
    {"name": "Rossari Biotech Limited", "symbol": "ROSSARI.NS"},
    {"name": "Happiest Minds Technologies Limited", "symbol": "HAPPSTMNDS.NS"},
    {"name": "Route Mobile Limited", "symbol": "ROUTE.NS"},
    {"name": "Computer Age Management Services Limited", "symbol": "CAMS.NS"},
    {"name": "Chemcon Speciality Chemicals Limited", "symbol": "CHEMCON.NS"},
    {"name": "Angel One Limited", "symbol": "ANGELONE.NS"},
    {"name": "Mazagon Dock Shipbuilders Limited", "symbol": "MAZDOCK.NS"},
    {"name": "UTI Asset Management Company Limited", "symbol": "UTIAMC.NS"},
    {"name": "Likhitha Infrastructure Limited", "symbol": "LIKHITHA.NS"},
    {"name": "Equitas Small Finance Bank Limited", "symbol": "EQUITASBNK.NS"},
    {"name": "Gland Pharma Limited", "symbol": "GLAND.NS"},
    {"name": "Restaurant Brands Asia Limited", "symbol": "RBA.NS"},
    {"name": "Mrs. Bectors Food Specialities Limited", "symbol": "BECTORFOOD.NS"}
]

cache_dir = "new_strategy/cohort2019_2020_cache"
os.makedirs(cache_dir, exist_ok=True)

results = []
for item in stocks:
    sym = item["symbol"]
    name = item["name"]
    cache_path = os.path.join(cache_dir, f"{sym}.csv")
    
    df = None
    if os.path.exists(cache_path):
        try:
            df = pd.read_csv(cache_path, index_col=0, parse_dates=True)
        except Exception:
            df = None
            
    if df is None or len(df) < 5:
        print(f"Downloading {sym} ({name})...")
        try:
            ticker = yf.Ticker(sym)
            df = ticker.history(period="max")
            if len(df) > 5:
                df.to_csv(cache_path)
            else:
                # Try BSE fallback if NS has issue
                bse_sym = sym.replace(".NS", ".BO")
                ticker_bse = yf.Ticker(bse_sym)
                df_bse = ticker_bse.history(period="max")
                if len(df_bse) > 5:
                    sym = bse_sym
                    df = df_bse
                    df.to_csv(cache_path)
        except Exception as e:
            print(f"Error {sym}: {e}")
            
    status = "OK" if df is not None and len(df) > 5 else "FAILED"
    bars = len(df) if df is not None else 0
    start = df.index.min().strftime('%Y-%m-%d') if df is not None and len(df) > 0 else 'N/A'
    end = df.index.max().strftime('%Y-%m-%d') if df is not None and len(df) > 0 else 'N/A'
    print(f"[{status}] {sym:<15} | Bars: {bars:>5} | Listing: {start} to {end} | {name}")
    results.append({
        "name": name,
        "symbol": sym,
        "status": status,
        "bars": bars,
        "start_date": start,
        "end_date": end
    })

pd.DataFrame(results).to_csv("new_strategy/cohort2019_2020_status.csv", index=False)

