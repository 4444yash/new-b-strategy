"""Volume / ATR contraction before the NEW-B breakout.

For a breakout on bar j, look at the W sessions before it (bars j-W .. j-1). Flags:
  vol_dry : one of those bars has the LOWEST volume since listing (bars 1 .. j-1; the listing day itself is excluded)
  atr_dry : one of those bars has the LOWEST ATR3% since listing (ATR3 = mean true range of 3 bars / close,
            defined from bar 3 on)
If the history before the window is too short (fewer than W bars outside the window), the flag means nothing:
those signals are grouped as 'too early'. Everything uses bars before the breakout bar only.
Selection 2018-23, confirmation 2024+. Output: results/contraction_test.txt
"""
import os
import numpy as np, pandas as pd
from new_b_engine import load_universe, generate_trades, Market, simulate, summarize, vol_scaled, liquidity_capped, ROOT

lines = []
def p(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); lines.append(s)

data = load_universe(); T = generate_trades(data); mkt = Market(data)
SIZING = liquidity_capped(vol_scaled(0.15, 0.30, 0.05), 0.05); SLOTS = 6


def flags(d, j, W):
    h, l, c, v = (d[x].values for x in ['high', 'low', 'close', 'volume'])
    if j - 1 - W < W:                          # need at least W bars of history outside the window
        return 'too early'
    vv = v[1:j]                                 # bars 1..j-1
    vol_dry = vv[-W:].min() <= vv[:-W].min()
    tr = np.maximum.reduce([h[1:j] - l[1:j], abs(h[1:j] - c[:j - 1]), abs(l[1:j] - c[:j - 1])]) / c[:j - 1]   # bars 1..j-1
    atr3 = pd.Series(tr).rolling(3).mean().values          # defined from bar 3 on
    a_in, a_out = atr3[-W:], atr3[:-W]
    a_out = a_out[~np.isnan(a_out)]
    atr_dry = len(a_out) > 0 and np.nanmin(a_in) <= a_out.min()
    return {(False, False): 'neither', (True, False): 'volume only', (False, True): 'ATR only', (True, True): 'both'}[(bool(vol_dry), bool(atr_dry))]


GROUPS = ['too early', 'neither', 'volume only', 'ATR only', 'both']
for W in [3, 5, 10]:
    T[f'g{W}'] = [flags(data[t.symbol], t.entry_idx, W) for t in T.itertuples()]
T['big'] = T.ret >= 50

for W in [5, 3, 10]:
    p(f'\n=== WINDOW {W} sessions before the breakout ===')
    p(f'{"group":12s} | {"2018-23:  n   mean  median  win%  big%  stop%":46s} | {"2024+:  n   mean  median  win%  big%  stop%":44s}')
    for g in GROUPS:
        out = []
        for D in [T[T.in_sample], T[~T.in_sample]]:
            x = D[D[f'g{W}'] == g]
            out.append(f'{len(x):4d} {x.ret.mean():6.1f} {x.ret.median():7.1f} {100*(x.ret>0).mean():5.0f} {100*x.big.mean():5.0f} '
                       f'{100*x.reason.str.startswith("stop").mean():5.0f}' if len(x) else '   0')
        p(f'{g:12s} | {out[0]:46s} | {out[1]:44s}')
    for lab, sel in [('either (vol or ATR)', ['volume only', 'ATR only', 'both']), ('no contraction', ['neither'])]:
        out = []
        for D in [T[T.in_sample], T[~T.in_sample]]:
            x = D[D[f'g{W}'].isin(sel)]
            out.append(f'{len(x):4d} {x.ret.mean():6.1f} {x.ret.median():7.1f} {100*(x.ret>0).mean():5.0f} {100*x.big.mean():5.0f} '
                       f'{100*x.reason.str.startswith("stop").mean():5.0f}')
        p(f'{lab:12s} | {out[0]:46s} | {out[1]:44s}')

p('\n=== PORTFOLIO (window 5; "too early" signals are always kept: there is no contraction information for them) ===')
def run(mask, name):
    s = summarize(simulate(T[mask].reset_index(drop=True), mkt, SIZING, SLOTS)[0])
    p(f'{name:40s} signals {int(mask.sum()):3d} | CAGR {s["CAGR"]:5.1f} DD {s["maxDD"]:6.1f} | 18-23 {s["CAGR_2018_23"]:5.1f} DD {s["DD_2018_23"]:6.1f} | '
      f'24-26 {s["CAGR_2024_26"]:5.1f} DD {s["DD_2024_26"]:6.1f}')
for W in [5, 3, 10]:
    g = T[f'g{W}']
    p(f'-- window {W}')
    run(pd.Series(True, index=T.index), 'frozen (no filter)') if W == 5 else None
    run(g != 'neither', f'W{W}: skip if NO contraction')
    run(g.isin(['too early', 'both']), f'W{W}: keep only BOTH (+ too early)')
    run(g.isin(['too early', 'volume only', 'both']), f'W{W}: require volume contraction')
    run(g.isin(['too early', 'ATR only', 'both']), f'W{W}: require ATR contraction')
    run(g.isin(['neither', 'volume only', 'ATR only', 'both']), f'W{W}: skip all "too early" breakouts')

open(os.path.join(ROOT, 'results', 'contraction_test.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
T.to_csv(os.path.join(ROOT, 'results', 'contraction_flags.csv'), index=False)
