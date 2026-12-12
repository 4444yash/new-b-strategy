import os
import pandas as pd
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
master = pd.read_csv(os.path.join(BASE_DIR, 'results', 'master_all_325_ipo_trades.csv'))
cost_pct = 0.50

cohorts_order = [
    '0. Bear Market 2018',
    '0.2. Pre-COVID & COVID Recovery (2019-2020)',
    '0.5. Mega Frenzy 2021',
    '0.7. Inflation Shock 2022',
    '1. IS Dev 2023',
    '2. OOS 1 2024 H1',
    '3. OOS 2 2024 H2',
    '4. OOS 3 2025 H2',
    '5. OOS 4 Late 2025',
    '6. OOS 5 Mid 2026'
]

cohort_stats = []
for c in cohorts_order:
    sub = master[master['cohort'] == c].copy()
    if len(sub) == 0:
        continue
    net_returns = sub['pnl_pct'] - cost_pct
    wins = net_returns[net_returns > 0]
    losses = net_returns[net_returns <= 0]
    
    n_total = len(sub)
    n_wins = len(wins)
    n_losses = len(losses)
    
    wr = (n_wins / n_total) * 100
    aw = wins.mean() if n_wins > 0 else 0.0
    al = losses.mean() if n_losses > 0 else 0.0
    payoff = abs(aw / al) if al != 0 else 0.0
    exp_pct = (n_wins/n_total * aw) + (n_losses/n_total * al)
    exp_r = (n_wins/n_total * payoff) - (n_losses/n_total)
    exp_rs = (exp_pct / 100.0) * 10000.0
    pf = wins.sum() / abs(losses.sum()) if len(losses) > 0 else 0.0
    net_pnl = net_returns.sum()
    
    span = f"{pd.to_datetime(sub['entry_date']).min().strftime('%b %Y')} - {pd.to_datetime(sub['exit_date']).max().strftime('%b %Y')}"
    
    cohort_stats.append({
        'cohort': c,
        'span': span,
        'trades': n_total,
        'win_rate': round(wr, 1),
        'avg_win': round(aw, 1),
        'avg_loss': round(al, 1),
        'payoff': round(payoff, 2),
        'expectancy_pct': round(exp_pct, 2),
        'expectancy_r': round(exp_r, 2),
        'expectancy_rs10k': round(exp_rs, 0),
        'pf': round(pf, 2),
        'net_pnl': round(net_pnl, 1)
    })

# Add combined
all_net = master['pnl_pct'] - cost_pct
wins_all = all_net[all_net > 0]
losses_all = all_net[all_net <= 0]
wr_all = (len(wins_all) / len(master)) * 100
aw_all = wins_all.mean()
al_all = losses_all.mean()
payoff_all = abs(aw_all / al_all)
exp_all = (len(wins_all)/len(master) * aw_all) + (len(losses_all)/len(master) * al_all)
exp_r_all = (len(wins_all)/len(master) * payoff_all) - (len(losses_all)/len(master))
exp_rs_all = (exp_all / 100.0) * 10000.0
pf_all = wins_all.sum() / abs(losses_all.sum())
span_all = f"{pd.to_datetime(master['entry_date']).min().strftime('%b %Y')} - {pd.to_datetime(master['exit_date']).max().strftime('%b %Y')}"

combined_stats = {
    'cohort': 'COMBINED (All 10 Cohorts)',
    'span': span_all,
    'trades': len(master),
    'win_rate': round(wr_all, 1),
    'avg_win': round(aw_all, 1),
    'avg_loss': round(al_all, 1),
    'payoff': round(payoff_all, 2),
    'expectancy_pct': round(exp_all, 2),
    'expectancy_r': round(exp_r_all, 2),
    'expectancy_rs10k': round(exp_rs_all, 0),
    'pf': round(pf_all, 2),
    'net_pnl': round(all_net.sum(), 1)
}

# Clean trade history
trade_records = []
for idx, r in master.sort_values(by='entry_date', ascending=False).iterrows():
    pnl_net = r['pnl_pct'] - cost_pct
    trade_records.append({
        'symbol': r['symbol'],
        'name': r['name'],
        'cohort': r['cohort'],
        'entry_date': str(r['entry_date']),
        'entry_price': round(float(r['entry_price']), 2),
        'exit_date': str(r['exit_date']),
        'exit_price': round(float(r['exit_price']), 2),
        'pnl_pct': round(float(pnl_net), 2),
        'peak_gain_pct': round(float(r['peak_gain_pct']), 1),
        'hold_days': int(r['hold_days']),
        'exit_reason': r['exit_reason']
    })

data_payload = {
    'cohort_summary': cohort_stats,
    'combined_summary': combined_stats,
    'historical_trades': trade_records
}

for out_path in [
    os.path.join(BASE_DIR, 'results', 'historical_cohort_data.json'),
    os.path.join(BASE_DIR, 'deployment', 'historical_cohort_data.json'),
    os.path.join(BASE_DIR, 'deployment', 'data', 'historical_cohort_data.json'),
]:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'w') as f:
        json.dump(data_payload, f, indent=2)

print(f"Exported {len(trade_records)} historical trades and {len(cohort_stats)} cohorts to JSON.")

