"""
Part 1: does BASE capture the big post-listing momentum moves?
Part 2: Rs 10,00,000 in BASE vs index funds (2018-01-22 .. 2026-11-05), pre-tax and approx. post-tax.
"""
import sys, os
import numpy as np, pandas as pd
from engine import backtest, sig_w1close, sig_listing_open
import ten
from ten import stocks, by_sym, make_trade
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
BENCH = sys.argv[2]
CAP = 1_000_000
COST_SIDE = 0.0025
START, END = pd.Timestamp('2018-01-22'), pd.Timestamp('2026-11-05')
CAL = pd.DatetimeIndex(sorted(set(pd.to_datetime(np.concatenate([s.dates for s in stocks])))))
CAL = CAL[(CAL >= START) & (CAL <= END)]

base = backtest(stocks, sig_w1close, dict(sl_pct=10.0, st_mult=2.0))
for t in (base,):
    t['entry_dt'] = pd.to_datetime(t.entry_date); t['exit_dt'] = pd.to_datetime(t.exit_date)

# ======================================================================= PART 1: capture of big moves
w = pd.read_csv('../out_L0/ipo_windows_all.csv')
w = w[w.kind == 'IPO']
mv = w.pivot_table(index='symbol', columns='window', values='mfe')            # max run-up from listing open
mv.columns = [f'runup_{c}d' for c in mv.columns]
bt = base.set_index('symbol')
print("=== PART 1: DOES THE STRATEGY CATCH THE BIG POST-LISTING MOVES? ===")
rows = []
for win, lab in [(63, '3 months'), (126, '6 months')]:
    col = f'runup_{win}d'
    for thr in [30, 50, 100]:
        movers = mv[mv[col] >= thr].index
        traded = [s for s in movers if s in bt.index]
        tr = bt.loc[traded]
        # how much of the move had already happened before our entry (entry price vs listing open)
        pre = np.array([(tr.loc[s, 'entry_px'] / by_sym[s].o[0] - 1) * 100 for s in traded])
        stopped = tr[tr.reason.str.startswith('stop')]
        rows.append({'window': lab, 'run-up >=': f'{thr}%', 'IPOs with such a move': len(movers),
                     'traded': len(traded), 'traded %': len(traded) / len(movers) * 100,
                     'median max run-up %': mv.loc[movers, col].median(),
                     'median already-moved before entry %': np.median(pre),
                     'median trade return %': tr.ret.median(), 'mean trade return %': tr.ret.mean(),
                     'trade win %': (tr.ret > 0).mean() * 100,
                     'stopped out %': len(stopped) / len(tr) * 100,
                     'median capture (trade gain / max run-up)': (tr.gross / mv.loc[traded, col]).median() * 100})
print(pd.DataFrame(rows).set_index(['window', 'run-up >=']).round(1).to_string())
big = mv[mv['runup_126d'] >= 50].index
share = bt.loc[[s for s in big if s in bt.index]].ret.sum() / bt.ret.sum() * 100
print(f"\nshare of the strategy's total net profit coming from IPOs that ran >=50% within 6 months: {share:.0f}%")
nonmov = bt.loc[[s for s in bt.index if s in mv.index and mv.loc[s, 'runup_126d'] < 30]]
print(f"IPOs that never ran 30% in 6 months: strategy traded {len(nonmov)}, mean {nonmov.ret.mean():.2f}%, "
      f"worst {nonmov.ret.min():.1f}% (the stop keeps these small)")

# ======================================================================= PART 2: portfolios
def run_book(T, slots, frac, drop=None, seed=0):
    """Daily MTM equity + realized P&L by calendar year (for tax)."""
    T = T.reset_index(drop=True)
    if drop:
        T = T[np.random.default_rng(seed).random(len(T)) >= drop].reset_index(drop=True)
    ent, ex = {}, {}
    for tid in range(len(T)):
        ent.setdefault(T.at[tid, 'entry_dt'], []).append(tid); ex.setdefault(T.at[tid, 'exit_dt'], []).append(tid)
    cash, pos, eqs, equity, realized = CAP, {}, [], CAP, {}
    for d in CAL:
        for tid in ex.get(d, []):
            if tid in pos:
                u, s, alloc = pos.pop(tid); proceeds = u * T.at[tid, 'exit_px'] * (1 - COST_SIDE)
                cash += proceeds; realized[d.year] = realized.get(d.year, 0) + proceeds - alloc
        for tid in sorted(ent.get(d, []), key=lambda x: T.at[x, 'symbol']):
            if len(pos) >= slots: continue
            alloc = min(equity * frac, cash)
            if alloc <= 0: continue
            cash -= alloc; pos[tid] = (alloc * (1 - COST_SIDE) / T.at[tid, 'entry_px'], T.at[tid, 'symbol'], alloc)
            if T.at[tid, 'exit_idx'] == T.at[tid, 'entry_idx']:
                u, s, alloc = pos.pop(tid); proceeds = u * T.at[tid, 'exit_px'] * (1 - COST_SIDE)
                cash += proceeds; realized[d.year] = realized.get(d.year, 0) + proceeds - alloc
        m = sum(u * by_sym[s].c[np.searchsorted(by_sym[s].dates, np.datetime64(d), side='right') - 1] for u, s, _ in pos.values())
        equity = cash + m; eqs.append(equity)
    return pd.Series(eqs, index=CAL), realized


def post_tax_strategy(eq, realized):
    """Approx.: each year-end pay short-term capital-gains tax on net positive realized gains
    (15% up to 2023, 20% from 2024 - STCG rate rose in July 2024); tax leaves the portfolio, reducing compounding."""
    yr_end = eq.resample('A').last(); yr_end.index = yr_end.index.year
    growth = eq.copy(); scale = 1.0; out = []
    prev = CAP
    tax_paid = 0.0
    adj = eq.copy()
    cum_factor = 1.0
    for y in sorted(set(eq.index.year)):
        seg = eq[eq.index.year == y]
        start_val = eq[eq.index < seg.index[0]].iloc[-1] if (eq.index < seg.index[0]).any() else CAP
        adj.loc[seg.index] = seg * cum_factor
        gain = realized.get(y, 0.0)
        rate = 0.15 if y <= 2023 else 0.20
        tax = max(gain, 0) * rate * cum_factor
        if y < eq.index[-1].year or True:
            end_val = seg.iloc[-1] * cum_factor
            cum_factor *= (end_val - tax) / end_val
            tax_paid += tax
    return adj, tax_paid


def index_curve(name):
    b = pd.read_csv(os.path.join(BENCH, f'{name}.csv'))
    b['date'] = pd.to_datetime(b.iloc[:, 0]).dt.tz_localize(None).dt.normalize()
    s = b.set_index('date')['close'].reindex(CAL, method='ffill')
    return CAP * s / s.iloc[0]


def stats_of(eq):
    r = eq.pct_change().dropna()
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    cagr = ((eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1) * 100
    dd = (eq / eq.cummax() - 1).min() * 100
    vol = r.std() * np.sqrt(252) * 100
    y = eq.resample('A').last(); yr = y.pct_change(); yr.iloc[0] = y.iloc[0] / eq.iloc[0] - 1; yr.index = yr.index.year
    p1 = eq.loc[:'2023-12-31']; p2 = eq.loc['2024-01-01':]
    c1 = ((p1.iloc[-1] / p1.iloc[0]) ** (365.25 / (p1.index[-1] - p1.index[0]).days) - 1) * 100
    c2 = ((p2.iloc[-1] / p2.iloc[0]) ** (365.25 / (p2.index[-1] - p2.index[0]).days) - 1) * 100
    return {'final Rs lakh': eq.iloc[-1] / 1e5, 'CAGR%': cagr, 'maxDD%': dd, 'vol%': vol,
            'Sharpe(rf 6%)': (r.mean() * 252 * 100 - 6) / vol, 'worst_year%': yr.min() * 100, 'neg_years': int((yr < 0).sum()),
            'CAGR 2018-23%': c1, 'CAGR 2024-26%': c2}, yr * 100


books, years = {}, {}
eq10, rl10 = run_book(base, 10, 0.10)
eq15, rl15 = run_book(base, 6, 0.15)
books['STRATEGY 10%x10 (all signals)'] = eq10
books['STRATEGY 15%x6 (all signals)'] = eq15
# realistic: median of 25 runs that miss 20% of signals
runs = [run_book(base, 10, 0.10, drop=0.2, seed=900 + k)[0] for k in range(25)]
finals = [r.iloc[-1] for r in runs]; med = runs[int(np.argsort(finals)[len(finals) // 2])]
books['STRATEGY 10%x10, miss 20% (median run)'] = med
naive = pd.DataFrame(sum([[make_trade(s, -1, 0, s.c[min(63, len(s.c) - 1)], min(63, len(s.c) - 1), 'time', s.o[0])] for s in stocks], []))
naive['entry_dt'] = pd.to_datetime(naive.entry_date); naive['exit_dt'] = pd.to_datetime(naive.exit_date)
books['NAIVE: buy every IPO at listing, hold 3m (10%x10)'] = run_book(naive, 10, 0.10)[0]
for n, lab in [('nifty50', 'INDEX Nifty 50'), ('nifty500', 'INDEX Nifty 500'), ('midcap50', 'INDEX Nifty Midcap 50'),
               ('smallcap250', 'INDEX Nifty Smallcap 250')]:
    books[lab] = index_curve(n)

rows = {}
for k, eq in books.items():
    st, yr = stats_of(eq); rows[k] = st; years[k] = yr.round(1)
print(f"\n=== PART 2: Rs 10,00,000 from {CAL[0].date()} to {CAL[-1].date()} (PRE-TAX; strategy after 0.5% round-trip costs; "
      f"indices = price index, no dividends, no fund fees) ===")
print(pd.DataFrame(rows).T.round(2).to_string()); print()
print("=== CALENDAR-YEAR RETURNS % (2018 from 22 Jan, 2026 to 5 Nov) ===")
print(pd.DataFrame(years).T.to_string()); print()

# ---- approx post-tax
print("=== APPROX. POST-TAX final value (Rs lakh) ===")
adj10, tax10 = post_tax_strategy(eq10, rl10)
adj15, tax15 = post_tax_strategy(eq15, rl15)
out = {'STRATEGY 10%x10': (adj10.iloc[-1], tax10), 'STRATEGY 15%x6': (adj15.iloc[-1], tax15)}
for k in ['INDEX Nifty 50', 'INDEX Nifty 500', 'INDEX Nifty Midcap 50', 'INDEX Nifty Smallcap 250']:
    fv = books[k].iloc[-1]; gain = fv - CAP
    tax = max(gain - 125_000, 0) * 0.125           # sell once at the end: LTCG 12.5% above Rs 1.25 lakh exemption
    out[k] = (fv - tax, tax)
yrs = (CAL[-1] - CAL[0]).days / 365.25
print(pd.DataFrame({k: {'post-tax final Rs lakh': v[0] / 1e5, 'tax paid Rs lakh': v[1] / 1e5,
                        'post-tax CAGR%': ((v[0] / CAP) ** (1 / yrs) - 1) * 100} for k, v in out.items()}).T.round(2).to_string())
print("Strategy: STCG 15% (to 2023) / 20% (2024+) on each year's net realized gains, paid yearly out of the portfolio. "
      "Indices: LTCG 12.5% on gains above Rs 1.25 lakh, paid once at the end. Ignores surcharge/cess, loss carry-forward details, "
      "dividends and fund expense ratios (~0.1-0.3%/yr).")
