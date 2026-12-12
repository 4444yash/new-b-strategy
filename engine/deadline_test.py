"""
Entry deadline test: only take the breakout if it happens within N sessions of listing.
Step 1 - choose N on 2018-23 listings only (trade level + a portfolio that only knows 2018-23 and ends 31 Dec 2023).
Step 2 - confirm on 2024+ listings and on the full history (data to 10 Dec 2026), without changing anything.
"""
import numpy as np, pandas as pd
from new_b_engine import load_universe, generate_trades, Market, simulate, summarize, vol_scaled, liquidity_capped
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
data = load_universe(); T = generate_trades(data)
SIZING = liquidity_capped(vol_scaled(0.15, 0.30, 0.05), 0.05); SLOTS = 6
NS = [10, 20, 40, 60, 90, 120, 180, 250, None]
IS, OOS = T[T.in_sample], T[~T.in_sample]

def tstat(x):
    r = x.ret; g, l = r[r > 0].sum(), -r[r < 0].sum()
    return dict(n=len(r), mean=r.mean(), median=r.median(), win=(r > 0).mean() * 100, PF=g / l if l else np.nan)

print('=== 0. WHY: trade results by how late the breakout came (sessions after listing) ===')
b = pd.cut(T.entry_idx, [2, 10, 20, 40, 60, 120, 250, 5000], labels=['4-10', '11-20', '21-40', '41-60', '61-120', '121-250', '250+'])
print(pd.concat({'2018-23 listings': IS.groupby(b[T.in_sample]).apply(lambda x: pd.Series(tstat(x))),
                 '2024+ listings': OOS.groupby(b[~T.in_sample]).apply(lambda x: pd.Series(tstat(x)))}, axis=1).round(1).to_string())

print('\n=== 1. CHOOSE N ON 2018-23 ONLY ===')
mk_is = Market(data, end='2023-12-31')
rows = []
for N in NS:
    sub = IS if N is None else IS[IS.entry_idx <= N]
    s = summarize(simulate(sub.reset_index(drop=True), mk_is, SIZING, SLOTS)[0])
    mis = [summarize(simulate(sub[np.random.default_rng(50 + i).random(len(sub)) >= 0.2].reset_index(drop=True), mk_is, SIZING, SLOTS)[0])['CAGR'] for i in range(20)]
    rows.append(dict(deadline=N or 'none', **{f'trade_{k}': v for k, v in tstat(sub).items()},
                     port_CAGR=s['CAGR'], port_maxDD=s['maxDD'], port_Calmar=s['Calmar'], miss20_CAGR_med=np.median(mis)))
R1 = pd.DataFrame(rows); print(R1.round(2).to_string(index=False))

print('\n=== 2. CONFIRM ON 2024+ LISTINGS AND FULL HISTORY (data to 10 Dec 2026) ===')
mk = Market(data)
rows = []
for N in NS:
    sub = T if N is None else T[T.entry_idx <= N]
    d, L = simulate(sub.reset_index(drop=True), mk, SIZING, SLOTS); s = summarize(d)
    o = OOS if N is None else OOS[OOS.entry_idx <= N]
    rows.append(dict(deadline=N or 'none', **{f'OOS_trade_{k}': v for k, v in tstat(o).items()},
                     CAGR=s['CAGR'], maxDD=s['maxDD'], CAGR_2018_23=s['CAGR_2018_23'], CAGR_2024_26=s['CAGR_2024_26'],
                     DD_2024_26=s['DD_2024_26'], worst_year=s['worst_year'], trades=len(L), late_trades=(L.entry_idx > 120).sum()))
R2 = pd.DataFrame(rows); print(R2.round(2).to_string(index=False))

print('\n=== 3. TRADES A 120-SESSION DEADLINE REMOVES FROM THE BASELINE PORTFOLIO ===')
d0, L0 = simulate(T, mk, SIZING, SLOTS)
late = L0[L0.entry_idx > 120]
print(late[['symbol', 'list_date', 'entry', 'entry_idx', 'hold', 'ret', 'pnl']].assign(list_date=lambda x: pd.to_datetime(x.list_date).dt.date,
      entry=lambda x: pd.to_datetime(x.entry).dt.date, pnl_L=lambda x: x.pnl / 1e5).drop(columns='pnl').round(1).to_string(index=False))
print(f'late trades in baseline: {len(late)} | their rupee P&L Rs {late.pnl.sum() / 1e5:.1f} L')
