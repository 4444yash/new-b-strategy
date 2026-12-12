import pandas as pd
import numpy as np

master = pd.read_csv('new_strategy/master_all_295_ipo_trades.csv')
master['entry_date'] = pd.to_datetime(master['entry_date'])
master['exit_date'] = pd.to_datetime(master['exit_date'])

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
    daily_equity = []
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
    
    # Calculate CAGR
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

periods = {
    '2018 Bear': master[master['cohort'] == '0. Bear Market 2018'],
    '2021 Frenzy': master[master['cohort'] == '0.5. Mega Frenzy 2021'],
    '2022 Inflation Shock': master[master['cohort'] == '0.7. Inflation Shock 2022'],
    'Modern Walk-Forward': master[master['cohort'].isin([
        '1. IS Dev 2023', '2. OOS 1 2024 H1', '3. OOS 2 2024 H2',
        '4. OOS 3 2025 H2', '5. OOS 4 Late 2025', '6. OOS 5 Mid 2026'
    ])],
    'Combined All-Time': master
}

print(f"{'Period':<22} | {'Span':<18} | {'End Capital':<15} | {'Mult':<6} | {'CAGR':<8} | {'Max DD':<8} | {'Trades Exec/Total'}")
print("-" * 95)
for name, sub in periods.items():
    res = run_portfolio(sub)
    span_str = f"{res['start_date']} - {res['end_date']}"
    print(f"{name:<22} | {span_str:<18} | Rs {res['end_val']:>11,.2f} | {res['multiple']:>4.2f}x | {res['cagr']:>6.2f}% | {res['max_dd']:>6.2f}% | {res['executed']:>3d} / {res['total']:>3d} ({res['skipped']} skipped)")

