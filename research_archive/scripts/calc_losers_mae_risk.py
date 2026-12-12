import os
import pandas as pd
import numpy as np

# Load losers
l_df = pd.read_csv("new_strategy/all_118_losers.csv")

# We also need the planned risk (initial_stop_pct) for each trade.
# Let's get initial_stop and entry_price from finalist_breakout_low.csv and oos_trades.csv
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")

meta_source = pd.concat([is_df, oos_df], ignore_index=True)

enriched_losers = []
for idx, r in l_df.iterrows():
    sym = r['symbol']
    entry_dt = r['entry_date']
    exit_dt = r['exit_date']
    entry_price = float(r['entry_price'])
    exit_price = float(r['exit_price'])
    
    # Match with meta_source to get initial_stop
    match = meta_source[(meta_source['symbol'] == sym) & (meta_source['entry_date'] == entry_dt)]
    if len(match) > 0:
        initial_stop = float(match['initial_stop'].iloc[0])
        planned_risk_pct = float(match['initial_stop_pct'].iloc[0])
    else:
        initial_stop = np.nan
        planned_risk_pct = np.nan
        
    p1 = os.path.join("new_strategy", "data_cache", f"{sym}.csv")
    p2 = os.path.join("new_strategy", "oos_data_cache", f"{sym}.csv")
    csv_path = p1 if os.path.exists(p1) else (p2 if os.path.exists(p2) else None)
    
    if not csv_path:
        print(f"Warning: CSV not found for {sym}")
        continue
        
    df_bars = pd.read_csv(csv_path)
    df_bars['date_str'] = pd.to_datetime(df_bars['date']).dt.strftime('%Y-%m-%d')
    df_bars = df_bars.sort_values('date_str').reset_index(drop=True)
    
    trade_bars = df_bars[(df_bars['date_str'] >= entry_dt) & (df_bars['date_str'] <= exit_dt)].copy()
    if len(trade_bars) == 0:
        trade_bars = df_bars[df_bars['date_str'] == entry_dt].copy()
        
    min_low = float(trade_bars['low'].min())
    mae_pct = min(0.0, (min_low - entry_price) / entry_price * 100.0)
    
    item = dict(r)
    item['initial_stop'] = initial_stop
    item['planned_risk_pct'] = planned_risk_pct
    item['min_low'] = min_low
    item['mae_pct'] = mae_pct
    enriched_losers.append(item)

el_df = pd.DataFrame(enriched_losers)
el_df.to_csv("new_strategy/all_118_losers_drawdown.csv", index=False)

print(f"Processed {len(el_df)} losing trades successfully!")
print(f"Average Planned Risk (SL Distance %): {el_df['planned_risk_pct'].mean():.2f}% (Median: {el_df['planned_risk_pct'].median():.2f}%)")
print(f"Average MAE (Lowest Dip % from Entry): {el_df['mae_pct'].mean():.2f}% (Median: {el_df['mae_pct'].median():.2f}%)")
print(f"Average Realized Loss %              : {el_df['pnl_pct'].mean():.2f}% (Median: {el_df['pnl_pct'].median():.2f}%)")

print("\nSAMPLE WORST 10 LOSERS WITH PLANNED RISK & MAE:")
for idx, r in el_df.head(10).iterrows():
    print(f"{r['symbol']:<15} | Entry: {r['entry_price']:7.2f} | Stop: {r['initial_stop']:7.2f} | Planned Risk: {r['planned_risk_pct']:6.1f}% | MAE: {r['mae_pct']:6.1f}% | Realized: {r['pnl_pct']:6.1f}% | Exit: {r['exit_reason']}")
