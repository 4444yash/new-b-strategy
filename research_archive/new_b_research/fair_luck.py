import sys, numpy as np, pandas as pd
src = open('verify_portfolio.py').read()
exec(src[:src.index("BOOKS = {")])
BOOKS = {'BASE only (10% x 10)': (ALL[ALL.strat == 'BASE'].reset_index(drop=True), 10, 0.10),
         'BASE + S2 (7% x 14)': (ALL.reset_index(drop=True), 14, 0.07)}
for name, (T, slots, frac) in BOOKS.items():
    r = sim(T, slots, frac, log=True); tk = set(r['taken_ids'])
    T['taken'] = T.index.isin(tk)
    print(f"\n######## {name} ########  actual: CAGR {r['CAGR%']:.2f}% maxDD {r['maxDD%']:.2f}% Calmar {r['Calmar']:.2f}")
    print("taken vs skipped by strategy:")
    print(T.groupby(['strat', 'taken']).ret.agg(['count', 'mean']).round(2).to_string())
    # inclusion bias of the earlier random-packing benchmark, by hold length
    T['hold_q'] = pd.qcut(T.hold, 4, labels=['short', 'mid-short', 'mid-long', 'long'])
    inc = np.zeros(len(T)); rng = np.random.default_rng(3)
    for k in range(50):
        inc[feasible_subset(T, slots, rng.permutation(T.index)).index] += 1
    T['rand_incl'] = inc / 50
    print("old random-packing benchmark: inclusion rate by hold length (FCFS inclusion alongside):")
    print(T.groupby('hold_q', observed=True).agg(mean_ret=('ret', 'mean'), random_pack_incl=('rand_incl', 'mean'),
                                                  fcfs_incl=('taken', 'mean')).round(2).to_string())
    # FAIR luck: randomly miss p% of signals, then FCFS in arrival order
    for p in [0.10, 0.20, 0.30]:
        res = []
        for k in range(100):
            m = np.random.default_rng(1000 + k).random(len(T)) >= p
            res.append(sim(T[m], slots, frac))
        R = pd.DataFrame(res)
        q = R[['CAGR%', 'maxDD%', 'Calmar', 'ex2024%']].quantile([0.0, 0.05, 0.5, 0.95, 1.0]).round(2)
        q.index = ['min', '5th pct', 'median', '95th pct', 'max']
        print(f"\nFAIR LUCK: miss {int(p*100)}% of signals at random, take the rest first-come-first-served (100 runs)")
        print(q.to_string())
        print(f"actual (no misses) CAGR is above {(R['CAGR%'] < r['CAGR%']).mean()*100:.0f}% of these runs")
