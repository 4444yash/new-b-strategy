import yfinance as yf
import pandas as pd
import requests

stock_names = [
    ("Garuda Construction and Engineering Limited", ["GARUDA.NS", "GARUDA.BO"]),
    ("Hyundai Motor India Limited", ["HYUNDAI.NS", "HYUNDAI.BO"]),
    ("Waaree Energies Limited", ["WAAREEENER.NS", "WAAREEENER.BO"]),
    ("Deepak Builders & Engineers India Limited", ["DEEPAKBUILD.NS", "DEEPAKBLDR.NS", "DEEPAK.BO", "544275.BO"]),
    ("Godavari Biorefineries Limited", ["GODAVARI.NS", "GODAVARIBIO.NS", "544276.BO"]),
    ("Afcons Infrastructure Limited", ["AFCONS.NS", "AFCONS.BO", "544277.BO"]),
    ("Sagility India Limited", ["SAGILITY.NS", "SAGILITY.BO"]),
    ("Swiggy Limited", ["SWIGGY.NS", "SWIGGY.BO"]),
    ("ACME Solar Holdings Limited", ["ACMESOLAR.NS", "ACME.NS", "ACMESOLAR.BO"]),
    ("Niva Bupa Health Insurance Company Limited", ["NIVABUPA.NS", "NIVABUPA.BO"]),
    ("Zinka Logistics Solutions Limited (BlackBuck)", ["ZINKA.NS", "BLACKBUCK.NS", "ZINKA.BO"]),
    ("NTPC Green Energy Limited", ["NTPCGREEN.NS", "NTPCGREEN.BO"]),
    ("Enviro Infra Engineers Limited", ["EIEL.NS", "ENVIRO.NS", "ENVIROINFRA.NS", "544290.BO"]),
    ("Suraksha Diagnostic Limited", ["SURAKSHA.NS", "SURAKSHADX.NS", "544294.BO"]),
    ("Vishal Mega Mart Limited", ["VISHAL.NS", "VISHALMEGA.NS", "VMM.NS"]),
    ("One MobiKwik Systems Limited", ["MOBIKWIK.NS", "MOBIKWIK.BO"]),
    ("Sai Life Sciences Limited", ["SAILIFE.NS", "SAILIFE.BO"]),
    ("Inventurus Knowledge Solutions Limited", ["IKS.NS", "INVENTURUS.NS", "IKSHEALTH.NS"]),
    ("International Gemmological Institute (India) Limited", ["IGI.NS", "IGIL.NS"]),
    ("Transrail Lighting Limited", ["TRANSRAIL.NS", "TRANSRAIL.BO"]),
    ("Mamata Machinery Limited", ["MAMATA.NS", "MAMATAMACH.NS"]),
    ("Sanathan Textiles Limited", ["SANATHAN.NS", "SANATHANTX.NS"]),
    ("Concord Enviro Systems Limited", ["CONCORD.NS", "CONCORDENV.NS"]),
    ("DAM Capital Advisors Limited", ["DAMCAPITAL.NS", "DAMCAP.NS"]),
    ("Ventive Hospitality Limited", ["VENTIVE.NS"]),
    ("Senores Pharmaceuticals Limited", ["SENORES.NS", "SENORESPHR.NS"]),
    ("Carraro India Limited", ["CARRARO.NS"]),
    ("Unimech Aerospace and Manufacturing Limited", ["UNIMECH.NS"]),
    ("Indo Farm Equipment Limited", ["INDOFARM.NS"]),
    ("Standard Glass Lining Technology Limited", ["STANDARD.NS", "STANDARDGL.NS"]),
    ("Quadrant Future Tek Limited", ["QUADRANT.NS", "QUADRANTFT.NS"]),
    ("Laxmi Dental Limited", ["LAXMIDNTL.NS", "LAXMIDENTAL.NS"]),
    ("Stallion India Fluorochemicals Limited", ["STALLION.NS", "STALLIONFL.NS"]),
    ("Denta Water and Infra Solutions Limited", ["DENTA.NS", "DENTAWATER.NS"]),
    ("Ather Energy Limited", ["ATHER.NS", "ATHERENGY.NS"]),
    ("Belrise Industries Limited", ["BELRISE.NS"]),
    ("Schloss Bangalore Limited (The Leela)", ["SCHLOSS.NS", "LEELA.NS"]),
    ("Aegis Vopak Terminals Limited", ["AEGISVOPAK.NS"]),
    ("Prostarm Info Systems Limited", ["PROSTARM.NS"]),
    ("Scoda Tubes Limited", ["SCODA.NS", "SCODATUBES.NS"]),
    ("Oswal Pumps Limited", ["OSWALPUMPS.NS", "OSWALPUMP.NS"]),
    ("Arisinfra Solutions Limited", ["ARISINFRA.NS"])
]

def search_ticker(name):
    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={requests.utils.quote(name)}&quotesCount=5"
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        r = requests.get(url, headers=headers, timeout=5)
        if r.status_code == 200:
            data = r.json()
            quotes = data.get('quotes', [])
            for q in quotes:
                sym = q.get('symbol', '')
                if sym.endswith('.NS') or sym.endswith('.BO'):
                    return sym
    except Exception as e:
        pass
    return None

results = []

for name, candidates in stock_names:
    found_sym = None
    df_hist = None
    
    # Try candidates first
    for sym in candidates:
        try:
            t = yf.Ticker(sym)
            h = t.history(period='max')
            if len(h) > 0:
                found_sym = sym
                df_hist = h
                break
        except Exception:
            pass
            
    # If not found, try search
    if not found_sym:
        searched = search_ticker(name)
        if searched:
            try:
                t = yf.Ticker(searched)
                h = t.history(period='max')
                if len(h) > 0:
                    found_sym = searched
                    df_hist = h
            except Exception:
                pass
                
    if found_sym:
        results.append({
            'name': name,
            'symbol': found_sym,
            'status': 'LISTED',
            'bars': len(df_hist),
            'first_date': df_hist.index[0].strftime('%Y-%m-%d'),
            'last_date': df_hist.index[-1].strftime('%Y-%m-%d'),
            'last_close': round(df_hist['Close'].iloc[-1], 2)
        })
    else:
        results.append({
            'name': name,
            'symbol': candidates[0] if candidates else 'N/A',
            'status': 'UNLISTED / PRE-IPO',
            'bars': 0,
            'first_date': '-',
            'last_date': '-',
            'last_close': 0.0
        })

res_df = pd.DataFrame(results)
print("=" * 100)
print(f"SEARCH RESULTS: {len(res_df)} COMPANIES CHECKED")
print("=" * 100)
print(res_df.to_string())
res_df.to_csv("new_strategy/new_stocks_status.csv", index=False)

