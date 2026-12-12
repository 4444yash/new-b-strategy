import yfinance as yf
import pandas as pd
import requests
import os
import time

stock_names = [
    "Bharat Coking Coal Limited",
    "Amagi Media Labs Limited",
    "Shadowfax Technologies Limited",
    "Fractal Analytics Limited",
    "Aye Finance Limited",
    "Gaudium IVF and Women Health Limited",
    "Shree Ram Twistex Limited",
    "Clean Max Enviro Energy Solutions Limited",
    "PNGS Reva Diamond Jewellery Limited",
    "Omnitech Engineering Limited",
    "SEDEMAC Mechatronics Limited",
    "Rajputana Stainless Limited",
    "Innovision Limited",
    "GSP Crop Science Limited",
    "Central Mine Planning & Design Institute Limited",
    "Amir Chand Jagdish Kumar (Exports) Limited",
    "Sai Parenteral's Limited",
    "Powerica Limited",
    "Om Power Transmission Limited",
    "OnEMI Technology Solutions Limited",
    "CMR Green Technologies Limited",
    "Hexagon Nutrition Limited",
    "Turtlemint Fintech Solutions Limited",
    "Waterways Leisure Tourism Limited",
    "Advit Jewels Limited",
    "CSM Technologies Limited",
    "Aastha Spintex Limited",
    "Knack Packaging Limited",
    "Kusumgar Limited",
    "Laser Power & Infra Limited"
]

def search_ticker(name):
    clean_name = name.replace(" Limited", "").replace(" Ltd", "").replace(" (Exports)", "").replace(" (India)", "").strip()
    clean_name = clean_name.replace("'", "").strip()
    
    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={requests.utils.quote(clean_name)}&quotesCount=10"
    headers = {'User-Agent': 'Mozilla/5.0'}
    candidates = []
    try:
        r = requests.get(url, headers=headers, timeout=5)
        if r.status_code == 200:
            data = r.json()
            quotes = data.get('quotes', [])
            for q in quotes:
                sym = q.get('symbol', '')
                if sym.endswith('.NS') or sym.endswith('.BO'):
                    candidates.append((sym, q.get('shortname', '')))
    except Exception as e:
        pass
        
    # Also try first two words if no candidates
    words = clean_name.split()
    if not candidates and len(words) > 2:
        short_query = " ".join(words[:2])
        url = f"https://query2.finance.yahoo.com/v1/finance/search?q={requests.utils.quote(short_query)}&quotesCount=10"
        try:
            r = requests.get(url, headers=headers, timeout=5)
            if r.status_code == 200:
                data = r.json()
                quotes = data.get('quotes', [])
                for q in quotes:
                    sym = q.get('symbol', '')
                    if sym.endswith('.NS') or sym.endswith('.BO'):
                        candidates.append((sym, q.get('shortname', '')))
        except Exception:
            pass

    return candidates

def verify_history(sym):
    try:
        t = yf.Ticker(sym)
        df = t.history(period='max')
        if len(df) >= 5:
            first_dt = df.index[0].strftime('%Y-%m-%d')
            last_dt = df.index[-1].strftime('%Y-%m-%d')
            return len(df), first_dt, last_dt, df
    except Exception as e:
        pass
    return 0, "", "", None

os.makedirs("new_strategy/oos5_cache", exist_ok=True)

status_records = []

for idx, name in enumerate(stock_names):
    print(f"[{idx+1}/{len(stock_names)}] Searching: {name}...")
    candidates = search_ticker(name)
    found_sym = None
    found_bars = 0
    first_date = ""
    last_date = ""
    df_data = None
    
    # Prefer NSE (.NS) over BSE (.BO)
    candidates.sort(key=lambda x: 0 if x[0].endswith('.NS') else 1)
    
    for sym, sname in candidates:
        bars, f_dt, l_dt, df = verify_history(sym)
        if bars >= 5:
            # Check if this is indeed a recent IPO (2020 or later)
            first_year = int(f_dt.split('-')[0])
            if first_year >= 2020:
                found_sym = sym
                found_bars = bars
                first_date = f_dt
                last_date = l_dt
                df_data = df
                break
            
    if found_sym:
        print(f"  -> FOUND: {found_sym} ({found_bars} bars, {first_date} to {last_date})")
        status = "LISTED"
        df_d = df_data.reset_index()
        df_d.columns = [c.lower() for c in df_d.columns]
        date_col = 'date' if 'date' in df_d.columns else 'datetime'
        df_d['date_str'] = pd.to_datetime(df_d[date_col]).dt.strftime('%Y-%m-%d')
        df_d = df_d.sort_values('date_str').reset_index(drop=True)
        df_d.to_csv(f"new_strategy/oos5_cache/{found_sym}.csv", index=False)
    else:
        print(f"  -> NOT LISTED / UNLISTED DRHP FILED")
        status = "UNLISTED_OR_UPCOMING"
        
    status_records.append({
        'name': name,
        'symbol': found_sym if found_sym else "N/A",
        'status': status,
        'first_date': first_date,
        'last_date': last_date,
        'bars': found_bars
    })
    time.sleep(0.3)

res_df = pd.DataFrame(status_records)
res_df.to_csv("new_strategy/oos5_stocks_status.csv", index=False)

print("\n" + "=" * 90)
print(f"OOS 5 AUDIT COMPLETE: {len(res_df[res_df['status'] == 'LISTED'])} Listed, {len(res_df[res_df['status'] != 'LISTED'])} Unlisted/Pending")
print("=" * 90)

