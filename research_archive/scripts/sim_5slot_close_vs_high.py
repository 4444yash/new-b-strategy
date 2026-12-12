import pandas as pd
import numpy as np
from deep_dive_close_vs_high import res_high, res_close

def run_portfolio_5slot(trades_df, initial_cap=1_000_000, max_slots=5):
    # Sort trades by entry date
    df = trades_df.copy()
    df['entry_date'] = pd.to_datetime(df['entry_date'])
    df['exit_date'] = pd.to_datetime(df['exit_date'])
    df = df.sort_values('entry_date').reset_index(drop=True)
    
    # Track daily cash and active positions
    # Get all unique dates from min entry to max exit
    min_date = df['entry_date'].min()
    max_date = df['exit_date'].max()
    all_dates = pd.date_range(min_date, max_date, freq='B') # Business days
    
    cash = initial_cap
    active_positions = [] # list of dicts: {'symbol': sym, 'cost': cost, 'exit_date': dt, 'pnl_pct': pnl}
    equity_curve = []
    
    for cur_date in all_dates:
        # 1. Process exits on this date
        surviving = []
        for pos in active_positions:
            if pos['exit_date'] <= cur_date:
                # Returned capital
                pnl = pos['cost'] * (pos['pnl_pct'] / 100.0)
                cash += (pos['cost'] + pnl)
            else:
                surviving.append(pos)
        active_positions = surviving
        
        # 2. Process entries on this date
        cur_entries = df[df['entry_date'] == cur_date]
        for _, tr in cur_entries.iterrows():
            if len(active_positions) < max_slots:
                # Equal weight slot: total portfolio equity / max_slots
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
    cagr_mult = final_eq / initial_cap
    eq_df['hwm'] = eq_df['equity'].cummax()
    eq_df['dd_pct'] = (eq_df['equity'] - eq_df['hwm']) / eq_df['hwm'] * 100.0
    max_dd = eq_df['dd_pct'].min()
    
    return {
        'initial_cap': initial_cap,
        'final_cap': final_eq,
        'multiple': cagr_mult,
        'max_dd_pct': max_dd
    }

p_high = run_portfolio_5slot(res_high['trades_df'])
p_close = run_portfolio_5slot(res_close['trades_df'])

print("=" * 80)
print("REALISTIC 5-SLOT PORTFOLIO SIMULATION (Rs 10 Lakh Starting Capital)")
print("=" * 80)
print(f"Strategy: Week 1 High Breakout")
print(f"  Final Equity: Rs {p_high['final_cap']:,.0f} ({p_high['multiple']:.2f}x Starting Capital)")
print(f"  Max Portfolio Drawdown: {p_high['max_dd_pct']:.2f}%")
print("-" * 80)
print(f"Strategy: Week 1 Friday Close Breakout")
print(f"  Final Equity: Rs {p_close['final_cap']:,.0f} ({p_close['multiple']:.2f}x Starting Capital)")
print(f"  Max Portfolio Drawdown: {p_close['max_dd_pct']:.2f}%")
print("=" * 80)

