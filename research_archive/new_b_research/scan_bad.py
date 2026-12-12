import pandas as pd, glob, numpy as np, os
bad = []; wk = 0
for f in glob.glob('data/ohlcv_daily/*.csv'):
    d = pd.read_csv(f); c = d.close.values
    wk += (pd.to_datetime(d.date).dt.dayofweek >= 5).sum()
    if len(c) < 3: continue
    r1 = c[1:-1] / c[:-2]; r2 = c[2:] / c[1:-1]
    for i in np.where(((r1 > 1.4) & (r2 < 0.72)) | ((r1 < 0.72) & (r2 > 1.4)))[0]:
        bad.append((os.path.basename(f), d.date.iloc[i + 1], round(r1[i], 2), round(r2[i], 2), pd.Timestamp(d.date.iloc[i + 1]).day_name()))
print('spike-revert bars:', len(bad))
for b in bad: print(b)
print('weekend bars total:', wk)
