import pandas as pd

df295 = pd.read_csv('new_strategy/master_all_295_ipo_trades.csv')
df325 = pd.read_csv('new_strategy/master_all_325_ipo_trades.csv')

modern_cohorts = ['1. IS Dev 2023', '2. OOS 1 2024 H1', '3. OOS 2 2024 H2', '4. OOS 3 2025 H2', '5. OOS 4 Late 2025', '6. OOS 5 Mid 2026']

m295 = df295[df295['cohort'].isin(modern_cohorts)].sort_values(by='entry_date').reset_index(drop=True)
m325 = df325[df325['cohort'].isin(modern_cohorts)].sort_values(by='entry_date').reset_index(drop=True)

print(f"Len m295: {len(m295)}, Len m325: {len(m325)}")

# Let's run exact same simulation on m295 and m325
def sim(df, cap=1000000, max_slots=5, cost=0.2):
    trades = df.sort_values(by='entry_date').copy()
    capital = cap
    active_slots = []
    trade_logs = []
    events = []
    for idx, r in trades.iterrows():
        events.append({'date': pd.to_datetime(r['entry_date']), 'type': 'entry', 'data': r})
        events.append({'date': pd.to_datetime(r['exit_date']), 'type': 'exit', 'data': r})
    events = sorted(events, key=lambda x: (x['date'], 0 if x['type'] == 'exit' else 1))
    
    for ev in events:
        d = ev['date']
        if ev['type'] == 'exit':
            sym = ev['data']['symbol']
            ed = ev['data']['entry_date']
            matching = [s for s in active_slots if s['symbol'] == sym and s['entry_date'] == ed]
            if matching:
                s = matching[0]
                active_slots.remove(s)
                raw_pnl = ev['data']['pnl_pct'] - cost
                pnl_cash = s['allocated'] * (raw_pnl / 100.0)
                capital += (s['allocated'] + pnl_cash)
                trade_logs.append({'sym': sym, 'pnl': raw_pnl, 'cash_pnl': pnl_cash})
        elif ev['type'] == 'entry':
            if len(active_slots) < max_slots:
                alloc = capital / (max_slots - len(active_slots))
                if alloc > capital: alloc = capital
                capital -= alloc
                active_slots.append({'symbol': ev['data']['symbol'], 'entry_date': d, 'allocated': alloc})
    tot_val = capital + sum(s['allocated'] for s in active_slots)
    return tot_val, len(trade_logs)

val1, logs1 = sim(m295)
val2, logs2 = sim(m325)
print(f"Result on m295: Rs {val1:,.2f} ({logs1} trades)")
print(f"Result on m325: Rs {val2:,.2f} ({logs2} trades)")

