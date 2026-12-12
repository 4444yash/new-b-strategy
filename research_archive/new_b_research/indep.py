"""
INDEPENDENT re-implementation of NEW-B (no import of engine / ten / grid):
  entry : buy-stop at max(high of listing day, day 2, day 3); from day 4 fill at max(open, level) when high > level
  stop  : 15% below fill, intraday (gap below -> open), checked from the fill bar
  trail : exit at the close when close < 85% of the highest close since entry (from the bar after entry)
Portfolio: 10% of previous-day MTM equity per trade, max 10 open, first come first served (ties alphabetical),
0.25% cost per side. Then data/liquidity/execution checks and a full portfolio analysis.
"""
import os, sys
import numpy as np, pandas as pd
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30); pd.set_option('display.max_rows', 200)
ROOT, BENCH = sys.argv[1], sys.argv[2]
SPLIT = pd.Timestamp('2024-01-01')
CAP, SIDE = 1_000_000, 0.0025

# ---------------------------------------------------------------- load (own loader)
man = pd.read_csv(os.path.join(ROOT, 'data/manifests/master_symbol_universe.csv'))
man = man[man.has_daily_data & (man.cohort != 'Unknown') & (pd.to_datetime(man.first_date) >= '2017-06-01')]
D = {}
for _, m in man.iterrows():
    d = pd.read_csv(os.path.join(ROOT, m.daily_file))
    d['date'] = pd.to_datetime(d['date']).dt.normalize()
    d = d.dropna(subset=['open', 'high', 'low', 'close']).reset_index(drop=True)
    c = d.close.values
    if len(c) >= 3:   # one-bar spike-and-revert prints
        a, b = c[1:-1] / c[:-2], c[2:] / c[1:-1]
        d = d.drop(index=np.where(((a > 1.4) & (b < 0.72)) | ((a < 0.72) & (b > 1.4)))[0] + 1).reset_index(drop=True)
    if len(d) >= 10:
        D[m.symbol] = d


if os.environ.get('MB'):
    _sme = set(pd.read_csv('sme_flag.csv').query('lot_traded').symbol)
    D = {k: v for k, v in D.items() if k not in _sme}


def trade(sym, d, trail=0.15, sl=0.15, exit_next_open=False):
    o, h, l, c = (d[x].values for x in ['open', 'high', 'low', 'close'])
    lvl = h[:3].max()
    j = next((k for k in range(3, len(c)) if h[k] > lvl), None)
    if j is None: return None
    px = max(o[j], lvl); stop = px * (1 - sl); best = px
    for k in range(j, len(c)):
        if k > j and o[k] <= stop: xi, xp, why = k, o[k], 'gap-stop'; break
        if l[k] <= stop: xi, xp, why = k, stop, 'stop'; break
        best = max(best, c[k])
        if k > j and c[k] < (1 - trail) * best:
            if exit_next_open and k + 1 < len(c): xi, xp, why = k + 1, o[k + 1], 'trail'
            else: xi, xp, why = k, c[k], 'trail'
            break
    else:
        xi, xp, why = len(c) - 1, c[-1], 'open'
    return dict(symbol=sym, list_date=d.date[0], ei=j, entry=d.date[j], px=px, xi=xi, exit=d.date[xi], xp=xp, why=why,
                hold=xi - j, ret=(xp / px - 1) * 100 - 0.5, pre=(px / o[0] - 1) * 100,
                tv_entry=d.volume[j] * c[j], tv_med20=float((d.volume * d.close).iloc[max(0, j - 19):j + 1].median()))


def make(**kw):
    T = pd.DataFrame([t for s, d in D.items() if (t := trade(s, d, **kw))])
    T['IS'] = T.list_date < SPLIT
    return T


T = make()
CAL = pd.DatetimeIndex(sorted(set(np.concatenate([d.date.values for d in D.values()]))))
CAL = CAL[(CAL >= '2018-01-22') & (CAL <= '2026-11-05')]
CLOSE = {s: d.set_index('date').close for s, d in D.items()}


def sim(T, slots=10, frac=0.10, cap_abs=None, adv_cap=None):
    """returns daily frame (equity, cash, n_pos, invested) and per-trade ledger."""
    T = T.sort_values(['entry', 'symbol']).reset_index(drop=True)
    by_entry = T.groupby('entry').groups; by_exit = T.groupby('exit').groups
    cash, held, rows, led = float(CAP), {}, [], []
    eq_prev = float(CAP)
    for day in CAL:
        for i in by_exit.get(day, []):
            if i in held:
                q, cost = held.pop(i); v = q * T.at[i, 'xp'] * (1 - SIDE); cash += v
                led.append((i, cost, v - cost))
        for i in sorted(by_entry.get(day, []), key=lambda x: T.at[x, 'symbol']):
            if len(held) >= slots: continue
            amt = min(eq_prev * frac, cash)
            if cap_abs: amt = min(amt, cap_abs)
            if adv_cap: amt = min(amt, adv_cap * T.at[i, 'tv_med20'])
            if amt <= 0: continue
            cash -= amt; held[i] = (amt * (1 - SIDE) / T.at[i, 'px'], amt)
            if T.at[i, 'xi'] == T.at[i, 'ei']:
                q, cost = held.pop(i); v = q * T.at[i, 'xp'] * (1 - SIDE); cash += v; led.append((i, cost, v - cost))
        mv = 0.0
        for i, (q, _) in held.items():
            s = CLOSE[T.at[i, 'symbol']]; mv += q * s.iloc[s.index.searchsorted(day, side='right') - 1]
        eq_prev = cash + mv
        rows.append((day, eq_prev, cash, len(held), mv))
    E = pd.DataFrame(rows, columns=['date', 'equity', 'cash', 'npos', 'invested']).set_index('date')
    for i, (q, cost) in held.items():   # still open at the end: mark at last close
        s = CLOSE[T.at[i, 'symbol']]; led.append((i, cost, q * s.iloc[s.index.searchsorted(CAL[-1], side='right') - 1] - cost))
    L = pd.DataFrame(led, columns=['i', 'alloc', 'pnl']).set_index('i').join(T)
    L['open_at_end'] = L.index.isin(list(held.keys()))
    return E, L


def summ(E):
    e = E.equity; r = e.pct_change().dropna(); yrs = (e.index[-1] - e.index[0]).days / 365.25
    seg = lambda x: ((x.iloc[-1] / x.iloc[0]) ** (365.25 / (x.index[-1] - x.index[0]).days) - 1) * 100
    return dict(final_L=e.iloc[-1] / 1e5, CAGR=((e.iloc[-1] / CAP) ** (1 / yrs) - 1) * 100, maxDD=(e / e.cummax() - 1).min() * 100,
                CAGR_18_23=seg(e[:'2023-12-31']), CAGR_24_26=seg(e['2023-12-29':]))


# ================================================================ 1. reproduce
print('=== 1. INDEPENDENT RE-IMPLEMENTATION vs earlier grid engine ===')
G = pd.read_pickle('grid_trades.pkl') if False else None
E, L = sim(T)
s = summ(E)
print(f'trades generated {len(T)}  (earlier engine: 361)   sum of net trade returns {T.ret.sum():.1f}%')
print({k: round(v, 2) for k, v in s.items()})

# ================================================================ 2. data integrity
print('\n=== 2. DATA INTEGRITY inside traded windows ===')
sus = []
for _, t in T.iterrows():
    d = D[t.symbol]; c = d.close.values; o = d.open.values
    for k in range(t.ei + 1, t.xi + 1):
        g = o[k] / c[k - 1] - 1; r = c[k] / c[k - 1] - 1
        if abs(g) > 0.25 or abs(r) > 0.30:
            sus.append((t.symbol, d.date[k].date(), round(g * 100, 1), round(r * 100, 1)))
    gaps = np.diff(d.date.values[t.ei:t.xi + 1]).astype('timedelta64[D]').astype(int)
    if len(gaps) and gaps.max() > 10: sus.append((t.symbol, 'calendar gap days', int(gaps.max()), ''))
print(f'bars with |open gap|>25% or |close change|>30% (possible split/bonus/bad print): {len(sus)}')
for x in sus: print('   ', x)
print('\nTop 12 trades (check by eye that these are real runs):')
print(T.nlargest(12, 'ret')[['symbol', 'list_date', 'entry', 'px', 'exit', 'xp', 'hold', 'ret', 'why']].round(1).to_string(index=False))

# ================================================================ 3. execution realism
print('\n=== 3. EXECUTION REALISM (10%x10) ===')
L['size_vs_tv'] = L.alloc / L.tv_med20 * 100
print(f"position size as % of median daily traded value (20d): median {L.size_vs_tv.median():.2f}%  p90 {L.size_vs_tv.quantile(.9):.2f}%  max {L.size_vs_tv.max():.2f}%")
print(f"largest single position: Rs {L.alloc.max() / 1e5:.1f} lakh")
var = {'as tested': summ(E),
       'exit at NEXT OPEN after the trail close': summ(sim(make(exit_next_open=True))[0]),
       'size capped at 2% of 20d median traded value': summ(sim(T, adv_cap=0.02)[0]),
       'size capped at Rs 25 lakh per trade': summ(sim(T, cap_abs=2_500_000)[0]),
       'all costs doubled (1% round trip)': summ(sim(T.assign(ret=T.ret - 0.5, xp=T.xp * 0.995))[0]),
       'trail 15% but stop 12%': summ(sim(make(sl=0.12))[0]),
       'trail 20%': summ(sim(make(trail=0.20))[0])}
print(pd.DataFrame(var).T.round(2).to_string())

# ================================================================ 4. portfolio analysis
print('\n=== 4. PORTFOLIO ANALYSIS: Rs 10 lakh, 10% per trade, max 10 positions ===')
e = E.equity; r = e.pct_change().dropna()
print(f"final Rs {e.iloc[-1] / 1e5:.1f} lakh | CAGR {s['CAGR']:.1f}% | vol {r.std() * np.sqrt(252) * 100:.1f}% | "
      f"Sharpe(6%) {(r.mean() * 252 - 0.06) / (r.std() * np.sqrt(252)):.2f} | Sortino {(r.mean() * 252 - 0.06) / (r[r < 0].std() * np.sqrt(252)):.2f} | "
      f"Calmar {s['CAGR'] / -s['maxDD']:.2f}")
inv = E.invested / E.equity * 100
print(f"invested: avg {inv.mean():.0f}% of equity | days fully idle (0 positions) {(E.npos == 0).mean() * 100:.0f}% | "
      f"avg open positions {E.npos.mean():.1f} | days at 10/10 {(E.npos == 10).mean() * 100:.0f}%")
print(f"signals {len(T)} | taken {len(L)} | skipped because full {len(T) - len(L)}")

y = e.resample('A').last(); yr = y.pct_change(); yr.iloc[0] = y.iloc[0] / CAP - 1; yr.index = yr.index.year
ddy = e.groupby(e.index.year).apply(lambda x: (x / x.cummax() - 1).min() * 100)
L['exit_year'] = pd.to_datetime(L.exit).dt.year
py = L.groupby('exit_year').agg(trades=('pnl', 'size'), win_pct=('pnl', lambda x: (x > 0).mean() * 100),
                               pnl_L=('pnl', lambda x: x.sum() / 1e5), best_trade_L=('pnl', lambda x: x.max() / 1e5))
YT = pd.DataFrame({'return%': yr * 100, 'intra-year maxDD%': ddy, 'avg invested%': inv.groupby(inv.index.year).mean(),
                   'start_L': e.groupby(e.index.year).first() / 1e5, 'end_L': e.groupby(e.index.year).last() / 1e5}).join(py)
print('\nYear by year:'); print(YT.round(1).to_string())

m = e.resample('M').last(); mr = m.pct_change(); mr.iloc[0] = m.iloc[0] / CAP - 1
print(f"\nmonths: {len(mr)} | positive {(mr > 0).mean() * 100:.0f}% | best {mr.max() * 100:.1f}% | worst {mr.min() * 100:.1f}% | "
      f"median {mr.median() * 100:.1f}%")
roll = e.pct_change(252).dropna() * 100
print(f"rolling 12-month return: min {roll.min():.1f}% | p10 {roll.quantile(.1):.1f}% | median {roll.median():.1f}% | max {roll.max():.1f}% | "
      f"share of 12m windows < 0: {(roll < 0).mean() * 100:.1f}%")

# drawdown episodes
dd = e / e.cummax() - 1; eps = []; peak = None
for d_, v in dd.items():
    if v < 0 and peak is None: peak = d_; trough, tv = d_, v
    elif v < 0:
        if v < tv: trough, tv = d_, v
    elif peak is not None:
        eps.append((peak.date(), trough.date(), d_.date(), tv * 100, (d_ - peak).days)); peak = None
if peak is not None: eps.append((peak.date(), trough.date(), 'not yet', tv * 100, (e.index[-1] - peak).days))
EP = pd.DataFrame(eps, columns=['peak', 'trough', 'recovered', 'depth%', 'days']).sort_values('depth%').head(6)
print('\nworst drawdowns:'); print(EP.round(1).to_string(index=False))
print(f"longest time under water: {max(x[4] for x in eps)} days")

print('\nTrades inside the portfolio:')
w, lo = L[L.pnl > 0], L[L.pnl <= 0]
print(f"win rate {len(w) / len(L) * 100:.0f}% | avg win {w.ret.mean():.1f}% | avg loss {lo.ret.mean():.1f}% | "
      f"payoff {w.ret.mean() / -lo.ret.mean():.2f} | median hold win {w.hold.median():.0f} / loss {lo.hold.median():.0f} days")
tot = L.pnl.sum(); top = L.pnl.sort_values(ascending=False)
print(f"total P&L Rs {tot / 1e5:.1f} lakh | top 5 trades {top.head(5).sum() / tot * 100:.0f}% | top 10 {top.head(10).sum() / tot * 100:.0f}% | "
      f"top 20 {top.head(20).sum() / tot * 100:.0f}% of P&L | open at end {L.open_at_end.sum()} (Rs {L[L.open_at_end].pnl.sum() / 1e5:.1f} lakh unrealised)")
print(f"exit reasons: {L.why.value_counts().to_dict()}")
print(f"max consecutive losing trades (by exit date): "
      f"{max(len(list(g)) for k, g in __import__('itertools').groupby(L.sort_values('exit').pnl <= 0) if k)}")
print('\nP&L by trade size bucket (net %):')
print(pd.cut(L.ret, [-100, -10, -5, 0, 10, 25, 50, 100, 1000]).value_counts().sort_index().to_string())
print('\n10 biggest rupee winners:')
print(L.nlargest(10, 'pnl')[['symbol', 'entry', 'exit', 'hold', 'ret', 'alloc', 'pnl']].assign(
    alloc=lambda x: x.alloc / 1e5, pnl=lambda x: x.pnl / 1e5).round(1).to_string(index=False))

# vs indices
print('\n=== 5. SAME PERIOD vs INDICES ===')
out = {'NEW-B strategy': summ(E)}
for n in ['nifty50', 'nifty500', 'midcap50', 'smallcap250']:
    b = pd.read_csv(os.path.join(BENCH, f'{n}.csv')); b['date'] = pd.to_datetime(b.iloc[:, 0]).dt.tz_localize(None).dt.normalize()
    x = b.set_index('date').close.reindex(CAL, method='ffill'); out[n] = summ(pd.DataFrame({'equity': CAP * x / x.iloc[0]}))
print(pd.DataFrame(out).T.round(2).to_string())
tag = '_mb' if os.environ.get('MB') else ''; E.to_csv(f'newb_equity{tag}.csv'); L.to_csv(f'newb_ledger{tag}.csv')
