"""S2 parameter plateau + combination with the current strategy (R1) in one shared portfolio."""
import sys, numpy as np, pandas as pd
import ten
from ten import stocks, by_sym, buy_stop, scan, SPLIT, STRATS
pd.set_option('display.width', 220)
src = open('stage_e.py').read()
exec(src[src.index('def portfolio'):src.index('CUR = dict')])
def pf(r): return r[r > 0].sum() / -r[r <= 0].sum()

def make_s2(base=10, tight=0.12, near=0.85, chand=3.0):
    def sig(s, i):
        if i < base + 5: return None
        bh, bl = s.h[i - base + 1:i + 1].max(), s.l[i - base + 1:i + 1].min()
        if (bh - bl) / bh > tight or bh < near * s.hh_to_date[i]: return None
        f = buy_stop(s, i, bh)
        return (f[0], f[1], bl) if f else None
    return sig, (lambda s: dict(trail=lambda k, st: st['hh'] - chand * s.atr14[k]))

rows = []
for base in [7, 10, 15]:
    for tight in [0.08, 0.12, 0.16]:
        for chand in [2.5, 3.0, 3.5]:
            sg, ex = make_s2(base, tight, 0.85, chand)
            t = pd.DataFrame(sum([scan(s, sg, ex) for s in stocks], []))
            t['list_date'] = pd.to_datetime(t.list_date)
            i, o = t[t.list_date < SPLIT].ret, t[t.list_date >= SPLIT].ret
            rows.append({'base': base, 'tight%': int(tight * 100), 'chandATR': chand, 'n': len(t), 'mean%': t.ret.mean(),
                         'PF': pf(t.ret), 'PF_ex10': pf(t.ret.sort_values(ascending=False).iloc[10:]),
                         'IS_PF': pf(i), 'OOS_PF': pf(o)})
g = pd.DataFrame(rows)
print("=== S2 PLATEAU (27 combos) ==="); print(g.round(2).to_string(index=False))
print("\nsummary: PF min/median/max", g.PF.min().round(2), g.PF.median().round(2), g.PF.max().round(2),
      "| OOS_PF min/median/max", g.OOS_PF.min().round(2), g.OOS_PF.median().round(2), g.OOS_PF.max().round(2))

# combination
r1 = STRATS['R1 reference: current strategy'](); s2 = STRATS['S2 VCP tight-base breakout']()
print("\n=== COMBINED PORTFOLIO: R1 + S2 share one book ===")
out = []
for name, t in [('R1 alone', r1), ('S2 alone', s2), ('R1 + S2', pd.concat([r1, s2], ignore_index=True))]:
    for frac, slots in [(0.10, 10), (0.15, 6)]:
        res, eq, yearly = portfolio(t, slots=slots, frac=frac)
        yv = yearly.copy(); yv.index = yv.index.year
        ex = yv.drop(2024).values
        out.append({'book': name, 'size': f'{int(frac*100)}%x{slots}', 'CAGR%': res['CAGR%'], 'maxDD%': res['maxDD%'],
                    'CAGR/|DD|': res['CAGR%'] / -res['maxDD%'], 'ex2024 yr%': (np.prod(1 + ex) ** (1 / len(ex)) - 1) * 100,
                    'neg_years': res['neg_years'], 'worst_yr%': res['worst_year%'], 'exposure%': res['avg_open_pos'] * frac * 100,
                    **{str(y): round(v * 100, 1) for y, v in yv.items()}})
print(pd.DataFrame(out).set_index(['book', 'size']).round(2).to_string())
ya = pd.DataFrame(out).set_index(['book', 'size'])
