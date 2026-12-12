import os
import json
import yfinance as yf
import pandas as pd

WORKSPACE = r"c:\Users\ASAD\Desktop\v42"
OOS_CACHE_DIR = os.path.join(WORKSPACE, "new_strategy", "oos_data_cache")

REMAINING_TICKERS = {
    8: ("Yash Optics & Lens Limited", "YASHOPTICS.NS"),
    12: ("Teerth Gopicon Limited", "TGL.NS"),
    22: ("Energy-Mission Machineries (India) Limited", "EMMIL.NS"),
    23: ("Premier Roadlines Limited", "PRLIND.NS"),
    25: ("Indian Emulsifiers Limited", "IEML.NS"),
    27: ("Quest Laboratories Limited", "QUESTLAB.NS"),
    34: ("TBI Corn Limited", "TBI.NS"),
    45: ("Shivalic Power Control Limited", "SPCL.NS"),
    47: ("Sylvan Plyboard (India) Limited", "SYLVANPLY.NS"),
    49: ("Petro Carbon and Chemicals Limited", "PCCL.NS"),
    54: ("Dhansa Labs Limited", "DHANSA.NS"),
    56: ("Ganesh Green Bharat Limited", "GGBL.NS"),
    61: ("Kataria Industries Limited", "KATARIA.NS"),
    64: ("RNFI Services Limited", "RNFI.NS"),
    66: ("Chetana Education Limited", "CHETANA.NS"),
    67: ("Aprameya Engineering Limited", "APRAMEYA.NS"),
    68: ("Trom Industries Limited", "TROM.NS"),
    69: ("Esprit Stones Limited", "ESPRIT.NS"),
    71: ("Sathlokhar Synergys E&C Global Limited", "SSEGL.NS"),
    72: ("Ashapura Logistics Limited", "ASHALOG.NS"),
    73: ("Utssav CZ Gold Jewels Limited", "UTSSAV.NS"),
    79: ("Aesthetik Engineers Limited", "AESTHETIK.NS"),
    81: ("Positron Energy Limited", "POSITRON.NS"),
    82: ("Sunlite Recycling Industries Limited", "SUNLITE.NS"),
    83: ("Forcas Studio Limited", "FORCAS.NS"),
    87: ("Jay Bee Laminations Limited", "JAYBEE.NS"),
    88: ("Indian Phosphate Limited", "IPHL.NS"),
    89: ("Aeron Composite Limited", "AERON.NS"),
    91: ("Paramatrix Technologies Limited", "PARAMATRIX.NS"),
    94: ("Jeyyam Global Foods Limited", "JEYYAM.NS"),
    95: ("Namo eWaste Management Limited", "NAMOEWASTE.NS"),
    97: ("Shree Tirupati Balajee FIBC Limited", "BALAJEE.NS"),
    98: ("My Mudra Fincorp Limited", "MYMUDRA.NS"),
    99: ("Vision Infra Equipment Solutions Limited", "VIESL.NS"),
    105: ("Innomet Advanced Materials Limited", "INNOMET.NS"),
    107: ("Western Carriers (India) Limited", "WCIL.NS"),
    110: ("Envirotech Systems Limited", "ENVIRO.NS"),
    111: ("Pelatro Limited", "PELATRO.NS"),
    112: ("OSEL Devices Limited", "OSELDEVICE.NS"),
    113: ("Paramount Speciality Forgings Limited", "PSFL.NS"),
    114: ("Phoenix Overseas Limited", "PHOGLOBAL.NS"),
    115: ("S D Retail Limited", "SDREAMS.NS"),
    116: ("Rappid Valves (India) Limited", "RAPPID.NS"),
    119: ("Unilex Colours and Chemicals Limited", "UNILEX.NS"),
    120: ("TechEra Engineering (India) Limited", "TECHERA.NS"),
    122: ("Sahasra Electronic Solutions Limited", "SAHASRA.NS")
}

def fetch_remaining():
    manifest_path = os.path.join(WORKSPACE, "new_strategy", "oos_manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    # Remove WESTLIFE.NS if present in resolved
    manifest["resolved"] = [x for x in manifest["resolved"] if x["ticker"] != "WESTLIFE.NS"]
    
    # Also delete westlife CSV if exists
    westlife_csv = os.path.join(OOS_CACHE_DIR, "WESTLIFE.NS.csv")
    if os.path.exists(westlife_csv):
        os.remove(westlife_csv)

    existing_nums = {x["num"] for x in manifest["resolved"]}

    newly_resolved = []
    still_failed = []

    print(f"Attempting to resolve {len(REMAINING_TICKERS)} specific tickers...")
    for num, (name, ticker) in REMAINING_TICKERS.items():
        df = None
        try:
            t = yf.Ticker(ticker)
            cand_df = t.history(start="2024-01-01", interval="1wk")
            if len(cand_df) >= 2:
                df = cand_df
        except Exception:
            pass

        if df is None:
            # Try alternate exchange (.BO)
            alt = ticker.replace(".NS", ".BO") if ".NS" in ticker else ticker.replace(".BO", ".NS")
            try:
                t = yf.Ticker(alt)
                cand_df = t.history(start="2024-01-01", interval="1wk")
                if len(cand_df) >= 2:
                    ticker = alt
                    df = cand_df
            except Exception:
                pass

        if df is not None and len(df) >= 2:
            df = df.reset_index()
            df.columns = [c.lower() for c in df.columns]
            date_col = 'date' if 'date' in df.columns else df.columns[0]
            df.rename(columns={date_col: 'date'}, inplace=True)
            df = df[['date', 'open', 'high', 'low', 'close', 'volume']]
            csv_path = os.path.join(OOS_CACHE_DIR, f"{ticker}.csv")
            df.to_csv(csv_path, index=False)
            
            entry = {"num": num, "name": name, "ticker": ticker, "bars": len(df)}
            manifest["resolved"].append(entry)
            newly_resolved.append(entry)
            print(f"[{num:03d}/122] RESOLVED: {name[:30]:<30} -> {ticker:<16} ({len(df)} bars)")
        else:
            still_failed.append({"num": num, "name": name, "candidate": ticker})
            print(f"[{num:03d}/122] STILL FAILED: {name[:30]:<30} (Tried: {ticker})")

    # Update manifest
    # Re-sort resolved by num
    manifest["resolved"] = sorted(manifest["resolved"], key=lambda x: x["num"])
    manifest["failed"] = still_failed
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print("\n" + "=" * 80)
    print(f"TOTAL RESOLVED: {len(manifest['resolved'])} / 122")
    print(f"TOTAL FAILED:   {len(manifest['failed'])} / 122")
    print("=" * 80)

if __name__ == '__main__':
    fetch_remaining()
