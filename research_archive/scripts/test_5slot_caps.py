import pandas as pd
import numpy as np
from test_cap_models import hard_cap_results, baseline_trades
from backtest_oos import run_slot_simulation

# Run 5-slot simulation for each cap
print("=" * 80)
print("TRUE 5-SLOT CALENDAR SIMULATION UNDER HARD RISK CAPS (12%, 15%, 20%)")
print("=" * 80)

# Add candle_power, body_above_pct, close_loc to simulated trades
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")
pooled = pd.concat([is_df, oos_df], ignore_index=True)
meta_lookup = pooled.set_index(['symbol', 'entry_date']).to_dict(orient='index')

def prepare_for_slotsim(tr_list):
    res = []
    for t in tr_list:
        k = (t['symbol'], t['entry_date'])
        meta = meta_lookup.get(k, {})
        d = dict(t)
        d['body_above_pct'] = meta.get('body_above_pct', 50.0)
        d['close_loc'] = meta.get('close_loc', 0.8)
        d['candle_power'] = d['body_above_pct'] * d['close_loc']
        res.append(d)
    return pd.DataFrame(res)

for name, tr_raw in [
    ("Baseline (No Cap)", baseline_trades),
    ("Hard Cap 20%", hard_cap_results[20][1]),
    ("Hard Cap 15%", hard_cap_results[15][1]),
    ("Hard Cap 12%", hard_cap_results[12][1])
]:
    df_sim = prepare_for_slotsim(tr_raw)
    sim = run_slot_simulation(df_sim, num_slots=5)
    print(f"{name:<20} | Executed: {sim['executed_trades']:2d} | WR: {sim['wr']:5.1f}% | Avg Win: +{sim['avg_win']:5.1f}% | Avg Loss: -{sim['avg_loss']:5.1f}% | PF: {sim['pf']:4.2f} | 5-Slot Ret: {sim['compounded']:+7.1f}% | Max DD: {sim['max_dd']:5.2f}%")
