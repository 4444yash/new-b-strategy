import os
import pandas as pd
import numpy as np

# Load our full audit of 118 trades
audit_df = pd.read_csv("new_strategy/ladder_vs_base_full_audit.csv")

WEEKLY_DEV = "new_strategy/data_cache"
WEEKLY_OOS = "new_strategy/oos_data_cache"

is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")
meta = pd.concat([is_df, oos_df], ignore_index=True)

results = []

for idx, r in audit_df.iterrows():
    sym = r['symbol']
    e_dt = r['entry_date']
    pnl = r['ladder_pnl_pct']
    
    # Get metadata
    m = meta[(meta['symbol'] == sym) & (meta['entry_date'] == e_dt)]
    name = sym
    if len(m) > 0:
        name = str(m['name'].iloc[0])
        
    p1 = os.path.join(WEEKLY_DEV, f"{sym}.csv")
    p2 = os.path.join(WEEKLY_OOS, f"{sym}.csv")
    w_path = p1 if os.path.exists(p1) else (p2 if os.path.exists(p2) else None)
    if not w_path:
        continue
        
    df_w = pd.read_csv(w_path)
    df_w['date_str'] = pd.to_datetime(df_w['date']).dt.strftime('%Y-%m-%d')
    df_w = df_w.sort_values('date_str').reset_index(drop=True)
    
    # Entry date bar index
    entry_match = df_w[df_w['date_str'] == e_dt]
    if len(entry_match) == 0:
        continue
    e_idx = entry_match.index[0]
    
    # Breakout signal candle is the candle immediately before entry
    sig_idx = e_idx - 1
    if sig_idx < 0:
        continue
        
    sig_row = df_w.iloc[sig_idx]
    sig_dt = sig_row['date_str']
    s_open = float(sig_row['open'])
    s_high = float(sig_row['high'])
    s_low = float(sig_row['low'])
    s_close = float(sig_row['close'])
    
    # Previous close
    if sig_idx > 0:
        prev_close = float(df_w.iloc[sig_idx - 1]['close'])
        tr = max(s_high - s_low, abs(s_high - prev_close), abs(s_low - prev_close))
        tr_pct = (tr / prev_close) * 100.0
    else:
        prev_close = s_open
        tr = s_high - s_low
        tr_pct = (tr / s_open) * 100.0
        
    hl_range = s_high - s_low
    hl_range_pct = (hl_range / s_low) * 100.0 if s_low > 0 else 0.0
    candle_body_pct = (s_close - s_open) / s_open * 100.0 if s_open > 0 else 0.0
    
    results.append({
        "num": idx + 1,
        "symbol": sym,
        "name": name,
        "signal_date": sig_dt,
        "entry_date": e_dt,
        "open": round(s_open, 2),
        "high": round(s_high, 2),
        "low": round(s_low, 2),
        "close": round(s_close, 2),
        "prev_close": round(prev_close, 2),
        "hl_range": round(hl_range, 2),
        "hl_range_pct": round(hl_range_pct, 2),
        "true_range": round(tr, 2),
        "true_range_pct": round(tr_pct, 2),
        "candle_gain_pct": round(candle_body_pct, 2),
        "outcome": "WIN" if pnl > 0 else "LOSS",
        "pnl_pct": round(pnl, 2)
    })

res_df = pd.DataFrame(results)
res_df.to_csv("new_strategy/all_118_breakout_candles_tr.csv", index=False)

print(f"Calculated True Range for {len(res_df)} breakout candles.")
print("\n" + "=" * 90)
print("BREAKOUT CANDLE TRUE RANGE SUMMARY STATISTICS (ALL 118 TRADES)")
print("=" * 90)
print(f"Average True Range %  : {res_df['true_range_pct'].mean():.2f}%")
print(f"Median True Range %   : {res_df['true_range_pct'].median():.2f}%")
print(f"Min True Range %      : {res_df['true_range_pct'].min():.2f}% ({res_df.loc[res_df['true_range_pct'].idxmin(), 'symbol']})")
print(f"Max True Range %      : {res_df['true_range_pct'].max():.2f}% ({res_df.loc[res_df['true_range_pct'].idxmax(), 'symbol']})")

wins = res_df[res_df['outcome'] == 'WIN']
losses = res_df[res_df['outcome'] == 'LOSS']

print("\n" + "=" * 90)
print("TRUE RANGE COMPARISON: WINNERS vs. LOSERS")
print("=" * 90)
print(f"Winners (N={len(wins):2d}) : Avg TR% = {wins['true_range_pct'].mean():.2f}% | Median TR% = {wins['true_range_pct'].median():.2f}%")
print(f"Losers  (N={len(losses):2d}) : Avg TR% = {losses['true_range_pct'].mean():.2f}% | Median TR% = {losses['true_range_pct'].median():.2f}%")

print("\n" + "=" * 90)
print("TR % QUARTILE BUCKETS & WIN RATES:")
print("=" * 90)
for q_label, q_sub in [
    ("Tight Breakout Candle (TR% < 10%)", res_df[res_df['true_range_pct'] < 10]),
    ("Moderate Breakout Candle (10% <= TR% < 20%)", res_df[(res_df['true_range_pct'] >= 10) & (res_df['true_range_pct'] < 20)]),
    ("Wide Breakout Candle (20% <= TR% < 30%)", res_df[(res_df['true_range_pct'] >= 20) & (res_df['true_range_pct'] < 30)]),
    ("Mega Range Breakout Candle (TR% >= 30%)", res_df[res_df['true_range_pct'] >= 30]),
]:
    n_q = len(q_sub)
    if n_q > 0:
        w_q = len(q_sub[q_sub['outcome'] == 'WIN'])
        wr_q = w_q / n_q * 100
        net_q = q_sub['pnl_pct'].sum()
        print(f"{q_label:<45} | N={n_q:2d} | WR: {wr_q:4.1f}% ({w_q}W / {n_q - w_q}L) | Net PnL: {net_q:+8.1f}%")
