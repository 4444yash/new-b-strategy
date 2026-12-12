"""Portfolio test of grid candidates. Choose on 2018-01-22..2023-12-31 only; report 2024+ separately."""
import sys
import numpy as np, pandas as pd
import grid
from grid import run_combo, tstats, stocks, by_sym
pd.set_option('display.width', 260); pd.set_option('display.max_columns', 40); pd.set_option('display.max_rows', 300)
CAP, COST_SIDE = 1_000_000, 0.0025
START, END = pd.Timestamp('2018-01-22'), pd.Timestamp('2026-11-05')
CAL = pd.DatetimeIndex(sorted(set(pd.to_datetime(np.concatenate([s.dates for s in stocks])))))
CAL = CAL[(CAL >= START) & (CAL <= END)]
POS = {d: i for i, d in enumerate(CAL)}


def book(T, slots=10, frac=0.10):
    T = T.reset_index(drop=True)
    ent, ex = {}, {}
    for tid in range(len(T)):
        ent.setdefault(T.at[tid, 'entry_dt'], []).append(tid); ex.setdefault(T.at[tid, 'exit_dt'], []).append(tid)
    cash, pos, eqs, equity, taken, util = CAP, {}, [], CAP, 0, []
    for d in CAL:
        for tid in ex.get(d, []):
            if tid in pos:
                u, s = pos.pop(tid); cash += u * T.at[tid, 'exit_px'] * (1 - COST_SIDE)
        for tid in sorted(ent.get(d, []), key=lambda x: T.at[x, 'symbol']):
            if len(pos) >= slots: continue
            alloc = min(equity * frac, cash)
            if alloc <= 0: continue
            cash -= alloc; taken += 1
            pos[tid] = (alloc * (1 - COST_SIDE) / T.at[tid, 'entry_px'], T.at[tid, 'symbol'])
            if T.at[tid, 'exit_idx'] == T.at[tid, 'entry_idx']:
                u, s = pos.pop(tid); cash += u * T.at[tid, 'exit_px'] * (1 - COST_SIDE)
        m = sum(u * by_sym[s].c[np.searchsorted(by_sym[s].dates, np.datetime64(d), side='right') - 1] for u, s in pos.values())
        equity = cash + m; eqs.append(equity); util.append(m / equity)
    return pd.Series(eqs, index=CAL), taken, np.mean(util) * 100


def seg(eq):
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    cagr = ((eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1) * 100
    dd = (eq / eq.cummax() - 1).min() * 100
    return cagr, dd


def pstats(eq, taken, util):
    r = eq.pct_change().dropna(); vol = r.std() * np.sqrt(252) * 100
    c, d = seg(eq); c1, d1 = seg(eq.loc[:'2023-12-31']); c2, d2 = seg(eq.loc['2023-12-29':])
    yr = eq.resample('A').last(); y = yr.pct_change(); y.iloc[0] = yr.iloc[0] / CAP - 1
    return {'final_L': eq.iloc[-1] / 1e5, 'CAGR': c, 'maxDD': d, 'Calmar': c / -d, 'Sharpe': (r.mean() * 252 * 100 - 6) / vol,
            'IS_CAGR': c1, 'IS_DD': d1, 'IS_Calmar': c1 / -d1, 'OOS_CAGR': c2, 'OOS_DD': d2, 'OOS_Calmar': c2 / -d2,
            'worst_yr': y.min() * 100, 'taken': taken, 'util%': util}


CANDS = [('W1C', 'close', 'ST2', 10),     # CURRENT
         ('W1C', 'close', 'SMA21', 10), ('W1C', 'close', 'EMA21', 10), ('W1C', 'close', 'ST3', 10),
         ('W1C', 'close', 'PCT20', 10), ('W1C', 'close', 'PCT20', 15), ('W1C', 'close', 'CHAND3', 10),
         ('D3H', 'stop', 'ST2', 10), ('D3H', 'stop', 'ST2', 15), ('D3H', 'stop', 'ST3', 15),
         ('D3H', 'stop', 'PCT20', 10), ('D3H', 'stop', 'PCT20', 12), ('D3H', 'stop', 'PCT20', 15),
         ('D3H', 'close', 'PCT20', 15), ('D3H', 'stop', 'SMA21', 10), ('D3H', 'stop', 'EMA21', 10),
         ('W1H', 'stop', 'ST2', 15), ('W1H', 'stop', 'PCT20', 12), ('W1H', 'stop', 'PCT20', 15), ('W1H', 'stop', 'SMA50', 15),
         ('D2H', 'stop', 'PCT20', 15), ('LH', 'stop', 'PCT20', 15), ('LH', 'close', 'PCT20', 15),
         ('LIST', '-', 'PCT20', 15), ('LIST', '-', 'ST2', 10)]

if __name__ == '__main__':
    rows, curves = [], {}
    for key in CANDS:
        T = run_combo(*key)
        for slots, frac in [(10, 0.10), (6, 0.15)]:
            eq, tk, ut = book(T, slots, frac)
            curves[(key, slots)] = eq
            a = tstats(T[T.IS])
            rows.append({'combo': ' '.join(map(str, key)), 'book': f'{int(frac*100)}%x{slots}',
                         **pstats(eq, tk, ut), 'IS_PFx10': a['PFx10'], 'top10%': tstats(T)['top10share%']})
    P = pd.DataFrame(rows)
    P.to_csv('port_grid.csv', index=False); pd.to_pickle(curves, 'port_grid_curves.pkl')
    for b in ['10%x10', '15%x6']:
        print(f'\n=== {b} book, sorted by IS (2018-23) Calmar ===')
        print(P[P.book == b].sort_values('IS_Calmar', ascending=False).drop(columns='book').round(2).to_string(index=False))

    # ---- plateau check for percent trail and entry neighbours (10x10)
    print('\n=== PLATEAU: trail % x stop (entry D3H buy-stop), 10%x10: IS_Calmar / OOS_Calmar / full CAGR ===')
    out = []
    for ent in [('D3H', 'stop'), ('W1H', 'stop'), ('W1C', 'close')]:
        for pct in ['PCT15', 'PCT20', 'PCT25', 'PCT30']:
            for sl in [10, 12, 15]:
                T = run_combo(ent[0], ent[1], pct, sl); eq, tk, ut = book(T)
                st = pstats(eq, tk, ut)
                out.append({'entry': ' '.join(ent), 'trail': pct, 'sl': sl, **{k: st[k] for k in ['CAGR', 'maxDD', 'IS_Calmar', 'OOS_Calmar', 'IS_CAGR', 'OOS_CAGR']}})
    print(pd.DataFrame(out).round(2).to_string(index=False))
