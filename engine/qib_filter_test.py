"""Does pre-listing institutional demand (QIB subscription etc.) separate good NEW-B signals from bad ones?

Protocol: look and pick on 2018-23 listings only; the 2024+ listings are the confirmation set.
Signals with missing data are KEPT by any filter (no free pass from missing data).
Output: results/qib_filter_test.txt
"""
import os, sys
import numpy as np, pandas as pd
from new_b_engine import (load_universe, generate_trades, Market, simulate, summarize, vol_scaled, liquidity_capped, ROOT)

OUT = os.path.join(ROOT, 'results', 'qib_filter_test.txt')
lines = []
def p(*a):
    s = ' '.join(str(x) for x in a); print(s); lines.append(s)

data = load_universe(); T = generate_trades(data); mkt = Market(data)
SIZING = liquidity_capped(vol_scaled(0.15, 0.30, 0.05), 0.05); SLOTS = 6

nse = pd.read_csv(os.path.join(ROOT, 'data', 'ipo_meta', 'nse_subscription.csv'))
cg = pd.read_csv(os.path.join(ROOT, 'data', 'ipo_meta', 'ipo_meta.csv'))
F = T.merge(nse.drop(columns=['status']), on='symbol', how='left').merge(
    cg.drop(columns=['name', 'first_date', 'url', 'page_symbol', 'listed_on', 'status']), on='symbol', how='left')
F['sub_total_any'] = F.sub_total_nse.fillna(F.sub_total)
F['anchor_to_issue'] = F.anchor_cr / F.issue_size_cr
F['big'] = F.ret > 50
F['log_issue'] = np.log10(F.issue_size_cr)

p('=== COVERAGE (signals) ===')
p('signals', len(F), '| with QIB', int(F.sub_qib.notna().sum()), '| with anchor mix', int(F.anchor_mutual_pct.notna().sum()),
  '| with financials', int(F.rev_growth.notna().sum()))

feats = ['sub_qib', 'sub_nii', 'sub_retail', 'sub_total_any', 'qib_bid_share_mf', 'qib_bid_share_fii',
         'anchor_mutual_pct', 'anchor_fpi_pct', 'anchor_to_issue', 'log_issue', 'fresh_share', 'pe_post',
         'promoter_post', 'rev_growth', 'pat_margin', 'roe', 'debt_to_nw', 'brokers_avoid', 'members_avoid']

def table(D, label):
    p(f'\n=== {label}: n={len(D)} | mean ret {D.ret.mean():.1f}% | win {100*(D.ret>0).mean():.0f}% | big(>50%) {100*D.big.mean():.0f}% ===')
    p('feature: Spearman with ret | mean ret by quintile Q1(low)..Q5(high) | big-winner % by quintile')
    for f in feats:
        x = D[[f, 'ret', 'big']].dropna()
        if len(x) < 40:
            continue
        q = pd.qcut(x[f].rank(method='first'), 5, labels=False)
        m = x.groupby(q).ret.mean().round(1).tolist(); b = (100 * x.groupby(q).big.mean()).round(0).astype(int).tolist()
        p(f'{f:20s} rho {x[f].corr(x.ret, method="spearman"):+.2f} (n {len(x)}) | ret {m} | big {b}')

IS, OOS = F[F.in_sample], F[~F.in_sample]
table(IS, '2018-23 LISTINGS (selection set)')
table(OOS, '2024+ LISTINGS (confirmation set)')

p('\n=== QIB bands, trade level ===')
bands = [0, 2, 10, 50, 1e9]
for lab, D in [('2018-23', IS), ('2024+', OOS)]:
    g = D.dropna(subset=['sub_qib']).groupby(pd.cut(D.sub_qib, bands, right=False))
    p(lab); p(g.ret.agg(n='count', mean='mean', median='median').join(g.big.mean().mul(100).rename('big%')).round(1).to_string())

p('\n=== PORTFOLIO: skip signals below a QIB threshold (missing data kept) ===')
def run(mask):
    return summarize(simulate(T[mask.values].reset_index(drop=True), mkt, SIZING, SLOTS)[0])
rows = []
for thr in [None, 1, 2, 5, 10, 20, 50]:
    mask = pd.Series(True, index=F.index) if thr is None else ~(F.sub_qib < thr)
    s = run(mask)
    rows.append(dict(rule='none' if thr is None else f'QIB >= {thr}x', signals=int(mask.sum()),
                     CAGR=s['CAGR'], maxDD=s['maxDD'], Calmar=s['Calmar'], CAGR_18_23=s['CAGR_2018_23'],
                     DD_18_23=s['DD_2018_23'], CAGR_24_26=s['CAGR_2024_26'], DD_24_26=s['DD_2024_26']))
p(pd.DataFrame(rows).round(2).to_string(index=False))

open(OUT, 'w', encoding='utf-8').write('\n'.join(lines))
