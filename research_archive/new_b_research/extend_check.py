import sys, os
sys.path.insert(0, '../../engine')
import numpy as np, pandas as pd
import new_b_engine as NB
from new_b_engine import load_universe, generate_trades, Market, simulate, summarize, fixed_fraction, vol_scaled, liquidity_capped
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
YF = sys.argv[1]
data = load_universe(); T0 = generate_trades(data)

def yfd(s):
    y = pd.read_csv(os.path.join(YF, s + '.csv')); y['date'] = pd.to_datetime(y['date']).dt.tz_localize(None).dt.normalize()
    return y.dropna(subset=['open', 'high', 'low', 'close'])

print('=== A. PRICE CROSS-CHECK vs Yahoo on overlapping days (close ratio Yahoo/local) ===')
rows = []
for f in os.listdir(YF):
    s = f[:-4]; y = yfd(s).set_index('date'); l = data[s].set_index('date')
    j = l.join(y, rsuffix='_y', how='inner')
    r = j.close_y / j.close
    rows.append(dict(symbol=s, overlap_days=len(j), ratio_med=r.median(), ratio_min=r.min(), ratio_max=r.max(),
                     share_within_1pct=((r / r.median() - 1).abs() < 0.01).mean() * 100))
X = pd.DataFrame(rows)
print(f'{len(X)} symbols | median ratio {X.ratio_med.median():.4f} | symbols with >=95% of days within 1% of their own ratio: '
      f'{(X.share_within_1pct >= 95).sum()} | ratio != 1 (adjusted for later split/bonus): {(abs(X.ratio_med - 1) > 0.01).sum()}')
print(X[X.share_within_1pct < 95].round(3).to_string(index=False))

print('\n=== B. TOP TRADES: entry/exit prices vs Yahoo (local-scale) ===')
for s in ['JYOTICNC.NS', 'ATHERENERG.NS', 'AZAD.NS', 'LENSKART.NS', 'MOTISONS.NS', 'RBZJEWEL.NS', 'INNOVACAP.NS', 'IREDA.NS', 'KSHINTL.NS', 'BELRISE.NS']:
    t = T0[T0.symbol == s].iloc[0]; y = yfd(s).set_index('date'); l = data[s].set_index('date')
    k = l.close.reindex(y.index).dropna(); ratio = (y.close.reindex(k.index) / k).median()
    print(f'{s:14s} entry {t.entry.date()} local open/high {l.loc[t.entry, "open"]:.1f}/{l.loc[t.entry, "high"]:.1f}  yahoo {y.loc[t.entry, "open"] / ratio:.1f}/{y.loc[t.entry, "high"] / ratio:.1f} | '
          f'exit {t.exit.date()} local close {l.loc[t.exit, "close"]:.1f} yahoo {y.loc[t.exit, "close"] / ratio:.1f}')

print('\n=== C. EXTEND TRUNCATED HISTORIES WITH YAHOO BARS (scaled to local prices) ===')
ext = dict(data); n_ext = 0
for f in os.listdir(YF):
    s = f[:-4]; l = data[s]
    if l.date.iloc[-1] >= pd.Timestamp('2026-01-01'): continue
    y = yfd(s); ov = y.merge(l[['date', 'close']], on='date', suffixes=('', '_l'))
    ratio = (ov.close / ov.close_l).tail(20).median()
    add = y[y.date > l.date.iloc[-1]].copy()
    for c in ['open', 'high', 'low', 'close']: add[c] = add[c] / ratio
    add['volume'] = add['volume'] * ratio
    ext[s] = pd.concat([l, add[l.columns.intersection(add.columns)]], ignore_index=True); n_ext += 1
print(f'extended {n_ext} symbols')
T1 = generate_trades(ext)
m0, m1 = Market(data), Market(ext)
cmp = T0.merge(T1, on='symbol', how='outer', suffixes=('_old', '_new'), indicator=True)
print('signals old', len(T0), 'new', len(T1), '| only old', (cmp._merge == 'left_only').sum(), '| only new', (cmp._merge == 'right_only').sum())
chg = cmp[(cmp._merge == 'both') & ((cmp.exit_old != cmp.exit_new) | (cmp.entry_old != cmp.entry_new))]
print('trades whose entry or exit changed:')
print(chg[['symbol', 'entry_old', 'exit_old', 'ret_old', 'reason_old', 'entry_new', 'exit_new', 'ret_new', 'reason_new']].round(1).to_string(index=False))
print('new trades:'); print(cmp[cmp._merge == 'right_only'][['symbol', 'entry_new', 'exit_new', 'ret_new', 'reason_new']].round(1).to_string(index=False))

print('\n=== D. PORTFOLIOS: truncated data vs extended data (5% liquidity cap) ===')
rows = {}
for k, (fn, n) in {'fixed 10% x10': (fixed_fraction(0.10), 10), 'fixed 15% x6': (fixed_fraction(0.15), 6),
                   'fixed 20% x5': (fixed_fraction(0.20), 5), 'fixed 25% x4': (fixed_fraction(0.25), 4),
                   'fixed 33% x3': (fixed_fraction(0.33), 3),
                   'vol 15% (5-30%) x6': (vol_scaled(0.15, 0.30, 0.05), 6), 'vol 20% (7-40%) x5': (vol_scaled(0.20, 0.40, 0.07), 5)}.items():
    fn = liquidity_capped(fn, 0.05)
    for lab, TT, mm in [('old data', T0, m0), ('extended', T1, m1)]:
        s = summarize(simulate(TT, mm, fn, n)[0])
        rows[(k, lab)] = {c: s[c] for c in ['final_lakh', 'CAGR', 'maxDD', 'CAGR_2018_23', 'CAGR_2024_26', 'worst_year']}
print(pd.DataFrame(rows).T.round(2).to_string())
pd.to_pickle(ext, 'extended_data.pkl')
