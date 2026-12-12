"""
Ten structurally different post-IPO strategies + 2 references, same universe/costs/fill rules.

Fill conventions (daily bars, causal):
  * "next open"  : signal on bar i's close -> buy at bar i+1 open
  * "buy-stop"   : order resting above a level on bar i+1 -> filled at max(open, level) if high >= level
  * stops        : intraday touch -> fill at stop; gap through -> fill at open; checked from the entry bar
  * close exits  : decided and filled at that bar's close
  * initial risk capped at 20% (stop floored at entry*0.80); trade skipped if open is already below stop
Signals only within the first 120 bars after listing (the post-IPO window); re-entry allowed after an exit.
"""
import sys, os
import numpy as np, pandas as pd
import engine as E
from engine import load_universe, backtest, sig_w1close, sig_listing_open, make_trade

ROOT, BENCH = sys.argv[1], sys.argv[2]
SPLIT = pd.Timestamp('2024-01-01')
WIN = 120
stocks = load_universe(ROOT)
by_sym = {s.sym: s for s in stocks}


# ------------------------------------------------------------------ indicators
def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().values


def watr(h, l, c, n):
    tr = np.empty(len(c)); tr[0] = h[0] - l[0]
    tr[1:] = np.maximum.reduce([h[1:] - l[1:], abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])])
    return pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().values


def rsi(c, n):
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.clip(d, 0, None)).ewm(alpha=1 / n, adjust=False).mean().values
    dn = pd.Series(np.clip(-d, 0, None)).ewm(alpha=1 / n, adjust=False).mean().values
    return 100 - 100 / (1 + up / np.where(dn == 0, 1e-12, dn))


def prior_min(x, n): return pd.Series(x).shift(1).rolling(n, min_periods=1).min().values
def prior_max(x, n): return pd.Series(x).shift(1).rolling(n, min_periods=1).max().values


for s in stocks:
    h, l, c, v = s.h, s.l, s.c, s.v
    s.ema10, s.ema21 = ema(c, 10), ema(c, 21)
    s.atr14, s.atr20 = watr(h, l, c, 14), watr(h, l, c, 20)
    s.rsi3 = rsi(c, 3)
    tp = (h + l + c) / 3
    cv = np.cumsum(v)
    s.avwap = np.cumsum(tp * v) / np.where(cv == 0, np.nan, cv)
    s.low5, s.low10, s.low20 = prior_min(l, 5), prior_min(l, 10), prior_min(l, 20)
    s.hh20 = prior_max(h, 20)
    s.hh_to_date = np.maximum.accumulate(h)
    s.rng = h - l


# ------------------------------------------------------------------ generic trade engine
def run(s, ei, px, stop, close_exit=None, trail=None, max_hold=None):
    """close_exit(k, st) -> bool ; trail(k, st) -> new stop candidate (applies from next bar)."""
    o, h, l, c = s.o, s.h, s.l, s.c
    stop = max(stop, px * 0.80)
    st = {'hh': px, 'ei': ei, 'px': px}
    for k in range(ei, len(c)):
        if k > ei and o[k] <= stop:
            return k, o[k], 'stop-gap'
        if l[k] <= stop:
            return k, stop, 'stop'
        st['hh'] = max(st['hh'], h[k])
        if k > ei and close_exit is not None and close_exit(k, st):
            return k, c[k], 'exit'
        if max_hold and k - ei >= max_hold:
            return k, c[k], 'time'
        if trail is not None:
            stop = max(stop, trail(k, st))
    return len(c) - 1, c[-1], 'open'


def scan(s, signal, exit_kw_fn, start=1, end=WIN):
    """signal(s, i) -> (entry_idx, entry_px, init_stop) or None. Re-entry after exit allowed."""
    out, i = [], start
    while i <= min(end, len(s.c) - 2):
        sg = signal(s, i)
        if not sg:
            i += 1; continue
        ei, px, stop = sg
        if ei >= len(s.c) or px <= stop:
            i += 1; continue
        ex, xp, why = run(s, ei, px, stop, **exit_kw_fn(s))
        out.append(make_trade(s, i, ei, xp, ex, why, px))
        i = ex + 1
    return out


def buy_stop(s, i, level):
    j = i + 1
    if j < len(s.c) and s.h[j] > level:
        return j, max(s.o[j], level)
    return None


# ------------------------------------------------------------------ the 10 strategies
# S1 Pocket-pivot volume thrust (accumulation): up-day, close in top 30% of range, volume above every
#    down-day volume of the prior 10 bars and >= 1.5x 10-bar avg, close above EMA10. Exit: close < EMA21.
def s1_sig(s, i):
    if i < 5: return None
    c, o, h, l, v = s.c, s.o, s.h, s.l, s.v
    lo = max(1, i - 10)
    if not (c[i] > c[i - 1] and h[i] > l[i] and (c[i] - l[i]) / (h[i] - l[i]) >= 0.7 and c[i] > s.ema10[i]):
        return None
    downs = [v[j] for j in range(lo, i) if c[j] < c[j - 1]]
    if not downs or v[i] <= max(downs) or v[i] < 1.5 * v[lo:i].mean():
        return None
    return i + 1, s.o[i + 1], s.l[i]
S1 = (s1_sig, lambda s: dict(close_exit=lambda k, st: s.c[k] < s.ema21[k]))


# S2 Volatility-contraction base breakout (VCP): last 10 bars range <= 12% and base high within 15% of
#    the IPO high-to-date; buy-stop above base high. Stop: base low. Exit: chandelier (highest high - 3 ATR14).
def s2_sig(s, i):
    if i < 15: return None
    bh, bl = s.h[i - 9:i + 1].max(), s.l[i - 9:i + 1].min()
    if (bh - bl) / bh > 0.12 or bh < 0.85 * s.hh_to_date[i]:
        return None
    f = buy_stop(s, i, bh)
    return (f[0], f[1], bl) if f else None
S2 = (s2_sig, lambda s: dict(trail=lambda k, st: st['hh'] - 3 * s.atr14[k]))


# S3 Capitulation reversal (contrarian): >= 25% below IPO high-to-date, RSI(3) < 15 yesterday,
#    today closes above yesterday's high. Stop: 5-bar low. Exit: close < prior 10-bar low.
def s3_sig(s, i):
    if i < 5: return None
    if s.c[i] > 0.75 * s.hh_to_date[i] or s.rsi3[i - 1] >= 15 or s.c[i] <= s.h[i - 1]:
        return None
    return i + 1, s.o[i + 1], s.l[i - 4:i + 1].min()
S3 = (s3_sig, lambda s: dict(close_exit=lambda k, st: s.c[k] < s.low10[k]))


# S4 Anchored-VWAP reclaim (institutional cost basis since listing): close back above the listing AVWAP
#    after >= 5 closes below it. Stop: low of the below-AVWAP stretch. Exit: close < AVWAP.
def s4_sig(s, i):
    if i < 6: return None
    if not (s.c[i] > s.avwap[i] and all(s.c[j] < s.avwap[j] for j in range(i - 5, i))):
        return None
    return i + 1, s.o[i + 1], s.l[i - 5:i + 1].min()
S4 = (s4_sig, lambda s: dict(close_exit=lambda k, st: s.c[k] < s.avwap[k]))


# S6 Gap-and-go (news / demand shock): open >= 3% above prior day's HIGH -> buy at that open.
#    Stop: prior day's high (gap fill). Exit: close < prior 10-bar low.
def s6_sig(s, i):
    j = i + 1
    if i < 1 or j >= len(s.c) or s.o[j] < 1.03 * s.h[i]:
        return None
    return j, s.o[j], s.h[i]
S6 = (s6_sig, lambda s: dict(close_exit=lambda k, st: s.c[k] < s.low10[k]))


# S7 Turtle / Donchian: buy-stop above the prior 20-bar high (needs 20 bars of history).
#    Stop: entry - 2 ATR20. Exit: close < prior 10-bar low.
def s7_sig(s, i):
    if i < 20: return None
    f = buy_stop(s, i, s.hh20[i + 1] if i + 1 < len(s.c) else np.inf)
    return (f[0], f[1], f[1] - 2 * s.atr20[i]) if f else None
S7 = (s7_sig, lambda s: dict(close_exit=lambda k, st: s.c[k] < s.low10[k]))


# S8 EMA trend pullback (buy the dip in an uptrend): EMA10 > EMA21, low touches EMA10, close green above
#    EMA21. Stop: pullback bar low. Exit: EMA10 crosses below EMA21.
def s8_sig(s, i):
    if i < 15: return None
    if not (s.ema10[i] > s.ema21[i] and s.l[i] <= s.ema10[i] and s.c[i] > s.ema21[i] and s.c[i] > s.o[i]):
        return None
    return i + 1, s.o[i + 1], s.l[i]
S8 = (s8_sig, lambda s: dict(close_exit=lambda k, st: s.ema10[k] < s.ema21[k]))


# S9 Anchor lock-in expiry absorption (event-driven): one week after the 30-day and 90-day anchor unlocks,
#    buy if price is above its pre-unlock close AND above the listing open (supply was absorbed).
#    Stop: low of the unlock week. Exit: close < prior 20-bar low.
def s9_trades(s):
    out, last_exit = [], -1
    for days in (30, 90):
        u = int(np.searchsorted(s.dates, s.dates[0] + np.timedelta64(days, 'D')))
        sig = u + 4
        if u < 1 or sig + 1 >= len(s.c) or sig <= last_exit:
            continue
        if s.c[sig] > s.c[u - 1] and s.c[sig] > s.o[0]:
            ei, px, stop = sig + 1, s.o[sig + 1], s.l[u:sig + 1].min()
            if px <= stop:
                continue
            ex, xp, why = run(s, ei, px, stop, close_exit=lambda k, st: s.c[k] < s.low20[k])
            out.append(make_trade(s, sig, ei, xp, ex, why, px)); last_exit = ex
    return out


# S10 NR7 inside-bar squeeze in an uptrend: narrowest range of 7 bars AND inside bar AND close > EMA21;
#     buy-stop above its high. Stop: its low. Exit: Parabolic SAR (0.02 / 0.02 / 0.20) from entry.
def s10_sig(s, i):
    if i < 8: return None
    if not (s.rng[i] == s.rng[i - 6:i + 1].min() and s.h[i] <= s.h[i - 1] and s.l[i] >= s.l[i - 1]
            and s.c[i] > s.ema21[i]):
        return None
    f = buy_stop(s, i, s.h[i])
    return (f[0], f[1], s.l[i]) if f else None


def psar_trail(s):
    def tr(k, st):
        if 'sar' not in st:
            st.update(sar=s.l[st['ei'] - 1], af=0.02, ep=s.h[k])
        if s.h[k] > st['ep']:
            st['ep'] = s.h[k]; st['af'] = min(0.20, st['af'] + 0.02)
        st['sar'] = st['sar'] + st['af'] * (st['ep'] - st['sar'])
        return min(st['sar'], s.l[k])  # SAR never above the bar's low
    return tr
S10 = (s10_sig, lambda s: dict(trail=psar_trail(s)))


# S5 Relative-strength rotation (cross-sectional): every Friday rank IPOs aged 10-126 bars by return since
#    listing open minus Smallcap-250 return over the same span. Hold the top 5 (enter next open); drop when
#    rank > 10 or age > 126 bars (exit next open). 15% intraday catastrophe stop.
def s5_trades():
    sc = pd.read_csv(os.path.join(BENCH, 'smallcap250.csv'))
    sc['date'] = pd.to_datetime(sc.iloc[:, 0]).dt.tz_localize(None).dt.normalize()
    sc = sc.set_index('date')['close']
    fridays = sc.groupby(sc.index.to_period('W-FRI')).apply(lambda x: x.index[-1]).values
    sc_list = {s.sym: sc.loc[:s.list_date].iloc[-1] if len(sc.loc[:s.list_date]) else np.nan for s in stocks}
    held, out = {}, []

    def close_pos(sym, k, px, why):
        p = held.pop(sym); s = by_sym[sym]
        out.append(make_trade(s, p['sig'], p['ei'], px, k, why, p['px']))

    for D in pd.to_datetime(fridays):
        if D < pd.Timestamp('2018-01-01'):
            continue
        Dn = np.datetime64(D)
        # catastrophe stops since last check
        for sym in list(held):
            s, p = by_sym[sym], held[sym]
            j = np.searchsorted(s.dates, Dn, side='right') - 1
            for k in range(p['chk'], j + 1):
                if k > p['ei'] and s.o[k] <= p['stop']:
                    close_pos(sym, k, s.o[k], 'stop-gap'); break
                if s.l[k] <= p['stop']:
                    close_pos(sym, k, p['stop'], 'stop'); break
            else:
                p['chk'] = j + 1
        scores = []
        for s in stocks:
            j = np.searchsorted(s.dates, Dn, side='right') - 1
            if j < 10 or j > 126 or (Dn - s.dates[j]) > np.timedelta64(4, 'D'):
                continue
            scv = sc.loc[:D].iloc[-1]
            scores.append((((s.c[j] / s.o[0]) - (scv / sc_list[s.sym])) * 100, s.sym, j))
        scores.sort(reverse=True)
        rank = {sym: r for r, (_, sym, _) in enumerate(scores)}
        jmap = {sym: j for _, sym, j in scores}
        for sym in list(held):
            s = by_sym[sym]; j = np.searchsorted(s.dates, Dn, side='right') - 1
            if (rank.get(sym, 999) >= 10 or j >= 126) and j + 1 < len(s.c):
                close_pos(sym, j + 1, s.o[j + 1], 'rotate')
        for sc_, sym, j in scores[:5]:
            if len(held) >= 5:
                break
            s = by_sym[sym]
            if sym in held or j + 1 >= len(s.c) or any(t['symbol'] == sym and t['exit_idx'] >= j for t in out):
                continue
            px = s.o[j + 1]
            held[sym] = {'sig': j, 'ei': j + 1, 'px': px, 'stop': px * 0.85, 'chk': j + 1}
    for sym in list(held):
        s = by_sym[sym]; close_pos(sym, len(s.c) - 1, s.c[-1], 'open')
    return pd.DataFrame(out)


def run_strategy(sig_exit=None, per_stock=None):
    rows = []
    for s in stocks:
        rows += per_stock(s) if per_stock else scan(s, sig_exit[0], sig_exit[1])
    return pd.DataFrame(rows)


STRATS = {
    'S1 Pocket-pivot volume thrust': lambda: run_strategy(S1),
    'S2 VCP tight-base breakout': lambda: run_strategy(S2),
    'S3 Capitulation reversal (contrarian)': lambda: run_strategy(S3),
    'S4 Anchored-VWAP reclaim': lambda: run_strategy(S4),
    'S5 Relative-strength rotation (top 5)': s5_trades,
    'S6 Gap-and-go': lambda: run_strategy(S6),
    'S7 Turtle 20/10 Donchian': lambda: run_strategy(S7),
    'S8 EMA10/21 trend pullback': lambda: run_strategy(S8),
    'S9 Anchor lock-in absorption': lambda: run_strategy(per_stock=s9_trades),
    'S10 NR7 inside-bar + Parabolic SAR': lambda: run_strategy(S10),
    'R1 reference: current strategy': lambda: backtest(stocks, sig_w1close, dict(sl_pct=7.0, st_mult=2.0)),
    'R2 reference: buy listing open, hold 63 bars': lambda: run_strategy(per_stock=lambda s: [
        make_trade(s, -1, 0, s.c[min(63, len(s.c) - 1)], min(63, len(s.c) - 1), 'time', s.o[0])]),
}
