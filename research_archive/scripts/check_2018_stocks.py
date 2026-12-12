import yfinance as yf
import pandas as pd
import requests
import os
import time

stock_names = [
    "Apollo Micro Systems Limited",
    "Newgen Software Technologies Limited",
    "Amber Enterprises India Limited",
    "Galaxy Surfactants Limited",
    "Aster DM Healthcare Limited",
    "H.G. Infra Engineering Limited",
    "Bharat Dynamics Limited",
    "Bandhan Bank Limited",
    "Hindustan Aeronautics Limited",
    "Karda Construction Limited",
    "Sandhar Technologies Limited",
    "Mishra Dhatu Nigam Limited",
    "ICICI Securities Limited",
    "Lemon Tree Hotels Limited",
    "IndoStar Capital Finance Limited",
    "Fine Organic Industries Limited",
    "RITES Limited",
    "Varroc Engineering Limited",
    "TCNS Clothing Co. Limited",
    "HDFC Asset Management Company Limited",
    "CreditAccess Grameen Limited",
    "IRCON International Limited",
    "Aavas Financiers Limited",
    "Garden Reach Shipbuilders & Engineers Limited"
]

ticker_hints = {
    "Apollo Micro Systems Limited": "APOLLO.NS",
    "Newgen Software Technologies Limited": "NEWGEN.NS",
    "Amber Enterprises India Limited": "AMBER.NS",
    "Galaxy Surfactants Limited": "GALAXYSURF.NS",
    "Aster DM Healthcare Limited": "ASTERDM.NS",
    "H.G. Infra Engineering Limited": "HGINFRA.NS",
    "Bharat Dynamics Limited": "BDL.NS",
    "Bandhan Bank Limited": "BANDHANBNK.NS",
    "Hindustan Aeronautics Limited": "HAL.NS",
    "Karda Construction Limited": "KARDA.NS",
    "Sandhar Technologies Limited": "SANDHAR.NS",
    "Mishra Dhatu Nigam Limited": "MIDHANI.NS",
    "ICICI Securities Limited": "ISEC.NS",
    "Lemon Tree Hotels Limited": "LEMONTREE.NS",
    "IndoStar Capital Finance Limited": "INDOSTAR.NS",
    "Fine Organic Industries Limited": "FINEORG.NS",
    "RITES Limited": "RITES.NS",
    "Varroc Engineering Limited": "VARROC.NS",
    "TCNS Clothing Co. Limited": "TCNSBRND.NS",
    "HDFC Asset Management Company Limited": "HDFCAMC.NS",
    "CreditAccess Grameen Limited": "CREDITACC.NS",
    "IRCON International Limited": "IRCON.NS",
    "Aavas Financiers Limited": "AAVAS.NS",
    "Garden Reach Shipbuilders & Engineers Limited": "GRSE.NS"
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

os.makedirs("new_strategy/bear2018_cache", exist_ok=True)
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
        if bars >= 20 and f_dt.startswith('2018'):
            found_sym = hint
            found_bars = bars
            first_date = f_dt
            last_date = l_dt
            df_data = df
        else:
            # Try BSE
            bse_hint = hint.replace('.NS', '.BO')
            bars_b, f_dt_b, l_dt_b, df_b = verify_history(bse_hint)
            if bars_b >= 20 and f_dt_b.startswith('2018'):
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
                        if bars >= 20 and f_dt.startswith('2018'):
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
        status = "LISTED_2018"
        df_d = df_data.reset_index()
        df_d.columns = [c.lower() for c in df_d.columns]
        date_col = 'date' if 'date' in df_d.columns else 'datetime'
        df_d['date_str'] = pd.to_datetime(df_d[date_col]).dt.strftime('%Y-%m-%d')
        df_d = df_d.sort_values('date_str').reset_index(drop=True)
        # We only need the first 250 bars (roughly 1 year of trading post-IPO) to simulate the initial IPO breakout phase
        df_d = df_d.iloc[:250].copy().reset_index(drop=True)
        df_d.to_csv(f"new_strategy/bear2018_cache/{found_sym}.csv", index=False)
    else:
        print(f"  -> FAILED TO LOCATE 2018 LISTING FOR: {name}")
        status = "NOT_FOUND"

    status_records.append({
        'name': name,
        'symbol': found_sym if found_sym else "N/A",
        'status': status,
        'first_date': first_date,
        'last_date': last_date,
        'bars': found_bars
    })
    time.sleep(0.2)

res_df = pd.DataFrame(status_records)
res_df.to_csv("new_strategy/bear2018_stocks_status.csv", index=False)

print("\n" + "=" * 90)
print(f"2018 BEAR MARKET AUDIT: {len(res_df[res_df['status'] == 'LISTED_2018'])} Listed, {len(res_df[res_df['status'] != 'LISTED_2018'])} Failed")
print("=" * 90)

