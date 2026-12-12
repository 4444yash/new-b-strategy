"""Final in-depth metrics for NEW-B, main configuration (vol-scaled 15% (5-30%) x 6, 5% liquidity cap, Rs 10 lakh)."""
import os, itertools
import numpy as np, pandas as pd
from new_b_engine import (load_universe, generate_trades, Market, simulate, summarize, vol_scaled, fixed_fraction,
                          liquidity_capped, ROOT, COST_SIDE)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30); pd.set_option('display.max_rows', 200)
CAP = 1_000_000
data = load_universe(); T = generate_trades(data); mkt = Market(data)
SIZING = liquidity_capped(vol_scaled(0.15, 0.30, 0.05), 0.05); SLOTS = 6
d, L = simulate(T, mkt, SIZING, SLOTS)
e = d.equity; r = e.pct_change().dropna(); yrs = (e.index[-1] - e.index[0]).days / 365.25
P = lambda *a: print(*a)

# ------------------------------------------------------------------ returns & risk
cagr = (e.iloc[-1] / CAP) ** (1 / yrs) - 1
vol = r.std() * np.sqrt(252); dvol = r[r < 0].std() * np.sqrt(252)
dd = e / e.cummax() - 1; mdd = dd.min()
ulcer = np.sqrt((dd ** 2).mean())
m = e.resample('M').last(); mr = m.pct_change(); mr.iloc[0] = m.iloc[0] / CAP - 1
w = e.resample('W').last().pct_change().dropna()
ya = e.resample('A').last(); yr = ya.pct_change(); yr.iloc[0] = ya.iloc[0] / CAP - 1; yr.index = yr.index.year
P('=== 1. RETURNS & RISK ===')
P(f'period {e.index[0].date()} -> {e.index[-1].date()} ({yrs:.2f} years) | start Rs 10.00 L -> end Rs {e.iloc[-1] / 1e5:.2f} L | total return {(e.iloc[-1] / CAP - 1) * 100:.0f}%')
P(f'CAGR {cagr * 100:.2f}% | annual vol {vol * 100:.2f}% | downside vol {dvol * 100:.2f}% | Sharpe(rf 6%) {(r.mean() * 252 - 0.06) / vol:.2f} | '
  f'Sortino {(r.mean() * 252 - 0.06) / dvol:.2f} | max DD {mdd * 100:.2f}% | Calmar {cagr / -mdd:.2f} | Ulcer index {ulcer * 100:.2f}% | '
  f'UPI (CAGR-6%)/Ulcer {(cagr - 0.06) / ulcer:.2f}')
P(f'daily: best {r.max() * 100:.2f}% worst {r.min() * 100:.2f}% positive {(r > 0).mean() * 100:.1f}% skew {r.skew():.2f} kurtosis {r.kurt():.1f}')
P(f'weekly: best {w.max() * 100:.1f}% worst {w.min() * 100:.1f}% positive {(w > 0).mean() * 100:.1f}%')
P(f'monthly: best {mr.max() * 100:.1f}% worst {mr.min() * 100:.1f}% median {mr.median() * 100:.1f}% positive {(mr > 0).mean() * 100:.1f}% ({(mr > 0).sum()}/{len(mr)}) | '
  f'avg up month {mr[mr > 0].mean() * 100:.1f}% avg down month {mr[mr < 0].mean() * 100:.1f}%')
P(f'yearly: best {yr.max() * 100:.1f}% ({yr.idxmax()}) worst {yr.min() * 100:.1f}% ({yr.idxmin()}) losing years {(yr < 0).sum()}')
for n, lab in [(252, '12m'), (756, '36m')]:
    rr = (e / e.shift(n) - 1).dropna()
    if n == 756: rr = (1 + rr) ** (1 / 3) - 1
    P(f'rolling {lab} {"annualised " if n == 756 else ""}return: min {rr.min() * 100:.1f}% p10 {rr.quantile(.1) * 100:.1f}% median {rr.median() * 100:.1f}% max {rr.max() * 100:.1f}% negative {(rr < 0).mean() * 100:.1f}% of windows')

P('\n=== 2. MONTHLY RETURNS % ===')
M = pd.DataFrame({'y': mr.index.year, 'm': mr.index.month, 'r': mr.values * 100}).pivot(index='y', columns='m', values='r')
M.columns = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][:len(M.columns)]
M['Year'] = yr.values * 100
P(M.round(1).to_string())

P('\n=== 3. DRAWDOWNS ===')
eps, pk = [], None
for t_, v in dd.items():
    if v < 0 and pk is None: pk, tr, tv = t_, t_, v
    elif v < 0 and v < tv: tr, tv = t_, v
    elif v == 0 and pk is not None: eps.append(dict(peak=pk.date(), trough=tr.date(), recovered=t_.date(), depth=tv * 100, fall_days=(tr - pk).days, recover_days=(t_ - tr).days, total_days=(t_ - pk).days)); pk = None
if pk is not None: eps.append(dict(peak=pk.date(), trough=tr.date(), recovered='not yet', depth=tv * 100, fall_days=(tr - pk).days, recover_days=np.nan, total_days=(e.index[-1] - pk).days))
E = pd.DataFrame(eps).sort_values('depth')
P(E.head(8).round(1).to_string(index=False))
uw = dd < 0
P(f'drawdowns deeper than 5%: {(E.depth < -5).sum()} | deeper than 10%: {(E.depth < -10).sum()} | time below previous peak: {uw.mean() * 100:.0f}% of days | '
  f'longest stretch below a peak {E.total_days.max()} days | current DD {dd.iloc[-1] * 100:.1f}%')

P('\n=== 4. EXPOSURE & CAPITAL USE ===')
inv = d.invested / d.equity
P(f'avg invested {inv.mean() * 100:.0f}% | median {inv.median() * 100:.0f}% | days 0 positions {(d.n_open == 0).mean() * 100:.0f}% | days all 6 slots used {(d.n_open == 6).mean() * 100:.0f}% | avg open positions {d.n_open.mean():.1f}')
eqa = d.equity.shift(1).reindex(pd.to_datetime(L.entry)).values; L['size_pct'] = L.alloc.values / eqa * 100
P(f'position size % of equity: median {L.size_pct.median():.1f} | mean {L.size_pct.mean():.1f} | p10 {L.size_pct.quantile(.1):.1f} | p90 {L.size_pct.quantile(.9):.1f} | max {L.size_pct.max():.1f} | '
  f'liquidity cap bound on {(L.alloc >= 0.05 * L.tv_med20 * 0.999).sum()} trades')
fees = (L.alloc * COST_SIDE).sum() + ((L.alloc + L.pnl) / (1 - COST_SIDE) * COST_SIDE).sum()
turnover = L.alloc.sum() / e.mean()
P(f'fees paid Rs {fees / 1e5:.1f} L ({fees / (e.iloc[-1] - CAP) * 100:.1f}% of net profit) | turnover (buys / avg equity) {turnover / yrs:.1f}x per year')
P(f'signals {len(T)} | taken {len(L)} | skipped (slots full or no cash) {len(T) - len(L)}')

P('\n=== 5. TRADES IN THE PORTFOLIO ===')
win = L.pnl > 0; W, Lo = L[win], L[~win]
gp, gl = W.pnl.sum(), -Lo.pnl.sum()
seq = (L.sort_values('exit').pnl > 0).tolist()
mx = lambda v: max((len(list(g)) for k, g in itertools.groupby(seq) if k == v), default=0)
R = L.ret / 15.0   # R-multiple: initial risk = 15% stop (+ fees ignored)
P(f'trades {len(L)} | win rate {win.mean() * 100:.1f}% | avg win {W.ret.mean():.1f}% | avg loss {Lo.ret.mean():.1f}% | payoff ratio {W.ret.mean() / -Lo.ret.mean():.2f} | '
  f'expectancy {L.ret.mean():.1f}% per trade ({R.mean():.2f} R)')
P(f'profit factor (rupees) {gp / gl:.2f} | without the 5 best trades {(gp - W.pnl.nlargest(5).sum()) / gl:.2f} | without the 10 best {(gp - W.pnl.nlargest(10).sum()) / gl:.2f}')
P(f'median trade {L.ret.median():.1f}% | largest win {L.ret.max():.1f}% ({L.loc[L.ret.idxmax(), "symbol"]}) | largest loss {L.ret.min():.1f}% ({L.loc[L.ret.idxmin(), "symbol"]}) | '
  f'max consecutive wins {mx(True)} | losses {mx(False)}')
P(f'R-multiples: losers mostly -1R ({(R < -0.9).sum()} trades at about -1R); winners >= 3R: {(R >= 3).sum()} | >= 5R: {(R >= 5).sum()} | >= 10R: {(R >= 10).sum()}')
tp = L.pnl.sort_values(ascending=False)
P(f'concentration of rupee profit: best 1 {tp.iloc[0] / tp.sum() * 100:.0f}% | best 5 {tp.head(5).sum() / tp.sum() * 100:.0f}% | best 10 {tp.head(10).sum() / tp.sum() * 100:.0f}% | best 20 {tp.head(20).sum() / tp.sum() * 100:.0f}%')
P('return distribution (net %):')
P(pd.cut(L.ret, [-100, -15, -10, -5, 0, 10, 25, 50, 100, 1000]).value_counts().sort_index().to_string())
# MFE / give-back
mfe, gb = [], []
for _, t in L.iterrows():
    dd_ = data[t.symbol]; c = dd_.close.values[t.entry_idx:t.exit_idx + 1]; mfe.append((c.max() / t.entry_px - 1) * 100)
L['mfe_close'] = mfe
P(f'best close reached while in the trade (median): winners +{L[win].mfe_close.median():.0f}%, losers +{L[~win].mfe_close.median():.0f}% | '
  f'winners keep {np.median((W.ret + 0.5) / L[win].mfe_close) * 100:.0f}% of their best close (median) - the 15% trail gives back the rest')
P(f'losers that were up >= 10% at some close before losing: {(L[~win].mfe_close >= 10).sum()} of {len(Lo)}')
P('\nexit reasons:')
P(L.groupby('reason').agg(trades=('pnl', 'size'), median_hold=('hold', 'median'), avg_ret=('ret', 'mean'), pnl_lakh=('pnl', lambda x: x.sum() / 1e5)).round(1).to_string())

P('\n=== 6. HOLDING PERIOD ===')
P(f'median hold {L.hold.median():.0f} days (winners {W.hold.median():.0f}, losers {Lo.hold.median():.0f}) | mean {L.hold.mean():.0f} | longest {L.hold.max()}')
b = pd.cut(L.hold, [-1, 5, 10, 20, 40, 60, 120, 250, 2000], labels=['0-5', '6-10', '11-20', '21-40', '41-60', '61-120', '121-250', '250+'])
H = L.groupby(b).agg(trades=('pnl', 'size'), win_pct=('pnl', lambda x: (x > 0).mean() * 100), avg_ret=('ret', 'mean'), pnl_lakh=('pnl', lambda x: x.sum() / 1e5))
H['pnl_share%'] = H.pnl_lakh / (L.pnl.sum() / 1e5) * 100
P(H.round(1).to_string())
P(f'days from listing to entry: median {L.entry_idx.median():.0f} | within 10 days {(L.entry_idx <= 10).mean() * 100:.0f}% | after 60 days {(L.entry_idx > 60).mean() * 100:.0f}%')
P(f'price already up from listing open at entry: median {((L.entry_px / L.symbol.map(lambda s: data[s].open.iloc[0])) - 1).median() * 100:.1f}%')

P('\n=== 7. YEAR BY YEAR ===')
Y = pd.DataFrame({'start_L': e.groupby(e.index.year).first() / 1e5, 'end_L': e.groupby(e.index.year).last() / 1e5, 'return%': yr * 100,
                  'maxDD_in_year%': e.groupby(e.index.year).apply(lambda x: (x / x.cummax() - 1).min() * 100),
                  'invested%': (inv * 100).groupby(inv.index.year).mean()})
L['ey'] = pd.to_datetime(L.exit).dt.year; L['ly'] = pd.to_datetime(L.list_date).dt.year
g = L.groupby('ey'); Y['trades_closed'] = g.size(); Y['win%'] = g.pnl.apply(lambda x: (x > 0).mean() * 100); Y['avg_trade%'] = g.ret.mean()
Y['IPOs_listed'] = pd.Series({y_: sum(1 for d_ in data.values() if d_.date.iloc[0].year == y_) for y_ in Y.index})
P(Y.round(1).to_string())

P('\n=== 8. BENCHMARKS (same dates, price indices, no dividends) ===')
B = {}
for nme, lab in [('nifty50_full', 'Nifty 50'), ('nifty500_full', 'Nifty 500'), ('midcap50', 'Nifty Midcap 50'), ('smallcap250', 'Nifty Smallcap 250')]:
    bb = pd.read_csv(os.path.join(ROOT, 'data/benchmarks', f'{nme}.csv'))
    bb['date'] = pd.to_datetime(bb.iloc[:, 0]).dt.tz_localize(None).dt.normalize()
    x = bb.set_index('date').close.reindex(mkt.cal, method='ffill'); B[lab] = x
rows = {'NEW-B (vol 15% x6)': summarize(d)}
for lab, x in B.items():
    rows[lab] = summarize(pd.DataFrame({'equity': CAP * x / x.iloc[0], 'invested': 1.0}))
K = ['final_lakh', 'CAGR', 'maxDD', 'Calmar', 'Sharpe', 'vol', 'CAGR_2018_23', 'CAGR_2024_26', 'worst_year']
P(pd.DataFrame(rows).T[K].round(2).to_string())
n5 = B['Nifty 500'].pct_change().reindex(r.index)
beta = r.cov(n5) / n5.var(); corr = r.corr(n5)
alpha = (r.mean() - beta * n5.mean()) * 252
P(f'vs Nifty 500: correlation {corr:.2f} | beta {beta:.2f} | alpha {alpha * 100:.1f}% per year | '
  f'strategy in the 10 worst Nifty 500 months: {", ".join(f"{a:+.1f}/{b:+.1f}" for a, b in zip((B["Nifty 500"].resample("M").last().pct_change().nsmallest(10) * 100), (mr.reindex(B["Nifty 500"].resample("M").last().pct_change().nsmallest(10).index) * 100)))}  (index/strategy %)')

P('\n=== 9. ROBUSTNESS ===')
def rs(TT, fn=SIZING, n=SLOTS): return summarize(simulate(TT.reset_index(drop=True), mkt, fn, n)[0])
mis = pd.DataFrame([rs(T[np.random.default_rng(7000 + i).random(len(T)) >= 0.2]) for i in range(50)])
P(f'miss 20% of signals (50 runs): CAGR p10 {mis.CAGR.quantile(.1):.1f} | median {mis.CAGR.median():.1f} | p90 {mis.CAGR.quantile(.9):.1f} | maxDD median {mis.maxDD.median():.1f} | worst {mis.maxDD.min():.1f}')
s_top = rs(T.drop(T.ret.nlargest(10).index)); P(f'remove the 10 best signals: CAGR {s_top["CAGR"]:.1f} | maxDD {s_top["maxDD"]:.1f}')
U = T.copy(); U['entry_px'] *= 1.005; U['exit_px'] *= 0.9975; s_sl = rs(U); P(f'extra slippage (+0.5% entry, -0.25% exit): CAGR {s_sl["CAGR"]:.1f} | maxDD {s_sl["maxDD"]:.1f}')
conc = max(((T.entry <= dd_) & (T.exit > dd_)).sum() for dd_ in mkt.cal)
s_ns = rs(T, fixed_fraction(1 / conc), 10_000); P(f'take EVERY signal at 1/{conc} of equity (no selection at all): CAGR {s_ns["CAGR"]:.1f} | maxDD {s_ns["maxDD"]:.1f}')
s_ip = rs(T[T.in_sample]); s_oo = rs(T[~T.in_sample])
P(f'all signals, trade level: 2018-23 listings n {T.in_sample.sum()} mean {T[T.in_sample].ret.mean():.1f}% win {(T[T.in_sample].ret > 0).mean() * 100:.0f}% | '
  f'2024+ listings n {(~T.in_sample).sum()} mean {T[~T.in_sample].ret.mean():.1f}% win {(T[~T.in_sample].ret > 0).mean() * 100:.0f}%')
rng = np.random.default_rng(1); a = r.values; BL = 21; nb = len(a) // BL; dds, cg = [], []
for _ in range(2000):
    idx = np.concatenate([np.arange(st, st + BL) for st in rng.integers(0, len(a) - BL, nb)])
    p = np.cumprod(1 + a[idx]); dds.append((p / np.maximum.accumulate(p) - 1).min() * 100); cg.append((p[-1] ** (252 / len(p)) - 1) * 100)
dds, cg = np.array(dds), np.array(cg)
P(f'block bootstrap (2000 paths, 1-month blocks): CAGR p5 {np.quantile(cg, .05):.1f} median {np.median(cg):.1f} | maxDD median {np.median(dds):.1f} | 1-in-20 {np.quantile(dds, .05):.1f} | '
  f'P(DD worse than -20%) {(dds < -20).mean() * 100:.0f}% | -25% {(dds < -25).mean() * 100:.0f}% | -30% {(dds < -30).mean() * 100:.1f}%')

P('\n=== 10. APPROX. AFTER-TAX ===')
L['ex_dt'] = pd.to_datetime(L.exit); real = L.groupby(L.ex_dt.dt.year).pnl.sum()
f = 1.0; taxp = 0
for y_ in sorted(set(e.index.year)):
    seg = e[e.index.year == y_] * f; g_ = real.get(y_, 0) * f
    rate = 0.15 if y_ <= 2023 else 0.20; tax = max(g_, 0) * rate; taxp += tax
    f *= (seg.iloc[-1] - tax) / seg.iloc[-1]
fin = e.iloc[-1] * f
P(f'pay STCG on each year\'s net realised gains (15% to 2023, 20% from 2024; ignores cess/surcharge): final Rs {fin / 1e5:.1f} L | CAGR {((fin / CAP) ** (1 / yrs) - 1) * 100:.1f}% | tax paid Rs {taxp / 1e5:.1f} L')

L.drop(columns=['ey', 'ly', 'ex_dt']).to_csv(os.path.join(ROOT, 'results', 'new_b_final_trades.csv'))
d.to_csv(os.path.join(ROOT, 'results', 'new_b_final_equity.csv'))
M.round(2).to_csv(os.path.join(ROOT, 'results', 'new_b_final_monthly_returns.csv'))
