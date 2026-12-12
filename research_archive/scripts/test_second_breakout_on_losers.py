import os
import pandas as pd
import numpy as np

# Load the full audit of all 118 trades
audit_df = pd.read_csv("new_strategy/ladder_vs_base_full_audit.csv")

# Identify all losing trades in our strategy
losers = audit_df[audit_df['ladder_pnl_pct'] <= 0].copy()
print(f"Total Losing Stocks from Trade #1: {len(losers)}")

WEEKLY_DEV = "new_strategy/data_cache"
WEEKLY_OOS = "new_strategy/oos_data_cache"
DAILY_CACHE = "new_strategy/daily_cache"

# Load manifests to get op_week_high
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")
meta = pd.concat([is_df, oos_df], ignore_index=True)

second_trades = []

for idx, r in losers.iterrows():
    sym = r['symbol']
    t1_entry = r['entry_date']
    t1_exit = r['ladder_exit_date']
    t1_pnl = r['ladder_pnl_pct']
    
    # Get op_week_high from meta
    m = meta[(meta['symbol'] == sym) & (meta['entry_date'] == t1_entry)]
    if len(m) == 0:
        continue
    op_week_high = float(m['op_week_high'].iloc[0])
    
    # Load weekly data
    p1 = os.path.join(WEEKLY_DEV, f"{sym}.csv")
    p2 = os.path.join(WEEKLY_OOS, f"{sym}.csv")
    w_path = p1 if os.path.exists(p1) else (p2 if os.path.exists(p2) else None)
    if not w_path:
        continue
        
    df_w = pd.read_csv(w_path)
    df_w['date_str'] = pd.to_datetime(df_w['date']).dt.strftime('%Y-%m-%d')
    df_w = df_w.sort_values('date_str').reset_index(drop=True)
    
    # ATR10 on weekly
    high = df_w['high'].values
    low = df_w['low'].values
    close = df_w['close'].values
    n = len(df_w)
    tr = np.zeros(n)
    for k in range(n):
        if k == 0:
            tr[k] = high[k] - low[k]
        else:
            tr[k] = max(high[k] - low[k], abs(high[k] - close[k-1]), abs(low[k] - close[k-1]))
    df_w['tr'] = tr
    df_w['atr10'] = df_w['tr'].rolling(window=10, min_periods=1).mean()
    
    # Daily data
    d_path = os.path.join(DAILY_CACHE, f"{sym}.csv")
    if not os.path.exists(d_path):
        continue
    df_d = pd.read_csv(d_path)
    df_d['date_str'] = pd.to_datetime(df_d['date']).dt.strftime('%Y-%m-%d')
    df_d = df_d.sort_values('date_str').reset_index(drop=True)
    
    # Find exit weekly index of Trade #1
    exit_w_match = df_w[df_w['date_str'] >= t1_exit]
    if len(exit_w_match) == 0:
        continue
    t1_exit_w_idx = exit_w_match.index[0]
    
    # Scan subsequent weekly bars for Breakout #2
    # Breakout rules:
    # 1. Close > Open (bullish candle)
    # 2. Close > op_week_high
    # 3. body_above_pct >= 20%
    # 4. close_loc >= 0.60
    found_t2 = False
    for i in range(t1_exit_w_idx + 1, len(df_w) - 1):
        row = df_w.iloc[i]
        b_dt = row['date_str']
        o_i = float(row['open'])
        h_i = float(row['high'])
        l_i = float(row['low'])
        c_i = float(row['close'])
        
        if c_i > o_i and c_i > op_week_high:
            body = c_i - o_i
            body_above = c_i - max(o_i, op_week_high)
            body_above_pct = (body_above / body) * 100.0 if body > 0 else 0.0
            rng = h_i - l_i
            close_loc = (c_i - l_i) / rng if rng > 0 else 0.0
            
            if body_above_pct >= 20.0 and close_loc >= 0.60:
                # Signal 2 found! Entry on next Monday open
                nxt_row = df_w.iloc[i + 1]
                t2_entry_dt = nxt_row['date_str']
                t2_entry_price = float(nxt_row['open'])
                t2_raw_stop = l_i # breakout candle low
                t2_active_stop = max(t2_raw_stop, t2_entry_price * 0.85) # 15% cap
                
                # Now simulate Trade #2 using Ladder ST + 15% cap daily execution
                cur_stop = t2_active_stop
                peak_price = t2_entry_price
                is_exited = False
                t2_exit_price = 0.0
                t2_exit_date = ""
                t2_exit_reason = ""
                t2_hold_weeks = 0
                
                for w_idx2 in range(i + 1, len(df_w)):
                    w_r = df_w.iloc[w_idx2]
                    w_date = w_r['date_str']
                    
                    if w_idx2 + 1 < len(df_w):
                        next_w_date = df_w.iloc[w_idx2 + 1]['date_str']
                        w_daily = df_d[(df_d['date_str'] >= w_date) & (df_d['date_str'] < next_w_date)]
                    else:
                        w_daily = df_d[df_d['date_str'] >= w_date]
                        
                    for _, d_r in w_daily.iterrows():
                        d_dt = d_r['date_str']
                        d_o = float(d_r['open'])
                        d_h = float(d_r['high'])
                        d_l = float(d_r['low'])
                        
                        if d_h > peak_price:
                            peak_price = d_h
                            
                        # Daily stop check
                        if d_dt > t2_entry_dt and d_o <= t2_active_stop:
                            is_exited = True
                            t2_exit_price = d_o
                            t2_exit_date = d_dt
                            t2_exit_reason = "SL Hit (Daily Open Gap)"
                            t2_hold_weeks = w_idx2 - (i + 1)
                            break
                        if d_l <= t2_active_stop:
                            is_exited = True
                            t2_exit_price = t2_active_stop
                            t2_exit_date = d_dt
                            t2_exit_reason = "SL Hit (Daily at Cap)"
                            t2_hold_weeks = w_idx2 - (i + 1)
                            break
                            
                    if is_exited:
                        break
                        
                    # Trailing stop update at weekly close
                    w_h = float(w_r['high'])
                    w_l = float(w_r['low'])
                    w_c = float(w_r['close'])
                    w_atr = float(w_r['atr10'])
                    
                    gain_pct = (peak_price - t2_entry_price) / t2_entry_price * 100.0
                    mult = 1.5 if gain_pct >= 100.0 else (2.0 if gain_pct >= 50.0 else 3.0)
                    tsl = (w_h + w_l) / 2.0 - (mult * w_atr)
                    new_stop = max(cur_stop, tsl)
                    
                    if w_c <= new_stop:
                        is_exited = True
                        t2_exit_price = w_c
                        t2_exit_date = w_date
                        t2_exit_reason = "TSL Hit (Weekly Close)"
                        t2_hold_weeks = w_idx2 - (i + 1)
                        break
                    else:
                        cur_stop = new_stop
                        
                if not is_exited:
                    last_d = df_d.iloc[-1]
                    t2_exit_price = float(last_d['close'])
                    t2_exit_date = last_d['date_str']
                    t2_exit_reason = "Still Open"
                    t2_hold_weeks = len(df_w) - 1 - (i + 1)
                    
                t2_pnl = (t2_exit_price - t2_entry_price) / t2_entry_price * 100.0
                t2_peak_gain = (peak_price - t2_entry_price) / t2_entry_price * 100.0
                
                second_trades.append({
                    "symbol": sym,
                    "op_week_high": op_week_high,
                    "t1_entry_date": t1_entry,
                    "t1_exit_date": t1_exit,
                    "t1_pnl_pct": t1_pnl,
                    "t2_entry_date": t2_entry_dt,
                    "t2_entry_price": round(t2_entry_price, 2),
                    "t2_exit_date": t2_exit_date,
                    "t2_exit_price": round(t2_exit_price, 2),
                    "t2_pnl_pct": round(t2_pnl, 2),
                    "t2_peak_gain_pct": round(t2_peak_gain, 2),
                    "t2_hold_weeks": t2_hold_weeks,
                    "t2_exit_reason": t2_exit_reason,
                    "combined_pnl": round(t1_pnl + t2_pnl, 2)
                })
                found_t2 = True
                break # Only track the immediate second breakout

df_t2 = pd.DataFrame(second_trades)
df_t2.to_csv("new_strategy/second_breakout_trades.csv", index=False)

print(f"Total Losing Stocks from Trade #1: {len(losers)}")
print(f"Losing Stocks that gave a Second Breakout (Trade #2): {len(df_t2)}")
print(f"Stocks with NO second breakout: {len(losers) - len(df_t2)}")

if len(df_t2) > 0:
    t2_wins = df_t2[df_t2['t2_pnl_pct'] > 0]
    t2_losses = df_t2[df_t2['t2_pnl_pct'] <= 0]
    wr = len(t2_wins) / len(df_t2) * 100.0
    avg_w = t2_wins['t2_pnl_pct'].mean() if len(t2_wins) > 0 else 0
    avg_l = abs(t2_losses['t2_pnl_pct'].mean()) if len(t2_losses) > 0 else 0
    sum_w = t2_wins['t2_pnl_pct'].sum() if len(t2_wins) > 0 else 0
    sum_l = abs(t2_losses['t2_pnl_pct'].sum()) if len(t2_losses) > 0 else 0
    pf = sum_w / sum_l if sum_l > 0 else np.nan
    net = df_t2['t2_pnl_pct'].sum()
    
    print("\n" + "=" * 95)
    print("TRADE #2 PERFORMANCE (ON STOCKS THAT FAILED FIRST BREAKOUT)")
    print("=" * 95)
    print(f"Trades Taken       : {len(df_t2)}")
    print(f"Wins               : {len(t2_wins)} ({wr:.1f}%)")
    print(f"Losses             : {len(t2_losses)} ({100 - wr:.1f}%)")
    print(f"Average Win        : +{avg_w:.2f}%")
    print(f"Average Loss       : -{avg_l:.2f}%")
    print(f"Profit Factor      : {pf:.2f}")
    print(f"Net Cumulative PnL : {net:+.1f}%")
    
    # Combined outcome for the stock (Trade 1 + Trade 2)
    net_positive_stocks = df_t2[df_t2['combined_pnl'] > 0]
    print(f"\nStocks that became Net Positive overall (T1 + T2 > 0): {len(net_positive_stocks)} / {len(df_t2)} ({len(net_positive_stocks)/len(df_t2)*100:.1f}%)")
    print(f"Total Combined PnL across both trades: {df_t2['combined_pnl'].sum():+.1f}%")
    
    print("\n" + "=" * 115)
    print("ALL SECOND BREAKOUT TRADES ON PREVIOUS LOSERS:")
    print("=" * 115)
    print(df_t2[['symbol', 't1_pnl_pct', 't2_entry_date', 't2_exit_date', 't2_pnl_pct', 't2_peak_gain_pct', 'combined_pnl', 't2_exit_reason']].to_string())
