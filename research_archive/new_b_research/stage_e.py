"""Stage E: parameter-plateau check + mark-to-market portfolio simulation + cost stress."""
import sys, os
import numpy as np, pandas as pd
import engine as E
from engine import load_universe, backtest, backtest_pyramid, sig_w1close, sig_w1_high, sig_ipo_high, sig_listing_open
sys.argv += []
ROOT, BENCH = sys.argv[1], sys.argv[2]
SPLIT = pd.Timestamp('2024-01-01')
stocks = load_universe(ROOT)
by_sym = {s.sym: s for s in stocks}
pd.set_option('display.width', 250)


def pf(r):
    return r[r > 0].sum() / -r[r <= 0].sum()


def pf_x10(r):
    rest = r.sort_values(ascending=False).iloc[10:]
    return pf(rest)


# ---------------------------------------------------------------- 1. plateau: window x stop for A5
print("=== PLATEAU CHECK: entry A5 (close > week-1 high) | rows = entry window (bars from listing), cols = hard stop % ===")
for metric in ['mean', 'PF', 'PF_x10', 'IS_PF', 'OOS_PF']:
    tab = {}
    for win in [20, 30, 40, 60, 90]:
        row = {}
        for sl in [5, 7, 8, 10, 12, 15]:
            t = backtest(stocks, lambda s: sig_w1_high(s, max_day=win), dict(sl_pct=sl, st_mult=2.0))
            t['list_date'] = pd.to_datetime(t.list_date)
            r = t.ret
            row[f'SL{sl}'] = {'mean': r.mean(), 'PF': pf(r), 'PF_x10': pf_x10(r),
                              'IS_PF': pf(t[t.list_date < SPLIT].ret), 'OOS_PF': pf(t[t.list_date >= SPLIT].ret)}[metric]
        tab[f'<= {win} bars'] = row
    print(f"-- {metric}"); print(pd.DataFrame(tab).T.round(2).to_string()); print()

# same plateau for the CURRENT entry, stop only
print("=== PLATEAU CHECK: current entry A0, hard stop % ===")
rows = {}
for sl in [5, 7, 8, 10, 12, 15]:
    t = backtest(stocks, sig_w1close, dict(sl_pct=sl, st_mult=2.0)); t['list_date'] = pd.to_datetime(t.list_date)
    rows[f'SL{sl}'] = {'n': len(t), 'mean': t.ret.mean(), 'PF': pf(t.ret), 'PF_x10': pf_x10(t.ret),
                       'IS_PF': pf(t[t.list_date < SPLIT].ret), 'OOS_PF': pf(t[t.list_date >= SPLIT].ret)}
print(pd.DataFrame(rows).T.round(2).to_string()); print()


# ---------------------------------------------------------------- 2. MTM portfolio simulation
def portfolio(trades, slots=10, frac=0.10, cost_side=0.0025, start='2018-01-01', end='2026-11-05', cap=1_000_000):
    """Daily mark-to-market. New position = frac * current equity (if a slot and cash are free).
    Pyramids: reserve the full slot at first entry, invest first_frac, invest the rest at add_idx."""
    ev_entry, ev_exit, ev_add = {}, {}, {}
    for tid, t in trades.reset_index(drop=True).iterrows():
        s = by_sym[t.symbol]
        ev_entry.setdefault(pd.Timestamp(s.dates[t.entry_idx]), []).append(tid)
        ev_exit.setdefault(pd.Timestamp(s.dates[t.exit_idx]), []).append(tid)
        if 'add_idx' in t and pd.notna(t.get('add_idx')):
            ev_add.setdefault(pd.Timestamp(s.dates[int(t.add_idx)]), []).append(tid)
    T = trades.reset_index(drop=True)
    cal = pd.DatetimeIndex(sorted(set(pd.to_datetime(np.concatenate([s.dates for s in stocks])))))
    cal = cal[(cal >= start) & (cal <= end)]
    cash, pos, eq_hist, skipped, taken = cap, {}, [], 0, 0
    equity = cap
    for d in cal:
        # exits at exit price (stops / closes)
        for tid in ev_exit.get(d, []):
            if tid in pos:
                p = pos.pop(tid); t = T.loc[tid]
                cash += p['units'] * t.exit_px * (1 - cost_side) + p['reserved']
        # adds (pyramid) at add price = open
        for tid in ev_add.get(d, []):
            if tid in pos and pos[tid]['reserved'] > 0:
                p = pos[tid]; px = T.loc[tid].add_px
                p['units'] += p['reserved'] * (1 - cost_side) / px; p['reserved'] = 0.0
        # entries
        for tid in sorted(ev_entry.get(d, []), key=lambda x: T.loc[x].symbol):
            t = T.loc[tid]
            if tid in ev_exit.get(d, []) and False:
                pass
            if len(pos) >= slots:
                skipped += 1; continue
            alloc = min(equity * frac, cash)
            if alloc <= 0:
                skipped += 1; continue
            ff = t.get('first_frac', 1.0) if pd.notna(t.get('first_frac', np.nan)) else 1.0
            inv = alloc * ff
            cash -= alloc
            pos[tid] = {'units': inv * (1 - cost_side) / t.entry_px, 'reserved': alloc - inv, 'sym': t.symbol}
            taken += 1
            # same-day exit (stopped on entry day)
            if d in [pd.Timestamp(by_sym[t.symbol].dates[t.exit_idx])] and t.exit_idx == t.entry_idx:
                p = pos.pop(tid); cash += p['units'] * t.exit_px * (1 - cost_side) + p['reserved']
        # mark to market at close
        mv = 0.0
        for tid, p in pos.items():
            s = by_sym[p['sym']]
            j = np.searchsorted(s.dates, np.datetime64(d), side='right') - 1
            mv += p['units'] * s.c[j] + p['reserved']
        equity = cash + mv
        eq_hist.append((d, equity, len(pos)))
    eq = pd.DataFrame(eq_hist, columns=['date', 'equity', 'npos']).set_index('date')
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    dd = (eq.equity / eq.equity.cummax() - 1).min() * 100
    yearly = eq.equity.resample('A').last().pct_change()
    yearly.iloc[0] = eq.equity.resample('A').last().iloc[0] / cap - 1
    return {'final_x': eq.equity.iloc[-1] / cap, 'CAGR%': ((eq.equity.iloc[-1] / cap) ** (1 / yrs) - 1) * 100,
            'maxDD%': dd, 'taken': taken, 'skipped': skipped, 'avg_open_pos': eq.npos.mean(),
            'worst_year%': yearly.min() * 100, 'neg_years': int((yearly < 0).sum())}, eq, yearly


CUR = dict(sl_pct=7.0, st_mult=2.0)
SL10 = dict(sl_pct=10.0, st_mult=2.0)
TS = dict(sl_pct=7.0, st_mult=2.0, time_stop=(10, 0))
cands = {
    'A0 current (W1-close BO, SL7, ST2)': lambda: backtest(stocks, sig_w1close, CUR),
    'A0 current + SL10': lambda: backtest(stocks, sig_w1close, SL10),
    'A5 week-1-high BO <=40 + SL7': lambda: backtest(stocks, sig_w1_high, CUR),
    'A5 week-1-high BO <=40 + SL10': lambda: backtest(stocks, sig_w1_high, SL10),
    'A4 IPO-high BO <=40 + SL10': lambda: backtest(stocks, sig_ipo_high, SL10),
    'A2 listing open + SL7 + time stop': lambda: backtest(stocks, sig_listing_open, TS),
    'P  half@listing, add@IPO-high BO, SL7+TS': lambda: backtest_pyramid(stocks, sig_ipo_high, TS),
}
for cost in [0.5, 1.0]:
    E.COST_RT = cost
    rows, yrs_tab = {}, {}
    for k, f in cands.items():
        t = f()
        res, eq, yearly = portfolio(t, cost_side=cost / 200)
        rows[k] = {'trades': len(t), 'mean%': t.ret.mean(), 'PF': pf(t.ret), **res}
        yrs_tab[k] = (yearly * 100).round(1)
    print(f"=== PORTFOLIO (Rs 10L, 10 slots x 10% of MTM equity, daily mark-to-market) | cost {cost}% round trip ===")
    print(pd.DataFrame(rows).T.round(2).to_string()); print()
    if cost == 0.5:
        yt = pd.DataFrame(yrs_tab); yt.index = yt.index.year
        print("-- calendar-year returns % (0.5% cost)"); print(yt.to_string()); print()

# ---------------------------------------------------------------- 3. per-cohort mean, current vs best
E.COST_RT = 0.5
a = backtest(stocks, sig_w1close, CUR).groupby('cohort').ret.agg(['count', 'mean'])
b = backtest(stocks, sig_w1_high, SL10).groupby('cohort').ret.agg(['count', 'mean'])
print("=== PER-COHORT mean trade % : current vs A5 + SL10 ===")
print(a.join(b, lsuffix='_current', rsuffix='_A5SL10').round(2).to_string())
