"""
Out-of-sample test: 50 mainboard IPOs listed 17 Jul - 24 Sep 2026 (user-provided list), data to 10 Dec 2026.
Rules and sizing are frozen exactly as in NEW_B_FINAL_STRATEGY.md - nothing is re-fitted.
"""
import os
import numpy as np, pandas as pd
from new_b_engine import (load_universe, generate_trades, generate_trade, Market, simulate, summarize, vol_scaled,
                          liquidity_capped, ROOT, PARAMS, COST_SIDE)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30); pd.set_option('display.max_rows', 100)
OOS = pd.read_csv(os.path.join(ROOT, 'data/manifests/oos_2026h2_listings.csv'))
data = load_universe(); new = set(OOS.symbol)
T = generate_trades(data); Tn = T[T.symbol.isin(new)].copy()
SIZING = liquidity_capped(vol_scaled(0.15, 0.30, 0.05), 0.05); SLOTS = 6

# ------------------------------------------------------------------ A. every new IPO
print('=== A. THE 50 NEW LISTINGS (frozen rules, prices to 10 Dec 2026) ===')
rows = []
for _, o in OOS.sort_values('listed').iterrows():
    d = data[o.symbol]; lvl = d.high.values[:3].max(); last = d.close.iloc[-1]
    t = Tn[Tn.symbol == o.symbol]
    base = dict(name=o['name'], symbol=o.symbol, listed=o.listed, sessions=len(d), level=round(lvl, 1),
                last_vs_level=round((last / lvl - 1) * 100, 1))
    if len(t):
        t = t.iloc[0]
        base.update(entry=t.entry.date(), entry_px=round(t.entry_px, 1), atr=round(t.atr_pct, 1),
                    status='OPEN' if t.reason == 'open' else t.reason, exit=t.exit.date() if t.reason != 'open' else '',
                    held=t.hold, ret=round(t.ret, 1))
    else:
        base.update(status='no breakout')
    rows.append(base)
A = pd.DataFrame(rows)
print(A.to_string(index=False))

trig = Tn; closed = trig[trig.reason != 'open']; opn = trig[trig.reason == 'open']
print(f"\ntriggered {len(trig)} of {len(OOS)} ({len(trig) / len(OOS) * 100:.0f}%) | closed {len(closed)} "
      f"(stopped {closed.reason.str.startswith('stop').sum()}, trailed {(closed.reason == 'trail').sum()}) | still open {len(opn)}")
print(f"closed trades: mean {closed.ret.mean():.1f}% | win {(closed.ret > 0).mean() * 100:.0f}%   ||   open trades (marked at 10 Dec): "
      f"mean {opn.ret.mean():.1f}% | in profit {(opn.ret > 0).mean() * 100:.0f}% | best {opn.ret.max():.1f}% worst {opn.ret.min():.1f}%")
print(f"all triggered (closed + open marked): mean {trig.ret.mean():.1f}% | median {trig.ret.median():.1f}% | positive {(trig.ret > 0).mean() * 100:.0f}%")

# ------------------------------------------------------------------ B. fair benchmark: history cut at the same age
print('\n=== B. WHAT HISTORY SAYS AT THE SAME AGE ===')
print('For every earlier IPO (2018 - mid-2026), cut its price history at the same number of sessions that each new IPO has,')
print('run the same frozen rules, and average. This is the right yardstick for a test where many trades are still open.')
hist = [s for s in data if s not in new]
ages = [len(data[s]) for s in OOS.symbol]
agg = []
for age in ages:
    res = []
    for s in hist:
        d = data[s]
        if len(d) < age: continue
        t = generate_trade(s, d.iloc[:age].reset_index(drop=True), **PARAMS)
        res.append(dict(trig=t is not None, ret=t['ret'] if t else np.nan, stopped=bool(t and t['reason'].startswith('stop')),
                        open=bool(t and t['reason'] == 'open')))
    r = pd.DataFrame(res)
    agg.append(dict(trig=r.trig.mean(), ret=r.ret.mean(), med=r.ret.median(), pos=(r.ret > 0).sum() / r.trig.sum(),
                    stopped=r.stopped.sum() / r.trig.sum(), open=r.open.sum() / r.trig.sum()))
H = pd.DataFrame(agg).mean()
cmp = pd.DataFrame({'history at same age (expected)': [H.trig * 100, H.stopped * 100, H.open * 100, H.ret, H.med, H.pos * 100],
                    'new 50 IPOs (actual)': [len(trig) / len(OOS) * 100, trig.reason.str.startswith('stop').mean() * 100,
                                             (trig.reason == 'open').mean() * 100, trig.ret.mean(), trig.ret.median(), (trig.ret > 0).mean() * 100]},
                   index=['% of IPOs that triggered', '% of trades stopped out', '% of trades still open', 'mean return % (open marked)',
                          'median return %', '% of trades positive'])
print(cmp.round(1).to_string())

# ------------------------------------------------------------------ C. portfolio
print('\n=== C. PORTFOLIO (Rs 10 L from 22 Jan 2018, vol-scaled 15% x 6, data to 10 Dec 2026) ===')
mkt = Market(data)
d_with, L_with = simulate(T, mkt, SIZING, SLOTS)
d_wo, L_wo = simulate(T[~T.symbol.isin(new)], mkt, SIZING, SLOTS)
for lab, dd in [('with the 50 new IPOs', d_with), ('without them', d_wo)]:
    s = summarize(dd); e = dd.equity
    seg = e['2026-07-16':]
    print(f"{lab:22s}: final Rs {s['final_lakh']:.1f} L | CAGR {s['CAGR']:.2f}% | maxDD {s['maxDD']:.2f}% | "
          f"16 Jul -> 10 Dec 2026: {(seg.iloc[-1] / seg.iloc[0] - 1) * 100:+.1f}% (max DD in window {(seg / seg.cummax() - 1).min() * 100:.1f}%)")
Ln = L_with[L_with.symbol.isin(new)]
print(f"\nnew IPOs taken by the portfolio: {len(Ln)} of {len(trig)} signals (others came when all 6 slots were full or cash was short)")
if len(Ln):
    eqa = d_with.equity.shift(1).reindex(pd.to_datetime(Ln.entry)).values
    print(Ln.assign(size_pct=Ln.alloc.values / eqa * 100, alloc_L=Ln.alloc / 1e5, pnl_L=Ln.pnl / 1e5)[
        ['symbol', 'entry', 'entry_px', 'atr_pct', 'size_pct', 'alloc_L', 'reason', 'hold', 'ret', 'pnl_L']].round(2).to_string(index=False))
    print(f"rupee P&L from new IPOs: Rs {Ln.pnl.sum() / 1e5:+.2f} L")
print('\nportfolio positions open on 10 Dec 2026:')
op = L_with[L_with.reason == 'open']
print(op[['symbol', 'entry', 'entry_px', 'hold', 'ret']].assign(new_ipo=op.symbol.isin(new)).round(1).to_string(index=False))
print('\nmonthly returns 2026 (with new IPOs):')
m = d_with.equity.resample('M').last(); mr = m.pct_change() * 100
print(mr['2026-06':].round(1).to_string())
A.to_csv(os.path.join(ROOT, 'results', 'oos_2026h2_trades.csv'), index=False)
