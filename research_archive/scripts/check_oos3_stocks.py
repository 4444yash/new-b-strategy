import yfinance as yf
import pandas as pd
import requests
import os
import time

stock_names = [
    "Globe Civil Projects Limited",
    "Ellenbarrie Industrial Gases Limited",
    "Kalpataru Limited",
    "HDB Financial Services Limited",
    "Sambhv Steel Tubes Limited",
    "Indogulf Cropsciences Limited",
    "Crizac Limited",
    "Travel Food Services Limited",
    "Smartworks Coworking Spaces Limited",
    "Anthem Biosciences Limited",
    "GNG Electronics Limited",
    "Indiqube Spaces Limited",
    "Brigade Hotel Ventures Limited",
    "Shanti Gold International Limited",
    "Laxmi India Finance Limited",
    "Aditya Infotech Limited",
    "Sri Lotus Developers and Realty Limited",
    "National Securities Depository Limited (NSDL)",
    "M&B Engineering Limited",
    "Highway Infrastructure Limited",
    "JSW Cement Limited",
    "All Time Plastics Limited",
    "BlueStone Jewellery and Lifestyle Limited",
    "Regaal Resources Limited",
    "Shreeji Shipping Global Limited",
    "Patel Retail Limited",
    "Gem Aromatics Limited",
    "Vikram Solar Limited",
    "Mangal Electrical Industries Limited",
    "Vikran Engineering Limited",
    "Anlon Healthcare Limited",
    "Amanta Healthcare Limited",
    "Shringar House of Mangalsutra Limited",
    "Urban Company Limited",
    "Dev Accelerator Limited",
    "Euro Pratik Sales Limited",
    "VMS TMT Limited",
    "Ivalue Infosolutions Limited",
    "Saatvik Green Energy Limited",
    "GK Energy Limited",
    "Atlanta Electricals Limited",
    "Ganesh Consumer Products Limited",
    "Solarworld Energy Solutions Limited",
    "Jaro Institute of Technology Management and Research Limited",
    "Seshaasai Technologies Limited",
    "Anand Rathi Share and Stock Brokers Limited"
]

def search_ticker(name):
    # Try search query
    clean_name = name.replace(" Limited", "").replace(" Ltd", "").strip()
    # Remove parens
    clean_name = clean_name.split("(")[0].strip()
    
    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={requests.utils.quote(clean_name)}&quotesCount=8"
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        r = requests.get(url, headers=headers, timeout=5)
        if r.status_code == 200:
            data = r.json()
            quotes = data.get('quotes', [])
            candidates = []
            for q in quotes:
                sym = q.get('symbol', '')
                if sym.endswith('.NS') or sym.endswith('.BO'):
                    candidates.append((sym, q.get('shortname', '')))
            return candidates
    except Exception as e:
        pass
    return []

def verify_history(sym):
    try:
        t = yf.Ticker(sym)
        df = t.history(period='max')
        if len(df) >= 5:
            # Check if this is an IPO listed recently (e.g. 2021-2026)
            first_dt = df.index[0].strftime('%Y-%m-%d')
            last_dt = df.index[-1].strftime('%Y-%m-%d')
            return len(df), first_dt, last_dt, df
    except Exception as e:
        pass
    return 0, "", "", None

os.makedirs("new_strategy/oos3_cache", exist_ok=True)

status_records = []

for idx, name in enumerate(stock_names):
    print(f"[{idx+1}/{len(stock_names)}] Searching: {name}...")
    candidates = search_ticker(name)
    found_sym = None
    found_bars = 0
    first_date = ""
    last_date = ""
    df_data = None
    
    for sym, sname in candidates:
        bars, f_dt, l_dt, df = verify_history(sym)
        if bars >= 5:
            found_sym = sym
            found_bars = bars
            first_date = f_dt
            last_date = l_dt
            df_data = df
            break
            
    if found_sym:
        print(f"  -> FOUND: {found_sym} ({found_bars} bars, {first_date} to {last_date})")
        status = "LISTED"
        # Save daily data
        df_d = df_data.reset_index()
        df_d.columns = [c.lower() for c in df_d.columns]
        date_col = 'date' if 'date' in df_d.columns else 'datetime'
        df_d['date_str'] = pd.to_datetime(df_d[date_col]).dt.strftime('%Y-%m-%d')
        df_d = df_d.sort_values('date_str').reset_index(drop=True)
        df_d.to_csv(f"new_strategy/oos3_cache/{found_sym}.csv", index=False)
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
res_df.to_csv("new_strategy/oos3_stocks_status.csv", index=False)

print("\n" + "=" * 90)
print(f"OOS 3 AUDIT COMPLETE: {len(res_df[res_df['status'] == 'LISTED'])} Listed, {len(res_df[res_df['status'] != 'LISTED'])} Unlisted/Pending")
print("=" * 90)

