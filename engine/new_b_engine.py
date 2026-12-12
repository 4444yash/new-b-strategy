"""
NEW-B: Indian mainboard post-IPO breakout (strategy code MB-IPO-D3H-STOP-PCT15)
================================================================================
Universe : mainboard IPOs from data/manifests/master_symbol_universe.csv, listed 2017-06 onward,
           minus the SME listings in data/manifests/sme_excluded.csv.
Entry    : buy-stop resting at LEVEL = highest high of listing day, day 2 and day 3.
           From day 4 on, the first bar whose high > LEVEL fills at max(open, LEVEL).
Stop     : 15% below the fill, intraday (a gap below fills at the open). Checked from the fill bar.
Trail    : exit at the close when close < 85% of the highest close since entry (from the bar after entry).
One trade per IPO. Costs: 0.25% per side (0.5% round trip).
Portfolio: daily mark-to-market. Exits are processed before entries. Same-day entries are taken in
           alphabetical order. Sizing comes from a pluggable function (see simulate()).
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COST_SIDE = 0.0025
MIN_BARS = 3  # 3 base bars set the level; such a stock can break out on the next session (was 10; lowered for live use)
SPLIT = pd.Timestamp('2024-01-01')          # 2018-23 = rule-selection period, 2024+ = out-of-sample check
PARAMS = dict(base_bars=3, stop=0.15, trail=0.15, max_entry=180)   # max_entry: breakout must come within 180 sessions of listing (frozen 2026-12-10)


# ----------------------------------------------------------------------------- data
def load_universe(root=ROOT, exclude_sme=True, extend=True, include_added=True, include_oos_2026h2=True,
                  extend_recent=True, end=None):
    """include_oos_2026h2: the 50 mainboard listings of 17 Jul - 24 Sep 2026 (data/manifests/oos_2026h2_listings.csv).
    extend_recent: append Yahoo bars up to the latest download (10 Dec 2026). end: cut all data at this date."""
    """extend=True: 117 local files stop early (2019-2024). Bars after the local end are appended from
    data/ohlcv_daily_yahoo_ext (Yahoo Finance), rescaled to the local price level using the last 20 overlapping closes.
    include_added=True: also load the mainboard IPOs that were in the manifest without a price file, downloaded from
    Yahoo into data/ohlcv_daily_yahoo_added (rows with status 'included' in data/manifests/added_from_yahoo.csv)."""
    man = pd.read_csv(os.path.join(root, 'data/manifests/master_symbol_universe.csv'))
    man = man[man.has_daily_data & (man.cohort != 'Unknown') & (pd.to_datetime(man.first_date) >= '2017-06-01')]
    if exclude_sme:
        sme = set(pd.read_csv(os.path.join(root, 'data/manifests/sme_excluded.csv')).symbol)
        man = man[~man.symbol.isin(sme)]
    out = {}
    for _, m in man.iterrows():
        d = _read(os.path.join(root, m.daily_file))
        if extend:
            d = _extend(root, m.symbol, d)
        if len(d) >= MIN_BARS:
            out[m.symbol] = d
    extra = []
    if include_added:
        extra.append('data/manifests/added_from_yahoo.csv')
    if include_oos_2026h2:
        extra.append('data/manifests/oos_2026h2_listings.csv')
        extra.append('data/manifests/oos_2026q4_listings.csv')   # 24 Sep - 3 Dec 2026 listings (engine/fetch_new_listings.py)
    extra.append('data/manifests/live_listings.csv')   # added automatically by engine/daily_run.py (live operation)
    for mf in extra:
        mf = os.path.join(root, mf)
        if not os.path.exists(mf):
            continue
        for _, m in pd.read_csv(mf).query("status == 'included'").iterrows():
            if m.symbol not in out:
                d = _read(os.path.join(root, m.daily_file))
                if len(d) >= MIN_BARS:
                    out[m.symbol] = d
    if extend_recent:   # bring every stock up to the latest Yahoo date (data/ohlcv_daily_yahoo_recent)
        out = {s: _extend(root, s, d, folder='data/ohlcv_daily_yahoo_recent', only_if_before=None) for s, d in out.items()}
        # daily updates written by engine/daily_run.py (no-op for stocks without a live file)
        out = {s: _extend(root, s, d, folder='data/ohlcv_daily_live', only_if_before=None) for s, d in out.items()}
    if end:
        out = {s: d[d.date <= pd.Timestamp(end)].reset_index(drop=True) for s, d in out.items()}
        out = {s: d for s, d in out.items() if len(d) >= MIN_BARS}
    return out


def _read(path):
    d = pd.read_csv(path)
    d['date'] = pd.to_datetime(d['date']).dt.tz_localize(None).dt.normalize() if pd.to_datetime(d['date']).dt.tz is not None \
        else pd.to_datetime(d['date']).dt.normalize()
    d = d.dropna(subset=['open', 'high', 'low', 'close']).reset_index(drop=True)
    c = d.close.values
    if len(c) >= 3:  # drop one-bar spike-and-revert prints (e.g. unadjusted muhurat sessions)
        a, b = c[1:-1] / c[:-2], c[2:] / c[1:-1]
        d = d.drop(index=np.where(((a > 1.4) & (b < 0.72)) | ((a < 0.72) & (b > 1.4)))[0] + 1).reset_index(drop=True)
    return d[['date', 'open', 'high', 'low', 'close', 'volume']]


def _extend(root, sym, d, folder='data/ohlcv_daily_yahoo_ext', only_if_before='2026-01-01'):
    f = os.path.join(root, folder, sym + '.csv')
    if not os.path.exists(f) or (only_if_before and d.date.iloc[-1] >= pd.Timestamp(only_if_before)):
        return d
    y = pd.read_csv(f)
    y['date'] = pd.to_datetime(y['date']).dt.tz_localize(None).dt.normalize()
    y = y.dropna(subset=['open', 'high', 'low', 'close'])
    ov = y.merge(d[['date', 'close']], on='date', suffixes=('', '_l'))
    if len(ov) < 5:
        return d
    ratio = (ov.close / ov.close_l).tail(20).median()
    add = y[y.date > d.date.iloc[-1]].copy()
    for c in ['open', 'high', 'low', 'close']:
        add[c] = add[c] / ratio
    add['volume'] = add['volume'] * ratio
    return pd.concat([d, add[['date', 'open', 'high', 'low', 'close', 'volume']]], ignore_index=True)


# ----------------------------------------------------------------------------- one trade per IPO
def generate_trade(sym, d, base_bars=3, stop=0.15, trail=0.15, max_entry=None):
    o, h, l, c = (d[x].values for x in ['open', 'high', 'low', 'close'])
    level = h[:base_bars].max()
    last = len(c) if max_entry is None else min(len(c), max_entry + 1)
    j = next((k for k in range(base_bars, last) if h[k] > level), None)
    if j is None:
        return None
    px = max(o[j], level); sl = px * (1 - stop); best = px
    for k in range(j, len(c)):
        if k > j and o[k] <= sl:
            xi, xp, why = k, o[k], 'stop-gap'; break
        if l[k] <= sl:
            xi, xp, why = k, sl, 'stop'; break
        best = max(best, c[k])
        if k > j and c[k] < (1 - trail) * best:
            xi, xp, why = k, c[k], 'trail'; break
    else:
        xi, xp, why = len(c) - 1, c[-1], 'open'
    return dict(symbol=sym, list_date=d.date[0], level=level, entry_idx=j, entry=d.date[j], entry_px=px,
                exit_idx=xi, exit=d.date[xi], exit_px=xp, reason=why, hold=xi - j,
                ret=(xp / px - 1) * 100 - 2 * COST_SIDE * 100,
                atr_pct=_atr_pct(h, l, c, j), tv_med20=float(np.median((d.volume * d.close).values[max(0, j - 19):j + 1])))


def _atr_pct(h, l, c, j, n=14):
    """ATR(n) as % of price, using bars before the entry bar only (known at the time of the order)."""
    k = max(1, j)
    tr = np.maximum.reduce([h[1:k] - l[1:k], abs(h[1:k] - c[:k - 1]), abs(l[1:k] - c[:k - 1])]) if k > 1 else np.array([h[0] - l[0]])
    return float(tr[-n:].mean() / c[k - 1] * 100)


def generate_trades(data, **kw):
    p = {**PARAMS, **kw}
    T = pd.DataFrame([t for s, d in data.items() if (t := generate_trade(s, d, **p))])
    T['in_sample'] = T.list_date < SPLIT
    return T


# ----------------------------------------------------------------------------- portfolio
class Market:
    """Calendar + forward-filled close matrix, so mark-to-market is fast."""
    def __init__(self, data, start='2018-01-22', end=None):
        cal = pd.DatetimeIndex(sorted(set(np.concatenate([d.date.values for d in data.values()]))))
        cal = cal[cal >= start]
        if end: cal = cal[cal <= end]
        self.cal = cal
        self.syms = list(data)
        self.col = {s: i for i, s in enumerate(self.syms)}
        self.close = pd.concat({s: d.set_index('date').close for s, d in data.items()}, axis=1) \
                       .reindex(cal).ffill().values


def fixed_fraction(frac):
    return lambda ctx, t: ctx['equity'] * frac


REF_ATR_PCT = 3.92   # median entry ATR(14)% of the 2018-23 signals: frozen, never re-estimated on later data


def vol_scaled(base=0.15, cap=0.30, floor=0.05, ref_atr=REF_ATR_PCT):
    """Position = base fraction x (reference ATR% / this stock's ATR% at entry), clipped to [floor, cap].
    A calm breakout gets more than `base`, a wild one less. Same ATR as the reference -> exactly `base`."""
    return lambda ctx, t: ctx['equity'] * float(np.clip(base * ref_atr / t.atr_pct, floor, cap))


def liquidity_capped(sizing, max_share=0.05):
    """Never buy more than `max_share` of the stock's median daily traded value (20 bars up to entry)."""
    return lambda ctx, t: min(sizing(ctx, t), max_share * t.tv_med20)


def simulate(T, mkt, sizing, max_pos=10, capital=1_000_000, adds=None):
    """
    sizing(ctx, trade) -> rupees to allocate. ctx has equity (previous close MTM), cash, n_open, peak, dd.
    adds: optional DataFrame of scale-in legs (columns: parent, add_date, add_px, frac_of_equity); an add
          does not use a slot and exits together with its parent.
    Returns (daily DataFrame, ledger DataFrame).
    """
    T = T.reset_index(drop=True)
    ent = T.groupby('entry').groups; ext = T.groupby('exit').groups
    add_by_day = adds.groupby('add_date').groups if adds is not None and len(adds) else {}
    cash, pos, eq, peak = float(capital), {}, float(capital), float(capital)
    rows, led = [], []
    for di, day in enumerate(mkt.cal):
        for i in ext.get(day, []):
            if i in pos:
                p = pos.pop(i); v = p['qty'] * T.at[i, 'exit_px'] * (1 - COST_SIDE); cash += v
                led.append(dict(tid=i, alloc=p['cost'], pnl=v - p['cost'], added=p['added']))
        for a in add_by_day.get(day, []):
            i = adds.at[a, 'parent']
            if i in pos and day < T.at[i, 'exit']:
                amt = min(eq * adds.at[a, 'frac_of_equity'], cash)
                if amt > 0:
                    cash -= amt; pos[i]['qty'] += amt * (1 - COST_SIDE) / adds.at[a, 'add_px']
                    pos[i]['cost'] += amt; pos[i]['added'] = True
        for i in sorted(ent.get(day, []), key=lambda x: T.at[x, 'symbol']):
            if len(pos) >= max_pos:
                continue
            ctx = dict(equity=eq, cash=cash, n_open=len(pos), peak=peak, dd=eq / peak - 1)
            amt = min(sizing(ctx, T.loc[i]), cash)
            if amt <= 0:
                continue
            cash -= amt
            pos[i] = dict(qty=amt * (1 - COST_SIDE) / T.at[i, 'entry_px'], cost=amt, col=mkt.col[T.at[i, 'symbol']], added=False)
            if T.at[i, 'exit_idx'] == T.at[i, 'entry_idx']:
                p = pos.pop(i); v = p['qty'] * T.at[i, 'exit_px'] * (1 - COST_SIDE); cash += v
                led.append(dict(tid=i, alloc=p['cost'], pnl=v - p['cost'], added=False))
        mv = sum(p['qty'] * mkt.close[di, p['col']] for p in pos.values())
        eq = cash + mv; peak = max(peak, eq)
        rows.append((day, eq, cash, mv, len(pos)))
    for i, p in pos.items():   # still open at the end of the calendar
        led.append(dict(tid=i, alloc=p['cost'], pnl=p['qty'] * mkt.close[-1, p['col']] - p['cost'], added=p['added']))
    daily = pd.DataFrame(rows, columns=['date', 'equity', 'cash', 'invested', 'n_open']).set_index('date')
    ledger = pd.DataFrame(led).set_index('tid').join(T) if led else pd.DataFrame()
    return daily, ledger


def summarize(daily, capital=1_000_000):
    e = daily.equity; r = e.pct_change().dropna()
    def cagr(x): return ((x.iloc[-1] / x.iloc[0]) ** (365.25 / (x.index[-1] - x.index[0]).days) - 1) * 100 if len(x) > 1 and (x.index[-1] - x.index[0]).days > 0 else np.nan
    def mdd(x): return (x / x.cummax() - 1).min() * 100 if len(x) else np.nan
    y = e.resample('A').last(); yr = y.pct_change(); yr.iloc[0] = y.iloc[0] / capital - 1
    a, b = e[:'2023-12-31'], e['2023-12-29':]
    vol = r.std() * np.sqrt(252)
    return dict(final_lakh=e.iloc[-1] / 1e5, CAGR=cagr(e), maxDD=mdd(e), Calmar=cagr(e) / -mdd(e),
                Sharpe=(r.mean() * 252 - 0.06) / vol, vol=vol * 100,
                CAGR_2018_23=cagr(a), DD_2018_23=mdd(a), CAGR_2024_26=cagr(b), DD_2024_26=mdd(b),
                worst_year=yr.min() * 100, avg_invested=(daily.invested / daily.equity).mean() * 100)


if __name__ == '__main__':
    data = load_universe()
    T = generate_trades(data)
    mkt = Market(data)
    daily, ledger = simulate(T, mkt, fixed_fraction(0.10), max_pos=10)
    os.makedirs(os.path.join(ROOT, 'results'), exist_ok=True)
    T.to_csv(os.path.join(ROOT, 'results', 'new_b_signals.csv'), index=False)
    daily.to_csv(os.path.join(ROOT, 'results', 'new_b_equity_10x10.csv'))
    ledger.to_csv(os.path.join(ROOT, 'results', 'new_b_portfolio_trades_10x10.csv'))
    print(f'IPOs {len(data)} | signals {len(T)} | portfolio trades {len(ledger)}')
    print({k: round(v, 2) for k, v in summarize(daily).items()})
