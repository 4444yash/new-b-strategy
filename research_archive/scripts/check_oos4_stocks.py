import yfinance as yf
import pandas as pd
import requests
import os
import time

stock_names = [
    "BMW Ventures Limited",
    "Jinkushal Industries Limited",
    "TruAlt Bioenergy Limited",
    "Pace Digitek Limited",
    "Glottis Limited",
    "Fabtech Technologies Limited",
    "Om Freight Forwarders Limited",
    "Advance Agrolife Limited",
    "WeWork India Management Limited",
    "Tata Capital Limited",
    "LG Electronics India Limited",
    "Rubicon Research Limited",
    "Canara Robeco Asset Management Company Limited",
    "Canara HSBC Life Insurance Company Limited",
    "Midwest Limited",
    "Orkla India Limited",
    "Studds Accessories Limited",
    "Lenskart Solutions Limited",
    "Billionbrains Garage Ventures Limited (Groww)",
    "Pine Labs Limited",
    "Emmvee Photovoltaic Power Limited",
    "PhysicsWallah Limited",
    "Tenneco Clean Air India Limited",
    "Fujiyama Power Systems Limited",
    "Capillary Technologies India Limited",
    "Excelsoft Technologies Limited",
    "Sudeep Pharma Limited",
    "Aequs Limited",
    "Meesho Limited",
    "Vidya Wires Limited",
    "Wakefit Innovations Limited",
    "Corona Remedies Limited",
    "Nephrocare Health Services Limited",
    "Park Medi World Limited",
    "ICICI Prudential Asset Management Company Limited",
    "KSH International Limited",
    "Gujarat Kidney and Super Speciality Limited"
]

def search_ticker(name):
    clean_name = name.replace(" Limited", "").replace(" Ltd", "").replace(" (Groww)", "").strip()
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
            first_dt = df.index[0].strftime('%Y-%m-%d')
            last_dt = df.index[-1].strftime('%Y-%m-%d')
            return len(df), first_dt, last_dt, df
    except Exception as e:
        pass
    return 0, "", "", None

os.makedirs("new_strategy/oos4_cache", exist_ok=True)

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
        df_d = df_data.reset_index()
        df_d.columns = [c.lower() for c in df_d.columns]
        date_col = 'date' if 'date' in df_d.columns else 'datetime'
        df_d['date_str'] = pd.to_datetime(df_d[date_col]).dt.strftime('%Y-%m-%d')
        df_d = df_d.sort_values('date_str').reset_index(drop=True)
        df_d.to_csv(f"new_strategy/oos4_cache/{found_sym}.csv", index=False)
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
res_df.to_csv("new_strategy/oos4_stocks_status.csv", index=False)

print("\n" + "=" * 90)
print(f"OOS 4 AUDIT COMPLETE: {len(res_df[res_df['status'] == 'LISTED'])} Listed, {len(res_df[res_df['status'] != 'LISTED'])} Unlisted/Pending")
print("=" * 90)

