"""Today's book: open positions, their exit levels, free slots, and the watchlist of IPOs that can still trigger."""
import os
import numpy as np, pandas as pd
from new_b_engine import (load_universe, generate_trades, Market, simulate, vol_scaled, liquidity_capped, ROOT, PARAMS,
                          COST_SIDE, REF_ATR_PCT, _atr_pct)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30); pd.set_option('display.max_rows', 100)
data = load_universe(); T = generate_trades(data); mkt = Market(data)
SLOTS = 6; SIZING = liquidity_capped(vol_scaled(0.15, 0.30, 0.05), 0.05)
d, L = simulate(T, mkt, SIZING, SLOTS)
today = mkt.cal[-1]; eq = d.equity.iloc[-1]; cash = d.cash.iloc[-1]
rows = []
for i, t in L[L.reason == 'open'].iterrows():
    x = data[t.symbol]; c = x.close.values; px = t.entry_px
    qty = t.alloc * (1 - COST_SIDE) / px; hi = c[t.entry_idx:].max(); last = c[-1]
    stop = px * (1 - PARAMS['stop']); trail = hi * (1 - PARAMS['trail'])
    rows.append(dict(symbol=t.symbol, listed=pd.Timestamp(t.list_date).date(), entry=pd.Timestamp(t.entry).date(),
                     sessions_after_listing=t.entry_idx, entry_px=px, shares=int(qty), last=last, unreal_pct=(last / px - 1) * 100,
                     value_L=qty * last / 1e5, pct_equity=qty * last / eq * 100, highest_close=hi,
                     hard_stop=stop, trail_exit_below=trail, room_to_exit_pct=(last / max(stop, trail) - 1) * 100,
                     exit_rule_now='trail' if trail > stop else 'hard stop'))
P = pd.DataFrame(rows); inv = P.value_L.sum() * 1e5
print(f'=== BOOK AT CLOSE {today.date()} | equity Rs {eq / 1e5:.2f} L | invested Rs {inv / 1e5:.2f} L ({inv / eq * 100:.0f}%) | '
      f'cash Rs {(eq - inv) / 1e5:.2f} L | open {len(P)} of {SLOTS} slots -> {SLOTS - len(P)} free ===\n')
print(P.round(2).to_string(index=False))
print('\nexit rules: hard stop = intraday, 15% below entry | trail = sell at the close if the close is below 85% of the highest close')

print(f'\n=== WATCHLIST: IPOs still inside the {PARAMS["max_entry"]}-session window with no breakout yet ===')
traded = set(T.symbol); w = []
for s, x in data.items():
    n = len(x)
    if s in traded or n > PARAMS['max_entry'] or n < 3: continue
    h, l, c = x.high.values, x.low.values, x.close.values
    lvl = h[:3].max(); atr = _atr_pct(h, l, c, n)    # ATR as it would be for an entry tomorrow
    pct = float(np.clip(0.15 * REF_ATR_PCT / atr, 0.05, 0.30)); tv = np.median((x.volume * x.close).values[-20:])
    amt = min(eq * pct, 0.05 * tv)
    w.append(dict(symbol=s, listed=x.date[0].date(), sessions=n, sessions_left=PARAMS['max_entry'] - n + 1, level=lvl, last=c[-1],
                  below_level_pct=(c[-1] / lvl - 1) * 100, atr_pct=atr, size_pct_if_triggered=amt / eq * 100, size_L=amt / 1e5))
W = pd.DataFrame(w).sort_values('below_level_pct', ascending=False)
print(W.round(2).to_string(index=False))
print(f'\n{len(W)} IPOs on the watchlist | within 5% of their level: {(W.below_level_pct > -5).sum()} | within 10%: {(W.below_level_pct > -10).sum()}')
W.to_csv(os.path.join(ROOT, 'results', 'watchlist_latest.csv'), index=False)
pd.DataFrame(rows).to_csv(os.path.join(ROOT, 'results', 'open_positions_latest.csv'), index=False)
