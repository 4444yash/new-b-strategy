"""NEW-B daily run: update data, run the frozen strategy, write the dashboard's JSON.

Runs after the market close (GitHub Actions cron, or by hand):
    python engine/daily_run.py          # daily
    python engine/daily_run.py --full   # also recompute the slow risk statistics (weekly)

Steps
  1. IPO calendar   - the IPO-predictor dashboard's SQLite file (github.com/4444yash/ipo-cloud), mainboard rows only
  2. NSE equity list- official symbols + listing dates (nsearchives.nseindia.com EQUITY_L.csv)
  3. New listings   - calendar name + NSE listing date -> symbol; Yahoo prices; first bar = listing day; lot-size test
                      -> data/manifests/live_listings.csv + data/ohlcv_daily_live/
  4. Prices         - last 3 months for every IPO still inside its 180-session window and every open position
  5. Benchmarks     - Nifty 50 / 500 / Midcap 50 / Smallcap 250
  6. Strategy       - the frozen NEW-B engine (unchanged rules) on the updated data
  7. Dashboard JSON - site/data/*.json  (+ optional Telegram message)
Nothing here changes the trading rules; it only feeds data in and writes results out.
"""
import io, json, math, os, re, sqlite3, sys, tempfile, time, difflib, traceback, zipfile
from datetime import datetime, timezone
from functools import reduce
import numpy as np, pandas as pd
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from new_b_engine import (load_universe, generate_trades, generate_trade, Market, simulate, summarize, vol_scaled,
                          liquidity_capped, _atr_pct, ROOT, PARAMS, COST_SIDE, REF_ATR_PCT, SPLIT)

SITE_DATA = os.path.join(ROOT, 'site', 'data')
LIVE_DIR = os.path.join(ROOT, 'data', 'ohlcv_daily_live')
LIVE_MAN = os.path.join(ROOT, 'data', 'manifests', 'live_listings.csv')
OVERRIDES = os.path.join(ROOT, 'data', 'manifests', 'symbol_overrides.csv')   # hand-made: calendar name -> symbol
CAL_DIR = os.path.join(ROOT, 'data', 'ipo_calendar')
CAL_URL = 'https://raw.githubusercontent.com/4444yash/ipo-cloud/main/data/ipo_ml_withsme.db'
NSE_LIST_URL = 'https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv'
BACKFILL_FROM = pd.Timestamp('2026-09-24')     # listings before this are already in the research manifests
LIVE_START = pd.Timestamp('2026-12-14')        # first session of live (forward) tracking
CAPITAL = 1_000_000; SLOTS = 6
SIZING = liquidity_capped(vol_scaled(0.15, 0.30, 0.05), 0.05)
BENCH = [('Nifty 50', 'nifty50_full.csv', '^NSEI'), ('Nifty 500', 'nifty500_full.csv', '^CRSLDX'),
         ('Nifty Midcap 50', 'midcap50.csv', '^NSEMDCP50'), ('Nifty Smallcap 250', 'smallcap250.csv', 'NIFTYSMLCAP250.NS')]
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
RUNLOG = []


def log(level, msg):
    print(f'[{level}] {msg}', flush=True)
    RUNLOG.append(dict(level=level, msg=msg))


# ----------------------------------------------------------------------------- helpers
def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (pd.Timestamp, datetime)):
        return o.strftime('%Y-%m-%d')
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if (math.isnan(o) or math.isinf(o)) else round(float(o), 4)
    if isinstance(o, np.bool_):
        return bool(o)
    if o is pd.NaT:
        return None
    return o


def write_json(name, obj):
    os.makedirs(SITE_DATA, exist_ok=True)
    with open(os.path.join(SITE_DATA, name), 'w', encoding='utf-8') as f:
        json.dump(clean(obj), f, separators=(',', ':'))


def norm(s):
    s = str(s).lower().replace('&', ' and ')
    s = re.sub(r'\((india)\)|\b(limited|ltd|the|india|pvt|private|co|company|corporation|corp|holdings?)\b', ' ', s)
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def parse_dm(txt, ref):
    """'4-Nov' -> the date in the year that puts it closest to ref (the scrape time)."""
    if not isinstance(txt, str) or not re.match(r'^\d{1,2}-[A-Za-z]{3}', txt.strip()):
        return pd.NaT
    best = None
    for y in [ref.year - 1, ref.year, ref.year + 1]:
        try:
            d = pd.Timestamp(datetime.strptime(f'{txt.strip()[:6].strip("-")}-{y}', '%d-%b-%Y'))
        except ValueError:
            continue
        if best is None or abs((d - ref).days) < abs((best - ref).days):
            best = d
    return best if best is not None else pd.NaT


def yf_history(ticker, start=None, period=None):
    import yfinance as yf
    for attempt in range(3):
        try:
            d = yf.download(ticker, start=start, period=period, auto_adjust=False, progress=False, threads=False)
            if d is None or d.empty:
                return None
            if isinstance(d.columns, pd.MultiIndex):
                d.columns = d.columns.get_level_values(0)
            d = d.reset_index().rename(columns=str.lower)
            d['date'] = pd.to_datetime(d['date']).dt.tz_localize(None).dt.normalize()
            return d[['date', 'open', 'high', 'low', 'close', 'volume']].dropna(subset=['open', 'high', 'low', 'close'])
        except Exception as e:
            time.sleep(3 * (attempt + 1)); err = e
    log('warn', f'Yahoo download failed for {ticker}: {str(err)[:80]}')
    return None


def merge_save(path, new):
    if os.path.exists(path):
        old = pd.read_csv(path, parse_dates=['date'])
        new = pd.concat([old, new]).drop_duplicates('date', keep='last')
    new.sort_values('date').to_csv(path, index=False)


# ----------------------------------------------------------------------------- 1-2. sources
def fetch_calendar():
    os.makedirs(CAL_DIR, exist_ok=True); cache = os.path.join(CAL_DIR, 'calendar.csv')
    try:
        r = requests.get(CAL_URL, headers=UA, timeout=60); r.raise_for_status()
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as f:
            f.write(r.content); tmp = f.name
        con = sqlite3.connect(tmp); raw = pd.read_sql('select * from ipo_raw_data', con); con.close(); os.unlink(tmp)
        raw = raw[raw.ipo_type.astype(str).str.lower() == 'mainboard']
        raw = raw[~raw.ipo_name.str.contains(r'\bInvIT\b|\bREIT\b', case=False, regex=True)]
        ref = pd.to_datetime(raw.scraped_at, errors='coerce').fillna(pd.Timestamp.today())
        cal = pd.DataFrame(dict(name=raw.ipo_name.str.strip(),
                                listing_date=[parse_dm(a, b) for a, b in zip(raw.listing_date, ref)],
                                open_date=[parse_dm(a, b) for a, b in zip(raw.open_date, ref)],
                                close_date=[parse_dm(a, b) for a, b in zip(raw.close_date, ref)],
                                issue_price=pd.to_numeric(raw.ipo_price, errors='coerce'),
                                listing_price=pd.to_numeric(raw.listing_price, errors='coerce'),
                                gmp=pd.to_numeric(raw.gmp, errors='coerce'),
                                subscription_x=pd.to_numeric(raw.subscription_x, errors='coerce'),
                                size_cr=pd.to_numeric(raw.ipo_size_cr, errors='coerce'),
                                is_listed=raw.is_listed.fillna(0).astype(int)))
        cal.loc[cal.issue_price <= 0, 'issue_price'] = np.nan
        cal['gmp_pct'] = cal.gmp / cal.issue_price * 100
        cal.to_csv(cache, index=False)
        log('ok', f'IPO calendar: {len(cal)} mainboard rows from the ipo-cloud dashboard')
        return cal, 'live'
    except Exception as e:
        if os.path.exists(cache):
            log('warn', f'IPO calendar download failed ({str(e)[:60]}); using the cached copy')
            return pd.read_csv(cache, parse_dates=['listing_date', 'open_date', 'close_date']), 'cached'
        log('error', f'IPO calendar unavailable: {str(e)[:80]}')
        return pd.DataFrame(columns=['name', 'listing_date', 'issue_price', 'listing_price', 'gmp_pct', 'subscription_x',
                                     'size_cr', 'is_listed', 'open_date', 'close_date']), 'missing'


def fetch_nse_list():
    cache = os.path.join(CAL_DIR, 'nse_equity_list.csv')
    try:
        r = requests.get(NSE_LIST_URL, headers=UA, timeout=60); r.raise_for_status()
        d = pd.read_csv(io.StringIO(r.text)); d.columns = [c.strip() for c in d.columns]
        d.to_csv(cache, index=False); src = 'live'
        log('ok', f'NSE equity list: {len(d)} symbols')
    except Exception as e:
        if not os.path.exists(cache):
            log('warn', f'NSE equity list unavailable ({str(e)[:60]}); symbols will come from Yahoo search')
            return pd.DataFrame(columns=['SYMBOL', 'NAME OF COMPANY', 'SERIES', 'DATE OF LISTING']), 'missing'
        d = pd.read_csv(cache); src = 'cached'
        log('warn', f'NSE equity list download failed ({str(e)[:60]}); using the cached copy')
    d['DATE OF LISTING'] = pd.to_datetime(d['DATE OF LISTING'], format='%d-%b-%Y', errors='coerce')
    d['norm'] = d['NAME OF COMPANY'].map(norm)
    return d, src


# ----------------------------------------------------------------------------- 3. new listings
def known_listings():
    """Names/symbols already in the research universe (rows that actually have price data)."""
    m = os.path.join(ROOT, 'data', 'manifests'); names, syms = set(), set()
    for f in ['master_symbol_universe.csv', 'added_from_yahoo.csv', 'oos_2026h2_listings.csv', 'oos_2026q4_listings.csv']:
        p = os.path.join(m, f)
        if os.path.exists(p):
            x = pd.read_csv(p)
            if 'status' in x.columns:
                x = x[x.status == 'included']
            elif 'has_daily_data' in x.columns:
                x = x[x.has_daily_data.astype(bool)]
            names |= set(x.name.dropna().map(norm)); syms |= set(x.symbol.dropna().str.split('.').str[0].str.upper())
    return names, syms


# ----------------------------------------------------------------------------- NSE bhavcopy (official end-of-day prices)
_BHAV = {}
PATCHED = set()


def session_cutoff():
    """Last date whose bar is final. Before 15:45 IST on a weekday the market is still open (or just closed), so today's
    Yahoo bar is a partial one and must not be used: a GitHub run that starts late can land in market hours."""
    ist = pd.Timestamp.now(tz='UTC').tz_convert('Asia/Kolkata').tz_localize(None)
    day = ist.normalize()
    if ist.weekday() < 5 and ist < day + pd.Timedelta(hours=15, minutes=45):
        return day - pd.Timedelta(days=1)
    return day


def bhav(day):
    """All EQ/BE rows of the NSE cash-market bhavcopy for one day, or None (holiday / not published yet)."""
    day = pd.Timestamp(day).normalize()
    if day in _BHAV:
        return _BHAV[day]
    out = None
    if day.weekday() < 5:
        u = f'https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{day:%Y%m%d}_F_0000.csv.zip'
        try:
            r = requests.get(u, headers=UA, timeout=30)
            if r.status_code == 200 and r.content[:2] == b'PK':
                z = zipfile.ZipFile(io.BytesIO(r.content)); d = pd.read_csv(z.open(z.namelist()[0]))
                d = d[d.SctySrs.isin(['EQ', 'BE'])]
                out = pd.DataFrame(dict(symbol=d.TckrSymb.str.upper(), date=day, open=d.OpnPric, high=d.HghPric,
                                        low=d.LwPric, close=d.ClsPric, volume=d.TtlTradgVol)).set_index('symbol')
                out = out[~out.index.duplicated()]
        except Exception:
            out = None
    _BHAV[day] = out
    return out


def bhav_days(start, end):
    """Bhavcopies for every weekday in [start, end] that has one."""
    return [b for d in pd.bdate_range(start, end) if (b := bhav(d)) is not None]


def bhav_history(sym, start, end):
    rows = [b.loc[[sym]] for b in bhav_days(start, end) if sym in b.index]
    return pd.concat(rows).reset_index(drop=True)[['date', 'open', 'high', 'low', 'close', 'volume']] if rows else None


def patch_from_bhav(symbols, days=7):
    """Overwrite/insert the last `days` weekdays of each live file with NSE's official bars."""
    today = pd.Timestamp.today().normalize()
    bs = [b for b in bhav_days(today - pd.Timedelta(days=days + 4), today) if b.date.iloc[0] <= session_cutoff()]
    if not bs:
        log('warn', 'NSE bhavcopy not reachable: recent bars come from Yahoo only'); return None
    n = 0; PATCHED.clear()
    for s in symbols:
        if not s.endswith('.NS'):
            continue
        k = s[:-3].upper(); rows = [b.loc[[k]] for b in bs if k in b.index]
        if rows:
            merge_save(os.path.join(LIVE_DIR, s + '.csv'), pd.concat(rows).reset_index(drop=True)); n += 1; PATCHED.add(s)
    last = max(b.date.iloc[0] for b in bs)
    log('ok', f'NSE bhavcopy: official bars to {last.date()} applied to {n} stocks')
    return last


def name_score(n, x):
    """How surely two normalised company names are the same company (0-1). Loose fuzzy ratios matched unrelated
    companies listing the same week (e.g. 'Meta Tech Ventures' -> 'Mehta Hitech'), so a match needs the same first
    word, a prefix match, or a near-identical spelling."""
    if (x.startswith(n) or n.startswith(x)) and min(len(n), len(x)) >= 5:
        return 1.0
    r = difflib.SequenceMatcher(None, n, x).ratio()
    same_first = n.split()[:1] == x.split()[:1] and len(n.split()[0]) >= 3 if n and x else False
    return r if r >= 0.85 or (same_first and r >= 0.6) else 0.0


def load_overrides():
    if not os.path.exists(OVERRIDES):
        return {}
    o = pd.read_csv(OVERRIDES)
    return dict(zip(o.name.map(norm), o.symbol.str.strip()))


def map_symbol(row, nse, taken=(), overrides=None):
    """Calendar row -> NSE symbol, using the official list (listing date within 3 days + same company name).
    A symbol already assigned to another listing is never reused. data/manifests/symbol_overrides.csv wins."""
    o = (overrides or {}).get(norm(row['name']))
    if o:
        hit = nse[nse.SYMBOL == o.split('.')[0]] if len(nse) else nse
        return o, 'override', (hit['DATE OF LISTING'].iloc[0] if len(hit) else None)
    if len(nse) and pd.notna(row.listing_date):
        c = nse[((nse['DATE OF LISTING'] - row.listing_date).abs() <= pd.Timedelta(days=3)) & ~nse.SYMBOL.isin(taken)]
        if len(c):
            n = norm(row['name'])
            sc = c.norm.map(lambda x: name_score(n, x))
            if sc.max() > 0:
                return c.loc[sc.idxmax(), 'SYMBOL'] + '.NS', 'NSE list', c.loc[sc.idxmax(), 'DATE OF LISTING']
            # brand name inside the symbol, when the legal name differs (OYO -> PRISMOYO, 'Oravel Stays Limited')
            b = n.replace(' ', '').upper()
            hit = c[c.SYMBOL.str.contains(b, regex=False)] if len(b) >= 3 else c.iloc[0:0]
            if len(hit) == 1:
                return hit.SYMBOL.iloc[0] + '.NS', 'NSE list (brand in symbol)', hit['DATE OF LISTING'].iloc[0]
    try:
        import yfinance as yf
        for q in yf.Search(row['name'], max_results=8).quotes:
            if str(q.get('symbol', '')).endswith(('.NS', '.BO')):
                return q['symbol'], 'Yahoo search', None
    except Exception:
        pass
    return None, None, None


def add_new_listings(cal, nse):
    os.makedirs(LIVE_DIR, exist_ok=True)
    man = pd.read_csv(LIVE_MAN, parse_dates=['listed']) if os.path.exists(LIVE_MAN) else pd.DataFrame(
        columns=['symbol', 'name', 'listed', 'first_bar', 'bars', 'vol_gcd', 'status', 'daily_file', 'source', 'tries'])
    names, syms = known_listings(); overrides = load_overrides()
    done = set(man[man.status.isin(['included', 'excluded: SME lot-trading signature', 'review'])].name.map(norm))
    done -= {k for k in overrides if not (man[(man.name.map(norm) == k)].status == 'included').any()}   # retry overridden rows
    today = pd.Timestamp.today().normalize()
    todo = cal[(cal.listing_date <= today) & (cal.listing_date >= BACKFILL_FROM)]
    # ipo-cloud sometimes shows a past "listing date" for an issue that has not even closed yet: ignore those rows
    if 'close_date' in todo.columns:
        todo = todo[~(pd.to_datetime(todo.close_date) >= todo.listing_date)]
    man = man[~man.status.str.startswith('pending') | man.name.map(norm).isin(set(todo.name.map(norm)))]
    added = 0
    for _, r in todo.iterrows():
        n = norm(r['name'])
        if n in names or n in done:
            continue
        prev = man[man.name.map(norm) == n]
        tries = int(prev.tries.iloc[0]) + 1 if len(prev) else 1
        taken = set(man[(man.status == 'included') & (man.name.map(norm) != n)].symbol.str.split('.').str[0].str.upper())
        sym, how, nse_date = map_symbol(r, nse, taken, overrides)
        if nse_date is not None and pd.notna(nse_date):
            r = r.copy(); r['listing_date'] = nse_date          # NSE's own listing date is the reference
        rec = dict(symbol=sym or '', name=r['name'], listed=r.listing_date, first_bar='', bars=0, vol_gcd=None,
                   status='pending: no symbol yet', daily_file='', source=f'ipo-cloud calendar; symbol via {how}', tries=tries)
        if sym and sym.split('.')[0].upper() in syms:
            continue                                   # already in the research universe under another name
        if sym:
            d = None
            if sym.endswith('.NS') and (today - r.listing_date).days <= 25:      # recent: official NSE bars, day 1 included
                d = bhav_history(sym[:-3].upper(), r.listing_date - pd.Timedelta(days=5), today)
                if d is not None:
                    rec['source'] += '; prices from NSE bhavcopy'
            if d is None:
                d = yf_history(sym, start=(r.listing_date - pd.Timedelta(days=10)).strftime('%Y-%m-%d'))
            if d is None or d.empty:
                rec['status'] = 'pending: no Yahoo prices yet'
            else:
                if d.date.iloc[0] > r.listing_date and sym.endswith('.NS'):      # Yahoo NSE series sometimes starts a day late
                    b = yf_history(sym.replace('.NS', '.BO'), start=(r.listing_date - pd.Timedelta(days=10)).strftime('%Y-%m-%d'))
                    if b is not None and len(b) and b.date.iloc[0] == r.listing_date:
                        d = pd.concat([b[b.date < d.date.iloc[0]], d], ignore_index=True)
                        rec['source'] += '; listing-day bar from BSE'
                vols = [int(v) for v in d.volume.head(60) if v > 0]
                g = reduce(math.gcd, vols) if vols else None
                rec.update(first_bar=d.date.iloc[0].strftime('%Y-%m-%d'), bars=len(d), vol_gcd=g)
                if d.date.iloc[0] != r.listing_date:
                    rec['status'] = 'review' if d.date.iloc[0] < r.listing_date else 'pending: listing-day bar missing'
                elif not str(how).startswith(('NSE list', 'override')) and len(vols) >= 5 and g and g >= 100:   # NSE EQ/BE series is mainboard by definition
                    rec['status'] = 'excluded: SME lot-trading signature'
                else:
                    rec['status'] = 'included'
                    f = os.path.join(LIVE_DIR, sym + '.csv'); d.to_csv(f, index=False)
                    rec['daily_file'] = os.path.relpath(f, ROOT).replace('\\', '/'); added += 1
        if rec['status'].startswith('pending') and tries >= 10:
            rec['status'] = 'review'
        man = pd.concat([man[man.name.map(norm) != n], pd.DataFrame([rec])], ignore_index=True)
        log('ok' if rec['status'] == 'included' else 'warn', f'new listing {r["name"]} ({r.listing_date.date()}): {sym} -> {rec["status"]}')
    man.to_csv(LIVE_MAN, index=False)
    log('ok', f'new listings: {added} added this run; {int(man.status.str.startswith("pending").sum())} pending')
    return man


def nse_review_list(nse, cal, man):
    """Listed on NSE in the last 45 days, mainboard series, but not in the IPO calendar: needs a human look."""
    if not len(nse):
        return []
    _, syms = known_listings()
    syms |= set(man.symbol.dropna().astype(str).str.split('.').str[0].str.upper())
    today = pd.Timestamp.today().normalize()
    rec = nse[(nse['DATE OF LISTING'] >= today - pd.Timedelta(days=45)) & nse.SERIES.isin(['EQ', 'BE'])]
    caln = set(cal.name.map(norm)) if len(cal) else set()
    out = []
    for _, r in rec.iterrows():
        if r.SYMBOL.upper() in syms:
            continue
        if any(difflib.SequenceMatcher(None, r.norm, c).ratio() >= 0.75 for c in caln):
            continue
        out.append(dict(symbol=r.SYMBOL, name=r['NAME OF COMPANY'], listed=r['DATE OF LISTING'], series=r.SERIES))
    return out


# ----------------------------------------------------------------------------- 4-5. prices
def update_prices(symbols):
    import yfinance as yf
    os.makedirs(LIVE_DIR, exist_ok=True); ok, bad = 0, []; cutoff = session_cutoff()
    symbols = sorted(set(symbols))
    for i in range(0, len(symbols), 40):
        chunk = symbols[i:i + 40]
        try:
            d = yf.download(chunk, period='3mo', auto_adjust=False, progress=False, group_by='ticker', threads=True)
        except Exception as e:
            log('warn', f'batch price download failed: {str(e)[:60]}'); bad += chunk; continue
        for s in chunk:
            try:
                x = d[s] if isinstance(d.columns, pd.MultiIndex) else d
                x = x.reset_index().rename(columns=str.lower)
                x['date'] = pd.to_datetime(x['date']).dt.tz_localize(None).dt.normalize()
                x = x[['date', 'open', 'high', 'low', 'close', 'volume']].dropna(subset=['open', 'high', 'low', 'close'])
                x = x[x.date <= cutoff]                     # never store a partial (in-session) bar
                if x.empty:
                    bad.append(s); continue
                merge_save(os.path.join(LIVE_DIR, s + '.csv'), x); ok += 1
            except Exception:
                bad.append(s)
    log('ok' if not bad else 'warn', f'prices updated for {ok} stocks' + (f'; failed: {", ".join(bad[:15])}' if bad else ''))
    return bad


def update_benchmarks():
    for name, f, tk in BENCH:
        p = os.path.join(ROOT, 'data', 'benchmarks', f)
        d = yf_history(tk, period='3mo')
        if d is None:
            continue
        old = pd.read_csv(p); dc = old.columns[0]
        old[dc] = pd.to_datetime(old[dc]).dt.tz_localize(None) if pd.to_datetime(old[dc]).dt.tz is not None else pd.to_datetime(old[dc])
        add = d[d.date > old[dc].max()].rename(columns={'date': dc})
        if len(add):
            pd.concat([old, add[[c for c in old.columns if c in add.columns]]], ignore_index=True).to_csv(p, index=False)
    log('ok', 'benchmarks updated')


def bench_series(cal):
    out = {}
    for name, f, _ in BENCH:
        b = pd.read_csv(os.path.join(ROOT, 'data', 'benchmarks', f))
        b.iloc[:, 0] = pd.to_datetime(b.iloc[:, 0]); s = b.set_index(b.columns[0]).close.sort_index()
        s.index = pd.to_datetime(s.index).tz_localize(None) if getattr(s.index, 'tz', None) else pd.to_datetime(s.index)
        out[name] = s[~s.index.duplicated()].reindex(cal, method='ffill')
    return out


# ----------------------------------------------------------------------------- 6-7. strategy + outputs
def ohlc(d, start=0, end=None):
    x = d.iloc[start:end]
    return dict(d=[t.strftime('%Y-%m-%d') for t in x.date], o=x.open.round(2).tolist(), h=x.high.round(2).tolist(),
                l=x.low.round(2).tolist(), c=x.close.round(2).tolist())


def tick_up(p):
    return math.ceil(p / 0.05 + 1e-9) * 0.05 if p == p else p


def label_exit(reason, entry_px, exit_px):
    if reason == 'open':
        return 'open'
    if reason in ('stop', 'stop-gap'):
        return 'stop'
    return 'trail_profit' if exit_px >= entry_px else 'trail_loss'


def build(data, T, mkt, daily, L, cal, review, man, sources, bad_prices, full):
    today = mkt.cal[-1]; eq = float(daily.equity.iloc[-1]); cash = float(daily.cash.iloc[-1])
    s = summarize(daily)
    meta_names = {}
    for f in ['master_symbol_universe.csv', 'added_from_yahoo.csv', 'oos_2026h2_listings.csv', 'oos_2026q4_listings.csv', 'live_listings.csv']:
        p = os.path.join(ROOT, 'data', 'manifests', f)
        if os.path.exists(p):
            x = pd.read_csv(p); meta_names.update(dict(zip(x.symbol, x.name)))
    nm = lambda sym: meta_names.get(sym, sym.split('.')[0])
    ex = os.path.join(ROOT, 'data', 'ipo_meta', 'ipo_meta_extra.csv')
    issue = dict(pd.read_csv(ex)[['symbol', 'issue_price_final']].dropna().values) if os.path.exists(ex) else {}
    for _, r in cal.iterrows():                                    # issue prices of new listings from the calendar
        for sym, name in meta_names.items():
            if norm(name) == norm(r['name']) and pd.notna(r.issue_price):
                issue.setdefault(sym, r.issue_price)

    # equity at the start of each day (for size % of equity at entry)
    eq_prev = daily.equity.shift(1).fillna(CAPITAL)

    # ---- trades (portfolio) and signals
    def trade_rows(L, eq_prev):
        out = []
        if L is None or not len(L):
            return out
        L = L.copy(); L['exit_type'] = [label_exit(a, b, c) for a, b, c in zip(L.reason, L.entry_px, L.exit_px)]
        for tid, t in L.sort_values('entry').iterrows():
            out.append(_trade_row(t, eq_prev))
        return out

    def _trade_row(t, eq_prev):
        dd = data[t.symbol]; c = dd.close.values
        peak = c[t.entry_idx:t.exit_idx + 1].max() / t.entry_px * 100 - 100
        e0 = float(eq_prev.get(pd.Timestamp(t.entry), np.nan))
        return dict(symbol=t.symbol, name=nm(t.symbol), listed=t.list_date, entry=t.entry, entry_px=t.entry_px,
                    exit=t.exit if t.reason != 'open' else None, exit_px=t.exit_px, reason=t.reason, exit_type=t.exit_type,
                    hold=int(t.hold), ret=t.ret if t.reason != 'open' else (c[-1] / t.entry_px - 1) * 100,
                    pnl=t.pnl, alloc=t.alloc, size_pct=t.alloc / e0 * 100 if e0 == e0 else None, peak_gain=peak,
                    days_to_entry=int(t.entry_idx), in_sample=bool(t.in_sample),
                    live=bool(pd.Timestamp(t.entry) >= LIVE_START))

    trades = trade_rows(L, eq_prev)
    taken = set(L.symbol)

    # ---- the LIVE book: a real account that starts with no positions on LIVE_START and follows only new breakouts
    TL = T[pd.to_datetime(T.entry) >= LIVE_START].reset_index(drop=True)
    if len(TL) and (mkt.cal >= LIVE_START).any():
        dL, LL = simulate(TL, Market(data, start=LIVE_START.strftime('%Y-%m-%d')), SIZING, SLOTS)
        live_eq, live_cash = float(dL.equity.iloc[-1]), float(dL.cash.iloc[-1])
        live_trades = trade_rows(LL, dL.equity.shift(1).fillna(CAPITAL))
    else:
        dL, LL, live_eq, live_cash, live_trades = None, None, float(CAPITAL), float(CAPITAL), []

    ent = T.entry.values
    sig = []
    for t in T.sort_values('entry').itertuples():
        d0 = data[t.symbol]; iss = issue.get(t.symbol)
        lo_gain = (d0.open.iloc[0] / iss - 1) * 100 if iss else None
        crowd = int(((ent < np.datetime64(t.entry)) & (ent >= np.datetime64(t.entry - pd.Timedelta(days=30)))).sum())
        sig.append(dict(symbol=t.symbol, name=nm(t.symbol), listed=t.list_date, entry=t.entry, ret=t.ret, reason=t.reason,
                        exit_type=label_exit(t.reason, t.entry_px, t.exit_px), taken=t.symbol in taken, hold=int(t.hold),
                        listing_open_vs_issue=lo_gain, flag_discount=bool(lo_gain is not None and lo_gain < -10),
                        breakouts_30d=crowd, flag_crowded=crowd >= 8, live=bool(t.entry >= LIVE_START)))
    write_json('trades.json', dict(trades=trades, signals=sig))

    # ---- open positions, today's events
    def positions_of(L, eq):
        out = []
        if L is None or not len(L):
            return out
        for tid, t in L[L.reason == 'open'].iterrows():
            out.append(_pos(t, eq))
        return out

    def _pos(t, eq):
        x = data[t.symbol]; c = x.close.values; px = t.entry_px; qty = t.alloc * (1 - COST_SIDE) / px
        hi = c[t.entry_idx:].max(); stop = px * (1 - PARAMS['stop']); trail = hi * (1 - PARAMS['trail'])
        trail_line = (pd.Series(c[t.entry_idx:]).cummax() * (1 - PARAMS['trail'])).round(2).tolist()
        return (dict(symbol=t.symbol, name=nm(t.symbol), listed=t.list_date, entry=t.entry, entry_idx=int(t.entry_idx),
                        entry_px=px, level=t.level, qty=int(qty), last=c[-1], last_date=x.date.iloc[-1], gain=(c[-1] / px - 1) * 100,
                        value=qty * c[-1], pct_equity=qty * c[-1] / eq * 100, highest_close=hi, hard_stop=stop, trail=trail,
                        exit_line=max(stop, trail), exit_rule='trail' if trail > stop else 'hard stop',
                        room_pct=(c[-1] / max(stop, trail) - 1) * 100, days_held=len(c) - 1 - int(t.entry_idx),
                        chart=ohlc(x), trail_line=trail_line))
    model_pos = positions_of(L, eq)                       # backtest model portfolio (reference only)
    pos = positions_of(LL, live_eq)                       # your live account
    exits_today = [x for x in live_trades if x['exit'] is not None and pd.Timestamp(x['exit']) == today]
    entries_today = [x for x in live_trades if pd.Timestamp(x['entry']) == today]

    # ---- watchlist (untraded, inside the 180-session window)
    traded = set(T.symbol); w = []
    ent_ts = pd.to_datetime(T.entry)
    crowd_now = int((ent_ts >= today - pd.Timedelta(days=30)).sum())
    for sym, x in data.items():
        n = len(x)
        if sym in traded or n > PARAMS['max_entry'] or n < 3:
            continue
        h, l, c = x.high.values, x.low.values, x.close.values
        lvl = h[:3].max(); atr = _atr_pct(h, l, c, n)
        pct = float(np.clip(0.15 * REF_ATR_PCT / atr, 0.05, 0.30)); tv = float(np.median((x.volume * x.close).values[-20:]))
        amt = min(live_eq * pct, 0.05 * tv); iss = issue.get(sym)
        trig = tick_up(lvl + 0.01)
        w.append(dict(symbol=sym, name=nm(sym), listed=x.date.iloc[0], sessions=n, sessions_left=PARAMS['max_entry'] - n + 1,
                      level=lvl, trigger=trig, limit=tick_up(trig * 1.02), last=c[-1], last_date=x.date.iloc[-1],
                      distance_pct=(c[-1] / lvl - 1) * 100, atr_pct=atr, vol_size_pct=pct * 100, tv_med20=tv,
                      model_size_pct=amt / live_eq * 100, model_qty=int(amt / trig) if trig else 0,
                      issue_price=iss, listing_open_vs_issue=(x.open.iloc[0] / iss - 1) * 100 if iss else None,
                      flag_discount=bool(iss and (x.open.iloc[0] / iss - 1) < -0.10), chart=ohlc(x)))
    w.sort(key=lambda r: -r['distance_pct'])
    write_json('watchlist.json', dict(as_of=today, crowding_30d=crowd_now, flag_crowded=crowd_now >= 8, items=w))

    # ---- orders for the next session
    free = SLOTS - len(pos)
    orders = dict(as_of=today, free_slots=free, open_positions=len(pos), equity=live_eq, cash=live_cash,
                  live_start=LIVE_START, started=bool(today >= LIVE_START),
                  buy=[dict(symbol=r['symbol'], name=r['name'], trigger=r['trigger'], limit=r['limit'], level=r['level'],
                            last=r['last'], distance_pct=r['distance_pct'], vol_size_pct=r['vol_size_pct'], tv_med20=r['tv_med20'],
                            model_size_pct=r['model_size_pct'], model_qty=r['model_qty'], sessions_left=r['sessions_left'],
                            flag_discount=r['flag_discount']) for r in w if r['distance_pct'] > -20],
                  sell_next_open=[dict(symbol=x['symbol'], name=x['name'], reason=x['reason'], exit_px=x['exit_px'],
                                       ret=x['ret'], entry_px=x['entry_px']) for x in exits_today if x['reason'] == 'trail'],
                  stopped_today=[dict(symbol=x['symbol'], name=x['name'], exit_px=x['exit_px'], ret=x['ret'])
                                 for x in exits_today if x['reason'] in ('stop', 'stop-gap')],
                  filled_today=[dict(symbol=x['symbol'], name=x['name'], entry_px=x['entry_px'],
                                     stop=x['entry_px'] * (1 - PARAMS['stop'])) for x in entries_today],
                  protect=[dict(symbol=p['symbol'], name=p['name'], qty=p['qty'], entry_px=p['entry_px'], hard_stop=p['hard_stop'],
                                trail=p['trail'], exit_line=p['exit_line'], last=p['last'], room_pct=p['room_pct'],
                                exit_rule=p['exit_rule']) for p in pos],
                  crowding_30d=crowd_now)
    write_json('positions.json', dict(as_of=today, equity=live_eq, cash=live_cash, positions=pos, exits_today=exits_today,
                                      entries_today=entries_today, live_trades=live_trades, live_start=LIVE_START,
                                      model_equity=eq, model_positions=model_pos))
    write_json('orders.json', orders)

    # ---- equity, drawdown, benchmarks, calendar returns
    e = daily.equity; bs = bench_series(mkt.cal)
    bench_idx = {k: (v / v.dropna().iloc[0] * CAPITAL) for k, v in bs.items()}
    dd = (e / e.cummax() - 1) * 100
    write_json('equity.json', dict(dates=[d.strftime('%Y-%m-%d') for d in e.index], strategy=e.round(0).tolist(),
                                   drawdown=dd.round(2).tolist(), invested_pct=(daily.invested / daily.equity * 100).round(1).tolist(),
                                   n_open=daily.n_open.astype(int).tolist(),
                                   bench={k: v.round(0).tolist() for k, v in bench_idx.items()}, split=SPLIT, live_start=LIVE_START))
    m = e.resample('M').last(); mr = m.pct_change(); mr.iloc[0] = m.iloc[0] / CAPITAL - 1
    years = sorted(set(mr.index.year))
    grid = [[(float(mr[(mr.index.year == y) & (mr.index.month == mo)].iloc[0]) * 100 if ((mr.index.year == y) & (mr.index.month == mo)).any() else None)
             for mo in range(1, 13)] for y in years]
    yrows = []
    for y in years:
        ey = e[e.index.year == y]; prev = e[e.index.year < y]
        start = prev.iloc[-1] if len(prev) else CAPITAL
        cl = [t for t in trades if t['exit'] and pd.Timestamp(t['exit']).year == y]
        yrows.append(dict(year=y, start=start, end=ey.iloc[-1], ret=(ey.iloc[-1] / start - 1) * 100,
                          maxdd=float(((ey / ey.cummax()) - 1).min() * 100), trades=len(cl),
                          win=(np.mean([t['ret'] > 0 for t in cl]) * 100 if cl else None),
                          avg_trade=(np.mean([t['ret'] for t in cl]) if cl else None),
                          ipos=sum(1 for d in data.values() if d.date.iloc[0].year == y),
                          invested=float((daily.invested / daily.equity)[daily.index.year == y].mean() * 100),
                          bench={k: (float(v[v.index.year == y].iloc[-1] / (v[v.index.year < y].iloc[-1] if (v.index.year < y).any() else v.dropna().iloc[0]) - 1) * 100)
                                 for k, v in bs.items()}))
    write_json('returns.json', dict(years=years, monthly=grid, yearly=yrows))

    # ---- summary
    cl = [t for t in trades if t['exit_type'] != 'open']
    wins = [t['ret'] for t in cl if t['ret'] > 0]; losses = [t['ret'] for t in cl if t['ret'] <= 0]
    bsum = {}
    for k, v in bs.items():
        v = v.dropna(); yrs = (v.index[-1] - v.index[0]).days / 365.25
        vy = v.resample('A').last(); vyr = vy.pct_change(); vyr.iloc[0] = vy.iloc[0] / v.iloc[0] - 1
        bsum[k] = dict(final=CAPITAL * v.iloc[-1] / v.iloc[0], cagr=((v.iloc[-1] / v.iloc[0]) ** (1 / yrs) - 1) * 100,
                       maxdd=float((v / v.cummax() - 1).min() * 100), worst_year=float(vyr.min() * 100))
    gp = sum(t['pnl'] for t in cl if t['pnl'] > 0); gl = -sum(t['pnl'] for t in cl if t['pnl'] < 0)
    summary = dict(as_of=today, start=mkt.cal[0], capital=CAPITAL, final=eq, total_return=(eq / CAPITAL - 1) * 100,
                   cagr=s['CAGR'], maxdd=s['maxDD'], calmar=s['Calmar'], sharpe=s['Sharpe'], vol=s['vol'],
                   cagr_18_23=s['CAGR_2018_23'], cagr_24_26=s['CAGR_2024_26'], dd_18_23=s['DD_2018_23'], dd_24_26=s['DD_2024_26'],
                   worst_year=s['worst_year'], avg_invested=s['avg_invested'], current_dd=float(dd.iloc[-1]),
                   trades=len(cl), open=len(model_pos), win_rate=len(wins) / len(cl) * 100 if cl else None,
                   avg_win=np.mean(wins) if wins else None, avg_loss=np.mean(losses) if losses else None,
                   profit_factor=gp / gl if gl else None, signals=len(T), skipped=len(T) - len(L),
                   equity=eq, cash=cash, invested=eq - cash, model_open=len(model_pos), free_slots=free, slots=SLOTS,
                   live_equity=live_eq, live_open=len(pos),
                   n_buy=len(orders['buy']), n_sell=len(orders['sell_next_open']), n_watch=len(w),
                   universe=len(data), bench=bsum,
                   exit_mix_signals={k: int(sum(1 for x in sig if x['exit_type'] == k)) for k in ['stop', 'trail_loss', 'trail_profit', 'open']})
    write_json('summary.json', summary)

    # ---- IPO pipeline
    up = cal[cal.listing_date > today].sort_values('listing_date') if len(cal) else cal
    recent = []
    for _, r in man.sort_values('listed', ascending=False).iterrows():
        sym = r.symbol if isinstance(r.symbol, str) else ''
        st = r.status
        if sym in data:
            x = data[sym]; n = len(x)
            if sym in traded:
                tr = [t for t in trades if t['symbol'] == sym]
                st = 'in portfolio' if tr and tr[0]['exit_type'] == 'open' else ('traded' if tr else 'broke out (no free slot)')
            elif n < 3:
                st = f'base forming: day {n} of 3'
            elif n <= PARAMS['max_entry']:
                st = 'on watchlist'
        elif st == 'included' and isinstance(r.daily_file, str) and os.path.exists(os.path.join(ROOT, r.daily_file)):
            st = f'base forming: day {len(pd.read_csv(os.path.join(ROOT, r.daily_file)))} of 3'
        recent.append(dict(symbol=sym, name=r['name'], listed=r.listed, status=st, source=r.source))
    young = []
    for sym, x in data.items():
        if (today - x.date.iloc[0]).days <= 45:
            lvl = x.high.values[:3].max() if len(x) >= 3 else None
            young.append(dict(symbol=sym, name=nm(sym), listed=x.date.iloc[0], sessions=len(x), level=lvl,
                              level_set=x.date.iloc[2] if len(x) >= 3 else None, last=x.close.iloc[-1],
                              broke_out=sym in traded))
    young.sort(key=lambda r: r['listed'], reverse=True)
    write_json('pipeline.json', dict(as_of=today,
                                     upcoming=[dict(name=r['name'], listing_date=r.listing_date, open_date=r.get('open_date'),
                                                    close_date=r.get('close_date'), issue_price=r.issue_price, gmp_pct=r.gmp_pct,
                                                    subscription_x=r.subscription_x, size_cr=r.size_cr) for _, r in up.iterrows()],
                                     recent=young, live_listings=recent, review=review,
                                     calendar_rows=len(cal), sources=sources))

    # ---- worked examples for the "How it works" page
    ex = {}
    for key, sym in [('winner', 'VENUSPIPES.NS'), ('loser', 'SONA.NS')]:
        t = T[T.symbol == sym]
        if len(t):
            t = t.iloc[0]; x = data[sym]; end = min(len(x), int(t.exit_idx) + 25)
            c = x.close.values
            ex[key] = dict(symbol=sym, name=nm(sym), level=t.level, entry_idx=int(t.entry_idx), entry=t.entry, entry_px=t.entry_px,
                           exit_idx=int(t.exit_idx), exit=t.exit, exit_px=t.exit_px, reason=t.reason, ret=t.ret,
                           stop=t.entry_px * (1 - PARAMS['stop']),
                           trail_line=(pd.Series(c[int(t.entry_idx):int(t.exit_idx) + 1]).cummax() * (1 - PARAMS['trail'])).round(2).tolist(),
                           chart=ohlc(x, 0, end))
    write_json('examples.json', ex)

    # ---- scorecard: live (forward) trades vs backtest expectations
    hist = [x for x in sig if not x['live'] and x['exit_type'] != 'open']
    # 'Taken?' on the live page = did YOUR live account take it (the backtest model's slots are a separate book)
    live_taken = set(LL.symbol) if LL is not None and len(LL) else set()
    live = [dict(x, taken=x['symbol'] in live_taken) for x in sig if x['live']]
    exp = {k: sum(1 for x in hist if x['exit_type'] == k) / len(hist) * 100 for k in ['stop', 'trail_loss', 'trail_profit']}
    lc = [x for x in live if x['exit_type'] != 'open']
    eq_live = dL.equity if dL is not None else e.iloc[0:0]
    write_json('scorecard.json', dict(live_start=LIVE_START, expected=exp,
                                      expected_big=sum(1 for x in hist if x['ret'] >= 50) / len(hist) * 100,
                                      live_closed=len(lc), live_open=sum(1 for x in live if x['exit_type'] == 'open'),
                                      live_mix={k: sum(1 for x in lc if x['exit_type'] == k) for k in ['stop', 'trail_loss', 'trail_profit']},
                                      live_big=sum(1 for x in lc if x['ret'] >= 50),
                                      live_avg=np.mean([x['ret'] for x in lc]) if lc else None, live_signals=live,
                                      live_equity=dict(dates=[d.strftime('%Y-%m-%d') for d in eq_live.index],
                                                       value=(eq_live / eq_live.iloc[0] * 100).round(2).tolist() if len(eq_live) else [])))

    # ---- risk (slow; weekly with --full, or when missing)
    rp = os.path.join(SITE_DATA, 'risk.json')
    if full or not os.path.exists(rp):
        write_json('risk.json', risk_stats(T, mkt, sig, trades))
    stale = sorted(sym for sym, x in data.items() if (today - x.date.iloc[0]).days <= 400 and x.date.iloc[-1] < today
                   and sym in set(T[T.reason == 'open'].symbol) | {r['symbol'] for r in w})
    write_json('meta.json', dict(as_of=today, built_at=datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'),
                                 universe=len(data), signals=len(T), live_start=LIVE_START, sources=sources,
                                 stale=stale, price_failures=bad_prices, log=RUNLOG,
                                 rules=dict(base_bars=PARAMS['base_bars'], stop=PARAMS['stop'], trail=PARAMS['trail'],
                                            max_entry=PARAMS['max_entry'], slots=SLOTS, base_size=15, min_size=5, max_size=30,
                                            ref_atr=REF_ATR_PCT, liquidity_cap=5, cost_side=COST_SIDE * 100)))
    return summary, orders


def risk_stats(T, mkt, sig, trades):
    log('ok', 'computing risk statistics (slow)')
    rng = np.random.default_rng(42); miss = []
    for _ in range(40):
        keep = rng.random(len(T)) > 0.2
        miss.append(summarize(simulate(T[keep].reset_index(drop=True), mkt, SIZING, SLOTS)[0])['CAGR'])
    top = T.sort_values('ret', ascending=False).head(10).index
    no_top = summarize(simulate(T.drop(top).reset_index(drop=True), mkt, SIZING, SLOTS)[0])
    every = summarize(simulate(T, mkt, liquidity_capped(lambda ctx, t: ctx['equity'] / 33, 0.05), 400)[0])
    d, _ = simulate(T, mkt, SIZING, SLOTS); r = d.equity.pct_change().dropna().values
    boots_c, boots_d = [], []
    nb = len(r) // 21
    for _ in range(1000):
        idx = np.concatenate([np.arange(k, k + 21) for k in rng.integers(0, len(r) - 21, nb)])
        path = np.cumprod(1 + r[idx]); yrs = len(path) / 252
        boots_c.append((path[-1] ** (1 / yrs) - 1) * 100); boots_d.append(float((path / np.maximum.accumulate(path) - 1).min() * 100))
    coh = pd.DataFrame(sig); coh['year'] = pd.to_datetime(coh.listed).dt.year
    coh = coh[coh.exit_type != 'open'].groupby('year').agg(n=('ret', 'size'), mean=('ret', 'mean'), median=('ret', 'median'),
                                                          big=('ret', lambda x: (x >= 50).mean() * 100)).reset_index()
    pn = sorted([t['pnl'] for t in trades], reverse=True); tot = sum(pn)
    return dict(miss20=miss, no_top10=dict(cagr=no_top['CAGR'], maxdd=no_top['maxDD']),
                every_signal=dict(cagr=every['CAGR'], maxdd=every['maxDD']),
                boot_cagr=boots_c, boot_dd=boots_d, cohorts=coh.to_dict('records'),
                concentration={str(k): sum(pn[:k]) / tot * 100 for k in [1, 5, 10, 20]})


def telegram(summary, orders):
    tok, chat = os.getenv('TELEGRAM_BOT_TOKEN'), os.getenv('TELEGRAM_CHAT_ID')
    if not tok or not chat:
        return
    lines = [f"NEW-B | close {summary['as_of'].date()} | your slots {SLOTS - orders['free_slots']}/{SLOTS} used"]
    for x in orders['sell_next_open']:
        lines.append(f"SELL at open: {x['name']} (closed below its trail line)")
    for x in orders['stopped_today']:
        lines.append(f"Stopped today: {x['name']} at {x['exit_px']:.2f}")
    for x in orders['filled_today']:
        lines.append(f"Bought today: {x['name']} @ {x['entry_px']:.2f} -> set stop {x['stop']:.2f}")
    if orders['free_slots'] > 0:
        for x in orders['buy'][:8]:
            lines.append(f"Buy-stop {x['name']}: trigger {x['trigger']:.2f}, limit {x['limit']:.2f} ({x['distance_pct']:+.1f}% away)")
    else:
        lines.append('All 6 slots full: no new buy orders.')
    for x in orders['protect']:
        lines.append(f"Hold {x['name']}: stop-loss order at {x['hard_stop']:.2f}; sell next open if a close is below {x['trail']:.2f}"
                     if x['trail'] > x['hard_stop'] else f"Hold {x['name']}: keep the stop-loss order at {x['hard_stop']:.2f}")
    try:
        requests.post(f'https://api.telegram.org/bot{tok}/sendMessage', data=dict(chat_id=chat, text='\n'.join(lines)), timeout=30)
        log('ok', 'Telegram message sent')
    except Exception as e:
        log('warn', f'Telegram failed: {str(e)[:60]}')


def main():
    full = '--full' in sys.argv; offline = '--offline' in sys.argv
    t0 = time.time(); sources = {}
    if offline:
        cal = pd.read_csv(os.path.join(CAL_DIR, 'calendar.csv'), parse_dates=['listing_date', 'open_date', 'close_date']) \
            if os.path.exists(os.path.join(CAL_DIR, 'calendar.csv')) else pd.DataFrame(columns=['name', 'listing_date', 'issue_price'])
        nse = pd.DataFrame(columns=['SYMBOL', 'NAME OF COMPANY', 'SERIES', 'DATE OF LISTING', 'norm'])
        sources = dict(calendar='offline', nse='offline', prices='offline'); bad = []
        man = pd.read_csv(LIVE_MAN, parse_dates=['listed']) if os.path.exists(LIVE_MAN) else pd.DataFrame(
            columns=['symbol', 'name', 'listed', 'status', 'source'])
        review = []
    else:
        cal, sources['calendar'] = fetch_calendar()
        nse, sources['nse'] = fetch_nse_list()
        man = add_new_listings(cal, nse)
        review = nse_review_list(nse, cal, man)
        data = load_universe(); T = generate_trades(data)
        today = max(d.date.iloc[-1] for d in data.values())
        active = [sym for sym, d in data.items() if (today - d.date.iloc[0]).days <= 300] + list(T[T.reason == 'open'].symbol)
        # brand-new listings have < MIN_BARS bars, so load_universe() leaves them out: refresh them anyway, or they never grow
        man_now = pd.read_csv(LIVE_MAN, parse_dates=['listed']) if os.path.exists(LIVE_MAN) else pd.DataFrame(columns=['symbol', 'listed', 'status'])
        active += list(man_now[(man_now.status == 'included') & (man_now.listed >= today - pd.Timedelta(days=300))].symbol)
        bad = update_prices(active)
        last_bhav = patch_from_bhav(active)
        bad = [b for b in bad if b not in PATCHED]
        sources['prices'] = 'live' if len(bad) < 10 else 'partial'
        sources['nse_bhavcopy'] = str(last_bhav.date()) if last_bhav is not None else 'unavailable'
        update_benchmarks()
    data = load_universe(); T = generate_trades(data); mkt = Market(data)
    # an open trade must stay open even if its own price file lags the calendar by a day (e.g. a BSE-only stock)
    T.loc[T.reason == 'open', 'exit'] = pd.Timestamp('2100-01-01')
    daily, L = simulate(T, mkt, SIZING, SLOTS)
    log('ok', f'strategy run: {len(data)} IPOs, {len(T)} signals, {len(L)} portfolio trades, data to {mkt.cal[-1].date()}')
    mp = os.path.join(SITE_DATA, 'meta.json')
    prev_asof = json.load(open(mp, encoding='utf-8')).get('as_of') if os.path.exists(mp) else None
    summary, orders = build(data, T, mkt, daily, L, cal, review, man, sources, bad, full)
    if not offline and str(summary['as_of'].date()) != prev_asof:    # one message per new close, however many runs
        telegram(summary, orders)
    log('ok', f'done in {time.time() - t0:.0f}s')
    # re-write meta with the complete log
    m = json.load(open(mp, encoding='utf-8')); m['log'] = RUNLOG
    json.dump(m, open(mp, 'w', encoding='utf-8'), separators=(',', ':'))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        traceback.print_exc(); sys.exit(1)
