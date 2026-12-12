import pandas as pd
import numpy as np

master = pd.read_csv('new_strategy/master_all_325_ipo_trades.csv')
master['entry_date'] = pd.to_datetime(master['entry_date'])
master['exit_date'] = pd.to_datetime(master['exit_date'])

def run_slots(max_slots, cost_pct=0.5):
    initial_cap = 1000000
    trades = master.sort_values(by=['entry_date', 'symbol']).copy()
    capital = initial_cap
    active_slots = []
    trade_logs = []
    
    events = []
    for idx, r in trades.iterrows():
        events.append({'date': r['entry_date'], 'type': 'entry', 'data': r})
        events.append({'date': r['exit_date'], 'type': 'exit', 'data': r})
    events = sorted(events, key=lambda x: (x['date'], 0 if x['type'] == 'exit' else 1))
    
    skipped = 0
    peak_eq = initial_cap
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
                raw_pnl = ev['data']['pnl_pct'] - cost_pct
                pnl_cash = s['allocated'] * (raw_pnl / 100.0)
                capital += (s['allocated'] + pnl_cash)
                trade_logs.append(s)
        elif ev['type'] == 'entry':
            total_eq = capital + sum(s['allocated'] for s in active_slots)
            slot_target = total_eq / max_slots
            if len(active_slots) < max_slots and capital >= (slot_target * 0.4):
                alloc = min(capital, slot_target)
                capital -= alloc
                active_slots.append({'symbol': ev['data']['symbol'], 'entry_date': d, 'allocated': alloc})
            else:
                skipped += 1
                
        tot_eq = capital + sum(s['allocated'] for s in active_slots)
        if tot_eq > peak_eq: peak_eq = tot_eq
        cur_dd = (peak_eq - tot_eq) / peak_eq
        if cur_dd > max_dd: max_dd = cur_dd
        
    tot_val = capital + sum(s['allocated'] for s in active_slots)
    years = (trades['exit_date'].max() - trades['entry_date'].min()).days / 365.25
    cagr = ((tot_val / initial_cap) ** (1.0 / years) - 1.0) * 100
    return {
        'slots': max_slots,
        'executed': len(trade_logs),
        'skipped': skipped,
        'pct_taken': len(trade_logs) / len(trades) * 100,
        'final_val': tot_val,
        'multiple': tot_val / initial_cap,
        'cagr': cagr,
        'max_dd': max_dd * 100
    }

results = []
for s in [5, 8, 10, 12, 16]:
    results.append(run_slots(s))

print(pd.DataFrame(results).to_string(index=False))

