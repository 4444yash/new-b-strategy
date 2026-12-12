"""Candidate upgrades on top of BASE = current entry (W1-close BO, body20) + 10% SL + ST(10,2)."""
import sys
import numpy as np, pandas as pd
import engine as E
from engine import backtest, sig_w1close, sig_w1_high, sig_ipo_high
import ten
from ten import stocks, by_sym, SPLIT, STRATS
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
src = open('stage_e.py').read()
exec(src[src.index('def portfolio'):src.index('CUR = dict')])
def pf(r): return r[r > 0].sum() / -r[r <= 0].sum()
X10 = dict(sl_pct=10.0, st_mult=2.0)

cands = {
    'BASE: current entry + SL10': lambda: backtest(stocks, sig_w1close, X10),
    'U1 + entry window <= 40 bars': lambda: backtest(stocks, lambda s: sig_w1close(s, max_day=40), X10),
    'U2 + entry window <= 60 bars': lambda: backtest(stocks, lambda s: sig_w1close(s, max_day=60), X10),
    'U3 no body filter (any close > ref)': lambda: backtest(stocks, lambda s: sig_w1close(s, body=0.0), X10),
    'U4 replace entry with week-1-high BO (A5)': lambda: backtest(stocks, sig_w1_high, X10),
    'U5 replace entry with IPO-high BO (A4)': lambda: backtest(stocks, sig_ipo_high, X10),
    'U6 BASE + S2 VCP sleeve': lambda: pd.concat([backtest(stocks, sig_w1close, X10), STRATS['S2 VCP tight-base breakout']()], ignore_index=True),
}
rows, prow = [], []
for k, f in cands.items():
    t = f(); t['list_date'] = pd.to_datetime(t.list_date)
    r = t.ret; srt = r.sort_values(ascending=False)
    i, o = t[t.list_date < SPLIT].ret, t[t.list_date >= SPLIT].ret
    coh = t.groupby('cohort').ret.mean()
    rows.append({'variant': k, 'n': len(t), 'mean%': r.mean(), 'PF': pf(r), 'PF_ex10': pf(srt.iloc[10:]),
                 'IS_PF': pf(i), 'IS_PF_ex10': pf(i.sort_values(ascending=False).iloc[10:]),
                 'OOS_PF': pf(o), 'OOS_PF_ex10': pf(o.sort_values(ascending=False).iloc[10:]),
                 'cohorts+': f"{(coh > 0).sum()}/{len(coh)}"})
    for frac, slots in [(0.10, 10), (0.15, 6), (0.20, 5)]:
        res, eq, yearly = portfolio(t, slots=slots, frac=frac)
        yv = yearly.copy(); yv.index = yv.index.year
        ex = yv.drop(2024).values
        prow.append({'variant': k, 'size': f'{int(frac*100)}%x{slots}', 'CAGR%': res['CAGR%'], 'maxDD%': res['maxDD%'],
                     'CAGR/|DD|': res['CAGR%'] / -res['maxDD%'], 'ex2024 yr%': (np.prod(1 + ex) ** (1 / len(ex)) - 1) * 100,
                     'neg_years': res['neg_years'], 'worst_yr%': res['worst_year%'], 'skipped': res['skipped']})
print("=== TRADE LEVEL ==="); print(pd.DataFrame(rows).set_index('variant').round(2).to_string()); print()
P = pd.DataFrame(prow).set_index(['variant', 'size'])
print("=== PORTFOLIO (daily MTM, 0.5% cost) ==="); print(P.round(2).to_string())
