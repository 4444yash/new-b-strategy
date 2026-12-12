"""Main configuration report: NEW-B, vol-scaled 15% (5-30%) x 6, 5% liquidity cap, Rs 10 lakh."""
import os
import numpy as np, pandas as pd
from new_b_engine import load_universe, generate_trades, Market, simulate, summarize, vol_scaled, fixed_fraction, liquidity_capped, ROOT
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)

data = load_universe(); T = generate_trades(data); mkt = Market(data)
SIZING = liquidity_capped(vol_scaled(0.15, 0.30, 0.05), 0.05); SLOTS = 6
d, L = simulate(T, mkt, SIZING, SLOTS)
e = d.equity; s = summarize(d)
print(f'universe {len(data)} mainboard IPOs | signals {len(T)} | portfolio trades {len(L)}')
print({k: round(v, 2) for k, v in s.items()})

print('\n=== YEAR BY YEAR ===')
y = pd.DataFrame({'start_L': e.groupby(e.index.year).first() / 1e5, 'end_L': e.groupby(e.index.year).last() / 1e5})
ye = e.resample('A').last(); r = ye.pct_change(); r.iloc[0] = ye.iloc[0] / 1e6 - 1; r.index = r.index.year
y['return%'] = r * 100
y['max_DD_in_year%'] = e.groupby(e.index.year).apply(lambda x: (x / x.cummax() - 1).min() * 100)
y['DD_from_all_time_peak%'] = (e / e.cummax() - 1).groupby(e.index.year).min() * 100
y['avg_invested%'] = (d.invested / d.equity * 100).groupby(d.index.year).mean()
L['exit_y'] = pd.to_datetime(L.exit).dt.year
g = L.groupby('exit_y')
y = y.join(pd.DataFrame({'trades_closed': g.size(), 'win%': g.ret.apply(lambda x: (x > 0).mean() * 100),
                         'realised_pnl_L': g.pnl.sum() / 1e5}))
print(y.round(1).to_string())
print(f"\noverall max drawdown {s['maxDD']:.1f}%")
dd = e / e.cummax() - 1; eps, pk = [], None
for t_, v in dd.items():
    if v < 0 and pk is None: pk, tr, tv = t_, t_, v
    elif v < 0 and v < tv: tr, tv = t_, v
    elif v == 0 and pk is not None: eps.append((pk.date(), tr.date(), t_.date(), round(tv * 100, 1), (t_ - pk).days)); pk = None
if pk is not None: eps.append((pk.date(), tr.date(), 'open', round(tv * 100, 1), (e.index[-1] - pk).days))
print('worst 5 drawdowns (peak, trough, recovered, depth%, days):')
for x in sorted(eps, key=lambda x: x[3])[:5]: print('  ', x)

print('\n=== HOLD DURATION (trading days, trades in the portfolio) ===')
L['win'] = L.pnl > 0
print(f"median hold all {L.hold.median():.0f} | winners {L[L.win].hold.median():.0f} | losers {L[~L.win].hold.median():.0f} | "
      f"mean {L.hold.mean():.0f} | longest {L.hold.max()} ({L.loc[L.hold.idxmax(), 'symbol']})")
b = pd.cut(L.hold, [-1, 5, 10, 20, 40, 60, 120, 250, 2000], labels=['0-5', '6-10', '11-20', '21-40', '41-60', '61-120', '121-250', '250+'])
H = L.groupby(b).agg(trades=('pnl', 'size'), win_pct=('win', lambda x: x.mean() * 100), avg_ret=('ret', 'mean'),
                     median_ret=('ret', 'median'), pnl_L=('pnl', lambda x: x.sum() / 1e5))
H['share_of_total_pnl%'] = H.pnl_L / (L.pnl.sum() / 1e5) * 100
H['share_of_trades%'] = H.trades / len(L) * 100
print(H.round(1).to_string())
print('\nby exit reason:')
print(L.groupby('reason').agg(trades=('pnl', 'size'), median_hold=('hold', 'median'), avg_ret=('ret', 'mean'),
                              pnl_L=('pnl', lambda x: x.sum() / 1e5)).round(1).to_string())
print('\nlosers: how fast do they die?')
lo = L[~L.win]
print(f"  losers {len(lo)} | stopped (15% stop) {(lo.reason.str.startswith('stop')).sum()} | trail exits at a loss {(lo.reason == 'trail').sum()} | "
      f"within 10 days {(lo.hold <= 10).mean() * 100:.0f}% | within 20 days {(lo.hold <= 20).mean() * 100:.0f}% | avg loss {lo.ret.mean():.1f}%")
w = L[L.win]
print(f"winners {len(w)} | held >60 days {(w.hold > 60).mean() * 100:.0f}% | those make {w[w.hold > 60].pnl.sum() / L.pnl.sum() * 100:.0f}% of total profit | avg win {w.ret.mean():.1f}%")
print('\nsignal-to-entry and hold by listing year (median days):')
print(L.groupby(pd.to_datetime(L.list_date).dt.year).agg(n=('pnl', 'size'), days_listing_to_entry=('entry_idx', 'median'),
                                                          hold=('hold', 'median'), avg_ret=('ret', 'mean')).round(1).to_string())
print('\nposition size % of equity at entry: ', end='')
eqa = d.equity.shift(1).reindex(pd.to_datetime(L.entry)).values; sz = L.alloc.values / eqa * 100
print(f'median {np.nanmedian(sz):.1f} | p10 {np.nanpercentile(sz, 10):.1f} | p90 {np.nanpercentile(sz, 90):.1f} | max {np.nanmax(sz):.1f}')
d.to_csv(os.path.join(ROOT, 'results', 'new_b_volscaled_equity.csv'))
L.drop(columns=['win', 'exit_y']).to_csv(os.path.join(ROOT, 'results', 'new_b_volscaled_trades.csv'))
