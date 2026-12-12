"""Issue price vs listing price: does the listing-day gain/loss (at the open and at the close) affect NEW-B?

listing_open_gain  = listing-day open  / issue price - 1
listing_close_gain = listing-day close / issue price - 1   (Chittorgarh's listing_day_closing_price)
listing_day_move   = listing-day close / listing-day open - 1
The open is derived from our own bars as close_gain-adjusted ratio (open/close of day 1), so split/bonus adjustments
in our price files cancel out. Everything here is known by the end of listing day, i.e. before any NEW-B entry (day 4+).
Output: results/listing_gain_test.txt
"""
import os
import numpy as np, pandas as pd
from new_b_engine import load_universe, generate_trades, Market, simulate, summarize, vol_scaled, liquidity_capped, ROOT

lines = []
def p(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); lines.append(s)

data = load_universe(); T = generate_trades(data); mkt = Market(data)
SIZING = liquidity_capped(vol_scaled(0.15, 0.30, 0.05), 0.05); SLOTS = 6
ex = pd.read_csv(os.path.join(ROOT, 'data', 'ipo_meta', 'ipo_meta_extra.csv'))[['symbol', 'issue_price_final', 'listing_day_closing_price']]

U = pd.DataFrame([dict(symbol=s, list_date=d.date[0], o0=d.open[0], c0=d.close[0]) for s, d in data.items()]).merge(ex, on='symbol', how='left')
U['listing_close_gain'] = U.listing_day_closing_price / U.issue_price_final - 1
U['listing_day_move'] = U.c0 / U.o0 - 1
U['listing_open_gain'] = (1 + U.listing_close_gain) / (1 + U.listing_day_move) - 1
U['in_sample'] = U.list_date < pd.Timestamp('2024-01-01')
U = U.merge(T[['symbol', 'ret']], on='symbol', how='left')
U['triggered'] = U.ret.notna(); U['big'] = U.ret >= 50
bad = U[(U.listing_close_gain.abs() > 3) | U.listing_close_gain.isna()]
p(f'IPOs {len(U)} | with issue price + listing close {U.listing_close_gain.notna().sum()} | dropped as missing/implausible: {list(bad.symbol)}')
U = U.drop(bad.index)
# sanity: our day-1 close vs the site's listing close should be the same day (ratio stable unless adjusted later)
p('median |our listing open - site-implied| check skipped; listing-day move taken from our own bars')

BINS = [-1, -0.10, 0, 0.10, 0.25, 0.50, 10]
LABS = ['< -10%', '-10..0%', '0..10%', '10..25%', '25..50%', '> 50%']

def table(col, title):
    p(f'\n=== {title} ===')
    p(f'{"bucket":10s} | {"2018-23: IPOs trig% n  mean  med  big%":40s} | {"2024+: IPOs trig% n  mean  med  big%":40s}')
    for lab in LABS:
        out = []
        for D in [U[U.in_sample], U[~U.in_sample]]:
            x = D[pd.cut(D[col], BINS, labels=LABS) == lab]; tr = x[x.triggered]
            out.append(f'{len(x):4d} {100*x.triggered.mean() if len(x) else 0:4.0f}% {len(tr):3d} {tr.ret.mean() if len(tr) else np.nan:6.1f} '
                       f'{tr.ret.median() if len(tr) else np.nan:5.1f} {100*tr.big.mean() if len(tr) else np.nan:4.0f}%')
        p(f'{lab:10s} | {out[0]:40s} | {out[1]:40s}')
    for lab, D in [('2018-23', U[U.in_sample & U.triggered]), ('2024+', U[~U.in_sample & U.triggered])]:
        p(f'   Spearman rho with trade return, {lab}: {D[col].corr(D.ret, method="spearman"):+.2f} (n {len(D)})')

table('listing_open_gain', 'LISTING-DAY OPEN vs ISSUE PRICE')
table('listing_close_gain', 'LISTING-DAY CLOSE vs ISSUE PRICE')

p('\n=== LISTING-DAY MOVE (close vs open): did the listing pop hold or fade? ===')
MB = [-1, -0.05, 0, 0.05, 10]; ML = ['faded > 5%', 'faded 0-5%', 'held 0-5%', 'ran > 5%']
for lab in ML:
    out = []
    for D in [U[U.in_sample], U[~U.in_sample]]:
        x = D[pd.cut(D.listing_day_move, MB, labels=ML) == lab]; tr = x[x.triggered]
        out.append(f'{len(x):4d} trig {100*x.triggered.mean() if len(x) else 0:3.0f}% n{len(tr):3d} mean {tr.ret.mean():6.1f} big {100*tr.big.mean():3.0f}%')
    p(f'{lab:12s} | 18-23: {out[0]} | 24+: {out[1]}')

p('\n=== COMBINED: listing open gain (premium / discount) x listing-day move ===')
U['open_grp'] = np.where(U.listing_open_gain < 0, 'discount open', np.where(U.listing_open_gain < 0.25, 'premium 0-25%', 'premium > 25%'))
U['move_grp'] = np.where(U.listing_day_move < 0, 'faded', 'held/ran')
for lab, D in [('2018-23', U[U.in_sample & U.triggered]), ('2024+', U[~U.in_sample & U.triggered])]:
    g = D.groupby(['open_grp', 'move_grp']).ret.agg(n='count', mean='mean', median='median')
    g['big%'] = D.groupby(['open_grp', 'move_grp']).big.mean() * 100
    p(lab); p(g.round(1).to_string())

p('\n=== PORTFOLIO: skip rules based on the listing ===')
def run(keep_syms, name):
    TT = T[T.symbol.isin(keep_syms) | ~T.symbol.isin(U.symbol)].reset_index(drop=True)   # IPOs without listing data are kept
    s = summarize(simulate(TT, mkt, SIZING, SLOTS)[0])
    p(f'{name:44s} signals {len(TT):3d} | CAGR {s["CAGR"]:5.1f} DD {s["maxDD"]:6.1f} | 18-23 {s["CAGR_2018_23"]:5.1f} DD {s["DD_2018_23"]:6.1f} | '
      f'24-26 {s["CAGR_2024_26"]:5.1f} DD {s["DD_2024_26"]:6.1f}')
run(set(U.symbol), 'frozen (no filter)')
for lo in [-0.10, 0.0]:
    run(set(U[U.listing_close_gain >= lo].symbol), f'skip listing CLOSE below issue {lo:+.0%}')
    run(set(U[U.listing_open_gain >= lo].symbol), f'skip listing OPEN below issue {lo:+.0%}')
for hi in [0.50, 0.75, 1.0]:
    run(set(U[U.listing_close_gain <= hi].symbol), f'skip listing CLOSE above issue +{hi:.0%}')
    run(set(U[U.listing_open_gain <= hi].symbol), f'skip listing OPEN above issue +{hi:.0%}')
run(set(U[U.listing_day_move >= -0.05].symbol), 'skip if listing day faded > 5%')
run(set(U[U.listing_day_move >= 0].symbol), 'skip if listing day closed below open')

open(os.path.join(ROOT, 'results', 'listing_gain_test.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
U.to_csv(os.path.join(ROOT, 'results', 'listing_gain_by_ipo.csv'), index=False)
