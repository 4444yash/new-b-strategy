import os
import pandas as pd
import numpy as np

# Load trades metadata
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")
is_df['dataset'] = 'Dev'
oos_df['dataset'] = 'OOS'
pooled = pd.concat([is_df, oos_df], ignore_index=True)

DAILY_CACHE = "new_strategy/daily_cache"
WEEKLY_DEV = "new_strategy/data_cache"
WEEKLY_OOS = "new_strategy/oos_data_cache"

DATA_MEMORY = {}

def preload_all_data():
    symbols = pooled['symbol'].unique().tolist()
    for sym in symbols:
        p1 = os.path.join(WEEKLY_DEV, f"{sym}.csv")
        p2 = os.path.join(WEEKLY_OOS, f"{sym}.csv")
        w_path = p1 if os.path.exists(p1) else (p2 if os.path.exists(p2) else None)
        if not w_path:
            continue
        df_w = pd.read_csv(w_path)
        df_w['date_str'] = pd.to_datetime(df_w['date']).dt.strftime('%Y-%m-%d')
        df_w = df_w.sort_values('date_str').reset_index(drop=True)
        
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
        
        d_path = os.path.join(DAILY_CACHE, f"{sym}.csv")
        if not os.path.exists(d_path):
            continue
        df_d = pd.read_csv(d_path)
        df_d['date_str'] = pd.to_datetime(df_d['date']).dt.strftime('%Y-%m-%d')
        df_d = df_d.sort_values('date_str').reset_index(drop=True)
        
        DATA_MEMORY[sym] = (df_w, df_d)

preload_all_data()
print(f"Preloaded data for {len(DATA_MEMORY)} symbols into memory.")

def simulate_trade(sym, entry_dt, entry_price, raw_initial_stop, cap_pct=None, daily_rule_mode="initial_only"):
    if sym not in DATA_MEMORY:
        return None
    df_w, df_d = DATA_MEMORY[sym]
        
    match_entry_w = df_w[df_w['date_str'] == entry_dt]
    if len(match_entry_w) == 0:
        return None
    w_entry_idx = match_entry_w.index[0]
    
    if cap_pct is not None:
        capped_stop = entry_price * (1.0 - cap_pct / 100.0)
        initial_protective_stop = max(raw_initial_stop, capped_stop)
    else:
        initial_protective_stop = raw_initial_stop
        
    cur_stop = initial_protective_stop
    peak_price = entry_price
    
    is_exited = False
    exit_price = 0.0
    exit_date = ""
    exit_reason = ""
    hold_weeks = 0
    
    for w_idx in range(w_entry_idx, len(df_w)):
        w_row = df_w.iloc[w_idx]
        w_dt = w_row['date_str']
        
        # Get daily bars belonging to this week
        if w_idx + 1 < len(df_w):
            next_w_dt = df_w.iloc[w_idx + 1]['date_str']
            w_daily_bars = df_d[(df_d['date_str'] >= w_dt) & (df_d['date_str'] < next_w_dt)]
        else:
            w_daily_bars = df_d[df_d['date_str'] >= w_dt]
            
        stop_to_check_daily = initial_protective_stop if daily_rule_mode == "initial_only" else cur_stop
        
        for _, d_row in w_daily_bars.iterrows():
            d_dt = d_row['date_str']
            d_o = float(d_row['open'])
            d_h = float(d_row['high'])
            d_l = float(d_row['low'])
            d_c = float(d_row['close'])
            
            if d_h > peak_price:
                peak_price = d_h
                
            # If after entry date, check gap down at Open
            if d_dt > entry_dt and d_o <= stop_to_check_daily:
                is_exited = True
                exit_price = d_o
                exit_date = d_dt
                exit_reason = "SL Hit (Daily Open Gap)"
                hold_weeks = w_idx - w_entry_idx
                break
                
            # Check intraday touch
            if d_l <= stop_to_check_daily:
                is_exited = True
                exit_price = stop_to_check_daily
                exit_date = d_dt
                exit_reason = "SL Hit (Daily at Cap)"
                hold_weeks = w_idx - w_entry_idx
                break
                
        if is_exited:
            break
            
        # Evaluate weekly Supertrend at Friday close
        w_h = float(w_row['high'])
        w_l = float(w_row['low'])
        w_c = float(w_row['close'])
        w_atr = float(w_row['atr10'])
        
        tsl_level = (w_h + w_l) / 2.0 - (3.0 * w_atr)
        new_stop = max(cur_stop, tsl_level)
        
        # Friday close check
        if w_c <= new_stop:
            is_exited = True
            exit_price = w_c
            exit_date = w_dt
            exit_reason = "TSL Hit (Weekly Close)"
            hold_weeks = w_idx - w_entry_idx
            break
        else:
            cur_stop = new_stop
            
    if not is_exited:
        last_r = df_d.iloc[-1]
        exit_price = float(last_r['close'])
        exit_date = last_r['date_str']
        exit_reason = "Still Open"
        hold_weeks = len(df_w) - 1 - w_entry_idx
        
    pnl_pct = (exit_price - entry_price) / entry_price * 100.0
    peak_gain_pct = (peak_price - entry_price) / entry_price * 100.0
    
    return {
        "symbol": sym,
        "entry_date": entry_dt,
        "entry_price": entry_price,
        "initial_stop": initial_protective_stop,
        "exit_date": exit_date,
        "exit_price": exit_price,
        "pnl_pct": pnl_pct,
        "peak_gain_pct": peak_gain_pct,
        "hold_weeks": hold_weeks,
        "exit_reason": exit_reason
    }

def get_stats(trades):
    df = pd.DataFrame(trades)
    n = len(df)
    if n == 0:
        return {}
    wins = df[df['pnl_pct'] > 0]
    losses = df[df['pnl_pct'] <= 0]
    n_w = len(wins)
    n_l = len(losses)
    wr = n_w / n * 100.0
    avg_w = wins['pnl_pct'].mean() if n_w > 0 else 0.0
    avg_l = abs(losses['pnl_pct'].mean()) if n_l > 0 else 0.0
    payoff = avg_w / avg_l if avg_l > 0 else np.nan
    sum_w = wins['pnl_pct'].sum()
    sum_l = abs(losses['pnl_pct'].sum())
    pf = sum_w / sum_l if sum_l > 0 else np.nan
    exp = (wr / 100.0 * avg_w) - ((1.0 - wr / 100.0) * avg_l)
    net_sum = df['pnl_pct'].sum()
    return {
        "n": n, "wins": n_w, "losses": n_l, "wr": wr,
        "avg_w": avg_w, "avg_l": avg_l, "payoff": payoff,
        "pf": pf, "exp": exp, "net_sum": net_sum
    }

caps = [None, 20, 18, 15, 12, 10]

for mode in ["initial_only", "all_stops_daily"]:
    print("\n" + "=" * 105)
    print(f"MODE: {mode.upper()} - REALISTIC DAILY STOP EXECUTION (CAP OR GAP-OPEN)")
    print("=" * 105)
    print(f"{'Cap Model':<22} | {'Trades':<7} | {'Win Rate':<10} | {'Avg Win':<9} | {'Avg Loss':<9} | {'Payoff':<7} | {'PF':<6} | {'Expectancy':<10} | {'Net PnL':<10}")
    print("-" * 105)
    
    for c in caps:
        label = "Baseline (No Cap)" if c is None else f"Hard Cap {c}%"
        tr_list = []
        for _, r in pooled.iterrows():
            res = simulate_trade(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), cap_pct=c, daily_rule_mode=mode)
            if res:
                tr_list.append(res)
        st = get_stats(tr_list)
        print(f"{label:<22} | {st['n']:<7} | {st['wr']:5.1f}%     | +{st['avg_w']:5.1f}%  | -{st['avg_l']:5.1f}%  | {st['payoff']:5.2f}  | {st['pf']:5.2f}| +{st['exp']:5.2f}%    | {st['net_sum']:+8.1f}%")
