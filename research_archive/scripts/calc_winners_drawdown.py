import os
import pandas as pd
import numpy as np

# Load winners
w_df = pd.read_csv("new_strategy/all_118_winners.csv")

enriched_winners = []
for idx, r in w_df.iterrows():
    sym = r['symbol']
    # Check data_cache and oos_data_cache
    p1 = os.path.join("new_strategy", "data_cache", f"{sym}.csv")
    p2 = os.path.join("new_strategy", "oos_data_cache", f"{sym}.csv")
    csv_path = p1 if os.path.exists(p1) else (p2 if os.path.exists(p2) else None)
    
    if not csv_path:
        print(f"Warning: CSV not found for {sym}")
        continue
        
    df_bars = pd.read_csv(csv_path)
    df_bars['date_str'] = pd.to_datetime(df_bars['date']).dt.strftime('%Y-%m-%d')
    df_bars = df_bars.sort_values('date_str').reset_index(drop=True)
    
    entry_dt = r['entry_date']
    exit_dt = r['exit_date']
    entry_price = float(r['entry_price'])
    exit_price = float(r['exit_price'])
    
    # Filter bars from entry to exit
    trade_bars = df_bars[(df_bars['date_str'] >= entry_dt) & (df_bars['date_str'] <= exit_dt)].copy()
    if len(trade_bars) == 0:
        # Single week trade
        trade_bars = df_bars[df_bars['date_str'] == entry_dt].copy()
        
    # 1. Max Adverse Excursion (MAE % from Entry)
    # The lowest low reached during the trade
    min_low = float(trade_bars['low'].min())
    mae_pct = min(0.0, (min_low - entry_price) / entry_price * 100.0)
    
    # 2. Max Drawdown from Peak during holding period (Giveback)
    running_peak = entry_price
    max_peak_dd = 0.0
    for _, b in trade_bars.iterrows():
        h = float(b['high'])
        l = float(b['low'])
        if h > running_peak:
            running_peak = h
        # Drawdown at this bar's low from running peak
        dd = (l - running_peak) / running_peak * 100.0
        if dd < max_peak_dd:
            max_peak_dd = dd
            
    # Exit giveback from final peak
    peak_price = float(trade_bars['high'].max())
    exit_giveback_pct = (exit_price - peak_price) / peak_price * 100.0
    
    item = dict(r)
    item['min_low'] = min_low
    item['mae_pct'] = mae_pct
    item['peak_price'] = peak_price
    item['max_peak_dd'] = max_peak_dd
    item['exit_giveback_pct'] = exit_giveback_pct
    enriched_winners.append(item)

ew_df = pd.DataFrame(enriched_winners)
ew_df.to_csv("new_strategy/all_118_winners_drawdown.csv", index=False)

print(f"Processed {len(ew_df)} winning trades successfully!")
print("\nSUMMARY STATISTICS FOR WINNERS:")
print(f"Average MAE (Drawdown from Entry)     : {ew_df['mae_pct'].mean():.2f}% (Median: {ew_df['mae_pct'].median():.2f}%)")
print(f"Trades with ZERO Drawdown below Entry : {len(ew_df[ew_df['mae_pct'] == 0])} / {len(ew_df)} ({len(ew_df[ew_df['mae_pct'] == 0])/len(ew_df)*100:.1f}%)")
print(f"Average Max Pullback from Peak        : {ew_df['max_peak_dd'].mean():.2f}%")
print(f"Average Final Exit Giveback from Peak : {ew_df['exit_giveback_pct'].mean():.2f}%")

# Print top 10
print("\nTOP 10 WINNERS WITH DRAWDOWN METRICS:")
for idx, r in ew_df.head(10).iterrows():
    print(f"{r['symbol']:<15} | PnL: {r['pnl_pct']:+6.1f}% | Peak MFE: {r['peak_gain_pct']:+6.1f}% | MAE (from Entry): {r['mae_pct']:5.1f}% | Max Pullback: {r['max_peak_dd']:5.1f}% | Exit Giveback: {r['exit_giveback_pct']:5.1f}%")
