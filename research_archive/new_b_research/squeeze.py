"""
Post-listing squeeze strategies (volume dry-up / ATR contraction / TTM squeeze), first setup per IPO.

Reference "listing activity" = average of listing day + day 2 (volume, true range).
Box = last 5 bars (all from day 3 onward). Squeeze armed at bar i if:
   volume squeeze : mean volume of box <= vol_thr  * reference volume
   ATR squeeze    : mean true range of box <= atr_thr * reference true range
Breakout within 10 bars after arming:
   'close' trigger : close > box high (and volume >= 1.5x box avg volume if vol_confirm) -> next open
   'stop'  trigger : buy-stop at box high -> fill max(open, box high)
   disarm if a close is below the box low first.
Stop = box low (risk capped at 20%). Exits:
   E1 = current trail: close < Supertrend(10,2)          E2 = chandelier: highest high - 3*ATR14 (intraday)
Control V0 = same 5-bar box breakout with NO squeeze condition.
Signals only from day 6 to day 40 after listing. One trade per IPO (the first setup).
"""
import sys
import numpy as np, pandas as pd
import ten
from ten import stocks, run, make_trade, SPLIT, STRATS, ema
pd.set_option('display.width', 260); pd.set_option('display.max_columns', 40)
src = open('stage_e.py').read()
exec(src[src.index('def portfolio'):src.index('CUR = dict')])

for s in stocks:
    tr = np.empty(len(s.c)); tr[0] = s.h[0] - s.l[0]
    tr[1:] = np.maximum.reduce([s.h[1:] - s.l[1:], abs(s.h[1:] - s.c[:-1]), abs(s.l[1:] - s.c[:-1])])
    s.tr = tr
    # TTM squeeze (10-bar): Bollinger(10,2) inside Keltner(10, 1.5*ATR10)
    m = pd.Series(s.c).rolling(10).mean().values
    sd = pd.Series(s.c).rolling(10).std(ddof=0).values
    atr10 = pd.Series(tr).rolling(10).mean().values
    s.bb_mid = m
    s.ttm_on = (m + 2 * sd < m + 1.5 * atr10) & (m - 2 * sd > m - 1.5 * atr10)

EXITS = {
    'E1 ST(10,2) trail': lambda s: dict(close_exit=lambda k, st: s.c[k] < s.st[2.0][k]),
    'E2 chandelier 3ATR': lambda s: dict(trail=lambda k, st: st['hh'] - 3 * s.atr14[k]),
}


def squeeze_trade(s, exit_fn, use_vol=False, vol_thr=0.3, use_atr=False, atr_thr=0.4,
                  trigger='close', vol_confirm=False, first=6, last=40, box=5, wait=10):
    if len(s.c) < first + 3:
        return []
    ref_v = s.v[:2].mean(); ref_tr = s.tr[:2].mean()
    i = first
    while i <= min(last, len(s.c) - 2):
        lo_i = i - box + 1
        if lo_i < 2:
            i += 1; continue
        bv = s.v[lo_i:i + 1].mean(); btr = s.tr[lo_i:i + 1].mean()
        armed = True
        if use_vol and not (ref_v > 0 and bv <= vol_thr * ref_v): armed = False
        if use_atr and not (ref_tr > 0 and btr <= atr_thr * ref_tr): armed = False
        if not armed:
            i += 1; continue
        bh, bl = s.h[lo_i:i + 1].max(), s.l[lo_i:i + 1].min()
        for j in range(i + 1, min(i + 1 + wait, len(s.c) - 1)):
            if trigger == 'stop':
                if s.h[j] > bh:
                    ei, px = j, max(s.o[j], bh); break
            else:
                if s.c[j] > bh and (not vol_confirm or s.v[j] >= 1.5 * bv):
                    ei, px = j + 1, s.o[j + 1]; break
            if s.c[j] < bl:
                ei = None; break
        else:
            ei = None
        if ei is None or ei >= len(s.c) or px <= bl:
            i += 1; continue
        ex, xp, why = run(s, ei, px, bl, **exit_fn(s))
        return [make_trade(s, i, ei, xp, ex, why, px)]
    return []


def ttm_trade(s, exit_fn, first=12, last=60, min_on=3):
    """TTM squeeze: >= min_on bars 'on', then first bar it turns off with close > 10-SMA and close > close 5 bars ago."""
    on_run = 0
    for i in range(first, min(last, len(s.c) - 2) + 1):
        if s.ttm_on[i]:
            on_run += 1; continue
        if on_run >= min_on and s.c[i] > s.bb_mid[i] and s.c[i] > s.c[i - 5]:
            stop = s.l[i - on_run:i + 1].min()
            ei, px = i + 1, s.o[i + 1]
            if px > stop:
                ex, xp, why = run(s, ei, px, stop, **exit_fn(s))
                return [make_trade(s, i, ei, xp, ex, why, px)]
        on_run = 0
    return []


def collect(fn, **kw):
    t = pd.DataFrame(sum([fn(s, **kw) for s in stocks], []))
    if len(t): t['list_date'] = pd.to_datetime(t.list_date)
    return t


def pf(r): return r[r > 0].sum() / -r[r <= 0].sum() if (r <= 0).any() and len(r) else np.nan


def metrics(t):
    r = t.ret; srt = r.sort_values(ascending=False); w, l = r[r > 0], r[r <= 0]
    i, o = t[t.list_date < SPLIT].ret, t[t.list_date >= SPLIT].ret
    coh = t.groupby('cohort').ret.mean()
    return {'n': len(r), 'win%': (r > 0).mean() * 100, 'mean%': r.mean(), 'median%': r.median(),
            'avgW': w.mean(), 'avgL': l.mean(), 'payoff': w.mean() / -l.mean(), 'PF': pf(r),
            'PF_ex10': pf(srt.iloc[10:]), 'top10%': srt.head(10).sum() / r.sum() * 100 if r.sum() > 0 else np.nan,
            'loss<-10%': (r < -10).mean() * 100, 'hold': t.hold.median(), 'entry_day_med': t.entry_idx.median(),
            'IS_n': len(i), 'IS_PF': pf(i), 'OOS_n': len(o), 'OOS_PF': pf(o), 'cohorts+': f"{(coh > 0).sum()}/{len(coh)}"}


if __name__ == '__main__':
    VARIANTS = {
        'V0 control: 5-bar box breakout, no squeeze': dict(),
        'V1 volume squeeze (<=30% of listing vol) + vol-confirmed close BO': dict(use_vol=True, vol_thr=0.3, vol_confirm=True),
        'V1b volume squeeze, close BO without vol confirm': dict(use_vol=True, vol_thr=0.3),
        'V2 ATR squeeze (<=40% of listing TR), buy-stop BO': dict(use_atr=True, atr_thr=0.4, trigger='stop'),
        'V2b ATR squeeze, close BO': dict(use_atr=True, atr_thr=0.4),
        'V3 volume + ATR squeeze, vol-confirmed close BO': dict(use_vol=True, vol_thr=0.3, use_atr=True, atr_thr=0.4, vol_confirm=True),
        'V3b volume + ATR squeeze, buy-stop BO': dict(use_vol=True, vol_thr=0.3, use_atr=True, atr_thr=0.4, trigger='stop'),
    }
    rows, T = [], {}
    for en, ef in EXITS.items():
        for vn, kw in VARIANTS.items():
            t = collect(squeeze_trade, exit_fn=ef, **kw); T[(vn, en)] = t
            rows.append({'variant': vn, 'exit': en, **metrics(t)})
        t = collect(ttm_trade, exit_fn=ef); T[('V4 TTM squeeze release', en)] = t
        rows.append({'variant': 'V4 TTM squeeze (BB in KC) release', 'exit': en, **metrics(t)})
    r1 = STRATS['R1 reference: current strategy'](); r1['list_date'] = pd.to_datetime(r1.list_date)
    rows.append({'variant': 'R1 current strategy', 'exit': '7% SL + ST2', **metrics(r1)})
    M = pd.DataFrame(rows).set_index(['variant', 'exit'])
    print("=== TRADE STATS (0.5% cost, one trade per IPO, setups day 6-40) ===")
    print(M[['n', 'win%', 'mean%', 'median%', 'avgW', 'avgL', 'payoff', 'PF', 'hold', 'entry_day_med']].round(2).to_string()); print()
    print("=== ROBUSTNESS ===")
    print(M[['PF_ex10', 'top10%', 'loss<-10%', 'IS_n', 'IS_PF', 'OOS_n', 'OOS_PF', 'cohorts+']].round(2).to_string()); print()
    pd.to_pickle(T, 'squeeze_trades.pkl')
