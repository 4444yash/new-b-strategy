import os
import pandas as pd
import numpy as np
from run_daily_cap_sweep import simulate_trade, pooled, caps

def run_5slot_portfolio(trades_df, initial_capital=100000.0, max_slots=5):
    df = trades_df.copy()
    # Sort by entry_date, then symbol
    df['entry_dt'] = pd.to_datetime(df['entry_date'])
    df['exit_dt'] = pd.to_datetime(df['exit_date'])
    df = df.sort_values(['entry_dt', 'symbol']).reset_index(drop=True)
    
    # Portfolio tracking
    cash = initial_capital
    active_positions = [] # list of dicts: {symbol, entry_date, exit_date, invested, pnl_pct}
    completed_trades = []
    
    # Timeline of events
    events = []
    for idx, r in df.iterrows():
        events.append({'date': r['entry_dt'], 'type': 'ENTRY', 'idx': idx, 'row': r})
        events.append({'date': r['exit_dt'], 'type': 'EXIT', 'idx': idx, 'row': r})
        
    # Sort events: EXITS first if same date (to free up slots), then ENTRIES
    events = sorted(events, key=lambda x: (x['date'], 0 if x['type'] == 'EXIT' else 1))
    
    slot_allocation = 1.0 / max_slots
    
    for ev in events:
        r = ev['row']
        if ev['type'] == 'EXIT':
            # Check if this position was active
            match = [p for p in active_positions if p['idx'] == ev['idx']]
            if match:
                pos = match[0]
                active_positions.remove(pos)
                returned_capital = pos['invested'] * (1.0 + r['pnl_pct'] / 100.0)
                cash += returned_capital
                pos_completed = dict(r)
                pos_completed['invested'] = pos['invested']
                pos_completed['returned'] = returned_capital
                pos_completed['realized_pnl'] = returned_capital - pos['invested']
                completed_trades.append(pos_completed)
                
        elif ev['type'] == 'ENTRY':
            # Check available slots
            if len(active_positions) < max_slots:
                # Portfolio value = cash + current value of active positions (approx cost)
                curr_pv = cash + sum(p['invested'] for p in active_positions)
                invest_amt = curr_pv * slot_allocation
                invest_amt = min(cash, invest_amt)
                if invest_amt > 100.0:
                    cash -= invest_amt
                    active_positions.append({
                        'idx': ev['idx'],
                        'symbol': r['symbol'],
                        'entry_dt': ev['date'],
                        'invested': invest_amt
                    })
                    
    res_df = pd.DataFrame(completed_trades)
    final_pv = cash + sum(p['invested'] for p in active_positions)
    net_return_pct = (final_pv - initial_capital) / initial_capital * 100.0
    
    n = len(res_df)
    if n == 0:
        return {"return_pct": 0, "trades": 0, "wr": 0, "pf": 0}
    wins = res_df[res_df['pnl_pct'] > 0]
    losses = res_df[res_df['pnl_pct'] <= 0]
    wr = len(wins) / n * 100.0
    sum_w = wins['realized_pnl'].sum() if len(wins) > 0 else 0
    sum_l = abs(losses['realized_pnl'].sum()) if len(losses) > 0 else 0
    pf = sum_w / sum_l if sum_l > 0 else np.nan
    
    return {
        "final_pv": final_pv,
        "return_pct": net_return_pct,
        "trades": n,
        "wr": wr,
        "pf": pf
    }

print("=" * 95)
print("5-SLOT PORTFOLIO SIMULATION ACROSS CAPS (REALISTIC DAILY INITIAL STOP)")
print("=" * 95)
print(f"{'Cap Model':<22} | {'5-Slot Return':<14} | {'PF':<6} | {'Trades Taken':<14} | {'Win Rate':<10}")
print("-" * 95)

for c in caps:
    label = "Baseline (No Cap)" if c is None else f"Hard Cap {c}%"
    tr_list = []
    for _, r in pooled.iterrows():
        res = simulate_trade(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), cap_pct=c, daily_rule_mode="initial_only")
        if res:
            tr_list.append(res)
    tr_df = pd.DataFrame(tr_list)
    res_5s = run_5slot_portfolio(tr_df)
    print(f"{label:<22} | +{res_5s['return_pct']:7.1f}%      | {res_5s['pf']:5.2f}| {res_5s['trades']:<14} | {res_5s['wr']:5.1f}%")
