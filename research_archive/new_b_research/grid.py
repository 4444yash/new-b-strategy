"""
Permutation grid: entry base x trigger x trailing exit x initial stop.
Selection is done ONLY on listings before 2024 (IS); 2024+ listings (OOS) are reported, never used to choose.
One trade per IPO (like the current strategy). Costs 0.5% round trip.
"""
import sys, itertools, time
import numpy as np, pandas as pd
import ten
from ten import stocks, by_sym, SPLIT, make_trade
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40); pd.set_option('display.max_rows', 200)

for s in stocks:
    c = pd.Series(s.c)
    s.sma21 = c.rolling(21, min_periods=1).mean().values
    s.sma50 = c.rolling(50, min_periods=1).mean().values
    s.sma10 = c.rolling(10, min_periods=1).mean().values


# ------------------------------------------------------------------ entry bases
def ref_level(s, ref):
    """(level, first bar the trigger may fire). Levels are known before 'start'."""
    w1 = s.w1
    if ref == 'LO':  return s.o[0], 1
    if ref == 'LC':  return s.c[0], 1
    if ref == 'LH':  return s.h[0], 1
    if ref == 'D2H': return s.h[:2].max(), 2
    if ref == 'D3H': return s.h[:3].max(), 3
    if ref == 'W1C': return s.c[w1], w1 + 1
    if ref == 'W1H': return s.h[:w1 + 1].max(), w1 + 1
    raise ValueError(ref)


def entry(s, ref, trig):
    """returns (signal_idx, entry_idx, entry_px) or None"""
    n = len(s.c)
    if ref == 'LIST':                       # buy the listing-day open, no condition
        return -1, 0, s.o[0]
    if ref == 'AVWAP':                      # first strong green close above the anchored VWAP from listing
        for i in range(1, n - 1):
            c, o, lv = s.c[i], s.o[i], s.avwap[i]
            if c > lv and c > o and (c - lv) / (c - o) >= 0.2 and s.c[i - 1] <= s.avwap[i - 1]:
                return i, i + 1, s.o[i + 1]
            if i == 1 and c > lv and c > o:  # already above on day 2 with a green candle
                return i, i + 1, s.o[i + 1]
        return None
    lv, start = ref_level(s, ref)
    if trig == 'close':                     # production rule: green close above level, >=20% of body above it
        for i in range(start, n - 1):
            c, o = s.c[i], s.o[i]
            if c > lv and c > o and (c - lv) / (c - o) >= 0.20:
                return i, i + 1, s.o[i + 1]
    else:                                   # 'stop': buy-stop resting at the level, filled intraday
        for j in range(start, n):
            if s.h[j] > lv:
                return j - 1, j, max(s.o[j], lv)
    return None


# ------------------------------------------------------------------ exits
CLOSE_LINES = {'ST2': lambda s: s.st[2.0], 'ST3': lambda s: s.st[3.0], 'EMA10': lambda s: s.ema10,
               'EMA21': lambda s: s.ema21, 'SMA10': lambda s: s.sma10, 'SMA21': lambda s: s.sma21,
               'SMA50': lambda s: s.sma50, 'AVWAP': lambda s: s.avwap}


def exit_(s, ei, px, sl, trail):
    o, h, l, c = s.o, s.h, s.l, s.c
    stop = px * (1 - sl / 100)
    line = CLOSE_LINES[trail](s) if trail in CLOSE_LINES else None
    hh, maxc = px, px
    for k in range(ei, len(c)):
        if k > ei and o[k] <= stop:
            return k, o[k], 'stop-gap'
        if l[k] <= stop:
            return k, stop, 'stop' if stop <= px * (1 - sl / 100) + 1e-9 else 'trail-stop'
        hh = max(hh, h[k]); maxc = max(maxc, c[k])
        if k > ei:
            if line is not None and c[k] < line[k]:
                return k, c[k], 'trail'
            if trail.startswith('PCT') and c[k] < (1 - int(trail[3:]) / 100) * maxc:
                return k, c[k], 'trail'
            if trail == 'ST2>EMA21':        # Supertrend until +30% close, then the looser EMA21
                ln = s.ema21 if maxc >= px * 1.30 else s.st[2.0]
                if c[k] < ln[k]:
                    return k, c[k], 'trail'
        # intraday trailing stops (computed at this close, active from the next bar)
        if trail == 'CHAND3':
            stop = max(stop, hh - 3 * s.atr14[k])
        elif trail == 'LOW10' and k + 1 < len(c):
            stop = max(stop, s.low10[k + 1])   # lowest low of bars k-9..k
    return len(c) - 1, c[-1], 'open'


def run_combo(ref, trig, trail, sl):
    out = []
    for s in stocks:
        e = entry(s, ref, trig)
        if not e: continue
        si, ei, px = e
        if ei >= len(s.c): continue
        ex, xp, why = exit_(s, ei, px, sl, trail)
        t = make_trade(s, si, ei, xp, ex, why, px)
        t['already_up'] = (px / s.o[0] - 1) * 100
        out.append(t)
    T = pd.DataFrame(out)
    T['entry_dt'] = pd.to_datetime(T.entry_date); T['exit_dt'] = pd.to_datetime(T.exit_date)
    T['IS'] = pd.to_datetime(T.list_date) < SPLIT
    return T


def tstats(T):
    r = T.ret.values
    if len(r) == 0: return {}
    rs = np.sort(r)
    g, ls = r[r > 0].sum(), -r[r < 0].sum()
    gx = np.sort(r[r > 0])[:-10].sum() if (r > 0).sum() > 10 else 0
    return {'n': len(r), 'mean%': r.mean(), 'median%': np.median(r), 'win%': (r > 0).mean() * 100,
            'PF': g / ls if ls else np.inf, 'PFx10': gx / ls if ls else np.inf,
            'avg_loss%': r[r < 0].mean(), 'worst%': r.min(), 'hold': T.hold.median(),
            'pre_move%': T.already_up.median(), 'top10share%': rs[-10:].sum() / r.sum() * 100 if r.sum() > 0 else np.nan}


REFS = [('LIST', '-'), ('AVWAP', 'close')] + [(r, t) for r in ['LO', 'LC', 'LH', 'D2H', 'D3H', 'W1C', 'W1H'] for t in ['close', 'stop']]
TRAILS = ['ST2', 'ST3', 'ST2>EMA21', 'EMA10', 'EMA21', 'SMA10', 'SMA21', 'SMA50', 'AVWAP', 'CHAND3', 'LOW10', 'PCT20']
SLS = [7, 10, 12, 15]

if __name__ == '__main__':
    t0 = time.time(); rows = []; store = {}
    for (ref, trig), trail, sl in itertools.product(REFS, TRAILS, SLS):
        T = run_combo(ref, trig, trail, sl)
        key = (ref, trig, trail, sl); store[key] = T
        a, b = tstats(T[T.IS]), tstats(T[~T.IS])
        rows.append({'entry': ref, 'trig': trig, 'trail': trail, 'sl': sl,
                     **{f'IS_{k}': v for k, v in a.items()}, **{f'OOS_{k}': v for k, v in b.items()}})
    G = pd.DataFrame(rows)
    G.to_csv('grid_results.csv', index=False)
    pd.to_pickle(store, 'grid_trades.pkl')
    print(f'{len(G)} combos in {time.time() - t0:.0f}s')
