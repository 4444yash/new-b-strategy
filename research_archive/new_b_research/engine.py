"""
Common backtest engine for post-IPO asymmetric strategies.
All signals are causal: decided on bar i's close (or known before bar i's open), filled at bar i+1 open
(or listing open for listing-day entries). Stops: intraday touch fills at stop, gap through fills at open.
"""
import os
import numpy as np, pandas as pd

COST_RT = 0.5  # % round trip (brokerage + STT + stamp + slippage, approximate)


def supertrend_lower(h, l, c, period=10, mult=2.0):
    """Same recursion as the project's engine (lower band, bullish side)."""
    n = len(c)
    tr = np.empty(n); tr[0] = h[0] - l[0]
    tr[1:] = np.maximum.reduce([h[1:] - l[1:], abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])])
    atr = pd.Series(tr).rolling(period, min_periods=1).mean().values
    bl = (h + l) / 2 - mult * atr
    fl = bl.copy()
    for k in range(1, n):
        fl[k] = bl[k] if (bl[k] > fl[k - 1] or c[k - 1] < fl[k - 1]) else fl[k - 1]
    return fl


def supertrend_full(h, l, c, period=10, mult=2.0):
    """Classic Supertrend line (direction-switching), as used in research_archive/run_*_evaluation.py."""
    n = len(c)
    tr = np.empty(n); tr[0] = h[0] - l[0]
    tr[1:] = np.maximum.reduce([h[1:] - l[1:], abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])])
    atr = pd.Series(tr).ewm(alpha=1.0 / period, adjust=False).mean().values  # Wilder, as in research code
    hl2 = (h + l) / 2
    ub, lb = hl2 + mult * atr, hl2 - mult * atr
    fu, fl = ub.copy(), lb.copy()
    st = np.empty(n); dirn = np.ones(n)
    st[0] = fl[0]
    for i in range(1, n):
        fu[i] = ub[i] if (ub[i] < fu[i - 1] or c[i - 1] > fu[i - 1]) else fu[i - 1]
        fl[i] = lb[i] if (lb[i] > fl[i - 1] or c[i - 1] < fl[i - 1]) else fl[i - 1]
        if dirn[i - 1] == 1:
            dirn[i] = -1 if c[i] < fl[i] else 1
        else:
            dirn[i] = 1 if c[i] > fu[i] else -1
        st[i] = fl[i] if dirn[i] == 1 else fu[i]
    return st


class Stock:
    def __init__(self, sym, cohort, path):
        d = pd.read_csv(path)
        d['dt'] = pd.to_datetime(d['date']).dt.normalize()
        d = d.dropna(subset=['open', 'high', 'low', 'close']).reset_index(drop=True)
        # drop one-bar spike-and-revert bars (unadjusted muhurat-session prints, e.g. INDIAMART 2019-10-27)
        c_ = d.close.values
        if len(c_) >= 3:
            r1, r2 = c_[1:-1] / c_[:-2], c_[2:] / c_[1:-1]
            bad = np.where(((r1 > 1.4) & (r2 < 0.72)) | ((r1 < 0.72) & (r2 > 1.4)))[0] + 1
            d = d.drop(index=bad).reset_index(drop=True)
        self.sym, self.cohort, self.d = sym, cohort, d
        self.dates = d.dt.values
        self.o, self.h, self.l, self.c = (d[x].values.astype(float) for x in ['open', 'high', 'low', 'close'])
        self.v = d['volume'].values.astype(float)
        wk = d.dt.dt.to_period('W-FRI')
        self.w1 = int(np.where(wk == wk.iloc[0])[0][-1])
        self.st = {m: supertrend_lower(self.h, self.l, self.c, 10, m) for m in (2.0, 3.0)}  # = production engine
        self.low20 = pd.Series(self.l).shift(1).rolling(20, min_periods=1).min().values
        self.list_date = d.dt.iloc[0]


def load_universe(root):
    uni = pd.read_csv(os.path.join(root, 'data/manifests/master_symbol_universe.csv'))
    uni = uni[uni.has_daily_data & (uni.cohort != 'Unknown')]
    uni = uni[pd.to_datetime(uni.first_date) >= '2017-06-01']
    out = []
    for _, u in uni.iterrows():
        s = Stock(u.symbol, u.cohort, os.path.join(root, u.daily_file))
        if len(s.c) >= 10:
            out.append(s)
    return out


# ---------------------------------------------------------------- entries
def sig_w1close(s, max_day=None, body=0.20):
    """Current strategy (production engine): first bar from week 2 with close > week-1 Friday close,
    bullish, and >= 20% of the real body above the reference. Entry next open."""
    ref = s.c[s.w1]
    last = len(s.c) - 1 if max_day is None else min(len(s.c) - 1, max_day + 1)
    for i in range(s.w1 + 1, last):
        c, o = s.c[i], s.o[i]
        if c > ref and c > o and (c - ref) / (c - o) >= body:
            return i, i + 1
    return None


def sig_listing_open(s):
    return -1, 0  # decided before listing (pre-open order); fill at listing open


def sig_day2_open(s):
    return 0, 1 if len(s.c) > 1 else None


def sig_ipo_high(s, max_day=40, min_day=1):
    """First close above the highest high since listing (within max_day bars)."""
    for i in range(min_day, min(len(s.c) - 1, max_day + 1)):
        if s.c[i] > s.h[:i].max():
            return i, i + 1
    return None


def sig_w1_high(s, max_day=40):
    """First close above the week-1 high (fixed level), from week 2, within max_day bars."""
    ref = s.h[:s.w1 + 1].max()
    for i in range(s.w1 + 1, min(len(s.c) - 1, max_day + 1)):
        if s.c[i] > ref:
            return i, i + 1
    return None


# ---------------------------------------------------------------- exits
def run_exit(s, ei, entry_px, sl_pct=7.0, st_mult=2.0, be_trigger=None, time_stop=None,
             ratchet=None, max_hold=None, min_hold_close_exit=1, ratchet_mode='low20'):
    """
    Returns (exit_idx, exit_px, reason).
    sl_pct     : initial hard stop % below entry (intraday; gap -> open)
    st_mult    : Supertrend(10, m) close exit (from 2nd bar of the trade)
    be_trigger : once a CLOSE is >= +be_trigger %, stop moves to entry (breakeven)
    time_stop  : (N, x): at close of trade day N, exit if close < entry*(1+x/100)
    ratchet    : once a CLOSE is >= +ratchet %, trailing switches from Supertrend to 20-day lowest low
    max_hold   : exit on close after this many bars
    """
    c, h, l, o = s.c, s.h, s.l, s.o
    st = s.st[st_mult]
    stop = entry_px * (1 - sl_pct / 100)
    max_close = entry_px
    ratchet_on = False
    for k in range(ei, len(c)):
        if k > ei and o[k] <= stop:
            return k, o[k], 'stop-gap'
        if l[k] <= stop:
            return k, stop, 'stop'
        held = k - ei
        if held >= min_hold_close_exit:
            trail = (s.low20[k] if ratchet_mode == 'low20' else s.st[3.0][k]) if ratchet_on else st[k]
            if c[k] < trail:
                return k, c[k], 'trail'
            if time_stop and held == time_stop[0] and c[k] < entry_px * (1 + time_stop[1] / 100):
                return k, c[k], 'time'
            if max_hold and held >= max_hold:
                return k, c[k], 'maxhold'
        max_close = max(max_close, c[k])
        if be_trigger and max_close >= entry_px * (1 + be_trigger / 100):
            stop = max(stop, entry_px)
        if ratchet and max_close >= entry_px * (1 + ratchet / 100):
            ratchet_on = True
    return len(c) - 1, c[-1], 'open'


def make_trade(s, sig_idx, ei, xp, ex, reason, entry_px, legs=None):
    gross = (xp / entry_px - 1) * 100
    return {'symbol': s.sym, 'cohort': s.cohort, 'list_date': s.list_date,
            'signal_idx': sig_idx, 'entry_idx': ei, 'entry_date': s.dates[ei], 'entry_px': entry_px,
            'exit_idx': ex, 'exit_date': s.dates[ex], 'exit_px': xp, 'reason': reason,
            'hold': ex - ei, 'gross': gross, 'ret': gross - COST_RT,
            'peak': (s.h[ei:ex + 1].max() / entry_px - 1) * 100, 'legs': legs}


def backtest(stocks, signal_fn, exit_kw, regime_fn=None):
    trades = []
    for s in stocks:
        sg = signal_fn(s)
        if not sg:
            continue
        si, ei = sg
        if ei >= len(s.c):
            continue
        if regime_fn is not None and not regime_fn(s, ei):
            continue
        px = s.o[ei]
        ex, xp, why = run_exit(s, ei, px, **exit_kw)
        trades.append(make_trade(s, si, ei, xp, ex, why, px))
    return pd.DataFrame(trades)


def backtest_pyramid(stocks, add_fn, exit_kw, regime_fn=None, first_frac=0.5):
    """
    Probe-and-add: buy `first_frac` of a full slot at listing open; add the rest when add_fn fires
    (if still in the trade). Stop = sl% below the AVERAGE entry after the add; trail on whole position.
    Return is on the FULL slot (unused part earns 0), i.e. comparable to a 1-slot trade.
    """
    trades = []
    for s in stocks:
        ei = 0
        if regime_fn is not None and not regime_fn(s, ei):
            continue
        p1 = s.o[0]
        ex, xp, why = run_exit(s, ei, p1, **exit_kw)
        add = add_fn(s)
        if add and add[1] <= ex:
            ai = add[1]
            p2 = s.o[ai]
            avg = first_frac * p1 + (1 - first_frac) * p2
            # re-run exit from the add bar with stop relative to average price, keep trail state simple
            ex2, xp2, why2 = run_exit(s, ai, avg, **exit_kw)
            # leg1 could have been stopped on the add bar itself only if low<=p1 stop; run_exit from ai handles whole pos
            ex, xp, why = ex2, xp2, why2
            gross = (first_frac * (xp / p1 - 1) + (1 - first_frac) * (xp / p2 - 1)) * 100
            cost = COST_RT  # full slot traded
            legs = 2
        else:
            gross = first_frac * (xp / p1 - 1) * 100
            cost = COST_RT * first_frac
            legs = 1
        t = make_trade(s, -1, 0, xp, ex, why, p1, legs)
        t['add_idx'] = add[1] if legs == 2 else None
        t['add_px'] = s.o[add[1]] if legs == 2 else None
        t['first_frac'] = first_frac
        t['gross'], t['ret'] = gross, gross - cost
        trades.append(t)
    return pd.DataFrame(trades)
