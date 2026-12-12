import sys, numpy as np, pandas as pd
sys.argv=[sys.argv[0]]+sys.argv[1:]
exec(open('indep.py').read().split("# ================================================================ 1. reproduce")[0])
pd.set_option('display.width',250)
E,L = sim(T)
L['size_vs_tv']=L.alloc/L.tv_med20*100
print('=== positions > 5% of 20d median traded value ===')
print(L[L.size_vs_tv>5][['symbol','entry','ei','alloc','tv_med20','size_vs_tv','ret','pnl']].assign(alloc=lambda x:x.alloc/1e5,tv_med20=lambda x:x.tv_med20/1e5,pnl=lambda x:x.pnl/1e5).round(1).sort_values('size_vs_tv').to_string(index=False))
print('\n=== exchange suffix of signals ===', T.symbol.str[-3:].value_counts().to_dict())
bo=[s for s in T.symbol if s.endswith('.BO')]
for s in bo:
    v=D[s].volume.values[:60]; v=v[v>0]
    g=np.gcd.reduce(v.astype(np.int64)) if len(v) else 0
    print(f'  {s}: first-60-bar volume GCD {g} (SME stocks trade in fixed lots -> large GCD), median daily value Rs {np.median(D[s].volume.values[:60]*D[s].close.values[:60])/1e5:.1f} L')
print('\n=== entry bar index (days after listing) distribution ===')
print(T.ei.describe(percentiles=[.5,.75,.9,.95]).round(0).to_string())
rows={}
def run(lab,TT,**kw): rows[lab]=summ(sim(TT,**kw)[0])
run('as tested',T)
for n in [20,60,120,250]: run(f'entry must be within {n} bars of listing',T[T.ei<=n])
run('exclude .BO symbols',T[~T.symbol.str.endswith('.BO')])
run('within 120 bars AND no .BO',T[(T.ei<=120)&~T.symbol.str.endswith('.BO')])
run('within 120 bars, no .BO, size <= 2% of 20d traded value',T[(T.ei<=120)&~T.symbol.str.endswith('.BO')],adv_cap=0.02)
run('within 120 bars, no .BO, size <= 5% of 20d traded value',T[(T.ei<=120)&~T.symbol.str.endswith('.BO')],adv_cap=0.05)
run('drop MVKAGRO only',T[T.symbol!='MVKAGRO.NS'])
print(pd.DataFrame(rows).T.round(2).to_string())
