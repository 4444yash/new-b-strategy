import os
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Load 295 master
df295 = pd.read_csv(os.path.join(BASE_DIR, 'research_archive', 'intermediate_csvs', 'master_all_295_ipo_trades.csv'))

# Load 2019-2020 cohort
df_2019_2020 = pd.read_csv(os.path.join(BASE_DIR, 'results', 'cohort_breakdowns', 'cohort2019_2020_trade_breakdown.csv'))
df_2019_2020['cohort'] = '0.2. Pre-COVID & COVID Recovery (2019-2020)'
df_2019_2020['regime'] = 'Pre-COVID & COVID Crash / Recovery (2019-2020)'

cols = ['cohort', 'symbol', 'name', 'entry_date', 'entry_price', 'exit_date', 'exit_price', 'pnl_pct', 'peak_gain_pct', 'hold_days', 'exit_reason']
for c in cols:
    if c not in df_2019_2020.columns:
        df_2019_2020[c] = np.nan
    if c not in df295.columns:
        df295[c] = np.nan

df2019_aligned = df_2019_2020[cols]
df295_aligned = df295[cols]

# Combine
master = pd.concat([df295_aligned, df2019_aligned], ignore_index=True)
master['entry_date'] = pd.to_datetime(master['entry_date'])
master['exit_date'] = pd.to_datetime(master['exit_date'])
master = master.sort_values(by='entry_date').reset_index(drop=True)

# Save Master 325
master.to_csv(os.path.join(BASE_DIR, 'results', 'master_all_325_ipo_trades.csv'), index=False)
print(f"Total Master Trades saved: {len(master)}")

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
    'Cohort': 'COMBINED (10 Cohorts)',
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
print("\n=== GRAND SUMMARY (ALL 10 COHORTS) ===")
print(summary_df.to_string(index=False))

# Realistic 5-Slot Portfolio Simulation Function
def run_portfolio(df_subset, initial_cap=1000000, max_slots=5, roundtrip_cost_pct=0.2):
    trades = df_subset.sort_values(by='entry_date').copy()
    capital = initial_cap
    active_slots = []
    trade_logs = []
    
    events = []
    for idx, r in trades.iterrows():
        events.append({'date': pd.to_datetime(r['entry_date']), 'type': 'entry', 'data': r})
        events.append({'date': pd.to_datetime(r['exit_date']), 'type': 'exit', 'data': r})
    
    events = sorted(events, key=lambda x: (x['date'], 0 if x['type'] == 'exit' else 1))
    
    skipped_count = 0
    peak_equity = initial_cap
    max_dd = 0.0
    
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
                
        tot_eq = capital + sum(s['allocated'] for s in active_slots)
        if tot_eq > peak_equity:
            peak_equity = tot_eq
        cur_dd = (peak_equity - tot_eq) / peak_equity
        if cur_dd > max_dd:
            max_dd = cur_dd
            
    tot_val = capital + sum(s['allocated'] for s in active_slots)
    
    start_d = trades['entry_date'].min()
    end_d = trades['exit_date'].max()
    years = (end_d - start_d).days / 365.25
    cagr = ((tot_val / initial_cap) ** (1.0 / years) - 1.0) * 100 if years > 0 else 0
    
    return {
        'start_val': initial_cap,
        'end_val': tot_val,
        'multiple': tot_val / initial_cap,
        'net_return': (tot_val - initial_cap) / initial_cap * 100,
        'cagr': cagr,
        'max_dd': max_dd * 100,
        'executed': len(trade_logs),
        'total': len(trades),
        'skipped': skipped_count,
        'span_years': years,
        'start_date': start_d.strftime('%b %Y'),
        'end_date': end_d.strftime('%b %Y')
    }

eras = {
    '1. 2018 Bear Test': master[master['cohort'] == '0. Bear Market 2018'],
    '2. 2019-2020 Pre-COVID/Recovery': master[master['cohort'] == '0.2. Pre-COVID & COVID Recovery (2019-2020)'],
    '3. 2021 IPO Frenzy': master[master['cohort'] == '0.5. Mega Frenzy 2021'],
    '4. 2022 Inflation Shock': master[master['cohort'] == '0.7. Inflation Shock 2022'],
    '5. Modern Walk-Forward (23-26)': master[master['cohort'].isin([
        '1. IS Dev 2023', '2. OOS 1 2024 H1', '3. OOS 2 2024 H2',
        '4. OOS 3 2025 H2', '5. OOS 4 Late 2025', '6. OOS 5 Mid 2026'
    ])],
    'Combined All-Time (2018-2026)': master
}

print("\n=== REALISTIC 5-SLOT PORTFOLIO BY ERA ===")
print(f"{'Era':<32} | {'Span':<18} | {'End Capital':<15} | {'Mult':<6} | {'CAGR':<8} | {'Max DD':<8} | {'Trades Exec/Total'}")
print("-" * 105)
for name, sub in eras.items():
    res = run_portfolio(sub)
    span_str = f"{res['start_date']} - {res['end_date']}"
    print(f"{name:<32} | {span_str:<18} | Rs {res['end_val']:>11,.2f} | {res['multiple']:>4.2f}x | {res['cagr']:>6.2f}% | {res['max_dd']:>6.2f}% | {res['executed']:>3d} / {res['total']:>3d} ({res['skipped']} skipped)")

# Monte Carlo 10,000 across all 325 trades
returns = master['pnl_pct'].values / 100.0
np.random.seed(42)
n_sims = 10000
mc_results = []
mc_drawdowns = []

for _ in range(n_sims):
    sim_returns = np.random.choice(returns, size=len(returns), replace=True)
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

print("\n=== 10,000 MONTE CARLO SIMULATION (ALL 325 TRADES) ===")
print(f"5th Percentile:  Rs {np.percentile(mc_results, 5)*1000000:,.0f} ({np.percentile(mc_results, 5):.2f}x)")
print(f"25th Percentile: Rs {np.percentile(mc_results, 25)*1000000:,.0f} ({np.percentile(mc_results, 25):.2f}x)")
print(f"50th Percentile: Rs {np.percentile(mc_results, 50)*1000000:,.0f} ({np.percentile(mc_results, 50):.2f}x)")
print(f"75th Percentile: Rs {np.percentile(mc_results, 75)*1000000:,.0f} ({np.percentile(mc_results, 75):.2f}x)")
print(f"95th Percentile: Rs {np.percentile(mc_results, 95)*1000000:,.0f} ({np.percentile(mc_results, 95):.2f}x)")
print(f"Prob > 1.0x (Profitable): {(mc_results > 1.0).mean()*100:.2f}%")
print(f"Prob >= 2.0x (Doubled):   {(mc_results >= 2.0).mean()*100:.2f}%")
print(f"Prob >= 3.0x (Tripled):   {(mc_results >= 3.0).mean()*100:.2f}%")
print(f"Prob Ruin (>50% Loss):    {(mc_results < 0.5).mean()*100:.4f}%")
print(f"Median Max DD:            {np.median(mc_drawdowns)*100:.2f}%")
print(f"95th Pct Max DD:          {np.percentile(mc_drawdowns, 95)*100:.2f}%")

