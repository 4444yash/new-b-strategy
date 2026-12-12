import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import numpy as np, pandas as pd
from new_b_engine import load_universe, generate_trades, Market, simulate, summarize, fixed_fraction, liquidity_capped, COST_SIDE
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
data = load_universe(); T = generate_trades(data); mkt = Market(data)

print(f'=== 1. FEES: COST_SIDE = {COST_SIDE} per side ===')
d, L = simulate(T, mkt, fixed_fraction(0.25), 5)
t = L.sort_values('entry').iloc[0]
q = t.alloc * (1 - COST_SIDE) / t.entry_px
proceeds = q * t.exit_px * (1 - COST_SIDE)
print(f'{t.symbol}: invest Rs {t.alloc:,.0f} -> buy fee Rs {t.alloc * COST_SIDE:,.0f}, buys {q:,.2f} shares at {t.entry_px:.2f}; '
      f'sells at {t.exit_px:.2f} = Rs {q * t.exit_px:,.0f} gross, sell fee Rs {q * t.exit_px * COST_SIDE:,.0f}, receives Rs {proceeds:,.0f}')
print(f'   pnl by hand Rs {proceeds - t.alloc:,.0f} | pnl in ledger Rs {t.pnl:,.0f} | price move {(t.exit_px / t.entry_px - 1) * 100:.2f}% '
      f'-> net {(proceeds / t.alloc - 1) * 100:.2f}% (difference = fees ~0.5%)')
fees = (L.alloc * COST_SIDE).sum() + ((L.alloc + L.pnl) / (1 - COST_SIDE) * COST_SIDE).sum()
print(f'total fees paid over the backtest: Rs {fees / 1e5:.1f} lakh on {len(L)} round trips')

print('\n=== 2. CASH / SLOTS: fixed 25% x 5 ===')
print(f'min cash ever: Rs {d.cash.min():,.0f} (negative would mean borrowing) | max invested / equity: {(d.invested / d.equity).max() * 100:.1f}%')
L['eq_at_entry'] = d.equity.shift(1).reindex(pd.to_datetime(L.entry)).values
L['size_pct'] = L.alloc / L.eq_at_entry * 100
print('position size as % of equity at entry (25% unless cash ran short):')
print(pd.cut(L.size_pct, [0, 5, 10, 15, 20, 24.9, 30]).value_counts().sort_index().to_string())
print(f'days with 5 positions open: {(d.n_open == 5).sum()} of {len(d)}; with 4: {(d.n_open == 4).sum()}')
d4, L4 = simulate(T, mkt, fixed_fraction(0.25), 4)
for lab, dd in [('25% x 5 slots', d), ('25% x 4 slots', d4)]:
    s = summarize(dd); print(f'{lab}: CAGR {s["CAGR"]:.2f}  maxDD {s["maxDD"]:.2f}  final Rs {s["final_lakh"]:.1f} L')

print('\n=== 3. ACCOUNTING: final equity = start + sum of trade P&L ===')
print(f'final equity Rs {d.equity.iloc[-1]:,.0f} | 10,00,000 + sum(pnl) = Rs {1e6 + L.pnl.sum():,.0f}')

print('\n=== 4. TOP-10 RUPEE TRADES (fixed 25% x 4, liquidity cap 5%) - check these on a chart ===')
d, L = simulate(T, mkt, liquidity_capped(fixed_fraction(0.25), 0.05), 4)
top = L.nlargest(10, 'pnl')[['symbol', 'list_date', 'level', 'entry', 'entry_px', 'exit', 'exit_px', 'reason', 'ret', 'alloc', 'pnl']]
print(top.assign(alloc=top.alloc / 1e5, pnl=top.pnl / 1e5, list_date=top.list_date.dt.date, entry=top.entry.dt.date, exit=top.exit.dt.date).round(1).to_string(index=False))
top.to_csv('top10_check.csv', index=False)
