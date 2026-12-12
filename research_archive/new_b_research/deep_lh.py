"""Deep dive: squeeze<=50% + any green close above listing-day high + Supertrend(10,3) trail + 10% initial stop."""
import sys
import numpy as np, pandas as pd
import engine as E
import lh_break as L
from lh_break import collect, pf, stocks, by_sym, SPLIT, STRATS, portfolio
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40); pd.set_option('display.max_rows', 200)

KW = dict(squeeze=0.5, strong=False, trail='ST(10,3)', init='10%')
t = collect(**KW)
t['entry_date'] = pd.to_datetime(t.entry_date); t['exit_date'] = pd.to_datetime(t.exit_date)
r = t.ret
w, l = r[r > 0], r[r <= 0]
srt = r.sort_values(ascending=False)

print("=== 1. TRADE STATISTICS (0.5% round-trip cost included) ===")
print(f"IPOs scanned {len(stocks)} | trades {len(t)} | win rate {(r>0).mean()*100:.1f}% | mean {r.mean():.2f}% | median {r.median():.2f}%")
print(f"avg win {w.mean():.2f}% | avg loss {l.mean():.2f}% | payoff {w.mean()/-l.mean():.2f} | PF {pf(r):.2f} | "
      f"PF ex top10 {pf(srt.iloc[10:]):.2f} | PF ex top20 {pf(srt.iloc[20:]):.2f} | top10 share of net {srt.head(10).sum()/r.sum()*100:.1f}%")
print("return percentiles:", {p: round(np.percentile(r, p), 2) for p in [5, 10, 25, 50, 75, 90, 95, 99]})
bins = [-100, -10.6, -5, 0, 10, 25, 50, 100, 1000]
print("return buckets:\n", pd.cut(r, bins).value_counts().sort_index().to_string())
print(f"\nhold (trading days): median {t.hold.median():.0f}, winners {t[r>0].hold.median():.0f}, losers {t[r<=0].hold.median():.0f}, max {t.hold.max()}")
print("exit reasons:\n", t.groupby('reason').ret.agg(['count', 'mean']).round(2).to_string())
cap = (t[r > 0].gross / t[r > 0].peak)
print(f"winners: median peak gain {t[r>0].peak.median():.1f}%, median share of peak kept {cap.median()*100:.0f}%")
print(f"losers: share that were up >=10% at some point {(t[r<=0].peak>=10).mean()*100:.0f}%")

print("\n=== 2. ENTRY TIMING (trading days after listing) ===")
print(t.entry_idx.describe().round(1).to_string())
t['entry_bucket'] = pd.cut(t.entry_idx, [0, 10, 20, 30, 45, 62])
print(t.groupby('entry_bucket', observed=True).ret.agg(['count', 'mean', 'median', lambda x: pf(x)]).rename(columns={'<lambda_0>': 'PF'}).round(2).to_string())

print("\n=== 3. BY COHORT and BY ENTRY YEAR ===")
def agg(g): return pd.Series({'n': len(g), 'win%': (g.ret > 0).mean() * 100, 'mean%': g.ret.mean(), 'PF': pf(g.ret), 'sum%': g.ret.sum()})
print(t.groupby('cohort').apply(agg).round(2).to_string())
print(t.groupby(t.entry_date.dt.year).apply(agg).round(2).to_string())
i, o = t[t.list_date < SPLIT], t[t.list_date >= SPLIT]
print(f"\nIS (listed 2018-23): n {len(i)} mean {i.ret.mean():.2f} PF {pf(i.ret):.2f} PF_ex10 {pf(i.ret.sort_values(ascending=False).iloc[10:]):.2f}")
print(f"OOS (listed 2024-26): n {len(o)} mean {o.ret.mean():.2f} PF {pf(o.ret):.2f} PF_ex10 {pf(o.ret.sort_values(ascending=False).iloc[10:]):.2f}")

print("\n=== 4. TOP 10 and WORST 10 TRADES ===")
cols = ['symbol', 'cohort', 'entry_idx', 'entry_date', 'entry_px', 'exit_date', 'exit_px', 'reason', 'hold', 'peak', 'ret']
print(t.sort_values('ret', ascending=False)[cols].head(10).round(2).to_string(index=False))
print(t.sort_values('ret')[cols].head(10).round(2).to_string(index=False))

print("\n=== 5. STREAKS (trades in entry order) ===")
seq = (t.sort_values('entry_date').ret > 0).astype(int).values
def longest(v, x):
    best = cur = 0
    for a in v:
        cur = cur + 1 if a == x else 0; best = max(best, cur)
    return best
print(f"longest losing streak {longest(seq, 0)} | longest winning streak {longest(seq, 1)}")

print("\n=== 6. PORTFOLIO (Rs 10L, daily mark-to-market) ===")
r1 = STRATS['R1 reference: current strategy']()
rows = []
for name, tt in [('THIS strategy', t), ('R1 current', r1)]:
    for cost in [0.5, 1.0]:
        E.COST_RT = cost
        tt2 = collect(**KW) if name == 'THIS strategy' else STRATS['R1 reference: current strategy']()
        for frac, slots in [(0.10, 10), (0.15, 6), (0.20, 5)]:
            res, eq, yearly = portfolio(tt2, slots=slots, frac=frac, cost_side=cost / 200)
            yv = yearly.copy(); yv.index = yv.index.year
            ex = yv.drop(2024).values
            dd = eq.equity / eq.equity.cummax() - 1
            # longest time under water (calendar days)
            uw, longest_uw, start = False, 0, None
            for d, v in dd.items():
                if v < 0 and not uw: uw, start = True, d
                if v == 0 and uw:
                    uw = False; longest_uw = max(longest_uw, (d - start).days)
            if uw: longest_uw = max(longest_uw, (dd.index[-1] - start).days)
            rows.append({'book': name, 'cost%': cost, 'size': f'{int(frac*100)}%x{slots}', 'CAGR%': res['CAGR%'],
                         'maxDD%': res['maxDD%'], 'CAGR/|DD|': res['CAGR%'] / -res['maxDD%'],
                         'ex2024 yr%': (np.prod(1 + ex) ** (1 / len(ex)) - 1) * 100, 'neg_years': res['neg_years'],
                         'worst_yr%': res['worst_year%'], 'longest_underwater_days': longest_uw,
                         'exposure%': res['avg_open_pos'] * frac * 100, 'skipped': res['skipped'],
                         **({str(y): round(v * 100, 1) for y, v in yv.items()} if (cost == 0.5) else {})})
E.COST_RT = 0.5
P = pd.DataFrame(rows).set_index(['book', 'cost%', 'size'])
print(P.round(2).to_string())

print("\n=== 7. ONE-AT-A-TIME SENSITIVITY (from the 64-combo grid) ===")
G = pd.read_csv('lh_grid.csv')
base = dict(squeeze='<=50%', candle='any green', trail='ST(10,3)', init_stop='10%')
for k, vals in [('squeeze', ['none', '<=50%', '<=30%', '<=20%']), ('trail', ['SMA21', 'EMA21', 'ST(10,2)', 'ST(10,3)']),
                ('init_stop', ['candle', '10%']), ('candle', ['any green', 'strong'])]:
    sub = []
    for v in vals:
        q = dict(base); q[k] = v
        m = G[(G['squeeze'] == q['squeeze']) & (G.candle == q['candle']) & (G.trail == q['trail']) & (G.init_stop == q['init_stop'])].iloc[0]
        sub.append({k: v, 'n': m.n, 'mean%': m['mean%'], 'PF': m.PF, 'PF_ex10': m.PF_ex10, 'IS_PF': m.IS_PF, 'OOS_PF': m.OOS_PF, 'cohorts+': m['cohorts+']})
    print(pd.DataFrame(sub).round(2).to_string(index=False)); print()

print("=== 8. OVERLAP WITH CURRENT STRATEGY (R1) ===")
m = t.merge(r1, on='symbol', suffixes=('', '_r1'))
print(f"IPOs traded by both: {len(m)} of {len(t)} (this) / {len(r1)} (R1)")
print(f"same entry date: {(pd.to_datetime(m.entry_date) == pd.to_datetime(m.entry_date_r1)).sum()} | "
      f"this enters later than R1: {(m.entry_idx > m.entry_idx_r1).sum()} | earlier: {(m.entry_idx < m.entry_idx_r1).sum()}")
print(f"correlation of per-IPO returns: {m.ret.corr(m.ret_r1):.2f} | both win {( (m.ret>0)&(m.ret_r1>0)).sum()} | "
      f"both lose {((m.ret<=0)&(m.ret_r1<=0)).sum()} | only this wins {((m.ret>0)&(m.ret_r1<=0)).sum()} | only R1 wins {((m.ret<=0)&(m.ret_r1>0)).sum()}")
only = t[~t.symbol.isin(r1.symbol)]
print(f"IPOs only this strategy trades: {len(only)}, mean {only.ret.mean():.2f}%, PF {pf(only.ret):.2f}")
t.to_csv('lh_best_trades.csv', index=False)
