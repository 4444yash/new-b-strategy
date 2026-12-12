import pandas as pd
import numpy as np

master = pd.read_csv('new_strategy/master_all_325_ipo_trades.csv')
master['entry_date'] = pd.to_datetime(master['entry_date'])
master['exit_date'] = pd.to_datetime(master['exit_date'])
master = master.sort_values(by=['entry_date', 'symbol']).reset_index(drop=True)

cost_pct = 0.50 # 50 bps round trip

cash = 160000.0
position_size = 10000.0

active_positions = {}
trade_logs = []
skipped_trades = []

# Collect all unique dates
all_dates = sorted(list(set(master['entry_date']).union(set(master['exit_date']))))

peak_equity = 160000.0
max_dd = 0.0

for cur_date in all_dates:
    # 1. First process EXITS for positions that entered BEFORE today (e.g. at market open or previous days)
    # Actually, multi-day exits happen at market close or stop loss during the day
    # Let's handle exits that mature today
    # But wait, if a trade entered TODAY and stopped out TODAY, it enters at open and exits intraday
    
    # Process exits for trades entered strictly before cur_date
    exiting_prior = [idx for idx, pos in active_positions.items() if pos['exit_date'] == cur_date]
    for idx in exiting_prior:
        pos = active_positions.pop(idx)
        raw_pnl = pos['pnl_pct'] - cost_pct
        pnl_cash = pos['allocated'] * (raw_pnl / 100.0)
        cash += (pos['allocated'] + pnl_cash)
        trade_logs.append({
            'idx': idx,
            'symbol': pos['symbol'],
            'cohort': pos['cohort'],
            'entry_date': pos['entry_date'],
            'exit_date': cur_date,
            'allocated': pos['allocated'],
            'pnl_pct': raw_pnl,
            'pnl_cash': pnl_cash,
            'exit_reason': pos['exit_reason']
        })
        
    # 2. Process ENTRIES scheduled for today
    entering_today = master[master['entry_date'] == cur_date]
    for idx, r in entering_today.iterrows():
        if cash >= position_size:
            cash -= position_size
            active_positions[idx] = {
                'symbol': r['symbol'],
                'cohort': r['cohort'],
                'entry_date': cur_date,
                'exit_date': r['exit_date'],
                'allocated': position_size,
                'pnl_pct': r['pnl_pct'],
                'exit_reason': r['exit_reason']
            }
        else:
            skipped_trades.append({
                'idx': idx,
                'symbol': r['symbol'],
                'entry_date': cur_date,
                'cash_available': cash
            })
            
    # 3. Process same-day EXITS (trades that entered today and stopped out today)
    exiting_today = [idx for idx, pos in active_positions.items() if pos['exit_date'] == cur_date]
    for idx in exiting_today:
        pos = active_positions.pop(idx)
        raw_pnl = pos['pnl_pct'] - cost_pct
        pnl_cash = pos['allocated'] * (raw_pnl / 100.0)
        cash += (pos['allocated'] + pnl_cash)
        trade_logs.append({
            'idx': idx,
            'symbol': pos['symbol'],
            'cohort': pos['cohort'],
            'entry_date': pos['entry_date'],
            'exit_date': cur_date,
            'allocated': pos['allocated'],
            'pnl_pct': raw_pnl,
            'pnl_cash': pnl_cash,
            'exit_reason': pos['exit_reason']
        })
        
    # Track equity
    tot_equity = cash + sum(p['allocated'] for p in active_positions.values())
    if tot_equity > peak_equity:
        peak_equity = tot_equity
    cur_dd = (peak_equity - tot_equity) / peak_equity
    if cur_dd > max_dd:
        max_dd = cur_dd

final_equity = cash + sum(p['allocated'] for p in active_positions.values())
net_profit_rs = final_equity - 160000.0

print("=== EXACT REAL-TIME SIMULATION: RS 1,60,000 START, RS 10,000 PER TRADE ===")
print(f"Total Available Signals: {len(master)}")
print(f"Total Executed Trades:   {len(trade_logs)} / {len(master)} ({len(trade_logs)/len(master)*100:.1f}%)")
print(f"Total Skipped Trades:    {len(skipped_trades)} (Times when cash fell below Rs 10k)")
print(f"Active Positions Remaining: {len(active_positions)}")

print(f"\nStarting Capital:       Rs 1,60,000.00")
print(f"Final Portfolio Equity: Rs {final_equity:,.2f}")
print(f"Total Net Profit:       Rs {net_profit_rs:,.2f} (+{net_profit_rs/160000.0*100:.2f}%)")
print(f"Maximum Paper Drawdown: {max_dd*100:.2f}%")

tdf = pd.DataFrame(trade_logs)
wins = tdf[tdf['pnl_cash'] > 0]
losses = tdf[tdf['pnl_cash'] <= 0]
print(f"\nWin Rate: {len(wins)/len(tdf)*100:.1f}% ({len(wins)}W / {len(losses)}L)")
print(f"Gross Profit in Rupees:  Rs {wins['pnl_cash'].sum():,.2f}")
print(f"Gross Losses in Rupees: -Rs {abs(losses['pnl_cash'].sum()):,.2f}")
print(f"Profit Factor:           {wins['pnl_cash'].sum() / abs(losses['pnl_cash'].sum()):.2f}")
print(f"Average Winner:         +Rs {wins['pnl_cash'].mean():,.2f} (+{wins['pnl_pct'].mean():.1f}%)")
print(f"Average Loser:          -Rs {abs(losses['pnl_cash'].mean()):,.2f} ({losses['pnl_pct'].mean():.1f}%)")

print("\n--- Cohort Breakdown in Real Rupees ---")
cohort_summary = tdf.groupby('cohort').agg(
    Trades=('pnl_cash', 'count'),
    Net_Profit_Rs=('pnl_cash', 'sum'),
    Win_Rate=('pnl_cash', lambda x: f"{(x > 0).mean()*100:.1f}%"),
    Avg_PnL=('pnl_cash', 'mean')
).reset_index()
print(cohort_summary.to_string(index=False))

