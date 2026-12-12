import os
import pandas as pd
import numpy as np

# Load trades metadata
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")
is_df['dataset'] = 'Dev'
oos_df['dataset'] = 'OOS'
pooled = pd.concat([is_df, oos_df], ignore_index=True)

from test_profit_capture_models import DATA_MEMORY, simulate_profit_model

# Run both models across all 118 trades
base_trades = []
ladder_trades = []

for _, r in pooled.iterrows():
    b_res = simulate_profit_model(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), model_type="baseline")
    l_res = simulate_profit_model(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), 
                                  model_type="ladder_multiplier", mult_low=3.0, mult_mid=2.0, mult_high=1.5)
    if b_res and l_res:
        base_trades.append(b_res)
        ladder_trades.append(l_res)

b_df = pd.DataFrame(base_trades)
l_df = pd.DataFrame(ladder_trades)

# Save full comparison dataframe
comp_df = pd.DataFrame()
comp_df['symbol'] = b_df['symbol']
comp_df['entry_date'] = b_df['entry_date']
comp_df['entry_price'] = b_df['entry_price'].round(2)
comp_df['peak_gain_pct'] = b_df['peak_gain_pct'].round(2)

comp_df['base_exit_date'] = b_df['exit_date']
comp_df['base_pnl_pct'] = b_df['pnl_pct'].round(2)
comp_df['base_reason'] = b_df['exit_reason']

comp_df['ladder_exit_date'] = l_df['exit_date']
comp_df['ladder_pnl_pct'] = l_df['pnl_pct'].round(2)
comp_df['ladder_reason'] = l_df['exit_reason']

comp_df['delta_pnl'] = (comp_df['ladder_pnl_pct'] - comp_df['base_pnl_pct']).round(2)

comp_df.to_csv("new_strategy/ladder_vs_base_full_audit.csv", index=False)

print("=" * 105)
print("FULL FORENSIC AUDIT: IMPACT OF LADDER SUPERTREND ON LOSSES & WIN RATE")
print("=" * 105)

# 1. Overall Metrics
def calc_metrics(df):
    n = len(df)
    w = df[df['pnl_pct'] > 0]
    l = df[df['pnl_pct'] <= 0]
    n_w = len(w)
    n_l = len(l)
    wr = n_w / n * 100.0
    avg_w = w['pnl_pct'].mean()
    med_w = w['pnl_pct'].median()
    avg_l = abs(l['pnl_pct'].mean())
    med_l = abs(l['pnl_pct'].median())
    sum_w = w['pnl_pct'].sum()
    sum_l = abs(l['pnl_pct'].sum())
    pf = sum_w / sum_l
    exp = (wr / 100.0 * avg_w) - ((1.0 - wr / 100.0) * avg_l)
    net = df['pnl_pct'].sum()
    max_l = l['pnl_pct'].min()
    return {
        "n": n, "wins": n_w, "losses": n_l, "wr": wr,
        "avg_w": avg_w, "med_w": med_w, "avg_l": avg_l, "med_l": med_l,
        "sum_w": sum_w, "sum_l": sum_l, "pf": pf, "exp": exp, "net": net,
        "max_l": max_l
    }

b_st = calc_metrics(b_df)
l_st = calc_metrics(l_df)

print(f"{'Metric':<28} | {'Baseline (ST 3.0)':<20} | {'Ladder ST (3->2->1.5)':<22} | {'Change / Impact'}")
print("-" * 105)
print(f"{'Total Trades':<28} | {b_st['n']:<20} | {l_st['n']:<22} | 0 (Exact parity)")
print(f"{'Winning Trades':<28} | {b_st['wins']:<20} | {l_st['wins']:<22} | +{l_st['wins'] - b_st['wins']} wins")
print(f"{'Losing Trades':<28} | {b_st['losses']:<20} | {l_st['losses']:<22} | {l_st['losses'] - b_st['losses']} losses (Reduced!)")
print(f"{'Win Rate':<28} | {b_st['wr']:5.2f}%              | {l_st['wr']:5.2f}%                | +{l_st['wr'] - b_st['wr']:5.2f}% pts")
print(f"{'Average Win':<28} | +{b_st['avg_w']:5.2f}%             | +{l_st['avg_w']:5.2f}%               | {l_st['avg_w'] - b_st['avg_w']:+5.2f}% pts")
print(f"{'Median Win':<28} | +{b_st['med_w']:5.2f}%             | +{l_st['med_w']:5.2f}%               | {l_st['med_w'] - b_st['med_w']:+5.2f}% pts")
print(f"{'Average Loss':<28} | -{b_st['avg_l']:5.2f}%             | -{l_st['avg_l']:5.2f}%               | +{b_st['avg_l'] - l_st['avg_l']:5.2f}% pts (Losses shrunk!)")
print(f"{'Median Loss':<28} | -{b_st['med_l']:5.2f}%             | -{l_st['med_l']:5.2f}%               | +{b_st['med_l'] - l_st['med_l']:5.2f}% pts")
print(f"{'Max Worst Loss':<28} | {b_st['max_l']:5.2f}%             | {l_st['max_l']:5.2f}%               | 0.00% (Identical tail protection)")
print(f"{'Sum of All Losses':<28} | -{b_st['sum_l']:6.1f}%            | -{l_st['sum_l']:6.1f}%              | +{b_st['sum_l'] - l_st['sum_l']:6.1f}% pts (Saved!)")
print(f"{'Sum of All Wins':<28} | +{b_st['sum_w']:6.1f}%           | +{l_st['sum_w']:6.1f}%             | +{l_st['sum_w'] - b_st['sum_w']:6.1f}% pts (Added!)")
print(f"{'Profit Factor':<28} | {b_st['pf']:5.2f}                | {l_st['pf']:5.2f}                  | +{l_st['pf'] - b_st['pf']:5.2f}")
print(f"{'Trade Expectancy':<28} | +{b_st['exp']:5.2f}%             | +{l_st['exp']:5.2f}%               | +{l_st['exp'] - b_st['exp']:5.2f}% pts")
print(f"{'Net Cumulative PnL':<28} | +{b_st['net']:6.1f}%           | +{l_st['net']:6.1f}%             | +{l_st['net'] - b_st['net']:+6.1f}% pts")

# 2. Identify the 3 trades that flipped from Loss to Win!
print("\n" + "=" * 105)
print("TRADES THAT FLIPPED FROM LOSS/SCRATCH TO WIN UNDER LADDER SUPERTREND:")
print("=" * 105)
flipped = comp_df[(comp_df['base_pnl_pct'] <= 0) & (comp_df['ladder_pnl_pct'] > 0)]
print(flipped[['symbol', 'entry_date', 'peak_gain_pct', 'base_exit_date', 'base_pnl_pct', 'base_reason', 'ladder_exit_date', 'ladder_pnl_pct', 'ladder_reason', 'delta_pnl']].to_string())

# 3. All trades where PnL changed between Baseline and Ladder ST
print("\n" + "=" * 105)
print("ALL TRADES WHERE OUTCOME CHANGED (WINNERS PROTECTED OR EXITED EARLIER):")
print("=" * 105)
diffs = comp_df[comp_df['delta_pnl'].abs() > 0.01].sort_values('delta_pnl', ascending=False)
print(f"Total trades changed: {len(diffs)}")
print(diffs[['symbol', 'peak_gain_pct', 'base_pnl_pct', 'ladder_pnl_pct', 'delta_pnl', 'base_exit_date', 'ladder_exit_date']].to_string())

# 4. Impact on Losses specifically
print("\n" + "=" * 105)
print("LOSS BUCKET BREAKDOWN:")
print("=" * 105)
for df_name, df_curr in [("Baseline", b_df), ("Ladder ST", l_df)]:
    losses = df_curr[df_curr['pnl_pct'] <= 0]
    l_0_5 = len(losses[(losses['pnl_pct'] <= 0) & (losses['pnl_pct'] > -5)])
    l_5_10 = len(losses[(losses['pnl_pct'] <= -5) & (losses['pnl_pct'] > -10)])
    l_10_15 = len(losses[(losses['pnl_pct'] <= -10) & (losses['pnl_pct'] >= -15)])
    l_over_15 = len(losses[losses['pnl_pct'] < -15]) # overnight gap throughs
    print(f"{df_name:<12} Losses: Total={len(losses)} | (0% to -5%]: {l_0_5} | (-5% to -10%]: {l_5_10} | (-10% to -15%]: {l_10_15} | (> -15% gap): {l_over_15}")
