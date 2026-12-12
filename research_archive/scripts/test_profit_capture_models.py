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

def simulate_profit_model(sym, entry_dt, entry_price, raw_initial_stop, model_type="baseline", **params):
    """
    model_type options:
      1. 'baseline': Standard 15% cap + Supertrend(10, 3)
      2. 'st_multiplier': Supertrend with custom multiplier (e.g. 2.5, 2.0, 1.5)
      3. 'ladder_multiplier': Multiplier drops as profit expands:
            gain < 50%: mult=3.0
            gain >= 50%: mult=2.0
            gain >= 100%: mult=1.5
      4. 'peak_giveback_cap': Once gain >= min_gain (e.g. 50%), stop is at least max(cur_stop, peak_price * (1 - giveback_pct))
      5. 'breakeven_plus_trail': Once gain >= 50%, stop moved to entry (breakeven); plus Supertrend
      6. 'trailing_n_week_low': Once gain >= min_gain (e.g. 50%), stop is max(cur_stop, lowest low of prior N weeks)
    """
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
    
    is_exited = False
    exit_price = 0.0
    exit_date = ""
    exit_reason = ""
    hold_weeks = 0
    
    for w_idx in range(w_entry_idx, len(df_w)):
        w_row = df_w.iloc[w_idx]
        w_dt = w_row['date_str']
        
        # Daily bars for this week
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
                
            # Check gap down
            if d_dt > entry_dt and d_o <= active_stop:
                is_exited = True
                exit_price = d_o
                exit_date = d_dt
                exit_reason = "SL Hit (Daily Open Gap)"
                hold_weeks = w_idx - w_entry_idx
                break
                
            # Check intraday touch of initial cap
            if d_l <= active_stop:
                is_exited = True
                exit_price = active_stop
                exit_date = d_dt
                exit_reason = "SL Hit (Daily at Cap)"
                hold_weeks = w_idx - w_entry_idx
                break
                
        if is_exited:
            break
            
        # End of week: compute trailing stop
        w_h = float(w_row['high'])
        w_l = float(w_row['low'])
        w_c = float(w_row['close'])
        w_atr = float(w_row['atr10'])
        
        current_gain_pct = (peak_price - entry_price) / entry_price * 100.0
        
        # Determine trailing stop level based on model_type
        if model_type == "baseline":
            tsl_level = (w_h + w_l) / 2.0 - (3.0 * w_atr)
            new_stop = max(cur_stop, tsl_level)
            
        elif model_type == "st_multiplier":
            mult = params.get('multiplier', 2.0)
            tsl_level = (w_h + w_l) / 2.0 - (mult * w_atr)
            new_stop = max(cur_stop, tsl_level)
            
        elif model_type == "ladder_multiplier":
            # Dynamic multiplier based on peak gain
            if current_gain_pct >= 100.0:
                mult = params.get('mult_high', 1.5)
            elif current_gain_pct >= 50.0:
                mult = params.get('mult_mid', 2.0)
            else:
                mult = params.get('mult_low', 3.0)
            tsl_level = (w_h + w_l) / 2.0 - (mult * w_atr)
            new_stop = max(cur_stop, tsl_level)
            
        elif model_type == "peak_giveback_cap":
            # Baseline supertrend
            tsl_level = (w_h + w_l) / 2.0 - (3.0 * w_atr)
            candidate_stop = max(cur_stop, tsl_level)
            min_gain = params.get('min_gain', 50.0) # e.g. activate after +50% gain
            giveback_pct = params.get('giveback_pct', 25.0) # give back max 25% from peak
            if current_gain_pct >= min_gain:
                hwm_stop = peak_price * (1.0 - giveback_pct / 100.0)
                candidate_stop = max(candidate_stop, hwm_stop)
            new_stop = candidate_stop
            
        elif model_type == "breakeven_plus_trail":
            tsl_level = (w_h + w_l) / 2.0 - (3.0 * w_atr)
            candidate_stop = max(cur_stop, tsl_level)
            min_gain = params.get('min_gain', 40.0)
            if current_gain_pct >= min_gain:
                candidate_stop = max(candidate_stop, entry_price * 1.01) # Breakeven + 1%
            new_stop = candidate_stop
            
        elif model_type == "trailing_n_week_low":
            tsl_level = (w_h + w_l) / 2.0 - (3.0 * w_atr)
            candidate_stop = max(cur_stop, tsl_level)
            min_gain = params.get('min_gain', 50.0)
            n_bars = params.get('n_bars', 3)
            if current_gain_pct >= min_gain:
                # Prior N weeks low
                start_bar = max(0, w_idx - n_bars)
                prior_low = df_w.iloc[start_bar:w_idx+1]['low'].min()
                candidate_stop = max(candidate_stop, prior_low)
            new_stop = candidate_stop
            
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
    
    # Calculate average giveback from peak for winners
    if n_w > 0:
        avg_peak_w = wins['peak_gain_pct'].mean()
        avg_giveback = (wins['peak_gain_pct'] - wins['pnl_pct']).mean()
    else:
        avg_peak_w = 0.0
        avg_giveback = 0.0
        
    return {
        "n": n, "wins": n_w, "losses": n_l, "wr": wr,
        "avg_w": avg_w, "avg_l": avg_l, "payoff": payoff,
        "pf": pf, "exp": exp, "net_sum": net_sum,
        "avg_peak_w": avg_peak_w, "avg_giveback": avg_giveback
    }

# Run experiments across candidate models
experiments = [
    ("Baseline (ST 3.0, 15% Cap)", "baseline", {}),
    ("Static ST 2.5 Multiplier", "st_multiplier", {"multiplier": 2.5}),
    ("Static ST 2.0 Multiplier", "st_multiplier", {"multiplier": 2.0}),
    ("Static ST 1.5 Multiplier", "st_multiplier", {"multiplier": 1.5}),
    ("Ladder ST (3.0 -> 2.0 at 50% -> 1.5 at 100%)", "ladder_multiplier", {"mult_low": 3.0, "mult_mid": 2.0, "mult_high": 1.5}),
    ("Ladder ST (3.0 -> 2.5 at 50% -> 2.0 at 100%)", "ladder_multiplier", {"mult_low": 3.0, "mult_mid": 2.5, "mult_high": 2.0}),
    ("Breakeven at +40% Gain + ST 3.0", "breakeven_plus_trail", {"min_gain": 40.0}),
    ("Breakeven at +50% Gain + ST 3.0", "breakeven_plus_trail", {"min_gain": 50.0}),
    ("Peak Giveback Cap: Max 20% DD after +50%", "peak_giveback_cap", {"min_gain": 50.0, "giveback_pct": 20.0}),
    ("Peak Giveback Cap: Max 25% DD after +50%", "peak_giveback_cap", {"min_gain": 50.0, "giveback_pct": 25.0}),
    ("Peak Giveback Cap: Max 30% DD after +50%", "peak_giveback_cap", {"min_gain": 50.0, "giveback_pct": 30.0}),
    ("Peak Giveback Cap: Max 25% DD after +40%", "peak_giveback_cap", {"min_gain": 40.0, "giveback_pct": 25.0}),
    ("Trail Prior 3-Week Low after +50%", "trailing_n_week_low", {"min_gain": 50.0, "n_bars": 3}),
    ("Trail Prior 2-Week Low after +50%", "trailing_n_week_low", {"min_gain": 50.0, "n_bars": 2}),
]

print("=" * 115)
print("PROFIT CAPTURE RESEARCH: TAMING SUPERTREND WHIPLASH ACROSS ALL 118 TRADES")
print("=" * 115)
print(f"{'Exit Model':<42} | {'Win Rate':<9} | {'Avg Win':<8} | {'Avg Loss':<8} | {'PF':<5} | {'Net PnL':<9} | {'Avg Giveback':<12}")
print("-" * 115)

results_summary = []
for name, mtype, p in experiments:
    t_list = []
    for _, r in pooled.iterrows():
        res = simulate_profit_model(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), model_type=mtype, **p)
        if res:
            t_list.append(res)
    st = get_stats(t_list)
    results_summary.append((name, mtype, p, st, t_list))
    print(f"{name:<42} | {st['wr']:5.1f}%   | +{st['avg_w']:5.1f}% | -{st['avg_l']:5.1f}% | {st['pf']:4.2f}| {st['net_sum']:+8.1f}% | -{st['avg_giveback']:5.1f}% pts")
