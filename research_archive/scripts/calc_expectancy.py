import pandas as pd
import numpy as np

master = pd.read_csv('new_strategy/master_all_325_ipo_trades.csv')
cost_pct = 0.50 # 50 bps round trip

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

rows = []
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
    
    win_rate = n_wins / n_total
    loss_rate = n_losses / n_total
    
    avg_win = wins.mean() if n_wins > 0 else 0.0
    avg_loss = losses.mean() if n_losses > 0 else 0.0 # negative
    
    expectancy_pct = (win_rate * avg_win) + (loss_rate * avg_loss)
    payoff = abs(avg_win / avg_loss) if avg_loss != 0 else 0.0
    expectancy_r = (win_rate * payoff) - loss_rate
    expected_rs_10k = (expectancy_pct / 100.0) * 10000.0
    
    gross_w = wins.sum()
    gross_l = abs(losses.sum())
    pf = gross_w / gross_l if gross_l > 0 else 0.0
    
    rows.append({
        'Cohort': c,
        'Trades': n_total,
        'Win Rate': f"{win_rate*100:.1f}%",
        'Avg Win': f"+{avg_win:.1f}%",
        'Avg Loss': f"{avg_loss:.1f}%",
        'Payoff': f"{payoff:.2f}x",
        'Expectancy (%)': f"{expectancy_pct:+.2f}%",
        'Expectancy (R)': f"{expectancy_r:+.2f}R",
        'Expectancy per Rs 10k': f"Rs {expected_rs_10k:+.0f}",
        'PF': f"{pf:.2f}"
    })

# Combined
all_net = master['pnl_pct'] - cost_pct
wins_all = all_net[all_net > 0]
losses_all = all_net[all_net <= 0]
wr_all = len(wins_all) / len(master)
lr_all = len(losses_all) / len(master)
aw_all = wins_all.mean()
al_all = losses_all.mean()
exp_all = (wr_all * aw_all) + (lr_all * al_all)
payoff_all = abs(aw_all / al_all)
exp_r_all = (wr_all * payoff_all) - lr_all
exp_rs_all = (exp_all / 100.0) * 10000.0
pf_all = wins_all.sum() / abs(losses_all.sum())

rows.append({
    'Cohort': 'COMBINED (All 10 Cohorts)',
    'Trades': len(master),
    'Win Rate': f"{wr_all*100:.1f}%",
    'Avg Win': f"+{aw_all:.1f}%",
    'Avg Loss': f"{al_all:.1f}%",
    'Payoff': f"{payoff_all:.2f}x",
    'Expectancy (%)': f"{exp_all:+.2f}%",
    'Expectancy (R)': f"{exp_r_all:+.2f}R",
    'Expectancy per Rs 10k': f"Rs {exp_rs_all:+.0f}",
    'PF': f"{pf_all:.2f}"
})

exp_df = pd.DataFrame(rows)
print(exp_df.to_string(index=False))
