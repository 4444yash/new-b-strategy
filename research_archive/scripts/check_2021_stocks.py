import yfinance as yf
import pandas as pd
import requests
import os
import time

stock_names = [
    "Antony Waste Handling Cell Limited",
    "Indian Railway Finance Corporation Limited",
    "Indigo Paints Limited",
    "Home First Finance Company India Limited",
    "Stove Kraft Limited",
    "Nureca Limited",
    "RailTel Corporation of India Limited",
    "Heranba Industries Limited",
    "MTAR Technologies Limited",
    "Easy Trip Planners Limited",
    "Anupam Rasayan India Limited",
    "Craftsman Automation Limited",
    "Laxmi Organic Industries Limited",
    "Suryoday Small Finance Bank Limited",
    "Kalyan Jewellers India Limited",
    "Nazara Technologies Limited",
    "Barbeque-Nation Hospitality Limited",
    "Macrotech Developers Limited",
    "Shyam Metalics and Energy Limited",
    "Sona BLW Precision Forgings Limited",
    "Dodla Dairy Limited",
    "Krishna Institute of Medical Sciences Limited",
    "India Pesticides Limited",
    "Clean Science and Technology Limited",
    "G R Infraprojects Limited",
    "Zomato Limited",
    "Tatva Chintan Pharma Chem Limited",
    "Rolex Rings Limited",
    "Devyani International Limited",
    "Krsnaa Diagnostics Limited",
    "Exxaro Tiles Limited",
    "Windlas Biotech Limited",
    "CarTrade Tech Limited",
    "Nuvoco Vistas Corporation Limited",
    "Chemplast Sanmar Limited",
    "Aptus Value Housing Finance India Limited",
    "Ami Organics Limited",
    "Vijaya Diagnostic Centre Limited",
    "Alivus Life Sciences Limited",
    "Sansera Engineering Limited",
    "Paras Defence and Space Technologies Limited",
    "Aditya Birla Sun Life AMC Limited",
    "FSN E-Commerce Ventures Limited",
    "Fino Payments Bank Limited",
    "PB Fintech Limited",
    "Sigachi Industries Limited",
    "S.J.S. Enterprises Limited",
    "One 97 Communications Limited",
    "Sapphire Foods India Limited",
    "Latent View Analytics Limited",
    "Tarsons Products Limited",
    "Go Fashion (India) Limited",
    "Star Health and Allied Insurance Company Limited",
    "Tega Industries Limited",
    "Anand Rathi Wealth Limited",
    "RateGain Travel Technologies Limited",
    "Shriram Properties Limited",
    "C.E. Info Systems Limited",
    "Metro Brands Limited",
    "MedPlus Health Services Limited",
    "Data Patterns (India) Limited",
    "HP Adhesives Limited",
    "Supriya Lifescience Limited",
    "CMS Info Systems Limited"
]

ticker_hints = {
    "Antony Waste Handling Cell Limited": "AWHCL.NS",
    "Indian Railway Finance Corporation Limited": "IRFC.NS",
    "Indigo Paints Limited": "INDIGOPNTS.NS",
    "Home First Finance Company India Limited": "HOMEFIRST.NS",
    "Stove Kraft Limited": "STOVEKRAFT.NS",
    "Nureca Limited": "NURECA.NS",
    "RailTel Corporation of India Limited": "RAILTEL.NS",
    "Heranba Industries Limited": "HERANBA.NS",
    "MTAR Technologies Limited": "MTARTECH.NS",
    "Easy Trip Planners Limited": "EASEMYTRIP.NS",
    "Anupam Rasayan India Limited": "ANUPAM.NS",
    "Craftsman Automation Limited": "CRAFTSMAN.NS",
    "Laxmi Organic Industries Limited": "LXCHEM.NS",
    "Suryoday Small Finance Bank Limited": "SURYODAY.NS",
    "Kalyan Jewellers India Limited": "KALYANKJIL.NS",
    "Nazara Technologies Limited": "NAZARA.NS",
    "Barbeque-Nation Hospitality Limited": "BARBEQUE.NS",
    "Macrotech Developers Limited": "LODHA.NS",
    "Shyam Metalics and Energy Limited": "SHYAMMETL.NS",
    "Sona BLW Precision Forgings Limited": "SONACOMS.NS",
    "Dodla Dairy Limited": "DODLA.NS",
    "Krishna Institute of Medical Sciences Limited": "KIMS.NS",
    "India Pesticides Limited": "IPL.NS",
    "Clean Science and Technology Limited": "CLEAN.NS",
    "G R Infraprojects Limited": "GRINFRA.NS",
    "Zomato Limited": "ZOMATO.NS",
    "Tatva Chintan Pharma Chem Limited": "TATVA.NS",
    "Rolex Rings Limited": "ROLEXRINGS.NS",
    "Devyani International Limited": "DEVYANI.NS",
    "Krsnaa Diagnostics Limited": "KRSNAA.NS",
    "Exxaro Tiles Limited": "EXXARO.NS",
    "Windlas Biotech Limited": "WINDLAS.NS",
    "CarTrade Tech Limited": "CARTRADE.NS",
    "Nuvoco Vistas Corporation Limited": "NUVOCO.NS",
    "Chemplast Sanmar Limited": "CHEMPLASTS.NS",
    "Aptus Value Housing Finance India Limited": "APTUS.NS",
    "Ami Organics Limited": "AMIORG.NS",
    "Vijaya Diagnostic Centre Limited": "VIJAYA.NS",
    "Alivus Life Sciences Limited": "GLS.NS", # Glenmark Life Sciences
    "Sansera Engineering Limited": "SANSERA.NS",
    "Paras Defence and Space Technologies Limited": "PARAS.NS",
    "Aditya Birla Sun Life AMC Limited": "ABSLAMC.NS",
    "FSN E-Commerce Ventures Limited": "NYKAA.NS",
    "Fino Payments Bank Limited": "FINOPB.NS",
    "PB Fintech Limited": "POLICYBZR.NS",
    "Sigachi Industries Limited": "SIGACHI.NS",
    "S.J.S. Enterprises Limited": "SJS.NS",
    "One 97 Communications Limited": "PAYTM.NS",
    "Sapphire Foods India Limited": "SAPPHIRE.NS",
    "Latent View Analytics Limited": "LATENTVIEW.NS",
    "Tarsons Products Limited": "TARSONS.NS",
    "Go Fashion (India) Limited": "GOCOLORS.NS",
    "Star Health and Allied Insurance Company Limited": "STARHEALTH.NS",
    "Tega Industries Limited": "TEGA.NS",
    "Anand Rathi Wealth Limited": "ANANDRATHI.NS",
    "RateGain Travel Technologies Limited": "RATEGAIN.NS",
    "Shriram Properties Limited": "SHRIRAMPPS.NS",
    "C.E. Info Systems Limited": "MAPMYINDIA.NS",
    "Metro Brands Limited": "METROBRAND.NS",
    "MedPlus Health Services Limited": "MEDPLUS.NS",
    "Data Patterns (India) Limited": "DATAPATTNS.NS",
    "HP Adhesives Limited": "HPAL.NS",
    "Supriya Lifescience Limited": "SUPRIYA.NS",
    "CMS Info Systems Limited": "CMSINFO.NS"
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

os.makedirs("new_strategy/cohort2021_cache", exist_ok=True)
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
        # Check if listed in late 2020, 2021, or early 2022
        if bars >= 20 and (f_dt.startswith('2020-12') or f_dt.startswith('2021') or f_dt.startswith('2022-01')):
            found_sym = hint
            found_bars = bars
            first_date = f_dt
            last_date = l_dt
            df_data = df
        else:
            # Try BSE
            bse_hint = hint.replace('.NS', '.BO')
            bars_b, f_dt_b, l_dt_b, df_b = verify_history(bse_hint)
            if bars_b >= 20 and (f_dt_b.startswith('2020-12') or f_dt_b.startswith('2021') or f_dt_b.startswith('2022-01')):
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
                        if bars >= 20 and (f_dt.startswith('2020-12') or f_dt.startswith('2021') or f_dt.startswith('2022-01')):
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
        status = "LISTED_2021"
        df_d = df_data.reset_index()
        df_d.columns = [c.lower() for c in df_d.columns]
        date_col = 'date' if 'date' in df_d.columns else 'datetime'
        df_d['date_str'] = pd.to_datetime(df_d[date_col]).dt.strftime('%Y-%m-%d')
        df_d = df_d.sort_values('date_str').reset_index(drop=True)
        # First 250 trading bars (initial ~1 year of trading post-IPO)
        df_d = df_d.iloc[:250].copy().reset_index(drop=True)
        df_d.to_csv(f"new_strategy/cohort2021_cache/{found_sym}.csv", index=False)
    else:
        print(f"  -> FAILED TO LOCATE 2021 LISTING FOR: {name}")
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
res_df.to_csv("new_strategy/cohort2021_stocks_status.csv", index=False)

print("\n" + "=" * 90)
print(f"2021 COHORT AUDIT: {len(res_df[res_df['status'] == 'LISTED_2021'])} Listed, {len(res_df[res_df['status'] != 'LISTED_2021'])} Failed")
print("=" * 90)

