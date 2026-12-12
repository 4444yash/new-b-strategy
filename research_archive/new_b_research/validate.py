"""Check the engine reproduces the project's 325-trade ledger (7% SL + Supertrend(10,2), W1 close breakout)."""
import sys, numpy as np, pandas as pd
from engine import load_universe, backtest, sig_w1close, COST_RT

root = sys.argv[1]
stocks = load_universe(root)
t = backtest(stocks, sig_w1close, dict(sl_pct=7.0, st_mult=2.0))
led = pd.read_csv(f'{root}/results/master_all_325_ipo_trades.csv')
led['entry_date'] = pd.to_datetime(led.entry_date)
led = led[~led.cohort.str.startswith('0.2')]  # 2019-20 used a different ST/entry implementation
m = led.merge(t, on='symbol', suffixes=('_led', '_eng'))
print('ledger trades', len(led), '| engine trades', len(t), '| matched symbols', len(m))
same_entry = (m.entry_date_led == pd.to_datetime(m.entry_date_eng))
print('same entry date:', same_entry.sum())
diff = (m.pnl_pct - m.gross).abs()
print('pnl within 0.5pt:', (diff < 0.5).sum(), '| within 2pt:', (diff < 2).sum())
print('ledger mean (matched)', m.pnl_pct.mean().round(2), ' engine gross mean (matched)', m.gross.mean().round(2))
bad = m[~same_entry | (diff >= 2)][['symbol', 'entry_date_led', 'entry_date_eng', 'pnl_pct', 'gross', 'exit_reason', 'reason']]
print(bad.head(25).to_string())
print('ledger symbols missing from engine:', sorted(set(led.symbol) - set(t.symbol))[:20])
