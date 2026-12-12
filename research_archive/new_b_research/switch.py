"""Trade selection & BASE/S2 switching tests. All switch decisions use only information before the entry day."""
import sys
import numpy as np, pandas as pd
from engine import backtest, sig_w1close
import ten
from ten import stocks, by_sym, STRATS
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)

base = backtest(stocks, sig_w1close, dict(sl_pct=10.0, st_mult=2.0)); base['strat'] = 'BASE'
s2 = STRATS['S2 VCP tight-base breakout'](); s2['strat'] = 'S2'
ALL = pd.concat([base, s2], ignore_index=True)
for t in (ALL,):
    t['entry_dt'] = pd.to_datetime(t.entry_date); t['exit_dt'] = pd.to_datetime(t.exit_date)
CAL = pd.DatetimeIndex(sorted(set(pd.to_datetime(np.concatenate([s.dates for s in stocks])))))
CAL = CAL[(CAL >= '2018-01-01') & (CAL <= '2026-11-05')]


def portfolio2(T, slots=10, frac=0.10, cost_side=0.0025, order='alpha', caps=None, seed=0, cap=1_000_000):
    """order: 'alpha' | 'random' | 'base_first'. caps: {'S2': k} max concurrent positions per strategy."""
    T = T.reset_index(drop=True)
    rng = np.random.default_rng(seed)
    ent, ex = {}, {}
    for tid, t in T.iterrows():
        ent.setdefault(t.entry_dt, []).append(tid); ex.setdefault(t.exit_dt, []).append(tid)
    cash, pos, hist, skipped = cap, {}, [], {'BASE': 0, 'S2': 0}
    equity = cap
    for d in CAL:
        for tid in ex.get(d, []):
            if tid in pos:
                p = pos.pop(tid); cash += p['units'] * T.at[tid, 'exit_px'] * (1 - cost_side)
        todays = ent.get(d, [])
        if order == 'alpha':
            todays = sorted(todays, key=lambda x: T.at[x, 'symbol'])
        elif order == 'random':
            todays = list(rng.permutation(todays))
        elif order == 'base_first':
            todays = sorted(todays, key=lambda x: (T.at[x, 'strat'] != 'BASE', T.at[x, 'symbol']))
        for tid in todays:
            st = T.at[tid, 'strat']
            n_st = sum(1 for p in pos.values() if p['strat'] == st)
            if len(pos) >= slots or (caps and st in caps and n_st >= caps[st]):
                skipped[st] += 1; continue
            alloc = min(equity * frac, cash)
            if alloc <= 0:
                skipped[st] += 1; continue
            cash -= alloc
            pos[tid] = {'units': alloc * (1 - cost_side) / T.at[tid, 'entry_px'], 'sym': T.at[tid, 'symbol'], 'strat': st}
            if T.at[tid, 'exit_idx'] == T.at[tid, 'entry_idx']:
                p = pos.pop(tid); cash += p['units'] * T.at[tid, 'exit_px'] * (1 - cost_side)
        mv = 0.0
        for p in pos.values():
            s = by_sym[p['sym']]; j = np.searchsorted(s.dates, np.datetime64(d), side='right') - 1
            mv += p['units'] * s.c[j]
        equity = cash + mv
        hist.append((d, equity))
    eq = pd.Series(dict(hist))
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    ye = eq.resample('A').last(); yr = ye.pct_change(); yr.iloc[0] = ye.iloc[0] / cap - 1; yr.index = yr.index.year
    ex24 = yr.drop(2024).values
    cagr = ((eq.iloc[-1] / cap) ** (1 / yrs) - 1) * 100; dd = (eq / eq.cummax() - 1).min() * 100
    return {'CAGR%': cagr, 'maxDD%': dd, 'CAGR/|DD|': cagr / -dd, 'ex2024 yr%': (np.prod(1 + ex24) ** (1 / len(ex24)) - 1) * 100,
            'neg_years': int((yr < 0).sum()), 'skip_BASE': skipped['BASE'], 'skip_S2': skipped['S2'],
            **{str(y): round(v * 100, 1) for y, v in yr.items()}}


rows = []
def add(name, T, **kw):
    rows.append({'book': name, 'trades_offered': len(T), **portfolio2(T, **kw)})

add('BASE only', ALL[ALL.strat == 'BASE'])
add('S2 only', ALL[ALL.strat == 'S2'])
add('BASE+S2, FCFS, alphabetical ties (as before)', ALL)

# 1. random same-day order
rnd = [portfolio2(ALL, order='random', seed=k) for k in range(30)]
R = pd.DataFrame(rnd)
print("=== 1. BASE+S2 with RANDOM same-day order (30 runs) ===")
print(R[['CAGR%', 'maxDD%', 'CAGR/|DD|', 'ex2024 yr%', 'neg_years']].describe().loc[['mean', 'min', '50%', 'max']].round(2).to_string()); print()

# 2. base priority + S2 caps
add('BASE+S2, BASE wins same-day ties', ALL, order='base_first')
for k in [2, 3, 5]:
    add(f'BASE+S2, BASE first, S2 capped at {k} slots', ALL, order='base_first', caps={'S2': k})

# 3. IPO-supply switch: IPOs listed in the 60 calendar days before entry
ld = np.array(sorted(s.list_date for s in stocks), dtype='datetime64[ns]')
def recent_ipos(d, days=60):
    d = np.datetime64(d); return int(((ld < d) & (ld >= d - np.timedelta64(days, 'D'))).sum())
ALL['ipo60'] = ALL.entry_dt.map(recent_ipos)
print("IPOs listed in prior 60 days at BASE entries: median", ALL[ALL.strat == 'BASE'].ipo60.median(),
      "| at S2 entries: median", ALL[ALL.strat == 'S2'].ipo60.median())
for thr in [4, 6, 8, 10]:
    sw = ALL[((ALL.strat == 'BASE') & (ALL.ipo60 >= thr)) | ((ALL.strat == 'S2') & (ALL.ipo60 < thr))]
    add(f'SWITCH on IPO supply: BASE if >= {thr} IPOs in 60d, else S2', sw)
    hy = ALL[(ALL.strat == 'BASE') | ((ALL.strat == 'S2') & (ALL.ipo60 < thr))]
    add(f'  hybrid: BASE always + S2 only when < {thr} IPOs in 60d', hy, order='base_first')

# 4. performance switch: strategy with higher sum of its last 10 CLOSED trades (shadow, all signals) before entry day
closed = {k: ALL[ALL.strat == k].sort_values('exit_dt')[['exit_dt', 'ret']] for k in ['BASE', 'S2']}
def recent_perf(k, d, n=10):
    c = closed[k]; c = c[c.exit_dt < d].tail(n)
    return c.ret.sum() if len(c) >= n else np.nan
ALL['pb'] = ALL.entry_dt.map(lambda d: recent_perf('BASE', d)); ALL['ps'] = ALL.entry_dt.map(lambda d: recent_perf('S2', d))
keep = ALL.apply(lambda r: True if (np.isnan(r.pb) or np.isnan(r.ps)) else
                 (r.strat == 'BASE') == (r.pb >= r.ps), axis=1)
add('SWITCH on recent performance (last 10 closed trades)', ALL[keep])

P = pd.DataFrame(rows).set_index('book')
print("\n=== PORTFOLIOS (Rs 10L, 10% x 10 slots, daily MTM, 0.5% cost) ===")
print(P[['trades_offered', 'CAGR%', 'maxDD%', 'CAGR/|DD|', 'ex2024 yr%', 'neg_years', 'skip_BASE', 'skip_S2']].round(2).to_string()); print()
yc = [c for c in P.columns if c.isdigit()]
print(P[yc].to_string())
