"""Deep look at all collected IPO facts vs NEW-B signal outcomes.

Selection set: 2018-23 listings. Confirmation set: 2024+ listings. A feature only counts if the
relationship has the same sign and a usable size in BOTH sets. Output: results/ipo_feature_analysis.txt
"""
import os
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from new_b_engine import (load_universe, generate_trades, Market, simulate, summarize, vol_scaled, liquidity_capped, ROOT)

lines = []
def p(*a):
    s = ' '.join(str(x) for x in a); print(s); lines.append(s)

data = load_universe(); T = generate_trades(data); mkt = Market(data)
SIZING = liquidity_capped(vol_scaled(0.15, 0.30, 0.05), 0.05); SLOTS = 6
M = os.path.join(ROOT, 'data', 'ipo_meta')
nse = pd.read_csv(os.path.join(M, 'nse_subscription.csv')).drop(columns=['status'])
cg = pd.read_csv(os.path.join(M, 'ipo_meta.csv')).drop(columns=['name', 'first_date', 'url', 'page_symbol', 'listed_on', 'status'])
ex = pd.read_csv(os.path.join(M, 'ipo_meta_extra.csv'))
F = T.merge(nse, on='symbol', how='left').merge(cg, on='symbol', how='left').merge(ex, on='symbol', how='left')

# derived, all known before the NEW-B entry (entry is day 4 or later)
F['big'] = F.ret > 50
F['entry_vs_issue'] = F.entry_px / F.issue_price_final - 1          # premium already paid over the IPO price
F['qib_to_retail'] = np.log((F.sub_qib + 0.1) / (F.sub_retail + 0.1))
F['log_qib'] = np.log1p(F.sub_qib)
F['log_apps'] = np.log10(F.no_of_applications)
F['log_issue'] = np.log10(F.issue_size_cr)
F['anchor_to_issue'] = F.anchor_cr / F.issue_size_cr
F['log_mcap'] = np.log10(F.mcap_cr)
F['ofs_only'] = (F.fresh_share.fillna(0) == 0).astype(float)
F['site_avoid'] = F.recommendation.isin(['avoid', 'Neutral']).astype(float)
for c in ['kpi_roce', 'kpi_ronw']:
    F[c] = pd.to_numeric(F[c], errors='coerce')
IS, OOS = F[F.in_sample].copy(), F[~F.in_sample].copy()
p(f'signals {len(F)} | 2018-23 {len(IS)} (mean {IS.ret.mean():.1f}%, big {100*IS.big.mean():.0f}%) | 2024+ {len(OOS)} (mean {OOS.ret.mean():.1f}%, big {100*OOS.big.mean():.0f}%)')

num = ['log_qib', 'sub_nii', 'sub_retail', 'qib_to_retail', 'qib_bid_share_mf', 'qib_bid_share_fii', 'qib_bid_share_dfi',
       'anchor_mutual_pct', 'anchor_fpi_pct', 'anchor_insurance_pct', 'anchor_to_issue',
       'listing_gain', 'entry_vs_issue', 'log_issue', 'log_mcap', 'fresh_share', 'pe_post', 'price_to_book_value',
       'kpi_roce', 'kpi_ronw', 'promoter_post', 'rev_growth', 'pat_margin', 'roe', 'debt_to_nw',
       'n_lead_managers', 'band_width', 'log_apps', 'days_close_to_list', 'brokers_subscribe', 'brokers_avoid',
       'members_avoid', 'cm_rating', 'sm_rate', 'starrating_count', 'atr_pct']

p('\n=== 1. EVERY NUMERIC FACT: Spearman rho with trade return, and big-winner rate low half vs high half ===')
p(f'{"feature":22s} {"rho 18-23":>9s} {"rho 24+":>8s} | {"big% lo/hi 18-23":>17s} | {"big% lo/hi 24+":>15s} | verdict')
res = []
for f in num:
    a, b = IS[[f, 'ret', 'big']].dropna(), OOS[[f, 'ret', 'big']].dropna()
    if len(a) < 40 or len(b) < 40:
        continue
    ra, rb = a[f].corr(a.ret, method='spearman'), b[f].corr(b.ret, method='spearman')
    ma, mb = a[f].median(), a[f].median()  # split both sets at the 2018-23 median (no peeking)
    ba = (100 * a[a[f] <= ma].big.mean(), 100 * a[a[f] > ma].big.mean())
    bb = (100 * b[b[f] <= mb].big.mean(), 100 * b[b[f] > mb].big.mean())
    cons = np.sign(ra) == np.sign(rb) and min(abs(ra), abs(rb)) >= 0.10
    res.append((f, ra, rb, cons))
    p(f'{f:22s} {ra:+9.2f} {rb:+8.2f} | {ba[0]:6.0f} / {ba[1]:<6.0f}   | {bb[0]:5.0f} / {bb[1]:<5.0f}   | {"CONSISTENT" if cons else ""}')
p('consistent (same sign, |rho| >= 0.10 in both):', [r[0] for r in res if r[3]] or 'none')

p('\n=== 2. CATEGORIES (mean ret % / big% / n) ===')
def cat(col, top=8, minn=6):
    p(f'-- {col}')
    keys = F[col].value_counts().index[:top]
    for k in keys:
        a, b = IS[IS[col] == k], OOS[OOS[col] == k]
        if len(a) + len(b) < minn:
            continue
        fa = f'{a.ret.mean():6.1f} / {100*a.big.mean():3.0f}% / n{len(a):<3d}' if len(a) else ' ' * 22
        fb = f'{b.ret.mean():6.1f} / {100*b.big.mean():3.0f}% / n{len(b):<3d}' if len(b) else ''
        p(f'   {str(k)[:38]:38s} 18-23: {fa} | 24+: {fb}')
cat('recommendation'); cat('offer_type'); cat('comp_name', 10); cat('registrar_name', 5); cat('industry', 12, 5)

p('\n=== 3. QIB COMBINED WITH OTHER DEMAND / RECEPTION SIGNALS (2x2 at 2018-23 medians; mean ret / big% / n) ===')
def two(f1, f2):
    m1, m2 = IS[f1].median(), IS[f2].median()
    p(f'-- {f1} (median {m1:.2f}) x {f2} (median {m2:.2f})')
    for lab, D in [('18-23', IS), ('24+', OOS)]:
        D = D.dropna(subset=[f1, f2]); out = []
        for h1 in [False, True]:
            for h2 in [False, True]:
                x = D[((D[f1] > m1) == h1) & ((D[f2] > m2) == h2)]
                out.append(f'{"hi" if h1 else "lo"}/{"hi" if h2 else "lo"}: {x.ret.mean():5.1f} {100*x.big.mean():3.0f}% n{len(x)}')
        p(f'   {lab}: ' + ' | '.join(out))
two('log_qib', 'listing_gain'); two('log_qib', 'anchor_mutual_pct'); two('log_qib', 'qib_bid_share_mf')
two('log_qib', 'sub_retail'); two('listing_gain', 'entry_vs_issue'); two('log_qib', 'log_issue')

p('\n=== 4. LEAD MANAGER TRACK RECORD (only that bank\'s EARLIER signals count; >= 5 earlier) ===')
G = F.sort_values('entry').copy(); hist = {}; tr = []
for r in G.itertuples():
    h = hist.get(r.comp_name, [])
    tr.append(np.mean(h) if len(h) >= 5 else np.nan)
    hist.setdefault(r.comp_name, []).append(r.ret)  # NB: uses exit-known outcome; strictly only exits before entry count
G['lm_track'] = tr
# strict version: only outcomes whose exit happened before this entry
tr2 = []
for i, r in enumerate(G.itertuples()):
    prev = G.iloc[:i]; prev = prev[(prev.comp_name == r.comp_name) & (pd.to_datetime(prev.exit) < pd.to_datetime(r.entry))]
    tr2.append(prev.ret.mean() if len(prev) >= 5 else np.nan)
G['lm_track_strict'] = tr2
for lab, D in [('18-23', G[G.in_sample]), ('24+', G[~G.in_sample])]:
    x = D.dropna(subset=['lm_track_strict'])
    if len(x) > 20:
        m = x.lm_track_strict.median()
        p(f'   {lab}: rho {x.lm_track_strict.corr(x.ret, method="spearman"):+.2f} n{len(x)} | bank record below median: mean {x[x.lm_track_strict<=m].ret.mean():.1f}% | above: {x[x.lm_track_strict>m].ret.mean():.1f}%')

p('\n=== 5. ALL FEATURES TOGETHER: logistic model for "big winner" trained on 2018-23, scored on 2024+ ===')
feats = [r[0] for r in res]
X = F[feats].copy(); med = X[F.in_sample].median(); X = X.fillna(med)
mu, sd = X[F.in_sample].mean(), X[F.in_sample].std().replace(0, 1); X = (X - mu) / sd
for C in [0.03, 0.1, 1.0]:
    lr = LogisticRegression(C=C, max_iter=2000).fit(X[F.in_sample], F.big[F.in_sample])
    s_is = lr.predict_proba(X[F.in_sample])[:, 1]; s_oos = lr.predict_proba(X[~F.in_sample])[:, 1]
    auc_is = roc_auc_score(F.big[F.in_sample], s_is); auc_oos = roc_auc_score(F.big[~F.in_sample], s_oos)
    q = pd.qcut(pd.Series(s_oos).rank(method='first'), 3, labels=['low', 'mid', 'high'])
    o = OOS.reset_index(drop=True).assign(score=q.values)
    p(f'   C={C}: AUC 2018-23 (fit) {auc_is:.2f} | AUC 2024+ (unseen) {auc_oos:.2f} | 2024+ mean ret by score tercile: ' +
      ', '.join(f'{k} {v:.1f}%' for k, v in o.groupby('score').ret.mean().items()))
    if C == 0.1:
        F['score'] = lr.predict_proba(X)[:, 1]
        co = pd.Series(lr.coef_[0], index=feats).sort_values()
        p('   strongest weights (C=0.1):', ', '.join(f'{k} {v:+.2f}' for k, v in pd.concat([co.head(4), co.tail(4)]).items()))

p('\n=== 6. PORTFOLIO: skip the bottom third by model score (cut set on 2018-23 scores) ===')
cut = F.score[F.in_sample].quantile(1 / 3)
for lab, mask in [('frozen (no filter)', pd.Series(True, index=F.index)), ('skip bottom third by score', F.score > cut)]:
    s = summarize(simulate(T[mask.values].reset_index(drop=True), mkt, SIZING, SLOTS)[0])
    p(f'   {lab:28s} signals {int(mask.sum())} | CAGR {s["CAGR"]:.1f} maxDD {s["maxDD"]:.1f} | 2018-23 {s["CAGR_2018_23"]:.1f} | 2024-26 {s["CAGR_2024_26"]:.1f}')

open(os.path.join(ROOT, 'results', 'ipo_feature_analysis.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
