import sys, numpy as np, pandas as pd
src = open('verify_portfolio.py').read()
exec(src[:src.index("BOOKS = {")])
T = ALL[ALL.strat == 'BASE'].reset_index(drop=True)
def yearly(sub, slots=10, frac=0.10):
    # re-run sim and return calendar-year returns + taken-trade stats
    r = sim(sub, slots, frac, log=True)
    S = sub.reset_index(drop=True).loc[r['taken_ids']]
    return r, S
r0, S0 = yearly(T)
rows = [{'run': 'FCFS', 'CAGR': r0['CAGR%'], 'n': len(S0), 'mean_ret': S0.ret.mean(), 'mean_hold': S0.hold.mean(),
         'n_2024': (S0.entry_dt.dt.year == 2024).sum(), 'mean_ret_2024': S0[S0.entry_dt.dt.year == 2024].ret.mean(),
         'early_in_wave_share': np.nan}]
rng = np.random.default_rng(7)
for k in range(30):
    sub = feasible_subset(T, 10, rng.permutation(T.index))
    r, S = yearly(sub)
    rows.append({'run': f'rand{k}', 'CAGR': r['CAGR%'], 'n': len(S), 'mean_ret': S.ret.mean(), 'mean_hold': S.hold.mean(),
                 'n_2024': (S.entry_dt.dt.year == 2024).sum(), 'mean_ret_2024': S[S.entry_dt.dt.year == 2024].ret.mean()})
D = pd.DataFrame(rows)
print(D.iloc[:1].round(2).to_string(index=False))
print(D.iloc[1:].describe().loc[['mean', 'min', 'max']].round(2).to_string())
print('corr(CAGR, mean_ret) over random runs:', D.iloc[1:][['CAGR', 'mean_ret']].corr().iloc[0, 1].round(2),
      '| corr(CAGR, mean_hold):', D.iloc[1:][['CAGR', 'mean_hold']].corr().iloc[0, 1].round(2))
# rupee-weighted view: trade return x equity at entry. Compare FCFS vs random on *when* winners are taken
def weighted(sub):
    r = sim(sub, 10, 0.10, log=True); led = pd.DataFrame(r['ledger'], columns=['tid', 'alloc', 'pnl'])
    S = sub.reset_index(drop=True)
    led['entry_dt'] = led.tid.map(S.entry_dt); led['ret'] = led.tid.map(S.ret)
    led['q'] = led.entry_dt.dt.to_period('Q')
    return led.groupby('q').agg(n=('ret', 'size'), mean_ret=('ret', 'mean'), pnl_lakh=('pnl', lambda x: x.sum() / 1e5))
w0 = weighted(T)
wr = [weighted(feasible_subset(T, 10, np.random.default_rng(100 + k).permutation(T.index))) for k in range(10)]
wr = pd.concat(wr).groupby(level=0).mean()
cmp = w0.join(wr, lsuffix='_FCFS', rsuffix='_rand10avg').loc['2023Q4':'2025Q4']
print('\nby entry quarter (busy period):'); print(cmp.round(2).to_string())
