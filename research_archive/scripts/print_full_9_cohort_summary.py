import pandas as pd
import numpy as np

master = pd.read_csv('new_strategy/master_all_295_ipo_trades.csv')
master['entry_date'] = pd.to_datetime(master['entry_date'])
master['exit_date'] = pd.to_datetime(master['exit_date'])

# Normalize cohort names
cohort_map = {
    '0. Bear Market (2018-2019)': '0. Bear Market 2018',
    '0.5. IPO Frenzy (2021-2022)': '0.5. Mega Frenzy 2021',
    'Cohort 0.7 (Inflation Shock 2022)': '0.7. Inflation Shock 2022',
    '1. IS Dev (2021-2023)': '1. IS Dev 2023',
    '2. OOS 1 (2024 H1)': '2. OOS 1 2024 H1',
    '3. OOS 2 (2024 H2-2025 H1)': '3. OOS 2 2024 H2',
    '4. OOS 3 (2025 H2-2026)': '4. OOS 3 2025 H2',
    '5. OOS 4 (Late 2025-2026)': '5. OOS 4 Late 2025',
    '6. OOS 5 (2026 Mid-Late)': '6. OOS 5 Mid 2026'
}
master['cohort_clean'] = master['cohort'].map(cohort_map)

cohorts_order = [
    '0. Bear Market 2018',
    '0.5. Mega Frenzy 2021',
    '0.7. Inflation Shock 2022',
    '1. IS Dev 2023',
    '2. OOS 1 2024 H1',
    '3. OOS 2 2024 H2',
    '4. OOS 3 2025 H2',
    '5. OOS 4 Late 2025',
    '6. OOS 5 Mid 2026'
]

summary_rows = []
for c in cohorts_order:
    cdf = master[master['cohort_clean'] == c]
    if len(cdf) == 0:
        continue
    wins = cdf[cdf['pnl_pct'] > 0]
    losses = cdf[cdf['pnl_pct'] <= 0]
    wr = len(wins) / len(cdf) * 100
    avg_w = wins['pnl_pct'].mean() if len(wins) > 0 else 0
    avg_l = losses['pnl_pct'].mean() if len(losses) > 0 else 0
    payoff = abs(avg_w / avg_l) if avg_l != 0 else 0
    gross_w = wins['pnl_pct'].sum()
    gross_l = abs(losses['pnl_pct'].sum())
    pf = gross_w / gross_l if gross_l > 0 else np.nan
    net_pnl = cdf['pnl_pct'].sum()
    avg_hold = cdf['hold_days'].mean()
    span = f"{cdf['entry_date'].min().strftime('%b %Y')} - {cdf['exit_date'].max().strftime('%b %Y')}"
    
    summary_rows.append({
        'Cohort': c,
        'Calendar Span': span,
        'Trades': len(cdf),
        'Win Rate': f"{wr:.1f}%",
        'Avg Win': f"+{avg_w:.1f}%",
        'Avg Loss': f"{avg_l:.1f}%",
        'Payoff': f"{payoff:.2f}x",
        'PF': f"{pf:.2f}",
        'Net PnL': f"+{net_pnl:.1f}%",
        'Avg Hold': f"{avg_hold:.1f}d"
    })

# Combined
wins_all = master[master['pnl_pct'] > 0]
losses_all = master[master['pnl_pct'] <= 0]
wr_all = len(wins_all) / len(master) * 100
avg_w_all = wins_all['pnl_pct'].mean()
avg_l_all = losses_all['pnl_pct'].mean()
payoff_all = abs(avg_w_all / avg_l_all)
pf_all = wins_all['pnl_pct'].sum() / abs(losses_all['pnl_pct'].sum())
net_all = master['pnl_pct'].sum()
hold_all = master['hold_days'].mean()
span_all = f"{master['entry_date'].min().strftime('%b %Y')} - {master['exit_date'].max().strftime('%b %Y')}"

summary_rows.append({
    'Cohort': 'COMBINED (9 Cohorts)',
    'Calendar Span': span_all,
    'Trades': len(master),
    'Win Rate': f"{wr_all:.1f}%",
    'Avg Win': f"+{avg_w_all:.1f}%",
    'Avg Loss': f"{avg_l_all:.1f}%",
    'Payoff': f"{payoff_all:.2f}x",
    'PF': f"{pf_all:.2f}",
    'Net PnL': f"+{net_all:.1f}%",
    'Avg Hold': f"{hold_all:.1f}d"
})

summary_df = pd.DataFrame(summary_rows)
print("\n=== GRAND SUMMARY (ALL 9 COHORTS) ===")
print(summary_df.to_string(index=False))

# Update master csv with clean cohort name
master['cohort'] = master['cohort_clean']
master.drop(columns=['cohort_clean']).to_csv('new_strategy/master_all_295_ipo_trades.csv', index=False)

