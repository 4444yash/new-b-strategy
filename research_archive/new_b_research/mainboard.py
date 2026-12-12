import numpy as np, pandas as pd
from grid import run_combo, tstats
from port_grid import book, pstats, CAL
pd.set_option('display.width',260); pd.set_option('display.max_columns',30)
SME=set(pd.read_csv('sme_flag.csv').query('lot_traded').symbol)
C={'CURRENT W1C/ST2/SL10':('W1C','close','ST2',10),'NEW-B D3H stop/PCT15/SL15':('D3H','stop','PCT15',15),
   'NEW-A D3H stop/PCT20/SL15':('D3H','stop','PCT20',15),'NEW-C D3H stop/ST2/SL15':('D3H','stop','ST2',15)}
TR={k:run_combo(*v) for k,v in C.items()}
MB={k:T[~T.symbol.isin(SME)].reset_index(drop=True) for k,T in TR.items()}
K=['final_L','CAGR','maxDD','Calmar','Sharpe','IS_CAGR','IS_DD','OOS_CAGR','OOS_DD','worst_yr','taken']
print('=== MAINBOARD ONLY (354 IPOs) vs ALL 414, 10%x10 ===')
rows={}
for k in C:
    rows[(k,'all 414')]={x:pstats(*book(TR[k]))[x] for x in K}
    rows[(k,'mainboard')]={x:pstats(*book(MB[k]))[x] for x in K}
    rows[(k,'mainboard 15%x6')]={x:pstats(*book(MB[k],6,0.15))[x] for x in K}
print(pd.DataFrame(rows).T.round(2).to_string())
print('\n=== MAINBOARD trade level ===')
print(pd.DataFrame({(k,l):tstats(T[T.IS] if l=='IS' else T[~T.IS]) for k,T in MB.items() for l in ['IS','OOS']}).T.round(2).to_string())
print('\n=== MAINBOARD stress tests (10%x10): CAGR / maxDD ===')
out={}
for k,T in MB.items():
    r={}
    M=[pstats(*book(T[np.random.default_rng(500+i).random(len(T))>=0.2])) for i in range(40)]
    r['miss20% med CAGR']=np.median([m['CAGR'] for m in M]); r['miss20% p10 CAGR']=np.quantile([m['CAGR'] for m in M],.1)
    r['miss20% worst DD']=min(m['maxDD'] for m in M)
    conc=max(((T.entry_dt<=d)&(T.exit_dt>d)).sum() for d in CAL); st=pstats(*book(T,10000,1/conc))
    r['no-selection CAGR']=st['CAGR']; r['no-selection DD']=st['maxDD']
    st=pstats(*book(T.drop(T.ret.nlargest(10).index))); r['minus top10 CAGR']=st['CAGR']; r['minus top10 IS CAGR']=st['IS_CAGR']
    U=T[T.entry_idx<=120]; st=pstats(*book(U)); r['entry<=120 bars CAGR']=st['CAGR']; r['entry<=120 DD']=st['maxDD']
    U=T.copy(); U['entry_px']*=1.005; U['exit_px']*=0.9975; r['+slippage CAGR']=pstats(*book(U))['CAGR']
    out[k]=r
print(pd.DataFrame(out).T.round(1).to_string())
print('\n=== MAINBOARD calendar years 10%x10 ===')
yr={}
for k,T in MB.items():
    eq=book(T)[0]; y=eq.resample('A').last(); r=y.pct_change(); r.iloc[0]=y.iloc[0]/1e6-1; r.index=r.index.year; yr[k]=(r*100).round(1)
print(pd.DataFrame(yr).T.to_string())
