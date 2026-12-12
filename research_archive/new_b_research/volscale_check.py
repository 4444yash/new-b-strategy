import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import numpy as np, pandas as pd
from new_b_engine import load_universe, generate_trades, Market, simulate, summarize, fixed_fraction
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
data = load_universe(); T = generate_trades(data); mkt = Market(data)
MED = T[T.in_sample].atr_pct.median()
print(f'median entry ATR%: 2018-23 trades {MED:.2f}  | all {T.atr_pct.median():.2f}')
print('ATR% at entry vs trade result (all signals):')
q = pd.qcut(T.atr_pct, 5)
print(T.groupby(q).ret.agg(['size', 'mean', 'median', lambda x: (x > 0).mean() * 100]).round(1).to_string())
print('IS only / OOS only mean ret by ATR quintile (IS cut points):')
cuts = np.quantile(T[T.in_sample].atr_pct, [0, .2, .4, .6, .8, 1]); cuts[0] = 0; cuts[-1] = 1e9
print(T.groupby([T.in_sample, pd.cut(T.atr_pct, cuts)]).ret.agg(['size', 'mean']).round(1).unstack(0).to_string())

def miss(fn, n):
    o = [summarize(simulate(T[np.random.default_rng(1000 + r).random(len(T)) >= 0.2].reset_index(drop=True), mkt, fn, n)[0]) for r in range(20)]
    o = pd.DataFrame(o); return o.CAGR.median(), o.maxDD.min()

rows = []
for base, n in [(0.10, 10), (0.15, 6), (0.20, 5)]:
    rows.append(dict(scheme=f'fixed {base*100:g}% x {n}', **summarize(simulate(T, mkt, fixed_fraction(base), n)[0])))
    for cap in [base * 1.5, base * 2, base * 3]:
        for floor in [base / 3, base / 2]:
            fn = lambda c, t, b=base, cap=cap, fl=floor: c['equity'] * float(np.clip(b * MED / t.atr_pct, fl, cap))
            s = summarize(simulate(T, mkt, fn, n)[0]); m = miss(fn, n)
            rows.append(dict(scheme=f'vol base {base*100:g}% cap {cap*100:g}% floor {floor*100:.1f}% x {n}', **s, miss20_CAGR=m[0], miss20_worstDD=m[1]))
    # pure inverse-vol, no cap (only cash limits)
R = pd.DataFrame(rows)
print(R[['scheme', 'CAGR', 'maxDD', 'Calmar', 'Sharpe', 'CAGR_2018_23', 'DD_2018_23', 'CAGR_2024_26', 'DD_2024_26', 'worst_year', 'avg_invested', 'miss20_CAGR', 'miss20_worstDD']].round(2).to_string(index=False))
