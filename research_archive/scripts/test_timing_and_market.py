import sys
sys.path.append('new_strategy')
import pandas as pd
from combine_all_5_cohorts import all_bos

master = pd.read_csv('new_strategy/master_160_with_filters.csv')

days_from_listing = []
for idx, r in master.iterrows():
    bo = all_bos[r['symbol']]
    days_from_listing.append(bo['signal_idx'])

master['bo_bar_idx'] = days_from_listing
print("Breakout bar index (trading days since listing):")
for cohort, g in master.groupby('cohort'):
    med_b = g['bo_bar_idx'].median()
    mean_b = g['bo_bar_idx'].mean()
    min_b = g['bo_bar_idx'].min()
    max_b = g['bo_bar_idx'].max()
    print(f"{cohort:<28} | Med: {med_b:3.0f} | Mean: {mean_b:5.1f} | Min: {min_b:2d} | Max: {max_b:3d}")

print("\nPerformance by Breakout Timing:")
g1 = master[master['bo_bar_idx'] <= 10]
g2 = master[(master['bo_bar_idx'] > 10) & (master['bo_bar_idx'] <= 25)]
g3 = master[master['bo_bar_idx'] > 25]

def show(df, lbl):
    n = len(df)
    w = df[df['pnl_pct'] > 0]
    l = df[df['pnl_pct'] <= 0]
    wr = len(w)/n*100 if n>0 else 0
    pf = w['pnl_pct'].sum()/abs(l['pnl_pct'].sum()) if len(l)>0 and abs(l['pnl_pct'].sum())>0 else 0
    net = df['pnl_pct'].sum()
    print(f"{lbl:<45} | N={n:3d} | WR={wr:5.1f}% | PF={pf:5.2f} | Net={net:+7.1f}%")

show(g1, 'Early Breakout: Days 6-10 (Week 2)')
show(g2, 'Medium Consolidation: Days 11-25 (Weeks 3-5)')
show(g3, 'Extended Base: Days 26+ (>5 Weeks)')

