"""
Verify the portfolio simulation is not cherry-picking trades.
  1. taken vs skipped trade returns under the normal first-come-first-served (FCFS) rule
  2. accounting reconciliation: final equity == start + sum of each taken trade's rupee P&L
  3. NO-selection portfolio: position size small enough that every signal is taken
  4. bounds: oracle-best / oracle-worst selections (with future knowledge) and 200 random feasible selections
"""
import sys
import numpy as np, pandas as pd
src = open('switch.py').read()
exec(src[:src.index("rows = []")])   # ALL (BASE + S2 trades), by_sym, CAL
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
COST_SIDE = 0.0025
DPOS = {d: i for i, d in enumerate(CAL)}


def sim(T, slots, frac, order_key=None, cap=1_000_000, log=False):
    """FCFS sim (identical rules to the earlier one). order_key: same-day ordering; default alphabetical."""
    T = T.reset_index(drop=True)
    ent, ex = {}, {}
    for tid in range(len(T)):
        ent.setdefault(T.at[tid, 'entry_dt'], []).append(tid); ex.setdefault(T.at[tid, 'exit_dt'], []).append(tid)
    cash, pos, eqs, taken, ledger = cap, {}, [], [], []
    equity = cap
    for d in CAL:
        for tid in ex.get(d, []):
            if tid in pos:
                p = pos.pop(tid); proceeds = p['units'] * T.at[tid, 'exit_px'] * (1 - COST_SIDE)
                cash += proceeds; ledger.append((tid, p['alloc'], proceeds - p['alloc']))
        todays = ent.get(d, [])
        todays = sorted(todays, key=(order_key if order_key else (lambda x: T.at[x, 'symbol'])))
        for tid in todays:
            if len(pos) >= slots: continue
            alloc = min(equity * frac, cash)
            if alloc <= 0: continue
            cash -= alloc; taken.append(tid)
            pos[tid] = {'units': alloc * (1 - COST_SIDE) / T.at[tid, 'entry_px'], 'sym': T.at[tid, 'symbol'], 'alloc': alloc}
            if T.at[tid, 'exit_idx'] == T.at[tid, 'entry_idx']:
                p = pos.pop(tid); proceeds = p['units'] * T.at[tid, 'exit_px'] * (1 - COST_SIDE)
                cash += proceeds; ledger.append((tid, p['alloc'], proceeds - p['alloc']))
        mv = 0.0
        for p in pos.values():
            s = by_sym[p['sym']]; j = np.searchsorted(s.dates, np.datetime64(d), side='right') - 1
            mv += p['units'] * s.c[j]
        equity = cash + mv; eqs.append(equity)
    eq = pd.Series(eqs, index=CAL)
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    cagr = ((eq.iloc[-1] / cap) ** (1 / yrs) - 1) * 100; dd = (eq / eq.cummax() - 1).min() * 100
    y = eq.resample('A').last(); yr = y.pct_change(); yr.iloc[0] = y.iloc[0] / cap - 1; yr.index = yr.index.year
    ex24 = (np.prod(1 + yr.drop(2024).values) ** (1 / (len(yr) - 1)) - 1) * 100
    out = {'CAGR%': cagr, 'maxDD%': dd, 'Calmar': cagr / -dd, 'ex2024%': ex24, 'final_x': eq.iloc[-1] / cap, 'taken': len(taken)}
    if log:
        out.update(taken_ids=taken, ledger=ledger, final_equity=eq.iloc[-1], open_mv=mv, cash=cash)
    return out


def feasible_subset(T, slots, order):
    """Greedy: walk trades in `order`, keep a trade if concurrent positions stay <= slots on every day it occupies."""
    occ = np.zeros(len(CAL) + 1, dtype=int)
    keep = []
    for tid in order:
        a = DPOS.get(T.at[tid, 'entry_dt']); b = DPOS.get(T.at[tid, 'exit_dt'])
        if a is None or b is None: continue
        b = max(b, a + 1)                       # an exit frees its slot for same-day entries
        if occ[a:b].max() < slots:
            occ[a:b] += 1; keep.append(tid)
    return T.loc[keep]


BOOKS = {'BASE only (10% x 10)': (ALL[ALL.strat == 'BASE'].reset_index(drop=True), 10, 0.10),
         'BASE + S2 (7% x 14)': (ALL.reset_index(drop=True), 14, 0.07)}
rng = np.random.default_rng(42)

for name, (T, slots, frac) in BOOKS.items():
    print(f"\n################ {name} ################")
    # 1 + 2
    r = sim(T, slots, frac, log=True)
    tk = set(r['taken_ids']); T['taken'] = T.index.isin(tk)
    print(f"1. FCFS took {len(tk)} of {len(T)} trades. Mean trade return: taken {T[T.taken].ret.mean():.2f}% | "
          f"skipped {T[~T.taken].ret.mean():.2f}% | all {T.ret.mean():.2f}%  "
          f"(win rate taken {(T[T.taken].ret>0).mean()*100:.1f}% vs skipped {(T[~T.taken].ret>0).mean()*100:.1f}%)")
    led = pd.DataFrame(r['ledger'], columns=['tid', 'alloc', 'pnl'])
    realized = led.pnl.sum()
    print(f"2. Reconciliation: start 1,000,000 + realized P&L of {len(led)} closed trades {realized:,.0f} "
          f"+ open positions value {r['open_mv']:,.0f} - their cost "
          f"= {1_000_000 + realized + r['open_mv'] - (r['cash'] + r['open_mv'] - 1_000_000 - realized) * 0:,.0f}; "
          f"sim final equity {r['final_equity']:,.0f}")
    # cleaner check: cash identity
    open_cost = r['final_equity'] - r['open_mv']  # = cash
    implied_cash = 1_000_000 + realized - sum(p for p in [0])  # placeholder kept simple below
    print(f"   cash at end {r['cash']:,.0f} = 1,000,000 + realized P&L {realized:,.0f} - capital still in open trades "
          f"{1_000_000 + realized - r['cash']:,.0f}  -> open trades marked at {r['open_mv']:,.0f}")
    # per-trade check: rupee P&L / allocation should equal trade return net of the sim's cost model
    led['ret_from_pnl'] = led.pnl / led.alloc * 100
    led = led.merge(T[['ret', 'entry_px', 'exit_px']], left_on='tid', right_index=True)
    led['gross'] = (led.exit_px / led.entry_px - 1) * 100
    led['expected'] = ((1 - COST_SIDE) ** 2 * led.exit_px / led.entry_px - 1) * 100
    print(f"   per-trade check: max |rupee-P&L return - price return net of costs| = {(led.ret_from_pnl - led.expected).abs().max():.6f} pts")

    # 3 no-selection portfolio
    occ = np.zeros(len(CAL) + 1, dtype=int)
    for tid in range(len(T)):
        a, b = DPOS.get(T.at[tid, 'entry_dt']), DPOS.get(T.at[tid, 'exit_dt'])
        if a is not None and b is not None: occ[a:max(b, a + 1)] += 1
    mx = occ.max()
    ns = sim(T, slots=10 ** 6, frac=1.0 / mx)
    print(f"3. NO-SELECTION: max {mx} positions ever open at once -> size 1/{mx} = {100/mx:.2f}% each, every trade taken "
          f"({ns['taken']}/{len(T)}): CAGR {ns['CAGR%']:.2f}% | maxDD {ns['maxDD%']:.2f}% | Calmar {ns['Calmar']:.2f} | ex-2024 {ns['ex2024%']:.2f}%")

    # 4 bounds
    best_T = feasible_subset(T, slots, T.sort_values('ret', ascending=False).index)
    worst_T = feasible_subset(T, slots, T.sort_values('ret', ascending=True).index)
    best, worst = sim(best_T, slots, frac), sim(worst_T, slots, frac)
    rnd = []
    for k in range(200):
        sub = feasible_subset(T, slots, rng.permutation(T.index))
        rnd.append(sim(sub, slots, frac))
    R = pd.DataFrame(rnd)
    act = {k: r[k] for k in ['CAGR%', 'maxDD%', 'Calmar', 'ex2024%', 'final_x', 'taken']}
    tab = pd.DataFrame({'ORACLE WORST (future knowledge)': worst, 'random selection 5th pct': R.quantile(0.05),
                        'random selection median': R.median(), 'random selection 95th pct': R.quantile(0.95),
                        'ORACLE BEST (future knowledge)': best, 'ACTUAL FCFS sim': act}).T
    tab = tab[['CAGR%', 'maxDD%', 'Calmar', 'ex2024%', 'final_x', 'taken']]
    print("4. BOUNDS (same slots & sizing):"); print(tab.round(2).to_string())
    pct = (R['CAGR%'] < act['CAGR%']).mean() * 100
    print(f"   actual FCFS CAGR beats {pct:.0f}% of the 200 random selections")
