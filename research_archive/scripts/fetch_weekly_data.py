"""
Ticker resolution script for the 85 IPO stocks.
Resolves company names to NSE/BSE tickers on Yahoo Finance.
"""
import yfinance as yf
import pandas as pd
import json
import os

STOCKS_RAW = [
    (1, "Cello World", "06 Nov 2023", 14313),
    (2, "Transteel Seating", "06 Nov 2023", 141),
    (3, "Honasa Consumer", "07 Nov 2023", 10524),
    (4, "ESAF Small Finance Bank", "10 Nov 2023", 3089),
    (5, "Laxmi Goldorna", "10 Nov 2023", 282),
    (6, "Micropro Software", "10 Nov 2023", 116),
    (7, "Protean eGov Technologies", "13 Nov 2023", 3211),
    (8, "ASK Automotive", "15 Nov 2023", 5559),
    (9, "Baba Food Processing", "15 Nov 2023", 124),
    (10, "ROX Hi-Tech", "16 Nov 2023", 190),
    (11, "Kalyani Cast-Tech", "17 Nov 2023", 100),
    (12, "Indian Renewable Energy Development Agency", "29 Nov 2023", 8601),
    (13, "Gandhar Oil Refinery", "30 Nov 2023", 1654),
    (14, "Tata Technologies", "30 Nov 2023", 20283),
    (15, "Fedbank Financial Services", "30 Nov 2023", 5207),
    (16, "Flair Writing Industries", "01 Dec 2023", 3204),
    (17, "Swashthik Plascon", "05 Dec 2023", 151),
    (18, "Amic Forging", "06 Dec 2023", 132),
    (19, "Graphisads", "13 Dec 2023", 203),
    (20, "Accent Microcell", "15 Dec 2023", 295),
    (21, "SJ Logistics", "19 Dec 2023", 181),
    (22, "DOMS Industries", "20 Dec 2023", 4794),
    (23, "India Shelter Finance", "20 Dec 2023", 5295),
    (24, "Inox India", "21 Dec 2023", 5990),
    (25, "Muthoot Microfin", "26 Dec 2023", 4961),
    (26, "Motisons Jewellers", "26 Dec 2023", 541),
    (27, "Suraj Estate Developers", "26 Dec 2023", 1597),
    (28, "Shanti Spintex", "27 Dec 2023", 118),
    (29, "RBZ Jewellers", "27 Dec 2023", 400),
    (30, "Credo Brands", "27 Dec 2023", 1819),
    (31, "Happy Forgings", "27 Dec 2023", 8007),
    (32, "Electro Force", "27 Dec 2023", 218),
    (33, "Azad Engineering", "28 Dec 2023", 3098),
    (34, "Innova Captab", "29 Dec 2023", 2564),
    (35, "Supreme Power Equipment", "29 Dec 2023", 162),
    (36, "Sameera Agro", "01 Jan 2024", 214),
    (37, "Akanksha Power", "03 Jan 2024", 102),
    (38, "Kaushalya Logistics", "08 Jan 2024", 139),
    (39, "Jyoti CNC Automation", "16 Jan 2024", 7528),
    (40, "IBL Finance", "16 Jan 2024", 126),
    (41, "New Swan Multitech", "18 Jan 2024", 126),
    (42, "Australian Premium Solar", "18 Jan 2024", 107),
    (43, "Medi Assist Healthcare Services", "23 Jan 2024", 2941),
    (44, "Epack Durable", "30 Jan 2024", 2207),
    (45, "Konstelec Engineers", "30 Jan 2024", 106),
    (46, "Addictive Learning Technology", "30 Jan 2024", 223),
    (47, "Nova Agritech", "31 Jan 2024", 379),
    (48, "Delaplex", "02 Feb 2024", 175),
    (49, "Megatherm Induction", "05 Feb 2024", 203),
    (50, "BLS E-Services", "06 Feb 2024", 1227),
    (51, "Baweja Studios", "06 Feb 2024", 332),
    (52, "Apeejay Surrendra Park Hotels", "12 Feb 2024", 3307),
    (53, "Italian Edibles", "12 Feb 2024", 100),
    (54, "Jana Small Finance Bank", "14 Feb 2024", 4330),
    (55, "Rashi Peripherals", "14 Feb 2024", 2049),
    (56, "Capital Small Finance Bank", "14 Feb 2024", 2109),
    (57, "Alpex Solar", "15 Feb 2024", 281),
    (58, "Entero Healthcare Solutions", "16 Feb 2024", 5472),
    (59, "Wise Travel India", "19 Feb 2024", 350),
    (60, "Vibhor Steel Tubes", "20 Feb 2024", 286),
    (61, "Atmastco", "23 Feb 2024", 190),
    (62, "Thaai Casting", "23 Feb 2024", 178),
    (63, "Esconet Technologies", "23 Feb 2024", 104),
    (64, "Interiors & More", "23 Feb 2024", 159),
    (65, "Zenith Drugs", "27 Feb 2024", 136),
    (66, "Deem Roll-Tech", "27 Feb 2024", 108),
    (67, "Juniper Hotels", "28 Feb 2024", 8010),
    (68, "GPT Healthcare", "29 Feb 2024", 1526),
    (69, "Sadhav Shipping", "01 Mar 2024", 136),
    (70, "Owais Metal and Mineral Processing", "04 Mar 2024", 158),
    (71, "Purv Flexipack", "05 Mar 2024", 149),
    (72, "Exicom Tele-Systems", "05 Mar 2024", 1716),
    (73, "Platinum Industries", "05 Mar 2024", 939),
    (74, "Mukka Proteins", "07 Mar 2024", 840),
    (75, "M.V.K. Agro Food Product", "07 Mar 2024", 186),
    (76, "R K Swamy", "12 Mar 2024", 1454),
    (77, "Indus Infra Trust", "12 Mar 2024", 4429),
    (78, "J.G. Chemicals", "13 Mar 2024", 866),
    (79, "Sona Machinery", "13 Mar 2024", 196),
    (80, "Shree Karni Fabcom", "14 Mar 2024", 161),
    (81, "Gopal Snacks", "14 Mar 2024", 4997),
    (82, "Pune e-Stock Broking", "15 Mar 2024", 130),
    (83, "Pratham EPC Projects", "18 Mar 2024", 133),
    (84, "Popular Vehicles & Services", "19 Mar 2024", 2100),
    (85, "AVP Infracon", "20 Mar 2024", 187)
]

# Manual seed of known common ticker symbols for these IPOs
KNOWN_TICKERS = {
    "Cello World": "CELLO.NS",
    "Transteel Seating": "TRANSTEEL.BO",
    "Honasa Consumer": "HONASA.NS",
    "ESAF Small Finance Bank": "ESAFSFB.NS",
    "Laxmi Goldorna": "LGHL.NS",
    "Micropro Software": "MICROPRO.BO",
    "Protean eGov Technologies": "PROTEAN.NS",
    "ASK Automotive": "ASKAUTOLTD.NS",
    "Baba Food Processing": "BABAFOOD.BO",
    "ROX Hi-Tech": "ROX.NS",
    "Kalyani Cast-Tech": "KALYANI.BO",
    "Indian Renewable Energy Development Agency": "IREDA.NS",
    "Gandhar Oil Refinery": "GANDHAR.NS",
    "Tata Technologies": "TATATECH.NS",
    "Fedbank Financial Services": "FEDFINA.NS",
    "Flair Writing Industries": "FLAIR.NS",
    "Swashthik Plascon": "SWASHTHIK.BO",
    "Amic Forging": "AMIC.BO",
    "Graphisads": "GRAPHISAD.BO",
    "Accent Microcell": "ACCENTMIC.NS",
    "SJ Logistics": "SJLOGISTIC.NS",
    "DOMS Industries": "DOMS.NS",
    "India Shelter Finance": "INDIASHLTR.NS",
    "Inox India": "INOXINDIA.NS",
    "Muthoot Microfin": "MUTHOOTMF.NS",
    "Motisons Jewellers": "MOTISONS.NS",
    "Suraj Estate Developers": "SURAJEST.NS",
    "Shanti Spintex": "SHANTISPNT.BO",
    "RBZ Jewellers": "RBZJEWEL.NS",
    "Credo Brands": "MUFTI.NS",
    "Happy Forgings": "HAPPYFORGE.NS",
    "Electro Force": "EFORCE.NS",
    "Azad Engineering": "AZAD.NS",
    "Innova Captab": "INNOVACAP.NS",
    "Supreme Power Equipment": "SUPREMEPWR.NS",
    "Sameera Agro": "SAMEERA.BO",
    "Akanksha Power": "AKANKSHA.NS",
    "Kaushalya Logistics": "KLL.NS",
    "Jyoti CNC Automation": "JYOTICNC.NS",
    "IBL Finance": "IBLFL.BO",
    "New Swan Multitech": "NEWSWAN.BO",
    "Australian Premium Solar": "APS.NS",
    "Medi Assist Healthcare Services": "MEDIASSIST.NS",
    "Epack Durable": "EPACK.NS",
    "Konstelec Engineers": "KONSTELEC.NS",
    "Addictive Learning Technology": "LAWSIKHO.NS",
    "Nova Agritech": "NOVAAGRI.NS",
    "Delaplex": "DELAPLEX.NS",
    "Megatherm Induction": "MEGATHERM.NS",
    "BLS E-Services": "BLSE.NS",
    "Baweja Studios": "BAWEJA.BO",
    "Apeejay Surrendra Park Hotels": "PARKHTLS.NS",
    "Italian Edibles": "ITALIANE.BO",
    "Jana Small Finance Bank": "JSFB.NS",
    "Rashi Peripherals": "RPTECH.NS",
    "Capital Small Finance Bank": "CAPITALSFB.NS",
    "Alpex Solar": "ALPEXSOLAR.NS",
    "Entero Healthcare Solutions": "ENTERO.NS",
    "Wise Travel India": "WTICAB.BO",
    "Vibhor Steel Tubes": "VIBHOR.NS",
    "Atmastco": "ATMASTCO.NS",
    "Thaai Casting": "THAAI.NS",
    "Esconet Technologies": "ESCONET.NS",
    "Interiors & More": "INM.BO",
    "Zenith Drugs": "ZENITHDRUG.NS",
    "Deem Roll-Tech": "DEEM.NS",
    "Juniper Hotels": "JUNIPER.NS",
    "GPT Healthcare": "GPTHEALTH.NS",
    "Sadhav Shipping": "SADHAV.NS",
    "Owais Metal and Mineral Processing": "OWAIS.NS",
    "Purv Flexipack": "PURV.NS",
    "Exicom Tele-Systems": "EXICOM.NS",
    "Platinum Industries": "PLATIND.NS",
    "Mukka Proteins": "MUKKA.NS",
    "M.V.K. Agro Food Product": "MVKAGRO.NS",
    "R K Swamy": "RKSWAMY.NS",
    "Indus Infra Trust": "INDUSINVIT.BO",
    "J.G. Chemicals": "JGCHEM.NS",
    "Sona Machinery": "SONAMAC.NS",
    "Shree Karni Fabcom": "SKFABCOM.NS",
    "Gopal Snacks": "GOPAL.NS",
    "Pune e-Stock Broking": "PESB.BO",
    "Pratham EPC Projects": "PRATHAM.NS",
    "Popular Vehicles & Services": "PVSL.NS",
    "AVP Infracon": "AVP.NS"
}

def verify_and_cache():
    os.makedirs(r"c:\Users\ASAD\Desktop\v42\new_strategy\data_cache", exist_ok=True)
    cache_dir = r"c:\Users\ASAD\Desktop\v42\new_strategy\data_cache"
    
    resolved = []
    failed = []
    
    print(f"Verifying {len(STOCKS_RAW)} stocks on Yahoo Finance...")
    
    for item in STOCKS_RAW:
        num, name, ldate, mcap = item
        ticker = KNOWN_TICKERS.get(name)
        
        df = None
        # Try primary ticker
        if ticker:
            try:
                t = yf.Ticker(ticker)
                # fetch weekly data from 2023-10-01 to present
                df = t.history(start="2023-10-01", interval="1wk")
                if len(df) >= 3:
                    print(f"[{num:02d}/85] OK: {name:<35} -> {ticker:<15} ({len(df)} weekly bars)")
                else:
                    df = None
            except Exception as e:
                df = None
        
        # If primary failed, try search / fallback .BO or .NS
        if df is None:
            # Try alternate extension if ticker was provided
            candidates = []
            if ticker:
                alt = ticker.replace(".NS", ".BO") if ".NS" in ticker else ticker.replace(".BO", ".NS")
                candidates.append(alt)
            
            # Try some common search terms
            clean_word = name.split()[0].upper()
            candidates.extend([f"{clean_word}.NS", f"{clean_word}.BO"])
            
            found = False
            for cand in candidates:
                try:
                    t = yf.Ticker(cand)
                    cand_df = t.history(start="2023-10-01", interval="1wk")
                    if len(cand_df) >= 3:
                        ticker = cand
                        df = cand_df
                        found = True
                        print(f"[{num:02d}/85] FALLBACK OK: {name:<35} -> {ticker:<15} ({len(df)} weekly bars)")
                        break
                except Exception:
                    pass
            
            if not found:
                print(f"[{num:02d}/85] FAILED: {name:<35} (Candidate: {ticker})")
                failed.append((num, name, ldate, mcap, ticker))
                continue

        # Clean dataframe and save to cache
        df = df.reset_index()
        # Rename standard columns
        df.columns = [c.lower() for c in df.columns]
        date_col = 'date' if 'date' in df.columns else df.columns[0]
        df.rename(columns={date_col: 'date'}, inplace=True)
        # Keep essential columns
        df = df[['date', 'open', 'high', 'low', 'close', 'volume']]
        
        csv_path = os.path.join(cache_dir, f"{ticker}.csv")
        df.to_csv(csv_path, index=False)
        
        resolved.append({
            "num": num,
            "name": name,
            "ticker": ticker,
            "listing_date": ldate,
            "mcap": mcap,
            "cache_file": csv_path,
            "total_bars": len(df)
        })
    
    # Save resolution manifest
    manifest_path = r"c:\Users\ASAD\Desktop\v42\new_strategy\stock_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump({"resolved": resolved, "failed": failed}, f, indent=2)
        
    print("\n" + "="*80)
    print(f"Resolution complete: {len(resolved)} resolved, {len(failed)} failed.")
    print("="*80)
    if failed:
        print("Failed stocks to investigate:")
        for f_item in failed:
            print(f_item)

if __name__ == "__main__":
    verify_and_cache()
