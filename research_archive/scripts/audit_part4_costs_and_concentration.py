import pandas as pd
import numpy as np

master = pd.read_csv('new_strategy/master_all_325_ipo_trades.csv')
master['entry_date'] = pd.to_datetime(master['entry_date'])
master['exit_date'] = pd.to_datetime(master['exit_date'])

print("=== QUESTION 4: COSTS (0.5% ROUND TRIP) AND CONCENTRATION (TOP 3 WINNERS REMOVED) ===")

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

# 1. Top 3 Winners Removed per Cohort
print("\n--- A. IMPACT OF REMOVING TOP 3 WINNERS PER COHORT ---")
conc_rows = []
for c in cohorts_order:
    cdf = master[master['cohort'] == c].copy()
    if len(cdf) == 0:
        continue
    # identify top 3 winners
    top3 = cdf.sort_values(by='pnl_pct', ascending=False).head(3)
    top3_names = [f"{r['symbol']} (+{r['pnl_pct']:.1f}%)" for _, r in top3.iterrows()]
    
    # filter out top 3
    cdf_no_top3 = cdf.drop(top3.index)
    
    wins = cdf_no_top3[cdf_no_top3['pnl_pct'] > 0]
    losses = cdf_no_top3[cdf_no_top3['pnl_pct'] <= 0]
    wr = len(wins) / len(cdf_no_top3) * 100
    avg_w = wins['pnl_pct'].mean() if len(wins) > 0 else 0
    avg_l = losses['pnl_pct'].mean() if len(losses) > 0 else 0
    gross_w = wins['pnl_pct'].sum()
    gross_l = abs(losses['pnl_pct'].sum())
    pf = gross_w / gross_l if gross_l > 0 else 0
    net_pnl = cdf_no_top3['pnl_pct'].sum()
    
    conc_rows.append({
        'Cohort': c,
        'Original Trades': len(cdf),
        'After Drop': len(cdf_no_top3),
        'Top 3 Winners Removed': ', '.join(top3_names),
        'Win Rate': f"{wr:.1f}%",
        'Avg Win': f"+{avg_w:.1f}%",
        'Avg Loss': f"{avg_l:.1f}%",
        'PF (Ex-Top 3)': f"{pf:.2f}",
        'Net PnL (Ex-Top 3)': f"{net_pnl:+.1f}%"
    })

conc_df = pd.DataFrame(conc_rows)
print(conc_df[['Cohort', 'After Drop', 'PF (Ex-Top 3)', 'Net PnL (Ex-Top 3)', 'Top 3 Winners Removed']].to_string(index=False))

# 2. Portfolio Re-run with 0.5% (50 bps) round-trip friction
# Let's use strict deterministic slot allocation: fixed 20% of total portfolio equity, tie-breaker = highest breakout % at signal close!
print("\n--- B. 5-SLOT PORTFOLIO UNDER 0.5% ROUND-TRIP FRICTION ---")

def run_portfolio_robust(df_subset, initial_cap=1000000, max_slots=5, roundtrip_cost_pct=0.5):
    trades = df_subset.sort_values(by=['entry_date', 'symbol']).copy()
    capital = initial_cap # cash
    active_slots = []
    trade_logs = []
    
    events = []
    for idx, r in trades.iterrows():
        events.append({'date': r['entry_date'], 'type': 'entry', 'data': r})
        events.append({'date': r['exit_date'], 'type': 'exit', 'data': r})
    
    # Exits processed first at date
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
            total_equity = capital + sum(s['allocated'] for s in active_slots)
            slot_target = total_equity / max_slots
            if len(active_slots) < max_slots and capital >= (slot_target * 0.5):
                alloc = min(capital, slot_target)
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
        'span': f"{start_d.strftime('%b %Y')} - {end_d.strftime('%b %Y')}"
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

cost_results = []
for name, sub in eras.items():
    r_02 = run_portfolio_robust(sub, roundtrip_cost_pct=0.2)
    r_05 = run_portfolio_robust(sub, roundtrip_cost_pct=0.5)
    cost_results.append({
        'Era': name,
        'Span': r_05['span'],
        'End (0.2% Cost)': f"Rs {r_02['end_val']:,.0f} ({r_02['multiple']:.2f}x)",
        'End (0.5% Cost)': f"Rs {r_05['end_val']:,.0f} ({r_05['multiple']:.2f}x)",
        'CAGR (0.5%)': f"{r_05['cagr']:.2f}%",
        'Max DD (0.5%)': f"{r_05['max_dd']:.2f}%",
        'Trades Exec/Total': f"{r_05['executed']} / {r_05['total']}"
    })

print(pd.DataFrame(cost_results).to_string(index=False))

