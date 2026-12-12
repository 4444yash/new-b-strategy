"""Two stop ideas from results/trade_drawdown_exits.txt, tested in the full portfolio.

 1. BREAKEVEN STOP: once the trade has reached +X% (intraday high, or a close, as a variant), the protective stop
    moves up to entry x (1 + L). It becomes active from the NEXT bar (the order of the high and the low inside the
    trigger bar is unknown, so we never assume it). The 15% trail runs as usual; the higher of the two stops applies.
 2. TIGHTER / WIDER INITIAL STOP: 8% .. 20% instead of 15%.
Everything else frozen: day 1-3 high buy-stop, 15% close trail, 180-session deadline, vol-scaled 15% x 6, 0.25%/side.
Selection on 2018-23, confirmation on 2024-26. Output: results/stop_variants_test.txt
"""
import os
import numpy as np, pandas as pd
from new_b_engine import (load_universe, Market, simulate, summarize, vol_scaled, liquidity_capped, _atr_pct,
                          COST_SIDE, PARAMS, ROOT)

TRAIL, MAXE = PARAMS['trail'], PARAMS['max_entry']
lines = []
def p(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); lines.append(s)


def trade(sym, d, stop=0.15, be_trig=None, be_level=0.0, be_on='high'):
    o, h, l, c = (d[x].values for x in ['open', 'high', 'low', 'close'])
    level = h[:3].max(); last = min(len(c), MAXE + 1)
    j = next((k for k in range(3, last) if h[k] > level), None)
    if j is None:
        return None
    px = max(o[j], level); sl = px * (1 - stop); best = px; armed = False; why = None
    for k in range(j, len(c)):
        if k > j and o[k] <= sl:
            xi, xp, why = k, o[k], 'stop-gap'; break
        if l[k] <= sl:
            xi, xp, why = k, sl, 'breakeven' if armed else 'stop'; break
        best = max(best, c[k])
        if k > j and c[k] < (1 - TRAIL) * best:
            xi, xp, why = k, c[k], 'trail'; break
        if be_trig is not None and not armed and (h[k] if be_on == 'high' else c[k]) >= px * (1 + be_trig):
            armed = True; sl = max(sl, px * (1 + be_level))      # active from the next bar
    if why is None:
        xi, xp, why = len(c) - 1, c[-1], 'open'
    return dict(symbol=sym, list_date=d.date[0], level=level, entry_idx=j, entry=d.date[j], entry_px=px, exit_idx=xi,
                exit=d.date[xi], exit_px=xp, reason=why, hold=xi - j, ret=(xp / px - 1) * 100 - 2 * COST_SIDE * 100,
                atr_pct=_atr_pct(h, l, c, j), tv_med20=float(np.median((d.volume * d.close).values[max(0, j - 19):j + 1])))


data = load_universe(); mkt = Market(data)
SIZING = liquidity_capped(vol_scaled(0.15, 0.30, 0.05), 0.05); SLOTS = 6


def build(**kw):
    T = pd.DataFrame([t for s, d in data.items() if (t := trade(s, d, **kw))])
    T['in_sample'] = T.list_date < pd.Timestamp('2024-01-01'); return T


def show(name, T):
    s = summarize(simulate(T, mkt, SIZING, SLOTS)[0])
    big = (T.ret >= 50).sum(); be = (T.reason == 'breakeven').sum()
    p(f'{name:36s} CAGR {s["CAGR"]:5.1f} DD {s["maxDD"]:6.1f} Calmar {s["Calmar"]:4.2f} | 18-23 {s["CAGR_2018_23"]:5.1f} DD {s["DD_2018_23"]:6.1f} | '
      f'24-26 {s["CAGR_2024_26"]:5.1f} DD {s["DD_2024_26"]:6.1f} | signal mean {T.ret.mean():5.1f}% big>=50%: {big:2d}'
      + (f' | breakeven exits {be}' if be else ''))
    return s

p('=== FROZEN (check: must be 47.65 / -14.92) ===')
show('frozen: stop 15%, no breakeven', build())

p('\n=== 1. BREAKEVEN STOP after the trade reaches +X% ===')
for on in ['high', 'close']:
    for trig in [0.05, 0.08, 0.10, 0.15, 0.20, 0.30]:
        for lev in [0.0, 0.01]:
            show(f'BE on {on:5s} +{trig:.0%} -> stop at {lev:+.0%}', build(be_trig=trig, be_level=lev, be_on=on))

p('\n=== 2. INITIAL STOP WIDTH ===')
for st in [0.08, 0.10, 0.12, 0.15, 0.18, 0.20]:
    show(f'initial stop {st:.0%}', build(stop=st))

open(os.path.join(ROOT, 'results', 'stop_variants_test.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
