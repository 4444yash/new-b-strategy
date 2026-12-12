import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import pandas as pd, yfinance as yf
from new_b_engine import load_universe
data = load_universe()
rows = []
for s, d in data.items():
    f0 = d.date.iloc[0]
    try:
        y = yf.download(s, start=str((f0 - pd.Timedelta(days=60)).date()), end=str((f0 + pd.Timedelta(days=5)).date()),
                        auto_adjust=False, progress=False, threads=False)
        yfirst = y.index[0].tz_localize(None).normalize() if len(y) else pd.NaT
    except Exception:
        yfirst = pd.NaT
    rows.append((s, f0, yfirst))
R = pd.DataFrame(rows, columns=['symbol', 'local_first', 'yahoo_first'])
R['local_late_by_days'] = (R.local_first - R.yahoo_first).dt.days
R.to_csv(sys.argv[1], index=False)
print('yahoo has data earlier than local first bar:'); print(R[R.local_late_by_days > 0].to_string(index=False))
print('no yahoo data in window:', R.yahoo_first.isna().sum())
