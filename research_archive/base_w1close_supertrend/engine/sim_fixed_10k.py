import os
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
master = pd.read_csv(os.path.join(BASE_DIR, 'results', 'master_all_325_ipo_trades.csv'))
master['entry_date'] = pd.to_datetime(master['entry_date'])
master['exit_date'] = pd.to_datetime(master['exit_date'])
master = master.sort_values(by=['entry_date', 'symbol']).reset_index(drop=True)

# Fixed Capital Simulation:
# Initial Capital = Rs 1,60,000
# Fixed allocation per trade = Rs 10,000
# Can take up to 16 concurrent trades at Rs 10,000 each!
# Does any trade get skipped if we have Rs 1,60,000 and max concurrency is 16?
# Let's track exact cash and active slots day by day!

cost_pct = 0.5 # 0.5% round-trip cost

trades = master.copy()
events = []
for idx, r in trades.iterrows():
    events.append({'date': r['entry_date'], 'type': 'entry', 'idx': idx, 'data': r})
    events.append({'date': r['exit_date'], 'type': 'exit', 'idx': idx, 'data': r})

events = sorted(events, key=lambda x: (x['date'], 0 if x['type'] == 'exit' else 1))

cash = 160000.0
active_positions = {}
trade_history = []
skipped_trades = []

equity_curve = []
peak_equity = 160000.0
max_dd = 0.0

for ev in events:
    d = ev['date']
    idx = ev['idx']
    r = ev['data']
    
    if ev['type'] == 'exit':
        if idx in active_positions:
            pos = active_positions.pop(idx)
            raw_pnl_pct = r['pnl_pct'] - cost_pct
            pnl_rupees = pos['allocated'] * (raw_pnl_pct / 100.0)
            returned_capital = pos['allocated'] + pnl_rupees
            cash += returned_capital
            trade_history.append({
                'symbol': r['symbol'],
                'cohort': r['cohort'],
                'entry_date': pos['entry_date'],
                'exit_date': d,
                'allocated': pos['allocated'],
                'pnl_pct': raw_pnl_pct,
                'pnl_rupees': pnl_rupees,
                'cash_after': cash
            })
    elif ev['type'] == 'entry':
        # Check if cash available >= 10,000
        if cash >= 10000.0:
            alloc = 10000.0
            cash -= alloc
            active_positions[idx] = {
                'symbol': r['symbol'],
                'entry_date': d,
                'allocated': alloc
            }
        else:
            skipped_trades.append({
                'symbol': r['symbol'],
                'entry_date': d,
                'cash_available': cash
            })
            
    # Calculate current total equity (cash + invested capital)
    tot_equity = cash + sum(p['allocated'] for p in active_positions.values())
    if tot_equity > peak_equity:
        peak_equity = tot_equity
    cur_dd = (peak_equity - tot_equity) / peak_equity
    if cur_dd > max_dd:
        max_dd = cur_dd
    equity_curve.append({'date': d, 'equity': tot_equity, 'cash': cash, 'open_pos': len(active_positions)})

final_equity = cash + sum(p['allocated'] for p in active_positions.values())
net_profit_rupees = final_equity - 160000.0
pct_return = (net_profit_rupees / 160000.0) * 100.0

print("=== RESULTS: RS 1,60,000 CAPITAL WITH FIXED RS 10,000 PER TRADE ===")
print(f"Starting Capital: Rs 1,60,000")
print(f"Position Size per Trade: Fixed Rs 10,000 (Non-compounding fixed unit)")
print(f"Round-Trip Transaction Cost: 0.50% (50 bps)")
print(f"Total Available Trades: {len(trades)}")
print(f"Trades Successfully Executed: {len(trade_history)} ({len(trade_history)/len(trades)*100:.1f}%)")
print(f"Trades Skipped (due to cash < Rs 10k): {len(skipped_trades)}")

print(f"\nFinal Portfolio Equity: Rs {final_equity:,.2f}")
print(f"Total Net Profit in Rupees: Rs {net_profit_rupees:,.2f}")
print(f"Overall Percentage Return on Rs 1.6L Capital: +{pct_return:.1f}%")
print(f"Maximum Portfolio Drawdown: {max_dd*100:.2f}%")

# Trade statistics for the executed trades
th_df = pd.DataFrame(trade_history)
wins = th_df[th_df['pnl_rupees'] > 0]
losses = th_df[th_df['pnl_rupees'] <= 0]
print(f"\nWin Rate: {len(wins)/len(th_df)*100:.1f}% ({len(wins)} Wins / {len(losses)} Losses)")
print(f"Total Gross Profits: Rs {wins['pnl_rupees'].sum():,.2f}")
print(f"Total Gross Losses:  Rs {losses['pnl_rupees'].sum():,.2f}")
print(f"Average Winning Trade: +Rs {wins['pnl_rupees'].mean():,.2f} (+{wins['pnl_pct'].mean():.1f}%)")
print(f"Average Losing Trade:  -Rs {abs(losses['pnl_rupees'].mean()):,.2f} ({losses['pnl_pct'].mean():.1f}%)")
print(f"Profit Factor: {wins['pnl_rupees'].sum() / abs(losses['pnl_rupees'].sum()):.2f}")

# Cohort-wise breakdown of profits in Rupees
print("\n--- Profit Breakdown by Era in Rupees ---")
cohort_pnl = th_df.groupby('cohort').agg(
    Trades=('pnl_rupees', 'count'),
    Net_Profit_Rs=('pnl_rupees', 'sum'),
    Win_Rate=('pnl_rupees', lambda x: f"{(x > 0).mean()*100:.1f}%"),
    Avg_PnL_per_Trade=('pnl_rupees', 'mean')
).reset_index()
print(cohort_pnl.to_string(index=False))

