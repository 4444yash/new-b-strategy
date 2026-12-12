import sys, os
sys.path.insert(0, '../../engine')
import pandas as pd, yfinance as yf
from new_b_engine import load_universe
OUT = sys.argv[1]
data = load_universe()
last = pd.Series({s: d.date.iloc[-1] for s, d in data.items()})
syms = list(last[last < '2026-01-01'].index) + ['JYOTICNC.NS', 'ATHERENERG.NS', 'AZAD.NS', 'LENSKART.NS', 'MOTISONS.NS', 'RBZJEWEL.NS', 'INNOVACAP.NS', 'IREDA.NS', 'KSHINTL.NS', 'BELRISE.NS']
ok = 0
for s in syms:
    try:
        df = yf.download(s, start=str(data[s].date.iloc[0].date()), end='2026-11-07', auto_adjust=False, progress=False, threads=False)
        if df is None or len(df) == 0: print('EMPTY', s); continue
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df = df.rename(columns=str.lower)[['open', 'high', 'low', 'close', 'volume']]
        df.index.name = 'date'; df.to_csv(os.path.join(OUT, s + '.csv')); ok += 1
    except Exception as e:
        print('FAIL', s, e)
print('downloaded', ok, 'of', len(syms))
