import pandas as pd
from test_partial_profit_50pct import simulate_trade, merged_trades

# Run ladder without partial vs ladder with partial
no_partial = []
with_partial = []

for _, r in merged_trades.iterrows():
    r1 = simulate_trade(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), trail_mode="ladder", take_partial_50=False)
    r2 = simulate_trade(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), trail_mode="ladder", take_partial_50=True, move_be_on_partial=False)
    r1['dataset'] = r['dataset']
    r2['dataset'] = r['dataset']
    r1['name'] = r['name']
    r2['name'] = r['name']
    no_partial.append(r1)
    with_partial.append(r2)

df1 = pd.DataFrame(no_partial)
df2 = pd.DataFrame(with_partial)

diff_records = []
for i in range(len(df1)):
    row1 = df1.iloc[i]
    row2 = df2.iloc[i]
    
    pnl1 = row1['blended_pnl_pct']
    pnl2 = row2['blended_pnl_pct']
    delta = pnl2 - pnl1
    
    if abs(delta) > 0.01:
        diff_records.append({
            "symbol": row1['symbol'],
            "name": row1['name'],
            "dataset": row1['dataset'],
            "peak_gain": round(row1['peak_gain_pct'], 1),
            "no_partial_pnl": round(pnl1, 1),
            "with_partial_pnl": round(pnl2, 1),
            "delta_pnl": round(delta, 1),
            "partial_taken": row2['partial_taken'],
            "partial_date": row2['partial_date']
        })

diff_df = pd.DataFrame(diff_records)
diff_df = diff_df.sort_values('delta_pnl', ascending=False)
diff_df.to_csv("new_strategy/partial_50_trade_deltas.csv", index=False)

print(f"Total trades affected by 50% partial exit: {len(diff_df)} out of 118")
print("\n--- TOP 5 BIGGEST BENEFICIARIES OF BOOKING 50% AT +50% ---")
print(diff_df.head(5)[['symbol', 'name', 'dataset', 'peak_gain', 'no_partial_pnl', 'with_partial_pnl', 'delta_pnl']])

print("\n--- TOP 5 BIGGEST CASUALTIES OF BOOKING 50% AT +50% ---")
print(diff_df.tail(5)[['symbol', 'name', 'dataset', 'peak_gain', 'no_partial_pnl', 'with_partial_pnl', 'delta_pnl']])
