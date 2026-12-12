import pandas as pd
import numpy as np

# 1. Load Master 260
df260 = pd.read_csv('new_strategy/master_all_260_ipo_trades.csv')

# 2. Load Cohort 2022 (35 trades)
df2022 = pd.read_csv('new_strategy/cohort2022_trade_breakdown.csv')
df2022['cohort'] = 'Cohort 0.7 (Inflation Shock 2022)'
df2022['regime'] = 'Global Rate-Hike / Inflation Shock (2022)'

# Ensure consistent columns
cols = ['cohort', 'symbol', 'name', 'entry_date', 'entry_price', 'exit_date', 'exit_price', 'pnl_pct', 'peak_gain_pct', 'hold_days', 'exit_reason']
for c in cols:
    if c not in df2022.columns:
        df2022[c] = np.nan
    if c not in df260.columns:
        df260[c] = np.nan

df2022_aligned = df2022[cols]
df260_aligned = df260[cols]

# Combine
master = pd.concat([df260_aligned, df2022_aligned], ignore_index=True)
master['entry_date'] = pd.to_datetime(master['entry_date'])
master['exit_date'] = pd.to_datetime(master['exit_date'])
master = master.sort_values(by='entry_date').reset_index(drop=True)

# Save Master 295
master.to_csv('new_strategy/master_all_295_ipo_trades.csv', index=False)
print(f"Total Master Trades saved: {len(master)}")

# Generate Cohort Breakdown Table
cohorts_order = [
    'Cohort 0 (Bear Market 2018)',
    'Cohort 0.5 (Mega Frenzy 2021)',
    'Cohort 0.7 (Inflation Shock 2022)',
    'Cohort 1 (In-Sample Dev)',
    'Cohort 2 (OOS 1)',
    'Cohort 3 (OOS 2)',
    'Cohort 4 (OOS 3)',
    'Cohort 5 (OOS 4)',
    'Cohort 6 (OOS 5 Mid 2026)'
]

summary_rows = []
for c in cohorts_order:
    cdf = master[master['cohort'] == c]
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

# Add Combined Row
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
print("\n=== GRAND SUMMARY (9 COHORTS) ===")
print(summary_df.to_string(index=False))

# Realistic 5-Slot Portfolio Simulation
def simulate_portfolio(trades_df, initial_capital=1000000, max_slots=5, roundtrip_cost_pct=0.2):
    trades = trades_df.sort_values(by='entry_date').copy()
    capital = initial_capital
    active_slots = []
    daily_equity = []
    trade_logs = []
    
    events = []
    for idx, r in trades.iterrows():
        events.append({'date': pd.to_datetime(r['entry_date']), 'type': 'entry', 'data': r})
        events.append({'date': pd.to_datetime(r['exit_date']), 'type': 'exit', 'data': r})
    
    events = sorted(events, key=lambda x: (x['date'], 0 if x['type'] == 'exit' else 1))
    
    skipped_count = 0
    slot_occupancy = {}
    
    for ev in events:
        d = ev['date']
        if ev['type'] == 'exit':
            sym = ev['data']['symbol']
            ed = ev['data']['entry_date']
            matching = [s for s in active_slots if s['symbol'] == sym and s['entry_date'] == ed]
            if matching:
                s = matching[0]
                active_slots.remove(s)
                raw_pnl = ev['data']['pnl_pct'] - roundtrip_cost_pct
                pnl_cash = s['allocated'] * (raw_pnl / 100.0)
                capital += (s['allocated'] + pnl_cash)
                trade_logs.append({
                    'symbol': sym,
                    'entry_date': ed,
                    'exit_date': d,
                    'allocated': s['allocated'],
                    'pnl_pct': raw_pnl,
                    'pnl_cash': pnl_cash,
                    'capital_after': capital
                })
        elif ev['type'] == 'entry':
            if len(active_slots) < max_slots:
                # 20% of current capital
                alloc = capital / (max_slots - len(active_slots))
                if alloc > capital:
                    alloc = capital
                capital -= alloc
                active_slots.append({
                    'symbol': ev['data']['symbol'],
                    'entry_date': d,
                    'allocated': alloc
                })
            else:
                skipped_count += 1
    
    total_val = capital + sum(s['allocated'] for s in active_slots)
    return total_val, trade_logs, skipped_count

tot_val, logs, skipped = simulate_portfolio(master)
portfolio_net_gain = (tot_val - 1000000) / 1000000 * 100
print(f"\n=== REALISTIC 5-SLOT PORTFOLIO (9 COHORTS) ===")
print(f"Starting Capital: Rs 10,00,000")
print(f"Ending Capital: Rs {tot_val:,.2f}")
print(f"Total Portfolio Return: +{portfolio_net_gain:.2f}%")
print(f"Trades Taken: {len(logs)} / {len(master)} (Skipped due to 5-slot constraint: {skipped})")

# 10,000-Run Monte Carlo Simulation
np.random.seed(42)
returns = master['pnl_pct'].values / 100.0
n_sims = 10000
mc_results = []
mc_drawdowns = []

for _ in range(n_sims):
    sim_returns = np.random.choice(returns, size=len(returns), replace=True)
    # simulate fixed 20% position size per trade
    equity = 1.0
    peak = 1.0
    max_dd = 0.0
    for r in sim_returns:
        pos_pnl = 0.20 * r
        equity *= (1.0 + pos_pnl)
        if equity > peak:
            peak = equity
        dd = (peak - equity) / peak
        if dd > max_dd:
            max_dd = dd
    mc_results.append(equity)
    mc_drawdowns.append(max_dd)

mc_results = np.array(mc_results)
mc_drawdowns = np.array(mc_drawdowns)

print(f"\n=== 10,000 MONTE CARLO SIMULATION (9 COHORTS, 295 TRADES) ===")
print(f"Median Capital Growth: {np.median(mc_results):.2f}x (+{(np.median(mc_results)-1)*100:.1f}%)")
print(f"5th Percentile (Worst 5% luck): {np.percentile(mc_results, 5):.2f}x (+{(np.percentile(mc_results, 5)-1)*100:.1f}%)")
print(f"25th Percentile: {np.percentile(mc_results, 25):.2f}x (+{(np.percentile(mc_results, 25)-1)*100:.1f}%)")
print(f"75th Percentile: {np.percentile(mc_results, 75):.2f}x (+{(np.percentile(mc_results, 75)-1)*100:.1f}%)")
print(f"95th Percentile: {np.percentile(mc_results, 95):.2f}x (+{(np.percentile(mc_results, 95)-1)*100:.1f}%)")
print(f"Median Max Drawdown: {np.median(mc_drawdowns)*100:.1f}%")
print(f"95th Percentile Max Drawdown: {np.percentile(mc_drawdowns, 95)*100:.1f}%")
print(f"Probability of Positive Return: {(mc_results > 1.0).mean() * 100:.2f}%")

