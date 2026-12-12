import sys, numpy as np, pandas as pd
exec(open('indep.py').read().split("# ================================================================ 1. reproduce")[0])
pd.set_option('display.width',250)
rows=[]
for s,d in D.items():
    v=d.volume.values[:60].astype(np.int64); v=v[v>0]
    g=int(np.gcd.reduce(v)) if len(v) else 0
    rows.append((s,d.date[0].year,g,np.median(d.volume.values[:20]*d.close.values[:20])/1e5, d.close.values[0]))
S=pd.DataFrame(rows,columns=['symbol','year','vol_gcd','med_tv_L','px0'])
S['lot_traded']=S.vol_gcd>=100
print('universe:',len(S),' lot-traded (SME signature, volume always a multiple of >=100):',S.lot_traded.sum())
print(S.groupby('year').lot_traded.agg(['size','sum']).T.to_string())
print('lot-traded list:',sorted(S[S.lot_traded].symbol.str.replace('.NS','').str.replace('.BO','(BO)')))
S.to_csv('sme_flag.csv',index=False)
