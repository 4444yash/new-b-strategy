"""
Compare entry / exit / filter / sizing variants for post-IPO asymmetric capture.
Selection discipline: judge on IS = IPOs listed before 2024-01-01; confirm on OOS = listed 2024-01-01 onward.
Usage: python compare.py <project_root> <bench_dir>
"""
import sys, os
import numpy as np, pandas as pd
import engine as E
from engine import (load_universe, backtest, backtest_pyramid, sig_w1close, sig_listing_open,
                    sig_day2_open, sig_ipo_high, sig_w1_high)

ROOT, BENCH = sys.argv[1], sys.argv[2]
SPLIT = pd.Timestamp('2024-01-01')
stocks = load_universe(ROOT)
by_sym = {s.sym: s for s in stocks}
print(f"IPOs: {len(stocks)}  (IS listed <2024: {sum(s.list_date < SPLIT for s in stocks)}, "
      f"OOS listed >=2024: {sum(s.list_date >= SPLIT for s in stocks)})  | cost {E.COST_RT}% round trip\n")

# ------------------------------------------------------------- regime filters (causal: data before entry day)
sc = pd.read_csv(os.path.join(BENCH, 'smallcap250.csv'))
sc['date'] = pd.to_datetime(sc.iloc[:, 0]).dt.tz_localize(None).dt.normalize()
sc = sc.set_index('date')['close']
sc_ok = (sc > sc.rolling(50).mean())


def regime_sc50(s, ei):
    prior = sc_ok.loc[:s.dates[ei] - np.timedelta64(1, 'D')]
    return bool(prior.iloc[-1]) if len(prior) else True


lst = [(s.list_date, s) for s in stocks]


def regime_breadth(s, ei, lookback_days=180, min_age_days=10, thr=0.5):
    """Share of IPOs listed in the prior ~6 months (and at least 10 days old) whose last close
    before our entry day is above their own listing open. Pass if >= thr (or < 5 IPOs to judge)."""
    d = pd.Timestamp(s.dates[ei])
    up = tot = 0
    for ld, x in lst:
        if x is s or not (d - pd.Timedelta(days=lookback_days) <= ld <= d - pd.Timedelta(days=min_age_days)):
            continue
        j = np.searchsorted(x.dates, np.datetime64(d)) - 1
        if j < 0:
            continue
        tot += 1
        up += x.c[j] > x.o[0]
    return True if tot < 5 else up / tot >= thr


def both(s, ei):
    return regime_sc50(s, ei) and regime_breadth(s, ei)


# ------------------------------------------------------------- metrics
def stats_block(t):
    if len(t) == 0:
        return dict(n=0)
    r = t.ret
    w, l = r[r > 0], r[r <= 0]
    srt = r.sort_values(ascending=False)
    rest = srt.iloc[10:]
    pf = w.sum() / -l.sum() if len(l) else np.inf
    return dict(n=len(r), win=(r > 0).mean() * 100, mean=r.mean(), median=r.median(),
                avgW=w.mean(), avgL=l.mean(), PF=pf,
                PF_x10=rest[rest > 0].sum() / -rest[rest <= 0].sum(),
                top10=srt.head(10).sum() / r.sum() * 100 if r.sum() > 0 else np.nan,
                hold=t.hold.median())


def report(name, t, rows):
    t = t.copy()
    t['list_date'] = pd.to_datetime(t.list_date)
    a = stats_block(t)
    i = stats_block(t[t.list_date < SPLIT]); o = stats_block(t[t.list_date >= SPLIT])
    coh = t.groupby('cohort').ret.mean()
    rows.append({'variant': name, **a, 'IS_n': i.get('n'), 'IS_mean': i.get('mean'), 'IS_PF': i.get('PF'),
                 'OOS_n': o.get('n'), 'OOS_mean': o.get('mean'), 'OOS_PF': o.get('PF'),
                 'cohorts+': f"{(coh > 0).sum()}/{len(coh)}"})


def show(title, rows):
    df = pd.DataFrame(rows).set_index('variant')
    cols = ['n', 'win', 'mean', 'median', 'avgW', 'avgL', 'PF', 'PF_x10', 'top10', 'hold',
            'IS_n', 'IS_mean', 'IS_PF', 'OOS_n', 'OOS_mean', 'OOS_PF', 'cohorts+']
    print(f"=== {title} ===")
    print(df[cols].round(2).to_string()); print()
    return df


pd.set_option('display.width', 260); pd.set_option('display.max_columns', 30)
CUR_X = dict(sl_pct=7.0, st_mult=2.0)
ALL = {}

# ------------------------------------------------------------- Stage A: entries (current exit)
rows = []
entries = {
    'A0 current: W1-close BO (body20), any time': sig_w1close,
    'A1 W1-close BO, <=40 bars from listing': lambda s: sig_w1close(s, max_day=40),
    'A2 buy listing open': sig_listing_open,
    'A3 buy day-2 open': sig_day2_open,
    'A4 close > IPO high-to-date, <=40 bars': sig_ipo_high,
    'A5 close > week-1 high, <=40 bars': sig_w1_high,
}
for k, fn in entries.items():
    t = backtest(stocks, fn, CUR_X); ALL[k] = t; report(k, t, rows)
show('STAGE A - ENTRIES (exit = 7% SL + Supertrend(10,2), the current exit)', rows)

# ------------------------------------------------------------- Stage B: exits
exits = {
    'X0 SL7 + ST2 (current)': CUR_X,
    'X1 SL7 + ST3': dict(sl_pct=7.0, st_mult=3.0),
    'X2 SL5 + ST2': dict(sl_pct=5.0, st_mult=2.0),
    'X3 SL10 + ST2': dict(sl_pct=10.0, st_mult=2.0),
    'X4 SL7 + ST2 + breakeven after +10% close': dict(sl_pct=7.0, st_mult=2.0, be_trigger=10),
    'X5 SL7 + ST2 + time stop (day 10 close < entry)': dict(sl_pct=7.0, st_mult=2.0, time_stop=(10, 0)),
    'X6 SL7 + ST2, after +20% trail 20d low': dict(sl_pct=7.0, st_mult=2.0, ratchet=20),
    'X7 SL7 + ST2, after +20% trail ST3': dict(sl_pct=7.0, st_mult=2.0, ratchet=20, ratchet_mode='st3'),
    'X8 SL7 + ST2 + max hold 63 bars': dict(sl_pct=7.0, st_mult=2.0, max_hold=63),
    'X9 X5 + X6 (time stop + ratchet)': dict(sl_pct=7.0, st_mult=2.0, time_stop=(10, 0), ratchet=20),
}
for ek in ['A0 current: W1-close BO (body20), any time', 'A2 buy listing open', 'A4 close > IPO high-to-date, <=40 bars']:
    rows = []
    for xk, kw in exits.items():
        t = backtest(stocks, entries[ek], kw); ALL[f'{ek[:2]}|{xk[:2]}'] = t; report(xk, t, rows)
    show(f'STAGE B - EXITS for entry {ek}', rows)

# ------------------------------------------------------------- Stage C: probe-and-add (pyramid)
rows = []
for xk in ['X0 SL7 + ST2 (current)', 'X5 SL7 + ST2 + time stop (day 10 close < entry)', 'X6 SL7 + ST2, after +20% trail 20d low']:
    t = backtest_pyramid(stocks, sig_ipo_high, exits[xk]); ALL[f'PYR|{xk[:2]}'] = t
    report(f'P: half @ listing open, add half on IPO-high BO | {xk}', t, rows)
show('STAGE C - PROBE & ADD (return on the full slot; un-added half earns 0)', rows)

# ------------------------------------------------------------- Stage D: regime filters
rows = []
cands = {
    'A0 current': (entries['A0 current: W1-close BO (body20), any time'], CUR_X),
    'A2 listing open + X5': (sig_listing_open, exits['X5 SL7 + ST2 + time stop (day 10 close < entry)']),
    'A4 IPO-high BO + X0': (sig_ipo_high, CUR_X),
}
for ck, (fn, kw) in cands.items():
    for rk, rf in [('no filter', None), ('smallcap250 > 50DMA', regime_sc50),
                   ('IPO breadth >= 50%', regime_breadth), ('both', both)]:
        t = backtest(stocks, fn, kw, regime_fn=rf); ALL[f'{ck}|{rk}'] = t; report(f'{ck} | {rk}', t, rows)
show('STAGE D - REGIME FILTERS (decided with data before the entry day)', rows)

pd.to_pickle(ALL, 'all_trades.pkl')
