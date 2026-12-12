"""(a) BASE vs BASE+S2 year by year; (b) why was 2024 so strong for BASE?"""
import sys, os
import numpy as np, pandas as pd
import engine as E
from engine import backtest, sig_w1close
import ten
from ten import stocks, by_sym, STRATS
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
src = open('stage_e.py').read()
exec(src[src.index('def portfolio'):src.index('CUR = dict')])
def pf(r): return r[r > 0].sum() / -r[r <= 0].sum() if (r <= 0).any() else np.nan

base = backtest(stocks, sig_w1close, dict(sl_pct=10.0, st_mult=2.0))
s2 = STRATS['S2 VCP tight-base breakout']()
yr = {}
for name, t, frac, slots in [('BASE 10%x10', base, .10, 10), ('BASE 15%x6', base, .15, 6), ('BASE+S2 10%x10', pd.concat([base, s2], ignore_index=True), .10, 10)]:
    res, eq, y = portfolio(t, slots=slots, frac=frac); y.index = y.index.year; yr[name] = (y * 100).round(1)
    if name == 'BASE 10%x10': eq_base = eq
print("=== (a) CALENDAR-YEAR RETURNS % ==="); print(pd.DataFrame(yr).T.to_string()); print()

# ---------------------------------------------------------------- (b) 2024
base['entry_date'] = pd.to_datetime(base.entry_date); base['exit_date'] = pd.to_datetime(base.exit_date)
base['year'] = base.entry_date.dt.year
lst = pd.Series([s.list_date.year for s in stocks]).value_counts().sort_index()
sc = pd.read_csv(os.path.join(sys.argv[2], 'smallcap250.csv'))
sc['date'] = pd.to_datetime(sc.iloc[:, 0]).dt.tz_localize(None)
scy = sc.set_index('date')['close'].resample('A').last().pct_change() * 100; scy.index = scy.index.year
n5 = pd.read_csv(os.path.join(sys.argv[2], 'nifty500.csv')); n5['date'] = pd.to_datetime(n5.iloc[:, 0]).dt.tz_localize(None)
n5y = n5.set_index('date')['close'].resample('A').last().pct_change() * 100; n5y.index = n5y.index.year
# IPO-level post-listing quality (from listing open, 2 months, excess vs smallcap 250) from earlier study
w = pd.read_csv('../out_L0/ipo_windows_all.csv')
w = w[(w.kind == 'IPO') & (w.window == 42)]
w['year'] = w.symbol.map({s.sym: s.list_date.year for s in stocks})
q = w.groupby('year').agg(ipo_2M_excess_median=('ex_sc250', 'median'), ipo_2M_runup_ge30pct=('mfe', lambda x: (x >= 30).mean() * 100))
g = base.groupby('year').agg(trades=('ret', 'size'), win_pct=('ret', lambda x: (x > 0).mean() * 100), mean_ret=('ret', 'mean'),
                             PF=('ret', pf), trades_ge50=('ret', lambda x: (x >= 50).sum()), trades_ge100=('ret', lambda x: (x >= 100).sum()))
eq_base['year'] = eq_base.index.year
expo = eq_base.groupby('year').npos.mean() * 10
tab = pd.concat([lst.rename('IPOs_listed_in_data'), g, expo.rename('avg_exposure%'), q, scy.rename('Smallcap250_%'), n5y.rename('Nifty500_%'),
                 yr['BASE 10%x10'].rename('portfolio_%')], axis=1).loc[2018:2026]
print("=== (b) WHY 2024? BASE strategy, by calendar year ===")
print(tab.round(1).to_string()); print()
print("listing gap check - IPOs in data listed Jan-Sep 2023:",
      sum((s.list_date >= pd.Timestamp('2023-01-01')) & (s.list_date < pd.Timestamp('2023-10-01')) for s in stocks))
print("IPOs listed per quarter 2022-2024:")
print(pd.Series([s.list_date.to_period('Q') for s in stocks]).value_counts().sort_index().loc['2022Q1':'2024Q4'].to_string()); print()

# 2024 contribution: rupee P&L of trades exited/held in 2024 (approx via MTM portfolio replay at trade level)
t24 = base[(base.entry_date.dt.year == 2024) | (base.exit_date.dt.year == 2024)].sort_values('ret', ascending=False)
print("2024 trades: count", len(t24), "| winners", (t24.ret > 0).sum(), "| sum of returns", round(t24.ret.sum(), 1))
print("top 10 trades touching 2024 (return %):")
print(t24[['symbol', 'entry_date', 'exit_date', 'hold', 'ret']].head(10).round(1).to_string(index=False))
top_share = t24.ret.head(10).sum() / t24.ret[t24.ret > 0].sum() * 100
print(f"top-10 share of 2024 gross gains: {top_share:.0f}%")
# what if 2024 had an ordinary year's trade quality? replace 2024 returns with same-count random draws from other years
others = base[base.year != 2024].ret.values
rng = np.random.default_rng(1)
sims = []
for _ in range(500):
    tt = base.copy()
    m = tt.year == 2024
    tt.loc[m, 'ret'] = rng.choice(others, m.sum())
    tt.loc[m, 'exit_px'] = tt.loc[m, 'entry_px'] * (1 + (tt.loc[m, 'ret'] + E.COST_RT) / 100)
    res, eq, y = portfolio(tt, slots=10, frac=0.10); y.index = y.index.year
    sims.append(y.get(2024, np.nan) * 100)
print(f"\n2024 portfolio return if its trades had other years' typical outcomes (500 resamples, same trade count & timing): "
      f"median {np.median(sims):.1f}%, 5-95% range [{np.percentile(sims, 5):.1f}, {np.percentile(sims, 95):.1f}]")
