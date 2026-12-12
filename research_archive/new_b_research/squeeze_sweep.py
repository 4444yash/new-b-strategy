"""Threshold / box / stop sweep for post-listing squeezes vs same-box no-squeeze control."""
import sys, numpy as np, pandas as pd
import squeeze as Q
from squeeze import squeeze_trade, collect, pf, EXITS, stocks, SPLIT
import ten
E1 = EXITS['E1 ST(10,2) trail']
# 7% fixed stop version: wrap run so init stop = entry*0.93 regardless of box low
orig_run = Q.run
def run7(s, ei, px, stop, **kw): return orig_run(s, ei, px, px * 0.93, **kw)
rows = []
for stopmode in ['box low', '7% fixed']:
    Q.run = orig_run if stopmode == 'box low' else run7
    for box in [3, 5, 10]:
        base = collect(squeeze_trade, exit_fn=E1, box=box)
        def add(kind, thr, t):
            r = t.ret; i, o = t[t.list_date < SPLIT].ret, t[t.list_date >= SPLIT].ret
            rows.append({'stop': stopmode, 'box': box, 'squeeze': kind, 'thr': thr, 'n': len(t), 'mean%': r.mean(), 'PF': pf(r),
                         'PF_ex10': pf(r.sort_values(ascending=False).iloc[10:]), 'IS_PF': pf(i), 'OOS_PF': pf(o)})
        add('none (control)', '-', base)
        for thr in [0.15, 0.2, 0.3, 0.4, 0.5]:
            add('volume', thr, collect(squeeze_trade, exit_fn=E1, box=box, use_vol=True, vol_thr=thr))
        for thr in [0.25, 0.3, 0.4, 0.5, 0.6]:
            add('ATR', thr, collect(squeeze_trade, exit_fn=E1, box=box, use_atr=True, atr_thr=thr))
Q.run = orig_run
g = pd.DataFrame(rows)
pd.set_option('display.width', 200)
print(g.round(2).to_string(index=False))
print()
# how each squeeze compares with its own control (same stop, same box)
ctrl = g[g.squeeze.str.startswith('none')].set_index(['stop', 'box'])
g2 = g[~g.squeeze.str.startswith('none')].copy()
for m in ['PF', 'PF_ex10', 'OOS_PF']:
    g2[f'{m}_vs_ctrl'] = g2.apply(lambda r: r[m] - ctrl.loc[(r['stop'], r['box']), m], axis=1)
print("=== Squeeze minus same-box control: how often does the squeeze IMPROVE things? ===")
print(g2.groupby('squeeze')[[f'{m}_vs_ctrl' for m in ['PF', 'PF_ex10', 'OOS_PF']]].agg(lambda x: f"{(x > 0).sum()}/{len(x)} better, median {x.median():+.2f}").to_string())
# share of IPOs that ever arm a squeeze
for thr in [0.2, 0.3]:
    arm = 0
    for s in stocks:
        rv = s.v[:2].mean()
        arm += any(s.v[i-4:i+1].mean() <= thr * rv for i in range(6, min(41, len(s.c))))
    print(f"IPOs with a volume squeeze <= {thr:.0%} of listing volume by day 40: {arm}/{len(stocks)}")
