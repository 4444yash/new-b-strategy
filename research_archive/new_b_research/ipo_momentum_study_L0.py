"""
Event study: do IPOs show unusually strong momentum in the first 1/2/3/6 months?

For every IPO with daily data:
  anchors : L0 = listing-day open, W1 = week-1 Friday close (the strategy's anchor)
  windows : 21 / 42 / 63 / 126 trading days (~1 / 2 / 3 / 6 months) after the anchor
  metrics : raw return, excess return vs Nifty 500 and Nifty Smallcap 250,
            max run-up (MFE) and max drawdown (MAE) inside the window
  control : the SAME stocks, same window lengths, starting 1 year (252 bars) after listing
Robustness: median, 10% trimmed mean, mean without top-10 names, % positive,
            Wilcoxon signed-rank test, bootstrap CI clustered by listing month,
            per-cohort breakdown.
Usage: python ipo_momentum_study.py <project_root> <bench_dir> <out_dir>
"""
import os, sys
import numpy as np, pandas as pd
from scipy import stats

ROOT, BENCH, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
WINDOWS = {'1M': 21, '2M': 42, '3M': 63, '6M': 126}
SEASON_START = 252
rng = np.random.default_rng(7)


def load_bench(name):
    b = pd.read_csv(os.path.join(BENCH, f'{name}.csv'))
    b['date'] = pd.to_datetime(b.iloc[:, 0]).dt.tz_localize(None).dt.normalize()
    return b.set_index('date')[['open', 'close']]


n500, sc250 = load_bench('nifty500'), load_bench('smallcap250')


def bench_ret(b, d0, d1, use_open):
    # index level at start (open if anchor is an open, else close) and close at end, aligned to <= date
    s = b.loc[:d0]
    e = b.loc[:d1]
    if s.empty or e.empty:
        return np.nan
    p0 = s['open'].iloc[-1] if (use_open and s.index[-1] == d0) else s['close'].iloc[-1]
    return (e['close'].iloc[-1] / p0 - 1) * 100


uni = pd.read_csv(os.path.join(ROOT, 'data/manifests/master_symbol_universe.csv'))
uni = uni[uni.has_daily_data & (uni.cohort != 'Unknown')]
uni = uni[pd.to_datetime(uni.first_date) >= '2017-06-01']  # drops KPIL (data from 2002 = not a listing)

rows, excluded, cont = [], [], []
for _, u in uni.iterrows():
    d = pd.read_csv(os.path.join(ROOT, u.daily_file))
    d['dt'] = pd.to_datetime(d['date']).dt.normalize()
    d = d.dropna(subset=['open', 'high', 'low', 'close']).reset_index(drop=True)
    if len(d) < 10:
        excluded.append((u.symbol, 'too few bars')); continue
    o, h, l, c = (d[x].values.astype(float) for x in ['open', 'high', 'low', 'close'])
    wk = d.dt.dt.to_period('W-FRI')
    w1 = int(np.where(wk == wk.iloc[0])[0][-1])
    w1_ret = (c[w1] / o[0] - 1) * 100
    lst_month = d.dt.iloc[0].strftime('%Y-%m')

    def window(start_idx, start_px, use_open, n, kind, anchor):
        end = start_idx + n
        if end >= len(c):
            return
        lo = start_idx if not use_open else start_idx  # window bars include anchor bar if open-anchored
        seg_h = h[lo + (0 if use_open else 1): end + 1]
        seg_l = l[lo + (0 if use_open else 1): end + 1]
        r = (c[end] / start_px - 1) * 100
        d0, d1 = d.dt.iloc[start_idx], d.dt.iloc[end]
        rows.append({
            'symbol': u.symbol, 'cohort': u.cohort, 'list_month': lst_month, 'kind': kind,
            'anchor': anchor, 'window': n, 'ret': r,
            'ex_n500': r - bench_ret(n500, d0, d1, use_open),
            'ex_sc250': r - bench_ret(sc250, d0, d1, use_open),
            'mfe': (seg_h.max() / start_px - 1) * 100,
            'mae': (seg_l.min() / start_px - 1) * 100,
            'w1_ret': w1_ret,
        })

    for wname, n in WINDOWS.items():
        window(0, o[0], True, n, 'IPO', 'L0 listing open')
        if SEASON_START < len(c):
            window(SEASON_START, o[SEASON_START], True, n, 'Seasoned (1y later)', 'L0 listing open')
    # continuation inputs: listing-day return and first-month return, forward return after month 1
    if len(c) > 21:
        cont.append({'symbol': u.symbol, 'cohort': u.cohort, 'd1_ret': (c[0]/o[0]-1)*100,
                     'm1_ret': (c[21]/o[0]-1)*100,
                     **{f'fwd_{k}': ((c[21+n]/c[21]-1)*100 - bench_ret(sc250, d.dt.iloc[21], d.dt.iloc[21+n], False)) if 21+n < len(c) else np.nan
                        for k, n in [('1M', 21), ('2M', 42), ('5M', 105)]}})

df = pd.DataFrame(rows)
df['wname'] = df.window.map({v: k for k, v in WINDOWS.items()})
os.makedirs(OUT, exist_ok=True)
df.to_csv(os.path.join(OUT, 'ipo_windows_all.csv'), index=False)


def cluster_boot_ci(sub, col, stat=np.mean, B=5000):
    # resample listing MONTHS (IPOs cluster in hot months), not individual stocks
    groups = [g[col].values for _, g in sub.groupby('list_month')]
    k = len(groups)
    out = np.empty(B)
    for b in range(B):
        pick = rng.integers(0, k, k)
        out[b] = stat(np.concatenate([groups[i] for i in pick]))
    return np.percentile(out, [2.5, 97.5])


def summarize(sub, col):
    x = sub[col].dropna().values
    srt = np.sort(x)[::-1]
    lo, hi = cluster_boot_ci(sub.dropna(subset=[col]), col)
    mlo, mhi = cluster_boot_ci(sub.dropna(subset=[col]), col, stat=np.median)
    p = stats.wilcoxon(x).pvalue if len(x) > 10 else np.nan
    pos = x[x > 0].sum()
    return {
        'n': len(x), 'mean': x.mean(), 'median': np.median(x),
        'trim10': stats.trim_mean(x, 0.10), 'mean_ex_top10': srt[10:].mean(),
        'pct_pos': (x > 0).mean() * 100,
        'mean_CI95': f'[{lo:.1f}, {hi:.1f}]', 'median_CI95': f'[{mlo:.1f}, {mhi:.1f}]',
        'wilcoxon_p': p,
        'top10_share_of_gains%': srt[:10].sum() / pos * 100 if pos > 0 else np.nan,
    }


pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
fmt = lambda t: t.round(2).to_string()

print(f"IPOs analysed: {df.symbol.nunique()}  (excluded: {excluded})")
print("Survivorship note: universe = IPOs still trading in Nov 2026; failed/delisted names are missing.\n")

for anchor in ['L0 listing open']:
    for col, label in [('ret', 'RAW RETURN %'), ('ex_n500', 'EXCESS vs NIFTY 500 %'), ('ex_sc250', 'EXCESS vs SMALLCAP 250 %')]:
        t = []
        for wname in WINDOWS:
            sub = df[(df.kind == 'IPO') & (df.anchor == anchor) & (df.wname == wname)]
            t.append({'window': wname, **summarize(sub, col)})
        t = pd.DataFrame(t).set_index('window')
        print(f"=== IPO | anchor: {anchor} | {label} ===")
        print(fmt(t)); print()

# Move size: IPO vs seasoned control (same stocks, W1-style close anchor)
print("=== SIZE OF MOVES INSIDE WINDOW: IPO (from listing open) vs SAME STOCKS 1 YEAR LATER ===")
t = []
for wname in WINDOWS:
    for kind in ['IPO', 'Seasoned (1y later)']:
        sub = df[(df.kind == kind) & (df.anchor == 'L0 listing open') & (df.wname == wname)]
        t.append({'window': wname, 'sample': kind, 'n': len(sub),
                  'median_ret': sub.ret.median(), 'median_ex_sc250': sub.ex_sc250.median(),
                  'median_maxRunup': sub.mfe.median(), 'pct_runup>=20': (sub.mfe >= 20).mean() * 100,
                  'pct_runup>=50': (sub.mfe >= 50).mean() * 100, 'median_maxDD': sub.mae.median(),
                  'pct_DD<=-20': (sub.mae <= -20).mean() * 100})
print(fmt(pd.DataFrame(t).set_index(['window', 'sample']))); print()

# Paired test on stocks that have both windows
print("=== PAIRED: same stock, IPO window minus seasoned window (excess vs Smallcap 250) ===")
t = []
for wname in WINDOWS:
    a = df[(df.kind == 'IPO') & (df.anchor == 'L0 listing open') & (df.wname == wname)].set_index('symbol')
    b = df[(df.kind != 'IPO') & (df.wname == wname)].set_index('symbol')
    j = a[['ex_sc250', 'mfe']].join(b[['ex_sc250', 'mfe']], rsuffix='_s', how='inner').dropna()
    dif = j.ex_sc250 - j.ex_sc250_s
    t.append({'window': wname, 'n_pairs': len(j), 'median_diff_excess': dif.median(),
              'pct_IPO_window_better': (dif > 0).mean() * 100, 'wilcoxon_p': stats.wilcoxon(dif).pvalue,
              'median_diff_maxRunup': (j.mfe - j.mfe_s).median()})
print(fmt(pd.DataFrame(t).set_index('window'))); print()

# Continuation: does early strength predict what comes next? (forward excess vs Smallcap 250, starting at month-1 close)
cd = pd.DataFrame(cont)
print("=== CONTINUATION: forward excess vs Smallcap 250 AFTER month 1, by early-strength tercile ===")
t = []
for sig in ['d1_ret', 'm1_ret']:
    cd['b'] = pd.qcut(cd[sig], 3, labels=['weak', 'mid', 'strong'])
    for fw in ['fwd_1M', 'fwd_2M', 'fwd_5M']:
        x = cd.dropna(subset=[fw])
        g = x.groupby('b', observed=True)[fw].median()
        rho, p = stats.spearmanr(x[sig], x[fw])
        t.append({'signal': {'d1_ret': 'listing-day return', 'm1_ret': 'month-1 return'}[sig],
                  'forward': fw.replace('fwd_', 'next '), 'n': len(x),
                  'weak median': g['weak'], 'mid median': g['mid'], 'strong median': g['strong'],
                  'spearman_rho': rho, 'p': p})
print(fmt(pd.DataFrame(t).set_index(['signal', 'forward']))); print()

# Cohort consistency
print("=== BY COHORT: median excess vs Smallcap 250 from listing open (n in brackets) ===")
sub = df[(df.kind == 'IPO') & (df.anchor == 'L0 listing open')]
g = sub.groupby(['cohort', 'wname']).ex_sc250.agg(['median', 'count'])
tab = g.apply(lambda r: f"{r['median']:+.1f} ({int(r['count'])})", axis=1).unstack()[list(WINDOWS)]
print(tab.to_string())
pos = sub.groupby(['cohort', 'wname']).ex_sc250.median().unstack()[list(WINDOWS)]
print("cohorts with positive median:", {w: f"{(pos[w] > 0).sum()}/{pos[w].notna().sum()}" for w in WINDOWS})
