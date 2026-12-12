import pandas as pd

df = pd.read_csv('new_strategy/master_all_124_ipo_trades.csv')
df['entry_date'] = pd.to_datetime(df['entry_date'].astype(str).str.slice(0, 10))
df['exit_date'] = pd.to_datetime(df['exit_date'].astype(str).str.slice(0, 10))
df = df.sort_values('entry_date').reset_index(drop=True)

initial_cap = 1_000_000
max_slots = 5

min_date = df['entry_date'].min()
max_date = df['exit_date'].max()
all_dates = pd.date_range(min_date, max_date, freq='B')

cash = initial_cap
active_positions = []
equity_curve = []

for cur_date in all_dates:
    surviving = []
    for pos in active_positions:
        if pos['exit_date'] <= cur_date:
            pnl = pos['cost'] * (pos['pnl_pct'] / 100.0)
            cash += (pos['cost'] + pnl)
        else:
            surviving.append(pos)
    active_positions = surviving
    
    cur_entries = df[df['entry_date'] == cur_date]
    for _, tr in cur_entries.iterrows():
        if len(active_positions) < max_slots:
            total_equity = cash + sum([p['cost'] for p in active_positions])
            slot_size = min(cash, total_equity / max_slots)
            if slot_size > 1000:
                cash -= slot_size
                active_positions.append({
                    'symbol': tr['symbol'],
                    'cost': slot_size,
                    'exit_date': tr['exit_date'],
                    'pnl_pct': tr['pnl_pct']
                })
                
    total_equity = cash + sum([p['cost'] for p in active_positions])
    equity_curve.append({'date': cur_date, 'equity': total_equity})

eq_df = pd.DataFrame(equity_curve)
final_eq = eq_df['equity'].iloc[-1]
eq_df['hwm'] = eq_df['equity'].cummax()
eq_df['dd_pct'] = (eq_df['equity'] - eq_df['hwm']) / eq_df['hwm'] * 100.0
max_dd = eq_df['dd_pct'].min()

print("=" * 80)
print(f"FULL 127-TRADE 5-SLOT PORTFOLIO SIMULATION (2021-2026):")
print(f"  Starting Capital: Rs {initial_cap:,.0f}")
print(f"  Final Capital:    Rs {final_eq:,.0f} ({final_eq/initial_cap:.2f}x)")
print(f"  Max Drawdown:     {max_dd:.2f}%")
print("=" * 80)
