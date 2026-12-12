import yfinance as yf
import pandas as pd
import requests
import os
import time

stock_names = [
    "Adani Wilmar Limited",
    "Vedant Fashions Limited",
    "Veranda Learning Solutions Limited",
    "Hariom Pipe Industries Limited",
    "Campus Activewear Limited",
    "Rainbow Children's Medicare Limited",
    "Life Insurance Corporation of India",
    "Prudent Corporate Advisory Services Limited",
    "Delhivery Limited",
    "Venus Pipes & Tubes Limited",
    "Paradeep Phosphates Limited",
    "Ethos Limited",
    "eMudhra Limited",
    "Aether Industries Limited",
    "Syrma SGS Technology Limited",
    "Dreamfolks Services Limited",
    "Tamilnad Mercantile Bank Limited",
    "Harsha Engineers International Limited",
    "Electronics Mart India Limited",
    "Tracxn Technologies Limited",
    "DCX Systems Limited",
    "Fusion Micro Finance Limited",
    "Global Health Limited",
    "Bikaji Foods International Limited",
    "Archean Chemical Industries Limited",
    "Five-Star Business Finance Limited",
    "Kaynes Technology India Limited",
    "Inox Green Energy Services Limited",
    "Keystone Realtors Limited",
    "Dharmaj Crop Guard Limited",
    "Uniparts India Limited",
    "Sula Vineyards Limited",
    "Abans Holdings Limited",
    "Landmark Cars Limited",
    "KFin Technologies Limited",
    "Elin Electronics Limited"
]

ticker_hints = {
    "Adani Wilmar Limited": "AWL.NS",
    "Vedant Fashions Limited": "MANYAVAR.NS",
    "Veranda Learning Solutions Limited": "VERANDA.NS",
    "Hariom Pipe Industries Limited": "HARIOMPIPE.NS",
    "Campus Activewear Limited": "CAMPUS.NS",
    "Rainbow Children's Medicare Limited": "RAINBOW.NS",
    "Life Insurance Corporation of India": "LICI.NS",
    "Prudent Corporate Advisory Services Limited": "PRUDENT.NS",
    "Delhivery Limited": "DELHIVERY.NS",
    "Venus Pipes & Tubes Limited": "VENUSPIPES.NS",
    "Paradeep Phosphates Limited": "PARADEEP.NS",
    "Ethos Limited": "ETHOSLTD.NS",
    "eMudhra Limited": "EMUDHRA.NS",
    "Aether Industries Limited": "AETHER.NS",
    "Syrma SGS Technology Limited": "SYRMA.NS",
    "Dreamfolks Services Limited": "DREAMFOLKS.NS",
    "Tamilnad Mercantile Bank Limited": "TMB.NS",
    "Harsha Engineers International Limited": "HARSHA.NS",
    "Electronics Mart India Limited": "EMIL.NS",
    "Tracxn Technologies Limited": "TRACXN.NS",
    "DCX Systems Limited": "DCXINDIA.NS",
    "Fusion Micro Finance Limited": "FUSION.NS",
    "Global Health Limited": "MEDANTA.NS",
    "Bikaji Foods International Limited": "BIKAJI.NS",
    "Archean Chemical Industries Limited": "ACI.NS",
    "Five-Star Business Finance Limited": "FIVESTAR.NS",
    "Kaynes Technology India Limited": "KAYNES.NS",
    "Inox Green Energy Services Limited": "INOXGREEN.NS",
    "Keystone Realtors Limited": "RUSTOMJEE.NS",
    "Dharmaj Crop Guard Limited": "DHARMAJ.NS",
    "Uniparts India Limited": "UNIPARTS.NS",
    "Sula Vineyards Limited": "SULA.NS",
    "Abans Holdings Limited": "ABANS.NS",
    "Landmark Cars Limited": "LANDMARK.NS",
    "KFin Technologies Limited": "KFINTECH.NS",
    "Elin Electronics Limited": "ELIN.NS"
}

def verify_history(sym):
    try:
        t = yf.Ticker(sym)
        df = t.history(period='max')
        if len(df) >= 20:
            first_dt = df.index[0].strftime('%Y-%m-%d')
            last_dt = df.index[-1].strftime('%Y-%m-%d')
            return len(df), first_dt, last_dt, df
    except Exception as e:
        pass
    return 0, "", "", None

os.makedirs("new_strategy/cohort2022_cache", exist_ok=True)
status_records = []

for idx, name in enumerate(stock_names):
    hint = ticker_hints.get(name)
    print(f"[{idx+1}/{len(stock_names)}] Checking {name} (Hint: {hint})...")
    
    found_sym = None
    found_bars = 0
    first_date = ""
    last_date = ""
    df_data = None
    
    # Try hint first
    if hint:
        bars, f_dt, l_dt, df = verify_history(hint)
        if bars >= 20 and (f_dt.startswith('2022') or f_dt.startswith('2023-01')):
            found_sym = hint
            found_bars = bars
            first_date = f_dt
            last_date = l_dt
            df_data = df
        else:
            # Try BSE
            bse_hint = hint.replace('.NS', '.BO')
            bars_b, f_dt_b, l_dt_b, df_b = verify_history(bse_hint)
            if bars_b >= 20 and (f_dt_b.startswith('2022') or f_dt_b.startswith('2023-01')):
                found_sym = bse_hint
                found_bars = bars_b
                first_date = f_dt_b
                last_date = l_dt_b
                df_data = df_b

    # Fallback search if not found
    if not found_sym:
        clean_name = name.replace(" Limited", "").replace(" Ltd", "").strip()
        url = f"https://query2.finance.yahoo.com/v1/finance/search?q={requests.utils.quote(clean_name)}&quotesCount=8"
        headers = {'User-Agent': 'Mozilla/5.0'}
        try:
            r = requests.get(url, headers=headers, timeout=5)
            if r.status_code == 200:
                quotes = r.json().get('quotes', [])
                for q in quotes:
                    sym = q.get('symbol', '')
                    if sym.endswith('.NS') or sym.endswith('.BO'):
                        bars, f_dt, l_dt, df = verify_history(sym)
                        if bars >= 20 and (f_dt.startswith('2022') or f_dt.startswith('2023-01')):
                            found_sym = sym
                            found_bars = bars
                            first_date = f_dt
                            last_date = l_dt
                            df_data = df
                            break
        except Exception:
            pass

    if found_sym:
        print(f"  -> FOUND: {found_sym} ({found_bars} bars, listed: {first_date})")
        status = "LISTED_2022"
        df_d = df_data.reset_index()
        df_d.columns = [c.lower() for c in df_d.columns]
        date_col = 'date' if 'date' in df_d.columns else 'datetime'
        df_d['date_str'] = pd.to_datetime(df_d[date_col]).dt.strftime('%Y-%m-%d')
        df_d = df_d.sort_values('date_str').reset_index(drop=True)
        # First 250 trading bars (initial ~1 year of trading post-IPO)
        df_d = df_d.iloc[:250].copy().reset_index(drop=True)
        df_d.to_csv(f"new_strategy/cohort2022_cache/{found_sym}.csv", index=False)
    else:
        print(f"  -> FAILED TO LOCATE 2022 LISTING FOR: {name}")
        status = "NOT_FOUND"

    status_records.append({
        'name': name,
        'symbol': found_sym if found_sym else "N/A",
        'status': status,
        'first_date': first_date,
        'last_date': last_date,
        'bars': found_bars
    })
    time.sleep(0.15)

res_df = pd.DataFrame(status_records)
res_df.to_csv("new_strategy/cohort2022_stocks_status.csv", index=False)

print("\n" + "=" * 90)
print(f"2022 COHORT AUDIT: {len(res_df[res_df['status'] == 'LISTED_2022'])} Listed, {len(res_df[res_df['status'] != 'LISTED_2022'])} Failed")
print("=" * 90)

