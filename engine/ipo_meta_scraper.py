"""Collect free IPO metadata (Chittorgarh public IPO pages) for the NEW-B universe.

Stages (each cached, so re-running is cheap):
  1. match   - map each universe symbol to an /ipo/<slug>/<id>/ page from the site's public sitemap
  2. fetch   - download each matched page once (polite: honest UA, 4 s between requests) -> data/raw/chittorgarh/
  3. parse   - extract pre-listing facts -> data/ipo_meta/ipo_meta.csv

Only data that is public before listing is kept (subscription total, anchor book, issue structure,
valuation, financials, promoter holding, broker review counts). Category-wise QIB/NII/retail multiples
are paywalled on this site and are NOT collected.
"""
import io, os, re, sys, time, json, difflib
import pandas as pd
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'chittorgarh')
OUT = os.path.join(ROOT, 'data', 'ipo_meta')
UA = {'User-Agent': 'Mozilla/5.0 (personal research script; low rate)'}
SITEMAPS = ['https://www.chittorgarh.com/google_sitemap_urlredirect.asp?a=27',
            'https://www.chittorgarh.com/google_sitemap_urlredirect.asp?a=61']
DELAY = 4.0
OVERRIDES = {  # verified by hand where the company name differs from the page name
    'ALIVUS.NS': 'https://www.chittorgarh.com/ipo/glenmark-life-sciences-ipo/1124/',
    'EMCURE.NS': 'https://www.chittorgarh.com/ipo/emcure-pharma-ipo/1766/',
    'GODAVARIB.NS': 'https://www.chittorgarh.com/ipo/godavari-biorefineries-ipo/1895/',
    'HONASA.NS': 'https://www.chittorgarh.com/ipo/mamaearth-ipo/1551/',
    'JSFB.NS': 'https://www.chittorgarh.com/ipo/jana-sfb-ipo/1640/',
    'RBA.NS': 'https://www.chittorgarh.com/ipo/burger-king-ipo/1075/',
    'PARKHOTELS.NS': 'https://www.chittorgarh.com/ipo/apeejay-surrendra-park-ipo/1635/',
    'VSTL.NS': 'https://www.chittorgarh.com/ipo/vibhor-steel-tubes-ipo/1646/',
    'ARCIL.NS': 'https://www.chittorgarh.com/ipo/asset-reconstruction-ipo/2558/',
}


def universe():
    m = os.path.join(ROOT, 'data', 'manifests')
    sme = set(pd.read_csv(os.path.join(m, 'sme_excluded.csv')).symbol)
    a = pd.read_csv(os.path.join(m, 'master_symbol_universe.csv'))
    a = a[a.has_daily_data.astype(bool) & ~a.symbol.isin(sme)][['symbol', 'name', 'first_date']]
    b = pd.read_csv(os.path.join(m, 'added_from_yahoo.csv'))
    b = b[b.status == 'included'].rename(columns={'first_bar': 'first_date'})[['symbol', 'name', 'first_date']]
    c = pd.read_csv(os.path.join(m, 'oos_2026h2_listings.csv'))
    c = c[c.status == 'included'].rename(columns={'first_bar': 'first_date'})[['symbol', 'name', 'first_date']]
    u = pd.concat([a, b, c]).drop_duplicates('symbol').reset_index(drop=True)
    sys.path.insert(0, os.path.join(ROOT, 'engine'))
    from new_b_engine import load_universe
    keep = set(load_universe().keys())
    return u[u.symbol.isin(keep)].reset_index(drop=True)


def norm(s):
    s = s.lower().replace('&', ' and ')
    s = re.sub(r'\b(limited|ltd|ipo|the|pvt|private|india|indian|co|company|corporation|corp)\b', ' ', s)
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def sitemap_urls():
    path = os.path.join(RAW, '_ipo_sitemap_urls.txt')
    if os.path.exists(path):
        return open(path, encoding='utf-8').read().split()
    urls = []
    for u in SITEMAPS:
        urls += re.findall(r'<loc>(https://www.chittorgarh.com/ipo/[^<]+)</loc>', requests.get(u, headers=UA, timeout=60).text)
        time.sleep(DELAY)
    open(path, 'w', encoding='utf-8').write('\n'.join(urls))
    return urls


def match(u, urls):
    slugs = [(x, norm(x.rstrip('/').split('/')[-2].replace('-', ' ').replace('_', ' '))) for x in urls]
    rows = []
    for r in u.itertuples():
        nm = str(r.name)
        aliases = [norm(re.sub(r'\(.*?\)', ' ', nm)), norm(r.symbol.split('.')[0])]
        aliases += [norm(x) for x in re.findall(r'\((.*?)\)', nm)]
        scored = {}
        for a in [x for x in aliases if x]:
            at = a.split()
            for url, sl in slugs:
                st = sl.split()
                if not st:
                    continue
                sc = difflib.SequenceMatcher(None, a, sl).ratio()
                if st[0] == at[0]:
                    sc = max(sc, 0.5 + 0.5 * len(set(st) & set(at)) / len(set(st)))
                if sl == a:
                    sc = 1.0
                if sc >= 0.6:
                    scored[url] = max(scored.get(url, 0), sc)
        best = sorted(scored.items(), key=lambda z: -z[1])[:4]
        rows.append(dict(symbol=r.symbol, name=r.name, first_date=r.first_date,
                         candidates='|'.join(b[0] for b in best), score=round(best[0][1], 2) if best else 0))
    return pd.DataFrame(rows)


def fetch(url):
    fn = os.path.join(RAW, re.sub(r'[^A-Za-z0-9]+', '_', url.split('.com/')[-1]).strip('_') + '.html')
    if os.path.exists(fn):
        return open(fn, encoding='utf-8').read(), False
    r = requests.get(url, headers=UA, timeout=60)
    r.raise_for_status()
    open(fn, 'w', encoding='utf-8').write(r.text)
    return r.text, True


def page_symbol_and_listing(t):
    kv = {}
    for tb in pd.read_html(io.StringIO(t), flavor='lxml'):
        if tb.shape[1] == 2:
            for a, b in tb.itertuples(index=False):
                kv[str(a).strip()] = str(b)
    return kv.get('BSE Script Code / NSE Symbol', ''), kv.get('Listed on', '')


def num(s):
    if s is None or (isinstance(s, float) and pd.isna(s)):
        return None
    m = re.search(r'-?[\d,]*\.?\d+', str(s).replace('₹', ''))
    return float(m.group(0).replace(',', '')) if m else None


def parse(t):
    d = {}
    tables = pd.read_html(io.StringIO(t), flavor='lxml')
    kv = {}
    for tb in tables:
        if tb.shape[1] == 2:
            for a, b in tb.itertuples(index=False):
                kv[str(a).strip()] = b
    d['issue_price'] = num(kv.get('Issue Price'))
    d['sale_type'] = kv.get('Sale Type')
    m = re.search(r'agg\. up to ₹([\d,\.]+) Cr', str(kv.get('Total Issue Size', '')))
    d['issue_size_cr'] = float(m.group(1).replace(',', '')) if m else None
    m = re.search(r'agg\. up to ₹([\d,\.]+) Cr', str(kv.get('Fresh Issue', '')))
    d['fresh_cr'] = float(m.group(1).replace(',', '')) if m else 0.0
    d['fresh_share'] = d['fresh_cr'] / d['issue_size_cr'] if d['issue_size_cr'] else None
    d['anchor_cr'] = num(kv.get('Anchor Portion (₹ Cr.)'))
    m = re.search(r'"category_name":"Total"[^}]*?"times_subscribed":"([\d\.]+)"', t.replace('\\"', '"'))
    d['sub_total'] = float(m.group(1)) if m else None
    for tb in tables:
        cols = [str(c) for c in tb.columns]
        if cols[:2] == ['Category', 'Amount (Rs.Cr.)']:
            tot = tb[tb.Category.str.upper() == 'TOTAL']['Amount (Rs.Cr.)']
            tot = float(tot.iloc[0]) if len(tot) else tb['Amount (Rs.Cr.)'].sum()
            for k in ['FPI', 'MUTUAL FUND', 'INSURANCE']:
                v = tb[tb.Category.str.upper() == k]['Amount (Rs.Cr.)']
                d['anchor_' + k.split()[0].lower() + '_pct'] = float(v.iloc[0]) / tot * 100 if len(v) and tot else 0.0
        if cols[:1] == ['Valuation Metric']:
            for r in tb.itertuples(index=False):
                if str(r[0]).startswith('P/E'):
                    d['pe_pre'], d['pe_post'] = num(r[1]), num(r[2])
                if str(r[0]).startswith('Market Cap'):
                    d['mcap_cr'] = num(r[2])
        if cols[:1] == ['Category'] and 'Post IPO' in cols and 'Pre IPO' in cols:
            p = tb[tb.Category.astype(str).str.startswith('Promoter')]
            if len(p):
                d['promoter_pre'], d['promoter_post'] = num(p['Pre IPO'].iloc[0]), num(p['Post IPO'].iloc[0])
        if cols[:1] == ['Period Ended']:
            f = tb.set_index('Period Ended')
            def row(name):
                r = [i for i in f.index if str(i).lower().startswith(name)]
                return [num(x) for x in f.loc[r[0]].values] if r else []
            rev, pat, nw, debt = row('revenue') or row('total income'), row('profit after tax'), row('net worth'), row('total borrowing')
            # columns are newest first; the newest may be a part year, so use the latest full-year (Mar) columns
            fy = [i for i, c in enumerate(f.columns) if '31 Mar' in str(c)]
            if len(fy) >= 2 and rev and pat:
                i0, i1 = fy[0], fy[1]
                dv = lambda a, b: a / b if (a is not None and b) else None
                d['rev_fy'] = rev[i0]; d['pat_fy'] = pat[i0]
                d['rev_growth'] = (dv(rev[i0], rev[i1]) - 1) if dv(rev[i0], rev[i1]) is not None else None
                d['pat_margin'] = dv(pat[i0], rev[i0])
                d['roe'] = dv(pat[i0], nw[i0]) if nw else None
                d['debt_to_nw'] = dv(debt[i0], nw[i0]) if (debt and nw) else None
        if cols[:1] == ['Review By']:
            for r in tb.itertuples(index=False):
                key = str(r[0]).lower()
                d[key + '_subscribe'] = num(r[1]); d[key + '_avoid'] = num(r[4])
    return d


def main():
    os.makedirs(RAW, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    u = universe()
    print('universe', len(u))
    mt = match(u, sitemap_urls())
    mt.to_csv(os.path.join(OUT, 'match_candidates.csv'), index=False)
    rows, n_new = [], 0
    for r in mt.itertuples():
        rec = dict(symbol=r.symbol, name=r.name, first_date=r.first_date, url='', page_symbol='', listed_on='', status='no candidate')
        base = r.symbol.split('.')[0].upper()
        for url in ([OVERRIDES[r.symbol]] if r.symbol in OVERRIDES else []) + [c for c in r.candidates.split('|') if c]:
            try:
                t, new = fetch(url)
            except Exception as e:
                rec['status'] = 'fetch error ' + str(e)[:60]; continue
            if new:
                n_new += 1; time.sleep(DELAY)
            ps, lo = page_symbol_and_listing(t)
            ok = base in [x.strip().upper() for x in ps.split('/')] or (base.isdigit() is False and base == ps.strip().upper())
            try:
                same_month = pd.Timestamp(lo).strftime('%Y-%m') == str(r.first_date)[:7]
            except Exception:
                same_month = False
            if ok or same_month:
                rec.update(url=url, page_symbol=ps, listed_on=lo,
                           status='ok (symbol)' if ok else 'ok (listing month)')
                try:
                    rec.update(parse(t))
                except Exception as e:
                    rec['status'] += ' parse error ' + str(e)[:60]
                break
            rec['status'] = 'no verified match'
        rows.append(rec)
        if len(rows) % 25 == 0:
            print(len(rows), 'done,', n_new, 'pages fetched', flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(OUT, 'ipo_meta.csv'), index=False)
    print(out.status.str.split(' ').str[0].value_counts())
    print('fetched this run', n_new)


if __name__ == '__main__':
    main()
