"""
Out-Of-Sample (OOS) IPO Data Fetcher & Ticker Resolver.
Resolves and downloads weekly OHLCV data for the 122 new IPO stocks.
"""
import yfinance as yf
import pandas as pd
import os
import json
import urllib.request
import urllib.parse

WORKSPACE = r"c:\Users\ASAD\Desktop\v42"
OOS_CACHE_DIR = os.path.join(WORKSPACE, "new_strategy", "oos_data_cache")
os.makedirs(OOS_CACHE_DIR, exist_ok=True)

OOS_STOCKS = [
    (1, "Krystal Integrated Services Limited"),
    (2, "KP Green Engineering Limited"),
    (3, "Chatha Foods Limited"),
    (4, "SRM Contractors Limited"),
    (5, "Trust Fintech Limited"),
    (6, "TAC Infosec Limited"),
    (7, "K2 Infragen Limited"),
    (8, "Yash Optics & Lens Limited"),
    (9, "Creative Graphics Solutions India Limited"),
    (10, "Aluwind Architectural Limited"),
    (11, "Bharti Hexacom Limited"),
    (12, "Teerth Gopicon Limited"),
    (13, "DCG Cables & Wires Limited"),
    (14, "Ramdevbaba Solvent Limited"),
    (15, "Vodafone Idea Limited"),
    (16, "JNK India Limited"),
    (17, "Emmforce Autotech Limited"),
    (18, "Storage Technologies & Automation Limited"),
    (19, "Indegene Limited"),
    (20, "TBO Tek Limited"),
    (21, "Aadhar Housing Finance Limited"),
    (22, "Energy-Mission Machineries (India) Limited"),
    (23, "Premier Roadlines Limited"),
    (24, "ABS Marine Services Limited"),
    (25, "Indian Emulsifiers Limited"),
    (26, "Go Digit General Insurance Limited"),
    (27, "Quest Laboratories Limited"),
    (28, "Rulka Electricals Limited"),
    (29, "AWFIS Space Solutions Limited"),
    (30, "Vilas Transcore Limited"),
    (31, "Beacon Trusteeship Limited"),
    (32, "Z-Tech (India) Limited"),
    (33, "Aimtron Electronics Limited"),
    (34, "TBI Corn Limited"),
    (35, "Kronox Lab Sciences Limited"),
    (36, "Le Travenues Technology Limited"),
    (37, "United Cotfab Limited"),
    (38, "GP Eco Solutions India Limited"),
    (39, "DEE Development Engineers Limited"),
    (40, "Akme Fintrade (India) Limited"),
    (41, "Durlax Top Surface Limited"),
    (42, "Gem Enviro Management Limited"),
    (43, "Dindigul Farm Product Limited"),
    (44, "Stanley Lifestyles Limited"),
    (45, "Shivalic Power Control Limited"),
    (46, "Mason Infratech Limited"),
    (47, "Sylvan Plyboard (India) Limited"),
    (48, "Allied Blenders and Distillers Limited"),
    (49, "Petro Carbon and Chemicals Limited"),
    (50, "Vraj Iron and Steel Limited"),
    (51, "Nephro Care India Limited"),
    (52, "Emcure Pharmaceuticals Limited"),
    (53, "Bansal Wire Industries Limited"),
    (54, "Dhansa Labs Limited"),
    (55, "Effwa Infra & Research Limited"),
    (56, "Ganesh Green Bharat Limited"),
    (57, "Sahaj Solar Limited"),
    (58, "Aelea Commodities Limited"),
    (59, "Three M Paper Boards Limited"),
    (60, "Tunwal E-Motors Limited"),
    (61, "Kataria Industries Limited"),
    (62, "Sanstar Limited"),
    (63, "Sar Televenture Limited"),
    (64, "RNFI Services Limited"),
    (65, "VVIP Infratech Limited"),
    (66, "Chetana Education Limited"),
    (67, "Aprameya Engineering Limited"),
    (68, "Trom Industries Limited"),
    (69, "Esprit Stones Limited"),
    (70, "Akums Drugs and Pharmaceuticals Limited"),
    (71, "Sathlokhar Synergys E&C Global Limited"),
    (72, "Ashapura Logistics Limited"),
    (73, "Utssav CZ Gold Jewels Limited"),
    (74, "Ceigall India Limited"),
    (75, "Afcom Holdings Limited"),
    (76, "Ola Electric Mobility Limited"),
    (77, "Unicommerce eSolutions Limited"),
    (78, "Brainbees Solutions Limited"),
    (79, "Aesthetik Engineers Limited"),
    (80, "Saraswati Saree Depot Limited"),
    (81, "Positron Energy Limited"),
    (82, "Sunlite Recycling Industries Limited"),
    (83, "Forcas Studio Limited"),
    (84, "Interarch Building Products Limited"),
    (85, "Orient Technologies Limited"),
    (86, "Premier Energies Limited"),
    (87, "Jay Bee Laminations Limited"),
    (88, "Indian Phosphate Limited"),
    (89, "Aeron Composite Limited"),
    (90, "Ecos (India) Mobility & Hospitality Limited"),
    (91, "Paramatrix Technologies Limited"),
    (92, "Baazar Style Retail Limited"),
    (93, "Gala Precision Engineering Limited"),
    (94, "Jeyyam Global Foods Limited"),
    (95, "Namo eWaste Management Limited"),
    (96, "Mach Conferences and Events Limited"),
    (97, "Shree Tirupati Balajee FIBC Limited"),
    (98, "My Mudra Fincorp Limited"),
    (99, "Vision Infra Equipment Solutions Limited"),
    (100, "Kross Limited"),
    (101, "Bajaj Housing Finance Limited"),
    (102, "Aditya Ultra Steel Limited"),
    (103, "Tolins Tyres Limited"),
    (104, "P N Gadgil Jewellers Limited"),
    (105, "Innomet Advanced Materials Limited"),
    (106, "Northern Arc Capital Limited"),
    (107, "Western Carriers (India) Limited"),
    (108, "Arkade Developers Limited"),
    (109, "Deccan Transcon Leasing Limited"),
    (110, "Envirotech Systems Limited"),
    (111, "Pelatro Limited"),
    (112, "OSEL Devices Limited"),
    (113, "Paramount Speciality Forgings Limited"),
    (114, "Phoenix Overseas Limited"),
    (115, "S D Retail Limited"),
    (116, "Rappid Valves (India) Limited"),
    (117, "Manba Finance Limited"),
    (118, "KRN Heat Exchanger and Refrigeration Limited"),
    (119, "Unilex Colours and Chemicals Limited"),
    (120, "TechEra Engineering (India) Limited"),
    (121, "Diffusion Engineers Limited"),
    (122, "Sahasra Electronic Solutions Limited")
]

# Seed of known tickers for major mainboard & SME IPOs
KNOWN_TICKERS = {
    "Krystal Integrated Services Limited": "KRYSTAL.NS",
    "KP Green Engineering Limited": "KPGREEN.BO",
    "Chatha Foods Limited": "CHATHA.BO",
    "SRM Contractors Limited": "SRM.NS",
    "Trust Fintech Limited": "TRUST.NS",
    "TAC Infosec Limited": "TAC.NS",
    "K2 Infragen Limited": "K2INFRA.NS",
    "Yash Optics & Lens Limited": "YASH.NS",
    "Creative Graphics Solutions India Limited": "CREATIVE.NS",
    "Aluwind Architectural Limited": "ALUWIND.NS",
    "Bharti Hexacom Limited": "BHARTIHEXA.NS",
    "Teerth Gopicon Limited": "TGOPICON.NS",
    "DCG Cables & Wires Limited": "DCG.NS",
    "Ramdevbaba Solvent Limited": "RBS.NS",
    "Vodafone Idea Limited": "IDEA.NS",
    "JNK India Limited": "JNKINDIA.NS",
    "Emmforce Autotech Limited": "EMMFORCE.BO",
    "Storage Technologies & Automation Limited": "STORAGE.BO",
    "Indegene Limited": "INDGN.NS",
    "TBO Tek Limited": "TBOTEK.NS",
    "Aadhar Housing Finance Limited": "AADHARHFC.NS",
    "Energy-Mission Machineries (India) Limited": "EMM.NS",
    "Premier Roadlines Limited": "PRL.NS",
    "ABS Marine Services Limited": "ABSMARINE.NS",
    "Indian Emulsifiers Limited": "IEL.NS",
    "Go Digit General Insurance Limited": "GODIGIT.NS",
    "Quest Laboratories Limited": "QUEST.NS",
    "Rulka Electricals Limited": "RULKA.NS",
    "AWFIS Space Solutions Limited": "AWFIS.NS",
    "Vilas Transcore Limited": "VILAS.NS",
    "Beacon Trusteeship Limited": "BEACON.NS",
    "Z-Tech (India) Limited": "ZTECH.NS",
    "Aimtron Electronics Limited": "AIMTRON.NS",
    "TBI Corn Limited": "TBICORN.NS",
    "Kronox Lab Sciences Limited": "KRONOX.NS",
    "Le Travenues Technology Limited": "IXIGO.NS",
    "United Cotfab Limited": "COTFAB.BO",
    "GP Eco Solutions India Limited": "GPECO.NS",
    "DEE Development Engineers Limited": "DEEDEV.NS",
    "Akme Fintrade (India) Limited": "AFIL.NS",
    "Durlax Top Surface Limited": "DURLAX.NS",
    "Gem Enviro Management Limited": "GEMENVIRO.BO",
    "Dindigul Farm Product Limited": "ENNORE.BO",
    "Stanley Lifestyles Limited": "STANLEY.NS",
    "Shivalic Power Control Limited": "SHIVALIC.NS",
    "Mason Infratech Limited": "MASON.NS",
    "Sylvan Plyboard (India) Limited": "SYLVAN.NS",
    "Allied Blenders and Distillers Limited": "ABDL.NS",
    "Petro Carbon and Chemicals Limited": "PETROCARBON.NS",
    "Vraj Iron and Steel Limited": "VRAJ.NS",
    "Nephro Care India Limited": "NEPHROCARE.NS",
    "Emcure Pharmaceuticals Limited": "EMCURE.NS",
    "Bansal Wire Industries Limited": "BANSALWIRE.NS",
    "Dhansa Labs Limited": "DHANSA.NS",
    "Effwa Infra & Research Limited": "EFFWA.NS",
    "Ganesh Green Bharat Limited": "GANESH.NS",
    "Sahaj Solar Limited": "SAHAJ.NS",
    "Aelea Commodities Limited": "AELEA.BO",
    "Three M Paper Boards Limited": "THREEM.BO",
    "Tunwal E-Motors Limited": "TUNWAL.NS",
    "Kataria Industries Limited": "KATARIA.NS",
    "Sanstar Limited": "SANSTAR.NS",
    "Sar Televenture Limited": "SARTELE.NS",
    "RNFI Services Limited": "RNFI.NS",
    "VVIP Infratech Limited": "VVIP.NS",
    "Chetana Education Limited": "CHETANA.NS",
    "Aprameya Engineering Limited": "APRAMEYA.BO",
    "Trom Industries Limited": "TROM.NS",
    "Esprit Stones Limited": "ESPRIT.NS",
    "Akums Drugs and Pharmaceuticals Limited": "AKUMS.NS",
    "Sathlokhar Synergys E&C Global Limited": "SATHLOKHAR.NS",
    "Ashapura Logistics Limited": "ASHAPURA.NS",
    "Utssav CZ Gold Jewels Limited": "UTSSAV.NS",
    "Ceigall India Limited": "CEIGALL.NS",
    "Afcom Holdings Limited": "AFCOM.BO",
    "Ola Electric Mobility Limited": "OLAELEC.NS",
    "Unicommerce eSolutions Limited": "UNICOMM.NS",
    "Brainbees Solutions Limited": "FIRSTCRY.NS",
    "Aesthetik Engineers Limited": "AESTHETIK.NS",
    "Saraswati Saree Depot Limited": "SARASWATI.NS",
    "Positron Energy Limited": "POSITRON.NS",
    "Sunlite Recycling Industries Limited": "SUNLITE.NS",
    "Forcas Studio Limited": "FORCAS.NS",
    "Interarch Building Products Limited": "INTERARCH.NS",
    "Orient Technologies Limited": "ORIENTTECH.NS",
    "Premier Energies Limited": "PREMIERENE.NS",
    "Jay Bee Laminations Limited": "JAYBEE.NS",
    "Indian Phosphate Limited": "IPHL.NS",
    "Aeron Composite Limited": "AERON.NS",
    "Ecos (India) Mobility & Hospitality Limited": "ECOSMOBLTY.NS",
    "Paramatrix Technologies Limited": "PARAMATRIX.BO",
    "Baazar Style Retail Limited": "STYLEBAAZA.NS",
    "Gala Precision Engineering Limited": "GALAPREC.NS",
    "Jeyyam Global Foods Limited": "JEYYAM.NS",
    "Namo eWaste Management Limited": "NAMO.NS",
    "Mach Conferences and Events Limited": "MACH.BO",
    "Shree Tirupati Balajee FIBC Limited": "TIRUPATIBL.NS",
    "My Mudra Fincorp Limited": "MYMUDRA.NS",
    "Vision Infra Equipment Solutions Limited": "VISION.NS",
    "Kross Limited": "KROSS.NS",
    "Bajaj Housing Finance Limited": "BAJAJHFL.NS",
    "Aditya Ultra Steel Limited": "ADITYA.NS",
    "Tolins Tyres Limited": "TOLINS.NS",
    "P N Gadgil Jewellers Limited": "PNGJL.NS",
    "Innomet Advanced Materials Limited": "INNOMET.NS",
    "Northern Arc Capital Limited": "NORTHARC.NS",
    "Western Carriers (India) Limited": "WESTLIFE.NS",
    "Arkade Developers Limited": "ARKADE.NS",
    "Deccan Transcon Leasing Limited": "DECCAN.NS",
    "Envirotech Systems Limited": "ENVIROTECH.NS",
    "Pelatro Limited": "PELATRO.NS",
    "OSEL Devices Limited": "OSEL.NS",
    "Paramount Speciality Forgings Limited": "PARAMOUNT.NS",
    "Phoenix Overseas Limited": "PHOENIX.NS",
    "S D Retail Limited": "SDRETAIL.NS",
    "Rappid Valves (India) Limited": "RAPPID.BO",
    "Manba Finance Limited": "MANBA.NS",
    "KRN Heat Exchanger and Refrigeration Limited": "KRN.NS",
    "Unilex Colours and Chemicals Limited": "UNILEX.NS",
    "TechEra Engineering (India) Limited": "TECHERA.NS",
    "Diffusion Engineers Limited": "DIFFUSION.NS",
    "Sahasra Electronic Solutions Limited": "SAHASRA.NS"
}

def search_yahoo_ticker(query):
    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={urllib.parse.quote(query)}&quotesCount=5"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            quotes = data.get('quotes', [])
            for q in quotes:
                sym = q.get('symbol', '')
                if sym.endswith('.NS') or sym.endswith('.BO'):
                    return sym
    except Exception:
        pass
    return None

def fetch_and_cache_all():
    resolved = []
    failed = []
    
    print(f"Resolving and fetching weekly data for {len(OOS_STOCKS)} OOS IPO stocks...")
    
    for num, name in OOS_STOCKS:
        ticker = KNOWN_TICKERS.get(name)
        df = None
        
        # 1. Try known ticker
        if ticker:
            try:
                t = yf.Ticker(ticker)
                cand_df = t.history(start="2024-01-01", interval="1wk")
                if len(cand_df) >= 2:
                    df = cand_df
            except Exception:
                df = None
                
        # 2. Try alternate exchange (.NS <-> .BO)
        if df is None and ticker:
            alt = ticker.replace(".NS", ".BO") if ".NS" in ticker else ticker.replace(".BO", ".NS")
            try:
                t = yf.Ticker(alt)
                cand_df = t.history(start="2024-01-01", interval="1wk")
                if len(cand_df) >= 2:
                    ticker = alt
                    df = cand_df
            except Exception:
                pass
                
        # 3. Dynamic search on Yahoo Finance
        if df is None:
            clean_name = name.replace(" Limited", "").replace(" (India)", "")
            found_sym = search_yahoo_ticker(clean_name)
            if not found_sym:
                words = clean_name.split()[:2]
                found_sym = search_yahoo_ticker(" ".join(words))
                
            if found_sym:
                try:
                    t = yf.Ticker(found_sym)
                    cand_df = t.history(start="2024-01-01", interval="1wk")
                    if len(cand_df) >= 2:
                        ticker = found_sym
                        df = cand_df
                except Exception:
                    pass

        if df is not None and len(df) >= 2:
            df = df.reset_index()
            df.columns = [c.lower() for c in df.columns]
            date_col = 'date' if 'date' in df.columns else df.columns[0]
            df.rename(columns={date_col: 'date'}, inplace=True)
            df = df[['date', 'open', 'high', 'low', 'close', 'volume']]
            
            # Save CSV
            csv_path = os.path.join(OOS_CACHE_DIR, f"{ticker}.csv")
            df.to_csv(csv_path, index=False)
            
            resolved.append({"num": num, "name": name, "ticker": ticker, "bars": len(df)})
            print(f"[{num:03d}/122] OK: {name[:32]:<32} -> {ticker:<16} ({len(df)} bars)")
        else:
            failed.append({"num": num, "name": name, "candidate": ticker})
            print(f"[{num:03d}/122] FAILED: {name[:32]:<32} (Candidate: {ticker})")
            
    manifest_path = os.path.join(WORKSPACE, "new_strategy", "oos_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump({"resolved": resolved, "failed": failed}, f, indent=2)
        
    print("\n" + "=" * 80)
    print(f"OOS Fetch Complete: {len(resolved)} RESOLVED, {len(failed)} FAILED")
    print("=" * 80)

if __name__ == '__main__':
    fetch_and_cache_all()
