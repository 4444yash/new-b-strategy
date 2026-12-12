"""
Position-sizing study for NEW-B (mainboard only). Rs 10 lakh start, 2018-01-22 .. data end.
Every scheme runs on the same signals. Robustness: 20 runs that randomly miss 20% of signals.
"""
import os, time
import numpy as np, pandas as pd
from new_b_engine import load_universe, generate_trades, Market, simulate, summarize, fixed_fraction, ROOT, REF_ATR_PCT
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30); pd.set_option('display.max_rows', 200)

data = load_universe(); T = generate_trades(data); mkt = Market(data)
MED_ATR = REF_ATR_PCT   # frozen 2018-23 median, no look-ahead


def robust(T, sizing, max_pos, adds_fn=None, n=20):
    out = []
    for r in range(n):
        U = T[np.random.default_rng(1000 + r).random(len(T)) >= 0.2].reset_index(drop=True)
        d, _ = simulate(U, mkt, sizing, max_pos, adds=adds_fn(U) if adds_fn else None)
        out.append(summarize(d))
    o = pd.DataFrame(out)
    return {'miss20_CAGR_med': o.CAGR.median(), 'miss20_CAGR_p10': o.CAGR.quantile(.1), 'miss20_DD_worst': o.maxDD.min()}


def adds_for(T, trigger=0.20, frac=0.05):
    """scale-in leg: first close >= entry*(1+trigger), add at the next open (if the trade is still open)."""
    rows = []
    for i, t in T.iterrows():
        d = data[t.symbol]; c, o = d.close.values, d.open.values
        for k in range(t.entry_idx, t.exit_idx):
            if c[k] >= t.entry_px * (1 + trigger):
                if k + 1 < t.exit_idx:
                    rows.append(dict(parent=i, add_date=d.date[k + 1], add_px=o[k + 1], frac_of_equity=frac))
                break
    return pd.DataFrame(rows)


SCHEMES = []
# A. fixed fraction x max positions
for f in [0.05, 0.075, 0.10, 0.125, 0.15, 0.20, 0.25, 0.33]:
    for n in sorted({4, 5, 6, 8, 10, 13, 15, 20}):
        if 0.75 <= f * n <= 2.0:
            SCHEMES.append((f'A fixed {f*100:g}% x {n}', fixed_fraction(f), n, None))
# B. use all idle cash, split equally over free slots
for n in [5, 8, 10, 15]:
    SCHEMES.append((f'B cash-fill equal x {n}', lambda c, t, n=n: c['cash'] / max(1, n - c['n_open']), n, None))
# C. volatility-scaled: a calm stock gets more, a wild one less; median position = base fraction
for f, cap, n in [(0.10, 0.20, 10), (0.15, 0.25, 6), (0.10, 0.20, 13)]:
    SCHEMES.append((f'C vol-scaled base {f*100:g}% cap {cap*100:g}% x {n}',
                    lambda c, t, f=f, cap=cap: c['equity'] * float(np.clip(f * MED_ATR / t.atr_pct, f / 3, cap)), n, None))
# D. drawdown throttle: halve new positions while the portfolio is >10% below its peak
for f, n in [(0.10, 10), (0.15, 6), (0.15, 8), (0.20, 5)]:
    SCHEMES.append((f'D DD-throttle {f*100:g}% (half when DD>10%) x {n}',
                    lambda c, t, f=f: c['equity'] * (f / 2 if c['dd'] < -0.10 else f), n, None))
# E. pyramid into winners: start small, add the same amount once the trade closes +20%
for f, n in [(0.05, 10), (0.075, 10), (0.075, 13), (0.10, 8)]:
    SCHEMES.append((f'E pyramid {f*100:g}% + {f*100:g}% at +20% x {n}', fixed_fraction(f), n,
                    lambda U, f=f: adds_for(U, 0.20, f)))
# F. anti-martingale on the strategy's own streak: half size after 3 consecutive losing exits
# (implemented via the drawdown proxy above; a separate streak rule adds nothing new - see D)

if __name__ == '__main__':
    t0 = time.time(); rows = []
    adds_cache = {}
    for name, fn, n, addf in SCHEMES:
        adds = addf(T) if addf else None
        d, L = simulate(T, mkt, fn, n, adds=adds)
        s = summarize(d)
        rows.append(dict(scheme=name, max_pos=n, taken=len(L), **s, **robust(T, fn, n, addf)))
    R = pd.DataFrame(rows)
    os.makedirs(os.path.join(ROOT, 'results'), exist_ok=True)
    R.to_csv(os.path.join(ROOT, 'results', 'new_b_sizing_study.csv'), index=False)
    cols = ['scheme', 'taken', 'final_lakh', 'CAGR', 'maxDD', 'Calmar', 'Sharpe', 'CAGR_2018_23', 'DD_2018_23', 'CAGR_2024_26',
            'DD_2024_26', 'worst_year', 'avg_invested', 'miss20_CAGR_med', 'miss20_CAGR_p10', 'miss20_DD_worst']
    print(f'{len(R)} schemes in {time.time() - t0:.0f}s | median entry ATR {MED_ATR:.2f}%')
    print(R[cols].round(2).to_string(index=False))
    # Kelly from 2018-23 trades only
    r = T[T.in_sample].ret / 100
    print(f'\nKelly fraction from 2018-23 trades (mean/variance): full {r.mean() / r.var() * 100:.0f}%  half {r.mean() / r.var() * 50:.0f}%  '
          f'(per-trade fraction of equity; ignores that 5-10 trades run at once)')
