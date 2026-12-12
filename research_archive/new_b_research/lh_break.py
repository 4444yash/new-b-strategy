"""
Listing-high breakout after a volume squeeze, strong green candle, MA / Supertrend trailing exit.
Signal bar i (day 6..60): close > listing-day high, candle condition, and volume squeeze over bars i-5..i-1.
Entry next open. Initial stop: signal-candle low (capped 20%) or fixed 10%. One trade per IPO (first signal).
"""
import sys, itertools
import numpy as np, pandas as pd
import ten
from ten import stocks, by_sym, run, make_trade, SPLIT, STRATS
pd.set_option('display.width', 260); pd.set_option('display.max_columns', 40)
src = open('stage_e.py').read()
exec(src[src.index('def portfolio'):src.index('CUR = dict')])

for s in stocks:
    s.sma21 = pd.Series(s.c).rolling(21, min_periods=1).mean().values  # uses available bars for very young IPOs

TRAILS = {
    'SMA21': lambda s: (lambda k, st: s.c[k] < s.sma21[k]),
    'EMA21': lambda s: (lambda k, st: s.c[k] < s.ema21[k]),
    'ST(10,2)': lambda s: (lambda k, st: s.c[k] < s.st[2.0][k]),
    'ST(10,3)': lambda s: (lambda k, st: s.c[k] < s.st[3.0][k]),
}


def candle_ok(s, i, strong):
    o, h, l, c = s.o[i], s.h[i], s.l[i], s.c[i]
    if c <= o or h <= l:
        return False
    if not strong:
        return True
    return (c - o) / (h - l) >= 0.60 and (c - l) / (h - l) >= 0.75


def trade(s, squeeze=0.30, strong=True, trail='SMA21', init='candle', first=6, last=60):
    lh, ref_v = s.h[0], s.v[0]
    for i in range(first, min(last, len(s.c) - 2) + 1):
        if s.c[i] <= lh or not candle_ok(s, i, strong):
            continue
        if squeeze is not None and not (ref_v > 0 and s.v[i - 5:i].mean() <= squeeze * ref_v):
            continue
        ei, px = i + 1, s.o[i + 1]
        stop = s.l[i] if init == 'candle' else px * 0.90
        if px <= stop:
            return []
        ex, xp, why = run(s, ei, px, stop, close_exit=TRAILS[trail](s))
        return [make_trade(s, i, ei, xp, ex, why, px)]
    return []


def collect(**kw):
    t = pd.DataFrame(sum([trade(s, **kw) for s in stocks], []))
    t['list_date'] = pd.to_datetime(t.list_date)
    return t


def pf(r): return r[r > 0].sum() / -r[r <= 0].sum() if (r <= 0).any() else np.nan


def metrics(t):
    r = t.ret; srt = r.sort_values(ascending=False); w, l = r[r > 0], r[r <= 0]
    i, o = t[t.list_date < SPLIT].ret, t[t.list_date >= SPLIT].ret
    coh = t.groupby('cohort').ret.mean()
    return {'n': len(r), 'win%': (r > 0).mean() * 100, 'mean%': r.mean(), 'median%': r.median(), 'avgW': w.mean(),
            'avgL': l.mean(), 'payoff': w.mean() / -l.mean(), 'PF': pf(r), 'PF_ex10': pf(srt.iloc[10:]),
            'top10%': srt.head(10).sum() / r.sum() * 100 if r.sum() > 0 else np.nan, 'loss<-10%': (r < -10).mean() * 100,
            'worst%': r.min(), 'hold': t.hold.median(), 'entry_day': t.entry_idx.median(),
            'IS_PF': pf(i), 'OOS_PF': pf(o), 'cohorts+': f"{(coh > 0).sum()}/{len(coh)}"}


if __name__ == '__main__':
    # ---- 1. main spec + controls
    main = {}
    for trail in ['SMA21', 'ST(10,2)']:
        main[f'MAIN squeeze30 + strong candle | {trail}'] = dict(squeeze=0.30, strong=True, trail=trail)
        main[f'  control: no squeeze, strong candle | {trail}'] = dict(squeeze=None, strong=True, trail=trail)
        main[f'  control: squeeze30, any green candle | {trail}'] = dict(squeeze=0.30, strong=False, trail=trail)
        main[f'  control: no squeeze, any green candle | {trail}'] = dict(squeeze=None, strong=False, trail=trail)
    rows, T = [], {}
    for k, kw in main.items():
        t = collect(**kw); T[k] = t; rows.append({'variant': k, **metrics(t)})
    r1 = STRATS['R1 reference: current strategy'](); r1['list_date'] = pd.to_datetime(r1.list_date)
    T['R1 current'] = r1; rows.append({'variant': 'R1 current strategy', **metrics(r1)})
    M = pd.DataFrame(rows).set_index('variant')
    print("=== MAIN SPEC vs CONTROLS (initial stop = signal-candle low) ===")
    print(M[['n', 'win%', 'mean%', 'median%', 'avgW', 'avgL', 'payoff', 'PF', 'hold', 'entry_day']].round(2).to_string()); print()
    print(M[['PF_ex10', 'top10%', 'loss<-10%', 'worst%', 'IS_PF', 'OOS_PF', 'cohorts+']].round(2).to_string()); print()

    # ---- 2. full grid
    rows = []
    for sq, strong, trail, init in itertools.product([None, 0.5, 0.3, 0.2], [False, True], list(TRAILS), ['candle', '10%']):
        t = collect(squeeze=sq, strong=strong, trail=trail, init=init)
        m = metrics(t)
        rows.append({'squeeze': 'none' if sq is None else f'<={int(sq*100)}%', 'candle': 'strong' if strong else 'any green',
                     'trail': trail, 'init_stop': init, **{k: m[k] for k in ['n', 'mean%', 'PF', 'PF_ex10', 'loss<-10%', 'IS_PF', 'OOS_PF', 'cohorts+']}})
    G = pd.DataFrame(rows)
    print("=== GRID (64 combos) ==="); print(G.round(2).to_string(index=False)); print()
    for col in ['squeeze', 'candle', 'trail', 'init_stop']:
        print(f"-- average over the grid by {col}")
        print(G.groupby(col)[['n', 'mean%', 'PF', 'PF_ex10', 'OOS_PF']].mean().round(2).to_string()); print()
    G.to_csv('lh_grid.csv', index=False)

    # ---- 3. portfolio: main spec (both trails), best-by-IS grid cell, R1, and R1 + main
    best = G[G.n >= 100].sort_values('IS_PF', ascending=False).iloc[0]
    print("best grid cell by IS PF (chosen on 2018-23 only):", best[['squeeze', 'candle', 'trail', 'init_stop', 'IS_PF', 'OOS_PF']].to_dict())
    bkw = dict(squeeze=None if best['squeeze'] == 'none' else int(best['squeeze'][2:-1]) / 100, strong=best.candle == 'strong',
               trail=best.trail, init=best.init_stop)
    books = {'R1 current': r1,
             'MAIN | SMA21': T['MAIN squeeze30 + strong candle | SMA21'],
             'MAIN | ST(10,2)': T['MAIN squeeze30 + strong candle | ST(10,2)'],
             'best-by-IS grid cell': collect(**bkw),
             'R1 + MAIN|ST(10,2)': pd.concat([r1, T['MAIN squeeze30 + strong candle | ST(10,2)']], ignore_index=True)}
    out = []
    for name, t in books.items():
        res, eq, yearly = portfolio(t, slots=10, frac=0.10)
        yv = yearly.copy(); yv.index = yv.index.year
        ex = yv.drop(2024).values
        out.append({'book': name, 'trades': len(t), 'CAGR%': res['CAGR%'], 'maxDD%': res['maxDD%'],
                    'CAGR/|DD|': res['CAGR%'] / -res['maxDD%'], 'ex2024 yr%': (np.prod(1 + ex) ** (1 / len(ex)) - 1) * 100,
                    'neg_years': res['neg_years'], 'worst_yr%': res['worst_year%'],
                    **{str(y): round(v * 100, 1) for y, v in yv.items()}})
    print("\n=== PORTFOLIO (Rs 10L, 10% x 10, daily MTM, 0.5% cost) ===")
    print(pd.DataFrame(out).set_index('book').round(2).to_string())
