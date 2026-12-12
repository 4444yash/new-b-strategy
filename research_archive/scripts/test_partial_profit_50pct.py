import os
import pandas as pd
import numpy as np

# Load trades metadata from reconciled 118 trades
reconciled = pd.read_csv("new_strategy/reconciled_118_body.csv")

# Load original raw initial stops from finalist and oos_trades
is_raw = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_raw = pd.read_csv("new_strategy/oos_trades.csv")
raw_stops = pd.concat([
    is_raw[['symbol', 'entry_date', 'initial_stop', 'entry_price']],
    oos_raw[['symbol', 'entry_date', 'initial_stop', 'entry_price']]
], ignore_index=True).drop_duplicates(subset=['symbol', 'entry_date'])

merged_trades = pd.merge(reconciled, raw_stops[['symbol', 'entry_date', 'initial_stop', 'entry_price']], on=['symbol', 'entry_date'], how='left')

DAILY_CACHE = "new_strategy/daily_cache"
WEEKLY_DEV = "new_strategy/data_cache"
WEEKLY_OOS = "new_strategy/oos_data_cache"

DATA_MEMORY = {}

def preload_data():
    for sym in merged_trades['symbol'].unique():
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

preload_data()

def simulate_trade(sym, entry_dt, entry_price, raw_initial_stop, trail_mode="ladder", take_partial_50=False, move_be_on_partial=False):
    if sym not in DATA_MEMORY:
        return None
    df_w, df_d = DATA_MEMORY[sym]
    
    match_entry_w = df_w[df_w['date_str'] == entry_dt]
    if len(match_entry_w) == 0:
        return None
    w_entry_idx = match_entry_w.index[0]
    
    # 15% Hard initial stop cap
    capped_stop = entry_price * 0.85
    active_stop = max(raw_initial_stop, capped_stop)
    cur_stop = active_stop
    peak_price = entry_price
    
    # Partial profit variables
    target_50_price = entry_price * 1.50
    partial_taken = False
    partial_fill_price = 0.0
    partial_date = ""
    partial_pnl_pct = 0.0
    
    is_exited = False
    final_exit_price = 0.0
    final_exit_date = ""
    final_exit_reason = ""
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
            d_c = float(d_row['close'])
            
            if d_h > peak_price:
                peak_price = d_h
                
            # Check Stop Loss on daily bars
            if d_dt > entry_dt and d_o <= active_stop:
                is_exited = True
                final_exit_price = d_o
                final_exit_date = d_dt
                final_exit_reason = "SL Hit (Daily Open Gap)"
                hold_weeks = w_idx - w_entry_idx
                break
                
            if d_l <= active_stop:
                is_exited = True
                final_exit_price = active_stop
                final_exit_date = d_dt
                final_exit_reason = "SL Hit (Daily at Cap)"
                hold_weeks = w_idx - w_entry_idx
                break
                
            # Check Partial Profit Trigger (+50%)
            if take_partial_50 and not partial_taken:
                if d_h >= target_50_price:
                    partial_taken = True
                    partial_date = d_dt
                    # If gapped up above 50%
                    if d_o >= target_50_price:
                        partial_fill_price = d_o
                    else:
                        partial_fill_price = target_50_price
                    partial_pnl_pct = (partial_fill_price - entry_price) / entry_price * 100.0
                    
                    if move_be_on_partial:
                        # Move stop to breakeven
                        active_stop = max(active_stop, entry_price)
                        cur_stop = max(cur_stop, entry_price)
                        
        if is_exited:
            break
            
        # End of week trailing stop calculation
        w_h = float(w_row['high'])
        w_l = float(w_row['low'])
        w_c = float(w_row['close'])
        w_atr = float(w_row['atr10'])
        
        current_gain_pct = (peak_price - entry_price) / entry_price * 100.0
        
        if trail_mode == "baseline":
            mult = 3.0
        elif trail_mode == "ladder":
            if current_gain_pct >= 100.0:
                mult = 1.5
            elif current_gain_pct >= 50.0:
                mult = 2.0
            else:
                mult = 3.0
                
        tsl_level = (w_h + w_l) / 2.0 - (mult * w_atr)
        new_stop = max(cur_stop, tsl_level)
        if move_be_on_partial and partial_taken:
            new_stop = max(new_stop, entry_price)
            
        if w_c <= new_stop:
            is_exited = True
            final_exit_price = w_c
            final_exit_date = w_dt
            final_exit_reason = "TSL Hit (Weekly Close)"
            hold_weeks = w_idx - w_entry_idx
            break
        else:
            cur_stop = new_stop
            
    if not is_exited:
        last_r = df_d.iloc[-1]
        final_exit_price = float(last_r['close'])
        final_exit_date = last_r['date_str']
        final_exit_reason = "Still Open"
        hold_weeks = len(df_w) - 1 - w_entry_idx
        
    final_pnl_pct = (final_exit_price - entry_price) / entry_price * 100.0
    peak_gain_pct = (peak_price - entry_price) / entry_price * 100.0
    
    # Calculate blended PnL
    if take_partial_50 and partial_taken:
        blended_pnl_pct = 0.5 * partial_pnl_pct + 0.5 * final_pnl_pct
    else:
        blended_pnl_pct = final_pnl_pct
        
    return {
        "symbol": sym,
        "entry_date": entry_dt,
        "entry_price": entry_price,
        "partial_taken": partial_taken,
        "partial_date": partial_date,
        "partial_fill_price": partial_fill_price,
        "partial_pnl_pct": partial_pnl_pct,
        "final_exit_date": final_exit_date,
        "final_exit_price": final_exit_price,
        "final_pnl_pct": final_pnl_pct,
        "blended_pnl_pct": blended_pnl_pct,
        "peak_gain_pct": peak_gain_pct,
        "hold_weeks": hold_weeks,
        "exit_reason": final_exit_reason
    }

def get_stats(trades_list):
    df = pd.DataFrame(trades_list)
    n = len(df)
    if n == 0:
        return {}
    wins = df[df['blended_pnl_pct'] > 0]
    losses = df[df['blended_pnl_pct'] <= 0]
    n_w = len(wins)
    n_l = len(losses)
    wr = (n_w / n) * 100.0 if n > 0 else 0.0
    avg_w = wins['blended_pnl_pct'].mean() if n_w > 0 else 0.0
    avg_l = abs(losses['blended_pnl_pct'].mean()) if n_l > 0 else 0.0
    pf = wins['blended_pnl_pct'].sum() / abs(losses['blended_pnl_pct'].sum()) if abs(losses['blended_pnl_pct'].sum()) > 0 else np.nan
    net_sum = df['blended_pnl_pct'].sum()
    exp = (wr / 100.0 * avg_w) - ((1.0 - wr / 100.0) * avg_l)
    
    n_partial = len(df[df['partial_taken'] == True])
    
    return {
        "n": n, "wins": n_w, "losses": n_l, "wr": wr,
        "avg_w": avg_w, "avg_l": avg_l, "pf": pf,
        "net_sum": net_sum, "exp": exp, "n_partial": n_partial
    }

def run_portfolio_5slot(trades_list, initial_capital=100000.0, max_slots=5):
    df = pd.DataFrame(trades_list)
    df['entry_dt'] = pd.to_datetime(df['entry_date'])
    df['exit_dt'] = pd.to_datetime(df['final_exit_date'])
    df = df.sort_values(['entry_dt', 'symbol']).reset_index(drop=True)
    
    cash = initial_capital
    active_positions = []
    completed_trades = []
    
    events = []
    for idx, r in df.iterrows():
        events.append({'date': r['entry_dt'], 'type': 'ENTRY', 'idx': idx, 'row': r})
        # If partial taken, return 50% capital at partial_date
        if r['partial_taken'] and pd.notnull(r['partial_date']) and r['partial_date'] != '':
            p_dt = pd.to_datetime(r['partial_date'])
            events.append({'date': p_dt, 'type': 'PARTIAL', 'idx': idx, 'row': r})
        events.append({'date': r['exit_dt'], 'type': 'EXIT', 'idx': idx, 'row': r})
        
    events = sorted(events, key=lambda x: (x['date'], 0 if x['type'] in ['EXIT', 'PARTIAL'] else 1))
    slot_allocation = 1.0 / max_slots
    
    for ev in events:
        r = ev['row']
        if ev['type'] == 'PARTIAL':
            match = [p for p in active_positions if p['idx'] == ev['idx']]
            if match:
                pos = match[0]
                if not pos.get('partial_done', False):
                    pos['partial_done'] = True
                    # Return 50% of original invested capital + 50% profit
                    half_inv = pos['invested'] * 0.5
                    ret_half = half_inv * (1.0 + r['partial_pnl_pct'] / 100.0)
                    cash += ret_half
                    pos['invested'] = half_inv # Remaining 50% still in trade
                    
        elif ev['type'] == 'EXIT':
            match = [p for p in active_positions if p['idx'] == ev['idx']]
            if match:
                pos = match[0]
                active_positions.remove(pos)
                rem_inv = pos['invested']
                ret_rem = rem_inv * (1.0 + r['final_pnl_pct'] / 100.0)
                cash += ret_rem
                pos_completed = dict(r)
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
                        'invested': invest_amt,
                        'partial_done': False
                    })
                    
    final_pv = cash + sum(p['invested'] for p in active_positions)
    net_return_pct = (final_pv - initial_capital) / initial_capital * 100.0
    return net_return_pct

# Run across configurations
configs = [
    ("Baseline (ST 3.0, No Partial)", "baseline", False, False),
    ("Baseline + Book 50% at +50% Gain", "baseline", True, False),
    ("Baseline + Book 50% at +50% + Move Stop to BE", "baseline", True, True),
    ("Ladder ST (Frozen Standard, No Partial)", "ladder", False, False),
    ("Ladder ST + Book 50% at +50% Gain", "ladder", True, False),
    ("Ladder ST + Book 50% at +50% + Move Stop to BE", "ladder", True, True),
]

summary_rows = []

for cfg_name, trail_mode, partial_50, move_be in configs:
    trades_all = []
    for _, r in merged_trades.iterrows():
        res = simulate_trade(
            r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']),
            trail_mode=trail_mode, take_partial_50=partial_50, move_be_on_partial=move_be
        )
        if res:
            res['dataset'] = r['dataset']
            trades_all.append(res)
            
    df_t = pd.DataFrame(trades_all)
    df_is = df_t[df_t['dataset'] == 'IS']
    df_oos = df_t[df_t['dataset'] == 'OOS']
    
    st_all = get_stats(trades_all)
    st_is = get_stats(df_is.to_dict('records'))
    st_oos = get_stats(df_oos.to_dict('records'))
    
    port_all = run_portfolio_5slot(trades_all)
    port_is = run_portfolio_5slot(df_is.to_dict('records'))
    port_oos = run_portfolio_5slot(df_oos.to_dict('records'))
    
    summary_rows.append({
        "Config": cfg_name,
        "Trail Mode": trail_mode,
        "Partial 50%": partial_50,
        "Move BE": move_be,
        # Combined
        "All_Trades": st_all['n'],
        "All_Partial_Hits": st_all['n_partial'],
        "All_WR": round(st_all['wr'], 1),
        "All_PF": round(st_all['pf'], 2),
        "All_NetSum": round(st_all['net_sum'], 1),
        "All_5Slot": round(port_all, 1),
        # IS (57 trades)
        "IS_WR": round(st_is['wr'], 1),
        "IS_PF": round(st_is['pf'], 2),
        "IS_NetSum": round(st_is['net_sum'], 1),
        "IS_5Slot": round(port_is, 1),
        # OOS (61 trades)
        "OOS_WR": round(st_oos['wr'], 1),
        "OOS_PF": round(st_oos['pf'], 2),
        "OOS_NetSum": round(st_oos['net_sum'], 1),
        "OOS_5Slot": round(port_oos, 1),
    })

res_df = pd.DataFrame(summary_rows)
res_df.to_csv("new_strategy/partial_profit_50pct_comparison.csv", index=False)
print("Simulation complete! Results saved to new_strategy/partial_profit_50pct_comparison.csv")
