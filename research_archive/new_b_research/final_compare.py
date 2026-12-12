"""BASE only vs BASE + S2 (both always on, first-come-first-served) on all fronts."""
import sys
import numpy as np, pandas as pd
src = open('switch.py').read()
exec(src[:src.index("rows = []")])   # ALL, base, s2, portfolio2-related setup, CAL
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 50)
SPLIT = pd.Timestamp('2024-01-01')
def pf(r): return r[r > 0].sum() / -r[r <= 0].sum()


def equity_curve(T, slots, frac, cost_side=0.0025, cap=1_000_000):
    """Same mechanics as portfolio2 (alphabetical ties) but returns the daily equity, exposure and taken trades."""
    T = T.reset_index(drop=True)
    ent, ex = {}, {}
    for tid, t in T.iterrows():
        ent.setdefault(t.entry_dt, []).append(tid); ex.setdefault(t.exit_dt, []).append(tid)
    cash, pos, hist, taken = cap, {}, [], []
    equity = cap
    for d in CAL:
        for tid in ex.get(d, []):
            if tid in pos:
                p = pos.pop(tid); cash += p['units'] * T.at[tid, 'exit_px'] * (1 - cost_side)
        for tid in sorted(ent.get(d, []), key=lambda x: T.at[x, 'symbol']):
            if len(pos) >= slots: continue
            alloc = min(equity * frac, cash)
            if alloc <= 0: continue
            cash -= alloc; taken.append(tid)
            pos[tid] = {'units': alloc * (1 - cost_side) / T.at[tid, 'entry_px'], 'sym': T.at[tid, 'symbol']}
            if T.at[tid, 'exit_idx'] == T.at[tid, 'entry_idx']:
                p = pos.pop(tid); cash += p['units'] * T.at[tid, 'exit_px'] * (1 - cost_side)
        mv = 0.0
        for p in pos.values():
            s = by_sym[p['sym']]; j = np.searchsorted(s.dates, np.datetime64(d), side='right') - 1
            mv += p['units'] * s.c[j]
        equity = cash + mv
        hist.append((d, equity, mv / equity))
    h = pd.DataFrame(hist, columns=['d', 'equity', 'expo']).set_index('d')
    return h, T.loc[taken]


def curve_stats(h):
    eq = h['equity']; r = eq.pct_change().dropna()
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    cagr = ((eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1) * 100
    dd = eq / eq.cummax() - 1
    # underwater spells
    uw, longest, start = False, 0, None
    for d, v in dd.items():
        if v < 0 and not uw: uw, start = True, d
        if v == 0 and uw: uw = False; longest = max(longest, (d - start).days)
    if uw: longest = max(longest, (dd.index[-1] - start).days)
    m = eq.resample('M').last().pct_change().dropna()
    y = eq.resample('A').last(); yr = y.pct_change(); yr.iloc[0] = y.iloc[0] / 1e6 - 1; yr.index = yr.index.year
    vol = r.std() * np.sqrt(252) * 100
    down = r[r < 0].std() * np.sqrt(252) * 100
    return {'CAGR%': cagr, 'maxDD%': dd.min() * 100, 'Calmar': cagr / -dd.min() / 100,
            'vol%': vol, 'Sharpe(rf0)': r.mean() * 252 * 100 / vol, 'Sortino(rf0)': r.mean() * 252 * 100 / down,
            'longest_underwater_d': longest, 'days_DD>10%': int((dd < -0.10).sum()),
            'pos_months%': (m > 0).mean() * 100, 'worst_month%': m.min() * 100, 'best_month%': m.max() * 100,
            'worst_year%': yr.min() * 100, 'neg_years': int((yr < 0).sum()),
            'ex2024_yr%': (np.prod(1 + yr.drop(2024).values) ** (1 / (len(yr) - 1)) - 1) * 100,
            'avg_exposure%': h.expo.mean() * 100}, yr


BOOKS = {'BASE only': ALL[ALL.strat == 'BASE'], 'BASE + S2': ALL}

# ------------------------------------------------ A. trade level
print("=== A. TRADE LEVEL (all signals, 0.5% cost) ===")
rows = []
for name, T in list(BOOKS.items()) + [('  (S2 component)', ALL[ALL.strat == 'S2'])]:
    T = T.copy(); T['list_date'] = pd.to_datetime(T.list_date); r = T.ret
    i, o = T[T.list_date < SPLIT].ret, T[T.list_date >= SPLIT].ret
    rows.append({'book': name, 'trades': len(T), 'win%': (r > 0).mean() * 100, 'mean%': r.mean(), 'median%': r.median(),
                 'PF': pf(r), 'PF_ex_top10': pf(r.sort_values(ascending=False).iloc[10:]),
                 'PF_ex_top20': pf(r.sort_values(ascending=False).iloc[20:]),
                 'IS_PF': pf(i), 'OOS_PF': pf(o), 'worst%': r.min(), 'hold_med': T.hold.median()})
print(pd.DataFrame(rows).set_index('book').round(2).to_string()); print()

# ------------------------------------------------ B. portfolio, all fronts
configs = [('BASE only', '10%x10', .10, 10), ('BASE only', '15%x6', .15, 6), ('BASE only', '20%x5', .20, 5),
           ('BASE + S2', '10%x10', .10, 10), ('BASE + S2', '7%x14', .07, 14), ('BASE + S2', '15%x6', .15, 6)]
rows, years, curves = [], {}, {}
for cost in [0.5, 1.0]:
    for name, lab, frac, slots in configs:
        h, taken = equity_curve(BOOKS[name], slots, frac, cost_side=cost / 200)
        st, yr = curve_stats(h)
        offered = len(BOOKS[name])
        rows.append({'book': name, 'size': lab, 'cost%': cost, 'taken': len(taken), 'skipped': offered - len(taken), **st})
        if cost == 0.5:
            years[(name, lab)] = (yr * 100).round(1); curves[(name, lab)] = h
P = pd.DataFrame(rows).set_index(['book', 'size', 'cost%'])
print("=== B. PORTFOLIO (Rs 10L, daily mark-to-market) ===")
print(P[['taken', 'skipped', 'CAGR%', 'maxDD%', 'Calmar', 'vol%', 'Sharpe(rf0)', 'Sortino(rf0)', 'avg_exposure%']].round(2).to_string()); print()
print(P[['ex2024_yr%', 'neg_years', 'worst_year%', 'pos_months%', 'worst_month%', 'best_month%', 'longest_underwater_d', 'days_DD>10%']].round(2).to_string()); print()

print("=== C. CALENDAR YEARS % (0.5% cost) ===")
print(pd.DataFrame(years).T.to_string()); print()

# ------------------------------------------------ D. period split of the portfolio
print("=== D. PORTFOLIO BY PERIOD (0.5% cost): 2018-2023 vs 2024-2026 ===")
rows = []
for key, h in curves.items():
    for lab, a, b in [('2018-2023', '2018-01-01', '2023-12-31'), ('2024-2026', '2024-01-01', '2026-12-31')]:
        e = h['equity'].loc[a:b]; yrs = (e.index[-1] - e.index[0]).days / 365.25
        dd = (e / e.cummax() - 1).min() * 100
        cg = ((e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1) * 100
        rows.append({'book': key[0], 'size': key[1], 'period': lab, 'CAGR%': cg, 'maxDD%': dd, 'Calmar': cg / -dd})
print(pd.DataFrame(rows).set_index(['book', 'size', 'period']).round(2).to_string()); print()

# ------------------------------------------------ E. how different are the two engines?
b = curves[('BASE only', '10%x10')]['equity'].pct_change(); s2c, _ = equity_curve(ALL[ALL.strat == 'S2'], 10, .10)
sc = s2c['equity'].pct_change()
mb, ms = curves[('BASE only', '10%x10')]['equity'].resample('M').last().pct_change(), s2c['equity'].resample('M').last().pct_change()
print("=== E. DIVERSIFICATION: BASE vs S2 (each alone, 10%x10) ===")
print(f"daily return correlation {b.corr(sc):.2f} | monthly return correlation {mb.corr(ms):.2f}")
both = pd.concat([mb.rename('b'), ms.rename('s')], axis=1).dropna()
print(f"months BASE negative: {(both.b<0).sum()} -> S2 positive in {( (both.b<0)&(both.s>0)).sum()} of them")
same = ALL[ALL.strat == 'S2'].symbol.isin(ALL[ALL.strat == 'BASE'].symbol).mean() * 100
print(f"S2 trades in IPOs that BASE also trades: {same:.0f}%")
