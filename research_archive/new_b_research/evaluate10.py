"""Evaluate the 10 strategies + references: trade stats, asymmetry, IS/OOS, cohorts, MTM portfolio."""
import sys, numpy as np, pandas as pd
from scipy import stats as SS
import ten
from ten import STRATS, stocks, by_sym, SPLIT
pd.set_option('display.width', 260); pd.set_option('display.max_columns', 40)
src = open('stage_e.py').read()
exec(src[src.index('def portfolio'):src.index('CUR = dict')])

def pf(r): return r[r > 0].sum() / -r[r <= 0].sum() if (r <= 0).any() else np.inf

T, A, P = {}, [], []
for name, fn in STRATS.items():
    t = fn(); t['list_date'] = pd.to_datetime(t.list_date); T[name] = t
    r = t.ret; srt = r.sort_values(ascending=False); w, l = r[r > 0], r[r <= 0]
    i, o = t[t.list_date < SPLIT].ret, t[t.list_date >= SPLIT].ret
    coh = t.groupby('cohort').ret.mean()
    A.append({'strategy': name, 'trades': len(r), 'stocks': t.symbol.nunique(), 'win%': (r > 0).mean() * 100,
              'mean%': r.mean(), 'median%': r.median(), 'avgWin': w.mean(), 'avgLoss': l.mean(),
              'payoff': w.mean() / -l.mean(), 'PF': pf(r), 'PF_ex_top10': pf(srt.iloc[10:]),
              'top10_share%': srt.head(10).sum() / r.sum() * 100 if r.sum() > 0 else np.nan,
              'skew': SS.skew(r), 'p95/|p5|': np.percentile(r, 95) / -np.percentile(r, 5),
              'loss<-10%': (r < -10).mean() * 100, 'worst%': r.min(), 'win>=30%': (r >= 30).mean() * 100,
              'hold_med': t.hold.median(),
              'IS_n': len(i), 'IS_mean': i.mean(), 'IS_PF': pf(i), 'OOS_n': len(o), 'OOS_mean': o.mean(), 'OOS_PF': pf(o),
              'cohorts+': f"{(coh > 0).sum()}/{len(coh)}"})
    for frac, slots in [(0.10, 10), (0.20, 5)]:
        res, eq, yearly = portfolio(t, slots=slots, frac=frac)
        yv = yearly.copy(); yv.index = yv.index.year
        ex = yv.drop(2024, errors='ignore').values
        P.append({'strategy': name, 'size': f'{int(frac*100)}%x{slots}', 'CAGR%': res['CAGR%'], 'maxDD%': res['maxDD%'],
                  'CAGR/|DD|': res['CAGR%'] / -res['maxDD%'], 'ex2024 yr%': (np.prod(1 + ex) ** (1 / len(ex)) - 1) * 100,
                  'neg_years': res['neg_years'], 'worst_yr%': res['worst_year%'], 'exposure%': res['avg_open_pos'] * frac * 100,
                  'skipped': res['skipped'], **{str(y): round(v * 100, 1) for y, v in yv.items()}})
A = pd.DataFrame(A).set_index('strategy'); P = pd.DataFrame(P).set_index(['strategy', 'size'])
print("=== TRADE STATS (0.5% round-trip cost) ==="); print(A[['trades','stocks','win%','mean%','median%','avgWin','avgLoss','payoff','PF','hold_med']].round(2).to_string()); print()
print("=== ASYMMETRY / FRAGILITY ==="); print(A[['PF_ex_top10','top10_share%','skew','p95/|p5|','loss<-10%','worst%','win>=30%']].round(2).to_string()); print()
print("=== ROBUSTNESS: IS (listed <2024) vs OOS (listed >=2024), cohorts with positive mean ==="); print(A[['IS_n','IS_mean','IS_PF','OOS_n','OOS_mean','OOS_PF','cohorts+']].round(2).to_string()); print()
print("=== PORTFOLIO (Rs 10L, daily MTM) ==="); print(P[['CAGR%','maxDD%','CAGR/|DD|','ex2024 yr%','neg_years','worst_yr%','exposure%','skipped']].round(2).to_string()); print()
print("=== CALENDAR-YEAR RETURNS % (10% x 10) ===")
yc = [c for c in P.columns if c.isdigit()]
print(P.xs('10%x10', level='size')[yc].to_string())
pd.to_pickle(T, 'ten_trades.pkl')
