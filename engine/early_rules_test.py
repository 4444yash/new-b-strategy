"""Portfolio tests of rules built on what really separates winners from losers (results/winner_loser_profile.txt).

 a. FAILED-BREAKOUT EXIT: at the close of the entry day, sell if close < fill x (1 - x) or close is in the bottom
    part of the day's range.
 b. CONFIRM AT CLOSE: no buy-stop; buy at the close of the first day (from day 4, within 180) that CLOSES above LEVEL.
 c. EARLY NO-PROGRESS EXIT: sell at the close k sessions after entry if still below the entry price.
 d. CROWDING: skip a signal if there were >= N other IPO breakouts in the previous 30 calendar days.
All exits/entries at prices known at that moment; 0.25% cost per side; same vol-scaled 15% x 6 sizing.
Selection 2018-23, confirmation 2024-26. Output: results/early_rules_test.txt
"""
import os
import numpy as np, pandas as pd
from new_b_engine import (load_universe, generate_trades, Market, simulate, summarize, vol_scaled, liquidity_capped,
                          _atr_pct, COST_SIDE, PARAMS, ROOT)

STOP, TRAIL, MAXE = PARAMS['stop'], PARAMS['trail'], PARAMS['max_entry']
lines = []
def p(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); lines.append(s)

data = load_universe(); T0 = generate_trades(data); mkt = Market(data)
SIZING = liquidity_capped(vol_scaled(0.15, 0.30, 0.05), 0.05); SLOTS = 6


def path(o, l, c, j, px, start_trail_next=True):
    sl = px * (1 - STOP); best = px
    for k in range(j, len(c)):
        if k > j and o[k] <= sl: return k, o[k], 'stop-gap'
        if l[k] <= sl and k > j - (0 if start_trail_next else 1): return k, sl, 'stop'
        best = max(best, c[k])
        if k > j and c[k] < (1 - TRAIL) * best: return k, c[k], 'trail'
    return len(c) - 1, c[-1], 'open'


def with_exit(T, i, k, px, why):
    d = data[T.at[i, 'symbol']]
    T.at[i, 'exit_idx'] = k; T.at[i, 'exit'] = d.date[k]; T.at[i, 'exit_px'] = px; T.at[i, 'reason'] = why
    T.at[i, 'hold'] = k - T.at[i, 'entry_idx']
    T.at[i, 'ret'] = (px / T.at[i, 'entry_px'] - 1) * 100 - 2 * COST_SIDE * 100


def rule_a(x, loc):
    T = T0.copy(); n = 0
    for i, t in T.iterrows():
        d = data[t.symbol]; j = t.entry_idx; c, h, l = d.close.values, d.high.values, d.low.values
        if t.exit_idx == j:
            continue                     # already stopped out on the entry day
        cl = (c[j] - l[j]) / (h[j] - l[j]) if h[j] > l[j] else 0.5
        if c[j] < t.entry_px * (1 - x) or cl < loc:
            with_exit(T, i, j, c[j], 'failed-bday'); n += 1
    return T, n


def rule_b(min_loc=0.0):
    rows = []
    for s, d in data.items():
        o, h, l, c = (d[x].values for x in ['open', 'high', 'low', 'close'])
        level = h[:3].max(); last = min(len(c), MAXE + 1)
        j = next((k for k in range(3, last) if c[k] > level and ((c[k] - l[k]) / (h[k] - l[k]) if h[k] > l[k] else 1) >= min_loc), None)
        if j is None:
            continue
        px = c[j]; sl = px * (1 - STOP); best = px
        for k in range(j + 1, len(c)):
            if o[k] <= sl: xi, xp, why = k, o[k], 'stop-gap'; break
            if l[k] <= sl: xi, xp, why = k, sl, 'stop'; break
            best = max(best, c[k])
            if c[k] < (1 - TRAIL) * best: xi, xp, why = k, c[k], 'trail'; break
        else:
            xi, xp, why = len(c) - 1, c[-1], 'open'
        rows.append(dict(symbol=s, list_date=d.date[0], level=level, entry_idx=j, entry=d.date[j], entry_px=px, exit_idx=xi,
                         exit=d.date[xi], exit_px=xp, reason=why, hold=xi - j, ret=(xp / px - 1) * 100 - 2 * COST_SIDE * 100,
                         atr_pct=_atr_pct(h, l, c, j + 1),   # ATR including the entry bar (we buy at its close)
                         tv_med20=float(np.median((d.volume * d.close).values[max(0, j - 19):j + 1]))))
    T = pd.DataFrame(rows); T['in_sample'] = T.list_date < pd.Timestamp('2024-01-01')
    # the entry happens at the close: exits are only possible from the next bar, so an exit on the entry day is impossible
    # and simulate's same-day exit branch never fires; the sim enters before marking to market, which is right for a close fill
    return T


def rule_c(k_days):
    T = T0.copy(); n = 0
    for i, t in T.iterrows():
        d = data[t.symbol]; k = t.entry_idx + k_days
        if t.exit_idx > k and k < len(d) and d.close.values[k] < t.entry_px:
            with_exit(T, i, k, d.close.values[k], f'no-progress-{k_days}d'); n += 1
    return T, n


def rule_d(N):
    T = T0.copy()
    cnt = T.entry.map(lambda e: ((T0.entry < e) & (T0.entry >= e - pd.Timedelta(days=30))).sum())
    return T[cnt < N].reset_index(drop=True), int((cnt >= N).sum())


def show(name, T, note=''):
    s = summarize(simulate(T.reset_index(drop=True), mkt, SIZING, SLOTS)[0])
    p(f'{name:40s} CAGR {s["CAGR"]:5.1f} DD {s["maxDD"]:6.1f} Calmar {s["Calmar"]:4.2f} | 18-23 {s["CAGR_2018_23"]:5.1f} DD {s["DD_2018_23"]:6.1f} | '
      f'24-26 {s["CAGR_2024_26"]:5.1f} DD {s["DD_2024_26"]:6.1f} | signal mean {T.ret.mean():5.1f}% {note}')

p('=== FROZEN ==='); show('frozen', T0)
p('\n=== a. FAILED-BREAKOUT EXIT AT THE ENTRY-DAY CLOSE ===')
for x, loc in [(0.0, 0), (0.02, 0), (0.04, 0), (0.06, 0), (1, 0.2), (1, 0.3), (0.02, 0.2)]:
    T, n = rule_a(x, loc)
    show(f'close < fill-{x:.0%}' if x < 1 else f'close loc < {loc}', T, f'| exits {n}') if loc == 0 or x == 1 else \
        show(f'close < fill-{x:.0%} or loc < {loc}', T, f'| exits {n}')
p('\n=== b. BUY AT THE CLOSE OF A CONFIRMED BREAKOUT (instead of the buy-stop) ===')
for loc in [0.0, 0.5, 0.7]:
    T = rule_b(loc); show(f'close > LEVEL, close loc >= {loc}', T, f'| signals {len(T)}')
p('\n=== c. EARLY NO-PROGRESS EXIT ===')
for k in [1, 2, 3, 5, 10, 15]:
    T, n = rule_c(k); show(f'below entry after {k} sessions -> sell', T, f'| exits {n}')
p('\n=== d. SKIP WHEN THE IPO MARKET IS CROWDED ===')
for N in [4, 6, 8, 10, 12]:
    T, n = rule_d(N); show(f'skip if >= {N} breakouts in 30 days', T, f'| skipped {n}')

open(os.path.join(ROOT, 'results', 'early_rules_test.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
