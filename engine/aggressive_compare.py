"""Aggressive sizing: fixed 20-33% vs vol-scaled at the same aggressiveness. Year by year plus risk detail."""
import numpy as np, pandas as pd
from new_b_engine import load_universe, generate_trades, Market, simulate, summarize, fixed_fraction, vol_scaled, liquidity_capped
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
data = load_universe(); T = generate_trades(data); mkt = Market(data)

S = {'fixed 10% x10': (fixed_fraction(0.10), 10),
     'fixed 15% x6': (fixed_fraction(0.15), 6),
     'fixed 20% x5': (fixed_fraction(0.20), 5),
     'fixed 25% x4': (fixed_fraction(0.25), 4),
     'fixed 33% x3': (fixed_fraction(0.33), 3),
     'vol 15% (5-30%) x6': (vol_scaled(0.15, 0.30, 0.05), 6),
     'vol 20% (7-40%) x5': (vol_scaled(0.20, 0.40, 0.07), 5),
     'vol 25% (8-50%) x4': (vol_scaled(0.25, 0.50, 0.08), 4),
     'vol 33% (10-60%) x3': (vol_scaled(0.33, 0.60, 0.10), 3)}

yrs, risk, ddy = {}, {}, {}
for k, (fn, n) in S.items():
    fn = liquidity_capped(fn, 0.05)
    d, L = simulate(T, mkt, fn, n); s = summarize(d); e = d.equity
    y = e.resample('A').last(); r = y.pct_change(); r.iloc[0] = y.iloc[0] / 1e6 - 1; r.index = r.index.year
    yrs[k] = (r * 100).round(1)
    ddy[k] = e.groupby(e.index.year).apply(lambda x: (x / x.cummax() - 1).min() * 100).round(1)
    dr = e.pct_change().dropna()
    # equity at entry for each trade: loss as % of the portfolio
    eq_at = e.reindex(pd.to_datetime(L.entry)).values
    hit = L.pnl.values / np.where(np.isnan(eq_at), np.nan, eq_at) * 100
    uw = (e < e.cummax()); runs = uw.groupby((~uw).cumsum()).sum()
    # 50 runs missing 20% of signals
    M = pd.DataFrame([summarize(simulate(T[np.random.default_rng(3000 + i).random(len(T)) >= 0.2].reset_index(drop=True),
                                         mkt, fn, n)[0]) for i in range(50)])
    # block bootstrap of daily returns, 21-day blocks, 2000 paths of the same length: distribution of max drawdown
    rng = np.random.default_rng(1); a = dr.values; B = 21; nb = len(a) // B
    dds = []
    for _ in range(2000):
        idx = np.concatenate([np.arange(st, st + B) for st in rng.integers(0, len(a) - B, nb)])
        p = np.cumprod(1 + a[idx]); dds.append((p / np.maximum.accumulate(p) - 1).min() * 100)
    dds = np.array(dds)
    risk[k] = {'CAGR': s['CAGR'], 'final_Rs_lakh': s['final_lakh'], 'maxDD': s['maxDD'], 'worst_day%': dr.min() * 100,
               'worst_month%': e.resample('M').last().pct_change().min() * 100,
               'worst_trade_%_of_portfolio': np.nanmin(hit), 'trades_taken': len(L), 'signals_skipped': len(T) - len(L),
               'longest_underwater_days': int(runs.max()),
               'miss20_CAGR_p10': M.CAGR.quantile(.1), 'miss20_CAGR_med': M.CAGR.median(), 'miss20_DD_worst': M.maxDD.min(),
               'boot_DD_median': np.median(dds), 'boot_DD_p95(1-in-20)': np.quantile(dds, .05),
               'boot_P(DD<-30%)': (dds < -30).mean() * 100, 'boot_P(DD<-40%)': (dds < -40).mean() * 100}

print('=== CALENDAR-YEAR RETURN % (5% liquidity cap on all) ===')
print(pd.DataFrame(yrs).T.to_string())
print('\n=== WORST DRAWDOWN INSIDE EACH YEAR % ===')
print(pd.DataFrame(ddy).T.to_string())
print('\n=== RISK DETAIL ===')
print(pd.DataFrame(risk).T.round(1).to_string())

# where does the extra return of big fixed sizes come from? share of P&L from the 5 best trades
print('\n=== CONCENTRATION: share of total rupee P&L from best 5 / 10 trades ===')
for k, (fn, n) in S.items():
    d, L = simulate(T, mkt, liquidity_capped(fn, 0.05), n); p = L.pnl.sort_values(ascending=False)
    print(f'{k:22s} best5 {p.head(5).sum() / p.sum() * 100:5.1f}%  best10 {p.head(10).sum() / p.sum() * 100:5.1f}%   '
          f'best trade {L.loc[p.index[0], "symbol"]} Rs {p.iloc[0] / 1e5:.1f} L')
