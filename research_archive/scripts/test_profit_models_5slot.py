import os
import pandas as pd
import numpy as np
from test_profit_capture_models import simulate_profit_model, pooled, experiments

def run_5slot_portfolio(trades_df, initial_capital=100000.0, max_slots=5):
    df = trades_df.copy()
    df['entry_dt'] = pd.to_datetime(df['entry_date'])
    df['exit_dt'] = pd.to_datetime(df['exit_date'])
    df = df.sort_values(['entry_dt', 'symbol']).reset_index(drop=True)
    
    cash = initial_capital
    active_positions = []
    completed_trades = []
    
    events = []
    for idx, r in df.iterrows():
        events.append({'date': r['entry_dt'], 'type': 'ENTRY', 'idx': idx, 'row': r})
        events.append({'date': r['exit_dt'], 'type': 'EXIT', 'idx': idx, 'row': r})
        
    events = sorted(events, key=lambda x: (x['date'], 0 if x['type'] == 'EXIT' else 1))
    slot_allocation = 1.0 / max_slots
    
    for ev in events:
        r = ev['row']
        if ev['type'] == 'EXIT':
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
            if len(active_positions) < max_slots:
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

print("=" * 105)
print("5-SLOT CALENDAR PORTFOLIO PERFORMANCE ACROSS PROFIT CAPTURE MODELS")
print("=" * 105)
print(f"{'Exit Model':<42} | {'5-Slot Return':<14} | {'PF':<6} | {'Trades Taken':<14} | {'Win Rate':<10}")
print("-" * 105)

for name, mtype, p in experiments:
    t_list = []
    for _, r in pooled.iterrows():
        res = simulate_profit_model(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), model_type=mtype, **p)
        if res:
            t_list.append(res)
    tr_df = pd.DataFrame(t_list)
    res_5s = run_5slot_portfolio(tr_df)
    print(f"{name:<42} | +{res_5s['return_pct']:7.1f}%      | {res_5s['pf']:5.2f}| {res_5s['trades']:<14} | {res_5s['wr']:5.1f}%")
