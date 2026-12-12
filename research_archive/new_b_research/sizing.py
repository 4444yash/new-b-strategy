"""Position-size sweep: compare variants at different % of equity per trade (return vs drawdown)."""
import sys, numpy as np, pandas as pd
import engine as E
from engine import load_universe, backtest, sig_w1close, sig_w1_high, sig_ipo_high
ROOT = sys.argv[1]
stocks = load_universe(ROOT); by_sym = {s.sym: s for s in stocks}
src = open('stage_e.py').read()
exec(src[src.index('def portfolio'):src.index('CUR = dict')])
pd.set_option('display.width', 200)
cands = {'A0 current SL7': backtest(stocks, sig_w1close, dict(sl_pct=7.0, st_mult=2.0)),
         'A0 + SL10': backtest(stocks, sig_w1close, dict(sl_pct=10.0, st_mult=2.0)),
         'A5 + SL10': backtest(stocks, sig_w1_high, dict(sl_pct=10.0, st_mult=2.0)),
         'A4 + SL10': backtest(stocks, sig_ipo_high, dict(sl_pct=10.0, st_mult=2.0))}
rows = []
for k, t in cands.items():
    for frac, slots in [(0.10, 10), (0.15, 6), (0.20, 5)]:
        r, eq, yearly = portfolio(t, slots=slots, frac=frac)
        ex = np.delete(yearly.values, list(yearly.index.year).index(2024))
        rows.append({'variant': k, 'size': f'{int(frac*100)}% x {slots}', 'CAGR%': r['CAGR%'], 'maxDD%': r['maxDD%'],
                     'CAGR/|DD|': r['CAGR%'] / -r['maxDD%'], 'exposure_avg%': r['avg_open_pos'] * frac * 100,
                     'skipped': r['skipped'], 'ex2024 yearly%': (np.prod(1 + ex) ** (1 / len(ex)) - 1) * 100,
                     'neg_years': r['neg_years']})
print(pd.DataFrame(rows).set_index(['variant', 'size']).round(2).to_string())
