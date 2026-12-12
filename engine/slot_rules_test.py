"""Two ways to make slot allocation less luck-driven, tested against the frozen NEW-B.

RECHECK  - a signal skipped because all slots were full goes into a queue. When a slot frees up, at that
           day's close we check the queued IPOs; one still in a live breakout (close above LEVEL, its own
           NEW-B trade not yet stopped or trailed out, signal at most W sessions old, inside the 180-session
           window) is bought at the NEXT open. It gets its own 15% stop and 15% trail from that fill.
SWAP     - when a new signal fires and all slots are full, sell the weakest STALE holding (held >= N sessions
           and up less than G% since entry) at that day's close and take the new signal.

Selection on 2018-23, confirmation on 2024-26. Output: results/slot_rules_test.txt
"""
import os
import numpy as np, pandas as pd
from new_b_engine import (load_universe, generate_trades, Market, summarize, vol_scaled, liquidity_capped,
                          _atr_pct, COST_SIDE, PARAMS, ROOT)

STOP, TRAIL, MAXE = PARAMS['stop'], PARAMS['trail'], PARAMS['max_entry']


def path(d, j, px):
    """NEW-B exit logic from entry bar j at price px. Returns (exit_idx, exit_px, reason)."""
    o, l, c = d['o'], d['l'], d['c']; sl = px * (1 - STOP); best = px
    for k in range(j, len(c)):
        if k > j and o[k] <= sl: return k, o[k], 'stop-gap'
        if l[k] <= sl: return k, sl, 'stop'
        best = max(best, c[k])
        if k > j and c[k] < (1 - TRAIL) * best: return k, c[k], 'trail'
    return len(c) - 1, c[-1], 'open'


def simulate_ext(T, D, mkt, sizing, max_pos=6, capital=1_000_000, recheck=None, swap=None, drop=None):
    """recheck: dict(W=max signal age in sessions, order='newest'|'oldest') or None.
    swap: dict(N=min sessions held, G=max gain % since entry to count as stale) or None.
    drop: optional set of trade indices to ignore (for miss-x% luck tests)."""
    T = T.reset_index(drop=True)
    ent = T.groupby('entry').groups
    cash, eq, peak = float(capital), float(capital), float(capital)
    pos = {}       # uid -> dict(sym, qty, cost, col, exit_date, exit_px, entry_i, entry_px, kind)
    queue = {}     # trade index -> signal date index (in the symbol's own bars)
    pending = []   # trade indices to buy at the next open
    led, rows = [], []
    cal = mkt.cal

    def open_pos(uid, sym, j, px, amt, kind):
        nonlocal cash
        d = D[sym]; xi, xp, why = path(d, j, px)
        cash -= amt
        pos[uid] = dict(sym=sym, qty=amt * (1 - COST_SIDE) / px, cost=amt, col=mkt.col[sym], exit_date=d['date'][xi],
                        exit_px=xp, entry_i=j, entry_px=px, entry_date=d['date'][j], kind=kind, reason=why)

    def close_pos(uid, px, reason):
        nonlocal cash
        p = pos.pop(uid); v = p['qty'] * px * (1 - COST_SIDE); cash += v
        led.append(dict(uid=uid, symbol=p['sym'], kind=p['kind'], entry=p['entry_date'], alloc=p['cost'], pnl=v - p['cost'],
                        ret=(px / p['entry_px'] - 1) * 100 - 2 * COST_SIDE * 100, reason=reason))

    for di, day in enumerate(cal):
        ctx = lambda: dict(equity=eq, cash=cash, n_open=len(pos), peak=peak, dd=eq / peak - 1)
        # 1. scheduled exits
        for uid in [u for u, p in pos.items() if p['exit_date'] == day]:
            close_pos(uid, pos[uid]['exit_px'], pos[uid]['reason'])
        # 2. queued re-entries decided yesterday: buy at today's open
        for i in pending:
            if len(pos) >= max_pos: break
            sym = T.at[i, 'symbol']; d = D[sym]; j = d['ix'].get(day)
            if j is None: continue
            t = T.loc[i].copy(); t['atr_pct'] = _atr_pct(d['h'], d['l'], d['c'], j)
            t['tv_med20'] = float(np.median(d['tv'][max(0, j - 19):j + 1]))
            amt = min(sizing(ctx(), t), cash)
            if amt > 0:
                open_pos(('late', i), sym, j, d['o'][j], amt, 'late')
                queue.pop(i, None)
                if pos[('late', i)]['exit_date'] == day:
                    close_pos(('late', i), pos[('late', i)]['exit_px'], pos[('late', i)]['reason'])
        pending = []
        # 3. today's new signals
        for i in sorted(ent.get(day, []), key=lambda x: T.at[x, 'symbol']):
            if drop is not None and i in drop: continue
            sym = T.at[i, 'symbol']
            if len(pos) >= max_pos and swap:
                stale = []
                for u, p in pos.items():
                    pj = D[p['sym']]['ix'].get(day)
                    if pj is None: continue
                    held = pj - p['entry_i']; gain = (D[p['sym']]['c'][pj] / p['entry_px'] - 1) * 100
                    if held >= swap['N'] and gain < swap['G'] and p['exit_date'] > day:
                        stale.append((gain, u, D[p['sym']]['c'][pj]))
                if stale:
                    gain, u, px = min(stale)
                    close_pos(u, px, 'swapped')
            if len(pos) >= max_pos:
                if recheck: queue[i] = D[sym]['ix'][day]
                continue
            amt = min(sizing(ctx(), T.loc[i]), cash)
            if amt <= 0:
                if recheck: queue[i] = D[sym]['ix'][day]
                continue
            open_pos(('sig', i), sym, int(T.at[i, 'entry_idx']), float(T.at[i, 'entry_px']), amt, 'signal')
            if pos[('sig', i)]['exit_date'] == day:
                close_pos(('sig', i), pos[('sig', i)]['exit_px'], pos[('sig', i)]['reason'])
        # 4. mark to market
        mv = sum(p['qty'] * mkt.close[di, p['col']] for p in pos.values())
        eq = cash + mv; peak = max(peak, eq)
        rows.append((day, eq, cash, mv, len(pos)))
        # 5. at the close: pick queued IPOs for tomorrow's open if slots are free
        if recheck and queue and len(pos) < max_pos:
            ok = []
            for i, sj in list(queue.items()):
                sym = T.at[i, 'symbol']; d = D[sym]; j = d['ix'].get(day)
                if j is None: continue
                if j - sj > recheck['W'] or j + 1 > MAXE or day >= T.at[i, 'exit']:
                    queue.pop(i); continue            # too old, outside window, or its breakout already failed
                if d['c'][j] > T.at[i, 'level']:
                    ok.append((sj, i))
            ok.sort(reverse=recheck.get('order', 'newest') == 'newest')
            pending = [i for _, i in ok[:max_pos - len(pos)]]
    for u, p in list(pos.items()):
        close_pos(u, mkt.close[-1, p['col']], 'open')
    daily = pd.DataFrame(rows, columns=['date', 'equity', 'cash', 'invested', 'n_open']).set_index('date')
    return daily, pd.DataFrame(led)


if __name__ == '__main__':
    lines = []
    def p(*a):
        s = ' '.join(str(x) for x in a); print(s, flush=True); lines.append(s)
    data = load_universe(); T = generate_trades(data); mkt = Market(data)
    D = {s: dict(date=d.date.values, o=d.open.values, h=d.high.values, l=d.low.values, c=d.close.values,
                 tv=(d.volume * d.close).values, ix={x: k for k, x in enumerate(d.date)}) for s, d in data.items()}
    SIZING = liquidity_capped(vol_scaled(0.15, 0.30, 0.05), 0.05)

    def row(name, daily, L):
        s = summarize(daily)
        extra = ''
        for k in ['late', 'signal']:
            x = L[L.kind == k] if len(L) else L
            if k == 'late' and len(x): extra += f' | late entries {len(x)} avg {x.ret.mean():.1f}% pnl {x.pnl.sum()/1e5:.1f}L'
        sw = L[L.reason == 'swapped'] if len(L) else L
        if len(sw): extra += f' | swapped out {len(sw)} (they were at {sw.ret.mean():.1f}%)'
        p(f'{name:34s} CAGR {s["CAGR"]:5.1f} DD {s["maxDD"]:6.1f} Calmar {s["Calmar"]:4.2f} | 18-23 {s["CAGR_2018_23"]:5.1f} DD {s["DD_2018_23"]:6.1f} | 24-26 {s["CAGR_2024_26"]:5.1f} DD {s["DD_2024_26"]:6.1f}{extra}')
        return s

    p('=== CHECK: extended simulator with both options off must equal the frozen result (47.65 / -14.92) ===')
    base = row('frozen', *simulate_ext(T, D, mkt, SIZING))

    p('\n=== A. RECHECK SKIPPED SIGNALS (buy next open when a slot frees, if breakout still alive) ===')
    for W in [5, 10, 20, 40, 80]:
        for order in ['newest', 'oldest']:
            row(f'recheck W={W} {order}', *simulate_ext(T, D, mkt, SIZING, recheck=dict(W=W, order=order)))

    p('\n=== B. SWAP OUT A STALE HOLDING FOR A NEW SIGNAL ===')
    for N in [10, 20, 40, 60, 90]:
        for G in [0, 5, 10, 20]:
            row(f'swap held>={N} gain<{G}%', *simulate_ext(T, D, mkt, SIZING, swap=dict(N=N, G=G)))

    open(os.path.join(ROOT, 'results', 'slot_rules_test.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
