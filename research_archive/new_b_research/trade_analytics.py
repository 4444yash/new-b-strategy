"""
BASE strategy (W1-close breakout + body20, 10% SL, ST(10,2)):
  1. calendar-year portfolio returns (actual + realistic 'miss 20% of signals' median)
  2. can entry-time features separate winners from losers? (univariate, IS vs OOS, then models trained on IS only)
  3. hold-duration analytics
"""
import sys, os
import numpy as np, pandas as pd
from scipy import stats
from engine import backtest, sig_w1close
import ten
from ten import stocks, by_sym, SPLIT
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
BENCH = sys.argv[2]
vsrc = open('verify_portfolio.py').read()
CAL = pd.DatetimeIndex(sorted(set(pd.to_datetime(np.concatenate([s.dates for s in stocks])))))
CAL = CAL[(CAL >= '2018-01-01') & (CAL <= '2026-11-05')]
exec(vsrc[vsrc.index('COST_SIDE ='):vsrc.index('def feasible_subset')])   # sim()

T = backtest(stocks, sig_w1close, dict(sl_pct=10.0, st_mult=2.0))
T['entry_dt'] = pd.to_datetime(T.entry_date); T['exit_dt'] = pd.to_datetime(T.exit_date)
T['list_date'] = pd.to_datetime(T.list_date); T['win'] = (T.ret > 0).astype(int)
def pf(r): return r[r > 0].sum() / -r[r <= 0].sum() if (r <= 0).any() else np.nan

# =============================================================== 1. YEARLY
def yearly_curve(TT, slots, frac):
    r = sim(TT, slots, frac, log=True)
    return r
print("=== 1. CALENDAR-YEAR PORTFOLIO RETURNS % (BASE; 2026 = Jan-5 Nov) ===")
rows = {}
for lab, slots, frac in [('10% x 10', 10, .10), ('15% x 6', 6, .15)]:
    # need equity curve: re-implement quickly via sim internals -> use a light copy returning yearly
    def sim_years(TT):
        TT = TT.reset_index(drop=True); ent, ex = {}, {}
        for tid in range(len(TT)):
            ent.setdefault(TT.at[tid, 'entry_dt'], []).append(tid); ex.setdefault(TT.at[tid, 'exit_dt'], []).append(tid)
        cash, pos, eqs, equity = 1e6, {}, [], 1e6
        for d in CAL:
            for tid in ex.get(d, []):
                if tid in pos: p = pos.pop(tid); cash += p[0] * TT.at[tid, 'exit_px'] * (1 - COST_SIDE)
            for tid in sorted(ent.get(d, []), key=lambda x: TT.at[x, 'symbol']):
                if len(pos) >= slots: continue
                alloc = min(equity * frac, cash)
                if alloc <= 0: continue
                cash -= alloc; pos[tid] = (alloc * (1 - COST_SIDE) / TT.at[tid, 'entry_px'], TT.at[tid, 'symbol'])
                if TT.at[tid, 'exit_idx'] == TT.at[tid, 'entry_idx']:
                    p = pos.pop(tid); cash += p[0] * TT.at[tid, 'exit_px'] * (1 - COST_SIDE)
            mv = sum(u * by_sym[s].c[np.searchsorted(by_sym[s].dates, np.datetime64(d), side='right') - 1] for u, s in pos.values())
            equity = cash + mv; eqs.append(equity)
        eq = pd.Series(eqs, index=CAL); y = eq.resample('A').last(); yr = y.pct_change(); yr.iloc[0] = y.iloc[0] / 1e6 - 1
        yr.index = yr.index.year
        dd = (eq / eq.cummax() - 1).groupby(eq.index.year).min()
        return yr * 100, dd * 100
    yr, dd = sim_years(T)
    rows[f'actual {lab}'] = yr; rows[f'  max DD within year {lab}'] = dd
    miss = [sim_years(T[np.random.default_rng(500 + k).random(len(T)) >= 0.2])[0] for k in range(40)]
    M = pd.DataFrame(miss)
    rows[f'miss-20% median {lab}'] = M.median(); rows[f'miss-20% 10th pct {lab}'] = M.quantile(0.1); rows[f'miss-20% 90th pct {lab}'] = M.quantile(0.9)
print(pd.DataFrame(rows).T.round(1).to_string()); print()
g = T.groupby(T.entry_dt.dt.year).agg(trades=('ret', 'size'), win_pct=('win', lambda x: x.mean() * 100), mean=('ret', 'mean'),
                                       median=('ret', 'median'), PF=('ret', pf), best=('ret', 'max'), worst=('ret', 'min'))
print("trades by entry year:"); print(g.round(2).to_string()); print()

# =============================================================== 2. FEATURES (all known by the entry open)
sc = pd.read_csv(os.path.join(BENCH, 'smallcap250.csv'))
sc['date'] = pd.to_datetime(sc.iloc[:, 0]).dt.tz_localize(None).dt.normalize(); sc = sc.set_index('date')['close']
sc50 = sc.rolling(50).mean()
ld = np.array(sorted(s.list_date for s in stocks), dtype='datetime64[ns]')
lst = [(s.list_date, s) for s in stocks]
F = []
for _, t in T.iterrows():
    s = by_sym[t.symbol]; si, ei = int(t.signal_idx), int(t.entry_idx)
    o, h, l, c, v = s.o, s.h, s.l, s.c, s.v
    ref = c[s.w1]; d_sig = pd.Timestamp(s.dates[si])
    scp = sc.loc[:d_sig]
    tr = np.maximum.reduce([h[1:si + 1] - l[1:si + 1], abs(h[1:si + 1] - c[:si]), abs(l[1:si + 1] - c[:si])])
    up = tot = 0
    for dl, x in lst:
        if x is s or not (d_sig - pd.Timedelta(days=180) <= dl <= d_sig - pd.Timedelta(days=10)): continue
        j = np.searchsorted(x.dates, np.datetime64(d_sig), side='right') - 1
        if j >= 0: tot += 1; up += x.c[j] > x.o[0]
    F.append({
        'age_days': ei,                                                    # trading days from listing to entry
        'listing_day_ret': (c[0] / o[0] - 1) * 100,                        # listing open -> listing close
        'week1_ret': (ref / o[0] - 1) * 100,                               # listing open -> W1 Friday close
        'dip_below_ref': (l[s.w1 + 1:si + 1].min() / ref - 1) * 100,       # deepest low below ref before breakout
        'bo_strength': (c[si] / ref - 1) * 100,                            # close above ref on signal day
        'signal_day_ret': (c[si] / c[si - 1] - 1) * 100,
        'body_frac': (c[si] - o[si]) / (h[si] - l[si]) if h[si] > l[si] else 0,
        'entry_gap': (o[ei] / c[si] - 1) * 100,                            # known at the entry open
        'vol_ratio_10d': v[si] / max(v[max(0, si - 10):si].mean(), 1),
        'vol_vs_listing': v[max(1, si - 4):si + 1].mean() / max(v[0], 1),
        'atr_pct': tr[-10:].mean() / c[si] * 100,
        'below_ipo_high': (c[si] / h[:si + 1].max() - 1) * 100,
        'listing_turnover_cr': c[0] * v[0] / 1e7,                          # size / liquidity proxy
        'mkt_20d_ret': (scp.iloc[-1] / scp.iloc[-21] - 1) * 100 if len(scp) > 21 else np.nan,
        'mkt_above_50dma': float(scp.iloc[-1] > sc50.loc[:d_sig].iloc[-1]) if len(scp) > 50 else np.nan,
        'ipos_last_60d': int(((ld < np.datetime64(d_sig)) & (ld >= np.datetime64(d_sig - pd.Timedelta(days=60)))).sum()),
        'ipo_breadth': up / tot if tot >= 5 else np.nan,
    })
F = pd.DataFrame(F, index=T.index); feats = list(F.columns)
D = pd.concat([T, F], axis=1)
IS, OOS = D[D.list_date < SPLIT], D[D.list_date >= SPLIT]

print("=== 2a. SINGLE FEATURES: rank correlation with trade return, IS (2018-23) vs OOS (2024-26) ===")
rows = []
for f in feats:
    a = IS[[f, 'ret']].dropna(); b = OOS[[f, 'ret']].dropna()
    ri, pi = stats.spearmanr(a[f], a.ret); ro, po = stats.spearmanr(b[f], b.ret)
    q = pd.qcut(D[f].rank(method='first'), 5, labels=False)
    gq = D.groupby(q).ret
    rows.append({'feature': f, 'IS_rho': ri, 'IS_p': pi, 'OOS_rho': ro, 'OOS_p': po,
                 'same_sign': np.sign(ri) == np.sign(ro), 'both_p<0.05': (pi < 0.05) and (po < 0.05),
                 'Q1(low)_PF': pf(D.ret[q == 0]), 'Q5(high)_PF': pf(D.ret[q == 4]),
                 'Q1_win%': (D.ret[q == 0] > 0).mean() * 100, 'Q5_win%': (D.ret[q == 4] > 0).mean() * 100})
U = pd.DataFrame(rows).set_index('feature').sort_values('OOS_p')
print(U.round(3).to_string()); print()

print("=== 2b. MODELS trained on IS only (2018-23 listings), evaluated on OOS (2024-26) ===")
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
Xi, yi, Xo, yo = IS[feats], IS.win, OOS[feats], OOS.win
models = {'logistic': make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), LogisticRegression(max_iter=2000, C=0.5)),
          'tree depth 3': make_pipeline(SimpleImputer(strategy='median'), DecisionTreeClassifier(max_depth=3, min_samples_leaf=15, random_state=0)),
          'random forest': make_pipeline(SimpleImputer(strategy='median'), RandomForestClassifier(300, max_depth=4, min_samples_leaf=10, random_state=0))}
rows = []
for k, m in models.items():
    m.fit(Xi, yi)
    p_is = m.predict_proba(Xi)[:, 1]; p_oos = m.predict_proba(Xo)[:, 1]
    oo = OOS.assign(p=p_oos)
    cut = np.quantile(p_is, 0.30)                       # filter threshold fixed from IS: drop the bottom 30%
    kept, drop = oo[oo.p > cut], oo[oo.p <= cut]
    rows.append({'model': k, 'AUC_in_sample': roc_auc_score(yi, p_is), 'AUC_OOS': roc_auc_score(yo, p_oos),
                 'OOS_all_n': len(oo), 'OOS_all_PF': pf(oo.ret), 'OOS_all_mean': oo.ret.mean(),
                 'OOS_kept_n': len(kept), 'OOS_kept_PF': pf(kept.ret), 'OOS_kept_mean': kept.ret.mean(),
                 'OOS_dropped_n': len(drop), 'OOS_dropped_mean': drop.ret.mean(),
                 'big_winners(>=50%)_dropped': int((drop.ret >= 50).sum()), 'big_winners_total': int((oo.ret >= 50).sum())})
print(pd.DataFrame(rows).set_index('model').round(3).to_string()); print()
print("(AUC 0.5 = coin flip; 1.0 = perfect separation)")

# =============================================================== 3. HOLD DURATION
print("\n=== 3. HOLD DURATION (trading days in trade) ===")
print(T.hold.describe(percentiles=[.1, .25, .5, .75, .9]).round(1).to_string())
print(f"winners: median {T[T.win==1].hold.median():.0f}, mean {T[T.win==1].hold.mean():.1f} | losers: median {T[T.win==0].hold.median():.0f}, mean {T[T.win==0].hold.mean():.1f}")
b = pd.cut(T.hold, [-1, 2, 5, 10, 20, 40, 80, 400], labels=['0-2', '3-5', '6-10', '11-20', '21-40', '41-80', '81+'])
print(T.groupby(b, observed=True).agg(trades=('ret', 'size'), win_pct=('win', lambda x: x.mean() * 100), mean=('ret', 'mean'),
                                      median=('ret', 'median'), sum_ret=('ret', 'sum')).round(2).to_string())
print("\nexit reason by hold bucket (counts):")
print(pd.crosstab(b, T.reason).to_string())
print(f"\ncorrelation hold vs return (Spearman): {stats.spearmanr(T.hold, T.ret)[0]:.2f}")
print(f"share of total net profit from trades held > 20 days: {T[T.hold>20].ret.sum()/T.ret.sum()*100:.0f}%  (they are {(T.hold>20).mean()*100:.0f}% of trades)")
# time to peak for winners, and early P&L as a predictor
tp, early = [], []
for _, t in T.iterrows():
    s = by_sym[t.symbol]; ei, xi = int(t.entry_idx), int(t.exit_idx)
    seg = s.h[ei:xi + 1]
    tp.append(int(np.argmax(seg)))
    row = {}
    for n in [1, 3, 5, 10]:
        row[f'd{n}'] = (s.c[ei + n] / t.entry_px - 1) * 100 if (xi >= ei + n) else np.nan
    early.append(row)
T['days_to_peak'] = tp; E = pd.DataFrame(early, index=T.index)
print(f"\nwinners: median days from entry to peak high {T[T.win==1].days_to_peak.median():.0f}; "
      f"median days from peak to exit {(T[T.win==1].hold - T[T.win==1].days_to_peak).median():.0f}")
print("\nIf the trade is still open on day N, does its P&L on that day predict the final result?")
rows = []
for n in [1, 3, 5, 10]:
    x = pd.concat([E[f'd{n}'], T.ret, T.win], axis=1).dropna()
    up, dn = x[x[f'd{n}'] > 0], x[x[f'd{n}'] <= 0]
    rows.append({'day N': n, 'still open': len(x), 'in profit on day N': len(up), 'their final win%': up.win.mean() * 100,
                 'their final mean%': up.ret.mean(), 'in loss on day N': len(dn), 'their final win% ': dn.win.mean() * 100,
                 'their final mean% ': dn.ret.mean()})
print(pd.DataFrame(rows).set_index('day N').round(1).to_string())
D.to_csv('base_trades_with_features.csv', index=False)
