import os
import pandas as pd
import numpy as np

is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")
pooled = pd.concat([is_df, oos_df], ignore_index=True)

from test_profit_capture_models import DATA_MEMORY, simulate_profit_model

# Let's test the 50/50 partial profit taking model
def simulate_partial_profit_trade(sym, entry_dt, entry_price, raw_initial_stop, target_gain=50.0, target_sell_frac=0.5):
    """
    Sells target_sell_frac (e.g. 50%) at target_gain (e.g. +50%),
    moves stop to breakeven for remainder, and trails remainder with Supertrend(10, 3.0).
    """
    if sym not in DATA_MEMORY:
        return None
    df_w, df_d = DATA_MEMORY[sym]
    
    match_entry_w = df_w[df_w['date_str'] == entry_dt]
    if len(match_entry_w) == 0:
        return None
    w_entry_idx = match_entry_w.index[0]
    
    # 15% Hard initial stop cap
    active_stop = max(raw_initial_stop, entry_price * 0.85)
    cur_stop = active_stop
    peak_price = entry_price
    
    target_price = entry_price * (1.0 + target_gain / 100.0)
    target_hit = False
    target_date = ""
    
    is_exited = False
    runner_exit_price = 0.0
    runner_exit_date = ""
    runner_exit_reason = ""
    hold_weeks = 0
    
    for w_idx in range(w_entry_idx, len(df_w)):
        w_row = df_w.iloc[w_idx]
        w_dt = w_row['date_str']
        
        if w_idx + 1 < len(df_w):
            next_w_dt = df_w.iloc[w_idx + 1]['date_str']
            w_daily_bars = df_d[(df_d['date_str'] >= w_dt) & (df_d['date_str'] < next_w_dt)]
        else:
            w_daily_bars = df_d[df_d['date_str'] >= w_dt]
            
        for _, d_row in w_daily_bars.iterrows():
            d_dt = d_row['date_str']
            d_o = float(d_row['open'])
            d_h = float(d_row['high'])
            d_l = float(d_row['low'])
            
            if d_h > peak_price:
                peak_price = d_h
                
            # Check target hit
            if not target_hit and d_h >= target_price:
                target_hit = True
                target_date = d_dt
                # Move stop to breakeven + 1% for the remaining runner
                cur_stop = max(cur_stop, entry_price * 1.01)
                
            # Check initial stop before target hit
            if not target_hit:
                if d_dt > entry_dt and d_o <= active_stop:
                    is_exited = True
                    runner_exit_price = d_o
                    runner_exit_date = d_dt
                    runner_exit_reason = "SL Hit (Daily Open Gap)"
                    hold_weeks = w_idx - w_entry_idx
                    break
                if d_l <= active_stop:
                    is_exited = True
                    runner_exit_price = active_stop
                    runner_exit_date = d_dt
                    runner_exit_reason = "SL Hit (Daily at Cap)"
                    hold_weeks = w_idx - w_entry_idx
                    break
            else:
                # If target hit, check runner stop (breakeven or trailing)
                if d_o <= cur_stop:
                    is_exited = True
                    runner_exit_price = d_o
                    runner_exit_date = d_dt
                    runner_exit_reason = "Runner SL/BE Hit (Open Gap)"
                    hold_weeks = w_idx - w_entry_idx
                    break
                if d_l <= cur_stop:
                    is_exited = True
                    runner_exit_price = cur_stop
                    runner_exit_date = d_dt
                    runner_exit_reason = "Runner SL/BE Hit (Intraday)"
                    hold_weeks = w_idx - w_entry_idx
                    break
                    
        if is_exited:
            break
            
        # Weekly supertrend ratchet
        w_h = float(w_row['high'])
        w_l = float(w_row['low'])
        w_c = float(w_row['close'])
        w_atr = float(w_row['atr10'])
        
        tsl_level = (w_h + w_l) / 2.0 - (3.0 * w_atr)
        new_stop = max(cur_stop, tsl_level)
        
        if w_c <= new_stop:
            is_exited = True
            runner_exit_price = w_c
            runner_exit_date = w_dt
            runner_exit_reason = "Runner TSL Hit (Weekly Close)" if target_hit else "TSL Hit (Weekly Close)"
            hold_weeks = w_idx - w_entry_idx
            break
        else:
            cur_stop = new_stop
            
    if not is_exited:
        last_r = df_d.iloc[-1]
        runner_exit_price = float(last_r['close'])
        runner_exit_date = last_r['date_str']
        runner_exit_reason = "Still Open"
        hold_weeks = len(df_w) - 1 - w_entry_idx
        
    # Calculate blended PnL
    if target_hit:
        # Part 1 sold at target_price
        p1_pnl = (target_price - entry_price) / entry_price * 100.0
        # Part 2 sold at runner_exit_price
        p2_pnl = (runner_exit_price - entry_price) / entry_price * 100.0
        blended_pnl = (p1_pnl * target_sell_frac) + (p2_pnl * (1.0 - target_sell_frac))
        final_exit_date = runner_exit_date
    else:
        blended_pnl = (runner_exit_price - entry_price) / entry_price * 100.0
        final_exit_date = runner_exit_date
        
    return {
        "symbol": sym,
        "entry_date": entry_dt,
        "entry_price": entry_price,
        "exit_date": final_exit_date,
        "pnl_pct": blended_pnl,
        "target_hit": target_hit,
        "peak_gain_pct": (peak_price - entry_price) / entry_price * 100.0,
        "hold_weeks": hold_weeks,
        "exit_reason": runner_exit_reason
    }

print("=" * 105)
print("PARTIAL SCALED PROFIT MODELS (SELL 50% AT TARGET, RIDE 50% WITH SUPERTREND)")
print("=" * 105)

from test_profit_capture_models import get_stats
from test_profit_models_5slot import run_5slot_portfolio

for tgt in [40.0, 50.0, 75.0, 100.0]:
    t_list = []
    for _, r in pooled.iterrows():
        res = simulate_partial_profit_trade(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), target_gain=tgt, target_sell_frac=0.5)
        if res:
            t_list.append(res)
    st = get_stats(t_list)
    tr_df = pd.DataFrame(t_list)
    res_5s = run_5slot_portfolio(tr_df)
    print(f"Sell 50% at +{tgt:3.0f}% | WR: {st['wr']:5.1f}% | Avg Win: +{st['avg_w']:5.1f}% | Avg Loss: -{st['avg_l']:5.1f}% | PF: {st['pf']:4.2f} | Net: {st['net_sum']:+8.1f}% | 5-Slot: +{res_5s['return_pct']:6.1f}% (PF {res_5s['pf']:5.2f})")
