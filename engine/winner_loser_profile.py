"""What actually differs between NEW-B winners and losers?

Three groups of characteristics, compared for big winners (>= +50%), small winners, and stopped losers:
  A. the breakout itself (known at entry): base length, pullback depth, gap, breakout-day volume, close location...
  B. the environment at entry (known at entry): Nifty 500 trend, small-cap trend, IPO-market heat,
     how the last NEW-B signals did (only those already closed before this entry)
  C. what happens AFTER entry (not known at entry): return after 1/3/5/10 sessions, early adverse move
Each entry-time feature is checked in 2018-23 AND 2024+; it must agree in both to count.
Output: results/winner_loser_profile.txt
"""
import os
import numpy as np, pandas as pd
from new_b_engine import load_universe, generate_trades, Market, simulate, summarize, vol_scaled, liquidity_capped, ROOT

lines = []
def p(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); lines.append(s)

data = load_universe(); T = generate_trades(data).sort_values('entry').reset_index(drop=True)

def idx(path):
    b = pd.read_csv(os.path.join(ROOT, 'data', 'benchmarks', path))
    b['date'] = pd.to_datetime(b.iloc[:, 0]); return b.set_index('date').close.sort_index()
n500 = idx('nifty500_full.csv'); sc = idx('smallcap250.csv')

rows = []
for t in T.itertuples():
    d = data[t.symbol]; o, h, l, c, v = (d[x].values for x in ['open', 'high', 'low', 'close', 'volume'])
    j = t.entry_idx; px = t.entry_px
    f = {}
    # A. breakout characteristics (bars before j, plus the breakout bar's open and the fill)
    f['days_to_breakout'] = j
    f['listing_pop'] = c[0] / o[0] - 1                                 # day-1 close vs listing open
    f['pullback_depth'] = l[1:j].min() / t.level - 1 if j > 1 else 0    # deepest low before breakout vs level
    f['gap_at_breakout'] = o[j] / t.level - 1                           # >0: opened above level
    f['fill_vs_prev_close'] = px / c[j - 1] - 1
    f['vol_ratio_prev5'] = v[max(0, j - 5):j].mean() / v[:3].mean() if v[:3].mean() > 0 else np.nan  # demand fading or building
    f['range_before'] = (h[max(0, j - 5):j].max() / l[max(0, j - 5):j].min() - 1) if j >= 2 else np.nan
    f['entry_vs_list_open'] = px / o[0] - 1
    f['log_tv'] = np.log10(t.tv_med20)
    # breakout-day facts that are only known at the CLOSE of the entry day (could be used as a confirm-or-exit rule)
    f['bday_close_vs_fill'] = c[j] / px - 1
    f['bday_vol_vs_avg'] = v[j] / v[max(0, j - 10):j].mean() if v[max(0, j - 10):j].mean() > 0 else np.nan
    f['bday_close_loc'] = (c[j] - l[j]) / (h[j] - l[j]) if h[j] > l[j] else 0.5
    # B. environment
    e = t.entry
    def tr(s, n):
        s2 = s[:e - pd.Timedelta(days=1)]
        return s2.iloc[-1] / s2.iloc[-1 - n] - 1 if len(s2) > n else np.nan
    def above(s, n):
        s2 = s[:e - pd.Timedelta(days=1)]
        return float(s2.iloc[-1] > s2.tail(n).mean()) if len(s2) >= n else np.nan
    f['n500_ret_1m'] = tr(n500, 21); f['n500_ret_3m'] = tr(n500, 63); f['n500_above_200dma'] = above(n500, 200)
    f['sc_ret_1m'] = tr(sc, 21); f['sc_ret_3m'] = tr(sc, 63); f['sc_above_50dma'] = above(sc, 50)
    prev = T[(T.entry < e) & (T.entry >= e - pd.Timedelta(days=30))]
    f['ipo_breakouts_30d'] = len(prev)
    done = T[T.exit < e].tail(10)                                       # last 10 NEW-B signals already closed
    f['last10_mean_ret'] = done.ret.mean() if len(done) == 10 else np.nan
    f['last10_win'] = (done.ret > 0).mean() if len(done) == 10 else np.nan
    # C. after entry (NOT known at entry)
    for k in [1, 3, 5, 10]:
        f[f'ret_after_{k}d'] = c[min(j + k, len(c) - 1)] / px - 1 if j + k < len(c) else np.nan
    f['mae_5d'] = l[j:j + 6].min() / px - 1
    rows.append(f)
F = pd.concat([T, pd.DataFrame(rows)], axis=1)
F['group'] = np.where(F.ret >= 50, 'big win', np.where(F.ret > 0, 'small win', 'loser'))

entry_feats = ['days_to_breakout', 'listing_pop', 'pullback_depth', 'gap_at_breakout', 'fill_vs_prev_close', 'vol_ratio_prev5',
               'range_before', 'entry_vs_list_open', 'atr_pct', 'log_tv', 'n500_ret_1m', 'n500_ret_3m', 'n500_above_200dma',
               'sc_ret_1m', 'sc_ret_3m', 'sc_above_50dma', 'ipo_breakouts_30d', 'last10_mean_ret', 'last10_win']
close_feats = ['bday_close_vs_fill', 'bday_vol_vs_avg', 'bday_close_loc']
after_feats = ['ret_after_1d', 'ret_after_3d', 'ret_after_5d', 'ret_after_10d', 'mae_5d']

p(f'signals {len(F)}: big winners {sum(F.group=="big win")}, small winners {sum(F.group=="small win")}, losers {sum(F.group=="loser")}')
for title, feats in [('A+B. KNOWN AT ENTRY', entry_feats), ('BREAKOUT-DAY CLOSE (known at end of entry day)', close_feats),
                     ('C. AFTER ENTRY (not known at entry)', after_feats)]:
    p(f'\n=== {title}: medians by group | Spearman rho with return, 2018-23 vs 2024+ ===')
    p(f'{"feature":20s} {"big win":>9s} {"small win":>9s} {"loser":>9s} | {"rho 18-23":>9s} {"rho 24+":>8s}')
    for f in feats:
        m = F.groupby('group')[f].median()
        a, b = F[F.in_sample][[f, 'ret']].dropna(), F[~F.in_sample][[f, 'ret']].dropna()
        ra, rb = a[f].corr(a.ret, method='spearman'), b[f].corr(b.ret, method='spearman')
        flag = 'CONSISTENT' if np.sign(ra) == np.sign(rb) and min(abs(ra), abs(rb)) >= 0.10 else ''
        p(f'{f:20s} {m.get("big win", np.nan):9.3f} {m.get("small win", np.nan):9.3f} {m.get("loser", np.nan):9.3f} | {ra:+9.2f} {rb:+8.2f}  {flag}')

p('\n=== D. THE EARLY-DAYS SPLIT: how many of each group are below entry after k sessions ===')
for k in [1, 3, 5, 10]:
    col = f'ret_after_{k}d'
    x = F.dropna(subset=[col])
    s = x.groupby('group')[col].apply(lambda r: 100 * (r < 0).mean()).round(0)
    p(f'after {k:2d} sessions below entry: big winners {s.get("big win", np.nan):.0f}% | small winners {s.get("small win", np.nan):.0f}% | losers {s.get("loser", np.nan):.0f}%')

p('\n=== E. CLUSTERING: does the IPO market run hot and cold? (outcome of a signal vs the last 10 closed signals) ===')
for lab, D in [('2018-23', F[F.in_sample]), ('2024+', F[~F.in_sample])]:
    x = D.dropna(subset=['last10_mean_ret'])
    q = pd.qcut(x.last10_mean_ret, 3, labels=['cold', 'mid', 'hot'])
    g = x.groupby(q).ret.agg(['count', 'mean', 'median']).join(x.groupby(q).ret.apply(lambda r: 100 * (r >= 50).mean()).rename('big%'))
    p(lab); p(g.round(1).to_string())

open(os.path.join(ROOT, 'results', 'winner_loser_profile.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
F.to_csv(os.path.join(ROOT, 'results', 'winner_loser_features.csv'), index=False)
