"""Fetch new mainboard listings from Yahoo Finance and write a manifest the engine can load.

Input: the user's list of non-SME listings (name, listing date). For each: find the ticker with yf.Search
(NSE preferred, BSE fallback), download daily bars (auto_adjust=False), and verify
  - first bar date == listing date (otherwise the ticker is wrong or the history is incomplete)
  - lot-trading test: GCD of daily volumes over the first 60 bars < 100 (SME listings trade in fixed lots)
Output: data/ohlcv_daily_oos_2026q4/<SYM>.csv and data/manifests/oos_2026q4_listings.csv
"""
import math, os, sys, time
from functools import reduce
import pandas as pd
import yfinance as yf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, 'data', 'ohlcv_daily_oos_2026q4')
MANIFEST = os.path.join(ROOT, 'data', 'manifests', 'oos_2026q4_listings.csv')
SOURCE = 'user-provided list (non-SME listings 24 Sep - 15 Dec 2026, screenshots of 10 Dec 2026)'

LISTINGS = [  # (name as shown, listing date); 'today'/'yesterday'/'tomorrow' resolved against the screenshot date
    ('Sonaselection India', '2026-09-24'), ('Varmora Granito', '2026-09-29'), ('Armee Infotech', '2026-09-30'),
    ('Adroit Industries', '2026-09-30'), ('Swastika Infra', '2026-09-30'), ('Elevate Campuses', '2026-09-30'),
    ('A-One Steels', '2026-10-01'), ('Moneyview', '2026-10-01'), ('German Green Steel', '2026-10-05'),
    ('Runwal Enterprises', '2026-10-05'), ('AceVector', '2026-10-05'), ('Orient Cables', '2026-10-05'),
    ('Shah Investor', '2026-10-06'), ('SRIT India', '2026-10-06'), ('Nityas Gems & Jewellery', '2026-10-08'),
    ('Vishal Nirmiti', '2026-10-08'), ('HD Fire Protect', '2026-10-21'), ('Fusion CX', '2026-10-22'),
    ('Tonbo Imaging', '2026-10-23'), ('Sahajanand Medical', '2026-10-23'), ('Zetwerk Manufacturing', '2026-10-23'),
    ('Bonfiglioli Transmissions', '2026-10-23'), ('Jio Platforms', '2026-10-28'), ('Paras Healthcare', '2026-10-28'),
    ('EAAA India', '2026-11-02'), ('BLS Polymers', '2026-11-03'), ('SFC Environmental', '2026-11-03'),
    ('M. K. Sons Fine', '2026-11-04'), ('Bombay Coated', '2026-11-05'), ('Crystal Crop', '2026-11-26'),
    ('Mahanadi Coalfields', '2026-11-27'), ('Foodlink F&B', '2026-12-03'), ('Matangi Rubber', '2026-12-08'),
    ('Monomark Engineering', '2026-12-09'), ('Swara Baby Products', '2026-12-09'), ('Encube Ethicals', '2026-12-10'),
    ('Integris Medtech', '2026-12-11'), ('Travelstack Tech', '2026-12-11'), ('TMC Transformers India', '2026-12-11'),
    ('Shree Balajee Tapes & Packaging', '2026-12-11'), ('Shreyas', '2026-12-14'), ('Gujarat Victory Forgings', '2026-12-14'),
    ('Yogiraj Powertech', '2026-12-14'), ('Cloud Interiors', '2026-12-14'), ('Mehta Hitech', '2026-12-15'),
    ('Milestone Gears', '2026-12-15'), ('Mother Agri Food', '2026-12-15'),
]
MANUAL = {}   # name -> ticker, for names where the search picks the wrong company (filled after review)


def search(name):
    if name in MANUAL:
        return MANUAL[name]
    try:
        q = yf.Search(name, max_results=10).quotes
    except Exception:
        return None
    for suf in ['.NS', '.BO']:
        for x in q:
            if str(x.get('symbol', '')).endswith(suf):
                return x['symbol']
    return None


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = []
    for name, listed in LISTINGS:
        rec = dict(symbol='', name=name, listed=listed, first_bar='', bars=0, vol_gcd=None, status='', daily_file='', source=SOURCE)
        if pd.Timestamp(listed) > pd.Timestamp.today().normalize():
            rec['status'] = 'not listed yet'; rows.append(rec); continue
        tk = search(name); time.sleep(1)
        if not tk:
            rec['status'] = 'no ticker found'; rows.append(rec); continue
        rec['symbol'] = tk
        d = yf.download(tk, start=(pd.Timestamp(listed) - pd.Timedelta(days=10)).strftime('%Y-%m-%d'), auto_adjust=False,
                        progress=False)
        time.sleep(1)
        if d is None or d.empty:
            rec['status'] = 'no price data'; rows.append(rec); continue
        if isinstance(d.columns, pd.MultiIndex):
            d.columns = d.columns.get_level_values(0)
        d = d.reset_index().rename(columns=str.lower)[['date', 'open', 'high', 'low', 'close', 'volume']].dropna()
        rec['first_bar'] = d.date.iloc[0].strftime('%Y-%m-%d'); rec['bars'] = len(d)
        vols = [int(v) for v in d.volume.head(60) if v > 0]
        rec['vol_gcd'] = reduce(math.gcd, vols) if vols else None
        if rec['first_bar'] != listed:
            rec['status'] = 'first bar != listing date (check ticker)'
        elif rec['vol_gcd'] and rec['vol_gcd'] >= 100:
            rec['status'] = 'excluded: SME lot-trading signature'
        else:
            rec['status'] = 'included'
        f = os.path.join(OUT_DIR, tk + '.csv'); d.to_csv(f, index=False)
        rec['daily_file'] = os.path.relpath(f, ROOT).replace('\\', '/')
        rows.append(rec)
        print(f'{name:34s} {listed} -> {tk:16s} first {rec["first_bar"]} bars {rec["bars"]:3d} gcd {rec["vol_gcd"]} | {rec["status"]}', flush=True)
    m = pd.DataFrame(rows)
    m.to_csv(MANIFEST, index=False)
    print(m.status.value_counts().to_string())


if __name__ == '__main__':
    main()
