"""Stress tests: current vs new candidates."""
import numpy as np, pandas as pd
from grid import run_combo, tstats, stocks, by_sym
import port_grid as PG
from port_grid import book, pstats, CAL
pd.set_option('display.width', 260); pd.set_option('display.max_columns', 40)

C = {'CURRENT  W1C close / ST2 / SL10': ('W1C', 'close', 'ST2', 10),
     'NEW-A    D3H buy-stop / PCT20 / SL15': ('D3H', 'stop', 'PCT20', 15),
     'NEW-B    D3H buy-stop / PCT15 / SL15': ('D3H', 'stop', 'PCT15', 15),
     'NEW-C    D3H buy-stop / ST2 / SL15': ('D3H', 'stop', 'ST2', 15)}
TR = {k: run_combo(*v) for k, v in C.items()}


def short(st): return {k: st[k] for k in ['final_L', 'CAGR', 'maxDD', 'Calmar', 'IS_CAGR', 'IS_DD', 'OOS_CAGR', 'OOS_DD', 'worst_yr']}


print('=== 1. TRADE LEVEL (every signal, one trade per IPO) ===')
rows = {}
for k, T in TR.items():
    for lab, sub in [('IS', T[T.IS]), ('OOS', T[~T.IS])]:
        a = tstats(sub); rows[(k, lab)] = a
print(pd.DataFrame(rows).T.round(2).to_string())

print('\n=== 2. YEARLY TRADE RESULTS by listing year: mean net % / n ===')
yy = {}
for k, T in TR.items():
    g = T.groupby(pd.to_datetime(T.list_date).dt.year).ret
    yy[k] = g.mean().round(1).astype(str) + ' / ' + g.size().astype(str)
print(pd.DataFrame(yy).to_string())

print('\n=== 3. PORTFOLIO 10%x10: base, random same-day order, miss 20% of signals (50 runs each) ===')
rng = np.random.default_rng(7)
for k, T in TR.items():
    eq, tk, ut = book(T); base = short(pstats(eq, tk, ut))
    # random same-day order: rename symbols to random aliases (book() sorts ties by symbol)
    outs_o, outs_m = [], []
    for r in range(50):
        perm = {s: i for i, s in enumerate(np.random.default_rng(100 + r).permutation(T.symbol.unique()))}
        U = T.copy(); U['_real'] = U.symbol; U['symbol'] = U.symbol.map(lambda x: f'{perm[x]:04d}')
        # book() values positions via by_sym[symbol]; register aliases
        for s, i in perm.items(): by_sym[f'{i:04d}'] = by_sym[s]
        eq, tk, ut = book(U); outs_o.append(pstats(eq, tk, ut))
        V = T[np.random.default_rng(500 + r).random(len(T)) >= 0.2]
        eq, tk, ut = book(V); outs_m.append(pstats(eq, tk, ut))
    O, M = pd.DataFrame(outs_o), pd.DataFrame(outs_m)
    print(f'{k}\n   as-run       : CAGR {base["CAGR"]:.1f}  maxDD {base["maxDD"]:.1f}  IS CAGR {base["IS_CAGR"]:.1f}  OOS CAGR {base["OOS_CAGR"]:.1f}')
    for lab, D in [('random order ', O), ('miss 20%     ', M)]:
        print(f'   {lab}: CAGR p10/med/p90 {D.CAGR.quantile(.1):.1f}/{D.CAGR.median():.1f}/{D.CAGR.quantile(.9):.1f}   '
              f'maxDD med {D.maxDD.median():.1f} worst {D.maxDD.min():.1f}   IS CAGR med {D.IS_CAGR.median():.1f} p10 {D.IS_CAGR.quantile(.1):.1f}   '
              f'OOS CAGR med {D.OOS_CAGR.median():.1f}')

print('\n=== 4. NO SELECTION: take EVERY signal, size = 1/(max concurrent positions) ===')
for k, T in TR.items():
    conc = max(((T.entry_dt <= d) & (T.exit_dt > d)).sum() for d in CAL)
    eq, tk, ut = book(T, slots=10_000, frac=1 / conc)
    st = pstats(eq, tk, ut)
    print(f'{k}: max concurrent {conc:3d} -> size {100/conc:.1f}%  CAGR {st["CAGR"]:.1f}  maxDD {st["maxDD"]:.1f}  Calmar {st["Calmar"]:.2f}  '
          f'IS CAGR {st["IS_CAGR"]:.1f}  OOS CAGR {st["OOS_CAGR"]:.1f}')

print('\n=== 5. EXTRA SLIPPAGE: +0.5% worse entry, -0.25% worse exit (on top of 0.5% round trip) 10%x10 ===')
for k, T in TR.items():
    U = T.copy(); U['entry_px'] *= 1.005; U['exit_px'] *= 0.9975
    st = pstats(*book(U))
    print(f'{k}: CAGR {st["CAGR"]:.1f}  maxDD {st["maxDD"]:.1f}  IS CAGR {st["IS_CAGR"]:.1f}  OOS CAGR {st["OOS_CAGR"]:.1f}')

print('\n=== 6. REMOVE THE 10 BEST TRADES (from the signal list), 10%x10 ===')
for k, T in TR.items():
    U = T.drop(T.ret.nlargest(10).index)
    st = pstats(*book(U))
    print(f'{k}: CAGR {st["CAGR"]:.1f}  maxDD {st["maxDD"]:.1f}  IS CAGR {st["IS_CAGR"]:.1f}  OOS CAGR {st["OOS_CAGR"]:.1f}')

print('\n=== 7. CALENDAR-YEAR RETURNS %, 10%x10 ===')
yr = {}
for k, T in TR.items():
    eq = book(T)[0]; y = eq.resample('A').last(); r = y.pct_change(); r.iloc[0] = y.iloc[0] / 1e6 - 1; r.index = r.index.year
    yr[k] = (r * 100).round(1)
print(pd.DataFrame(yr).T.to_string())

print('\n=== 8. MOMENTUM CAPTURE: IPOs with >=50% / >=100% max run-up within 6 months of listing open ===')
w = pd.read_csv('../out_L0/ipo_windows_all.csv'); w = w[(w.kind == 'IPO') & (w.window == 126)].set_index('symbol').mfe
for k, T in TR.items():
    t = T.set_index('symbol')
    for thr in [50, 100]:
        mv = [s for s in w[w >= thr].index if s in t.index]
        x = t.loc[mv]
        print(f'{k} >= {thr}%: traded {len(mv)}/{(w >= thr).sum()}  median trade {x.ret.median():.1f}%  mean {x.ret.mean():.1f}%  '
              f'median kept of run-up {(x.gross / w[mv]).median() * 100:.0f}%  already up at entry {x.already_up.median():.1f}%  stopped {x.reason.str.startswith("stop").mean() * 100:.0f}%')
    nm = t.loc[[s for s in t.index if s in w.index and w[s] < 30]]
    print(f'   IPOs that never ran 30%: n {len(nm)}  mean {nm.ret.mean():.2f}%  worst {nm.ret.min():.1f}%')
