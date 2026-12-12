"""Collect final IPO subscription by investor category from NSE (issue-information data).

For each universe symbol: GET /api/ipo-detail?symbol=<SYM>&series=EQ (the data behind NSE's public
"Issue Information" page; robots.txt allows it). Raw JSON is cached in data/raw/nse_ipo/<SYM>.json, so each
symbol is requested at most once. Renamed stocks: if the current symbol has no bid data, fall back to the
listing-time NSE symbol from the Chittorgarh page (data/ipo_meta/ipo_meta.csv) or a manual alias.

Output data/ipo_meta/nse_subscription.csv: final consolidated (NSE+BSE) times subscribed for QIB, NII,
bNII, sNII, retail, employees, total, and the QIB bid split by FII / domestic FI+insurance / mutual funds /
others. All of this is known when bidding closes, i.e. before listing.
"""
import json, os, re, sys, time
import pandas as pd
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'nse_ipo')
OUT = os.path.join(ROOT, 'data', 'ipo_meta')
DELAY = 3.0
ALIASES = {'ETERNAL': 'ZOMATO', 'ANGELONE': 'ANGELBRKG'}
HDR = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36',
       'Accept-Language': 'en-US,en;q=0.9', 'Accept': 'application/json, text/plain, */*'}


class NSE:
    def __init__(self):
        self.s = None; self.n = 0

    def warm(self):
        self.s = requests.Session(); self.s.headers.update(HDR)
        self.s.get('https://www.nseindia.com/market-data/all-upcoming-issues-ipo', timeout=30)
        time.sleep(DELAY)

    def get(self, sym):
        fn = os.path.join(RAW, sym + '.json')
        if os.path.exists(fn):
            return json.load(open(fn, encoding='utf-8'))
        for attempt in range(3):
            if self.s is None or self.n % 40 == 0:
                self.warm()
            self.n += 1
            try:
                r = self.s.get('https://www.nseindia.com/api/ipo-detail', params={'symbol': sym, 'series': 'EQ'}, timeout=30)
                j = r.json()
                json.dump(j, open(fn, 'w', encoding='utf-8'))
                time.sleep(DELAY)
                return j
            except Exception:
                self.s = None; time.sleep(10)
        return None


def f(x):
    try:
        return float(x)
    except Exception:
        return None


def extract(j):
    rows = ((j or {}).get('activeCat') or {}).get('dataList') or []
    by = {str(r.get('srNo')): r for r in rows}
    d = {}
    for key, sr in [('qib', '1'), ('nii', '2'), ('bnii', '2.1'), ('snii', '2.2'), ('retail', '3')]:
        if sr in by:
            d['sub_' + key] = f(by[sr].get('noOfTotalMeant'))
    for r in rows:
        c = str(r.get('category', ''))
        if c.startswith('Employee'):
            d['sub_employee'] = f(r.get('noOfTotalMeant'))
        if c.lower().startswith('total'):
            d['sub_total_nse'] = f(r.get('noOfTotalMeant'))
    q = f(by.get('1', {}).get('noOfSharesBid'))
    if q:
        for key, sr in [('fii', '1(a)'), ('dfi', '1(b)'), ('mf', '1(c)'), ('oth', '1(d)')]:
            v = f(by.get(sr, {}).get('noOfSharesBid'))
            d['qib_bid_share_' + key] = v / q if v is not None else None
    d['qib_offered_sh'] = f(by.get('1', {}).get('noOfShareOffered'))
    return d


def main():
    os.makedirs(RAW, exist_ok=True)
    sys.path.insert(0, os.path.join(ROOT, 'engine'))
    from new_b_engine import load_universe
    syms = sorted(load_universe().keys())
    meta_path = os.path.join(OUT, 'ipo_meta.csv')
    old = {}
    if os.path.exists(meta_path):
        m = pd.read_csv(meta_path)
        for r in m.itertuples():
            ps = str(getattr(r, 'page_symbol', '') or '')
            nse = ps.split('/')[-1].strip().upper() if '/' in ps else ps.strip().upper()
            if nse and nse != 'NAN':
                old[r.symbol] = nse
    out = []
    api = NSE()
    for i, sym in enumerate(syms):
        base = sym.split('.')[0].upper()
        tries = [base] + [x for x in [ALIASES.get(base), old.get(sym)] if x and x != base]
        rec = dict(symbol=sym, nse_symbol_used='', status='no data')
        for t in tries:
            d = extract(api.get(t))
            if d.get('sub_qib') is not None:
                rec.update(d, nse_symbol_used=t, status='ok'); break
        out.append(rec)
        if (i + 1) % 25 == 0:
            print(i + 1, 'done', sum(r['status'] == 'ok' for r in out), 'ok', flush=True)
    df = pd.DataFrame(out)
    df.to_csv(os.path.join(OUT, 'nse_subscription.csv'), index=False)
    print(df.status.value_counts())
    print(df[df.status != 'ok'].symbol.tolist())


if __name__ == '__main__':
    main()
