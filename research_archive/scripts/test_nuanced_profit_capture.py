import os
import pandas as pd
import numpy as np

# Load trades metadata
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")
is_df['dataset'] = 'Dev'
oos_df['dataset'] = 'OOS'
pooled = pd.concat([is_df, oos_df], ignore_index=True)

from test_profit_capture_models import DATA_MEMORY, get_stats

def simulate_advanced_capture(sym, entry_dt, entry_price, raw_initial_stop,
                              be_trigger=None,          # e.g. 25.0 (move SL to BE once peak hits +25%)
                              tiered_giveback=None,     # list of (threshold, max_dd_pct), e.g. [(50, 0.25), (100, 0.20), (200, 0.15)]
                              ladder_mult=None,         # e.g. (3.0, 2.0, 1.5)
                              daily_trail_hwm=False):   # whether HWM stop triggers intraday/daily vs weekly
    if sym not in DATA_MEMORY:
        return None
    df_w, df_d = DATA_MEMORY[sym]
    
    match_entry_w = df_w[df_w['date_str'] == entry_dt]
    if len(match_entry_w) == 0:
        return None
    w_entry_idx = match_entry_w.index[0]
    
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
                
            # If breakeven trigger reached during the trade
            gain_so_far = (peak_price - entry_price) / entry_price * 100.0
            if be_trigger is not None and gain_so_far >= be_trigger:
                active_stop = max(active_stop, entry_price * 1.01) # BE + 1%
                cur_stop = max(cur_stop, active_stop)
                
            # If tiered giveback is active on daily
            if daily_trail_hwm and tiered_giveback:
                for thresh, dd_pct in tiered_giveback:
                    if gain_so_far >= thresh:
                        hwm_floor = peak_price * (1.0 - dd_pct)
                        active_stop = max(active_stop, hwm_floor)
                        cur_stop = max(cur_stop, active_stop)
                        
            # Check gap down
            if d_dt > entry_dt and d_o <= active_stop:
                is_exited = True
                exit_price = d_o
                exit_date = d_dt
                exit_reason = "SL Hit (Daily Open Gap)"
                hold_weeks = w_idx - w_entry_idx
                break
                
            # Check intraday touch
            if d_l <= active_stop:
                is_exited = True
                exit_price = active_stop
                exit_date = d_dt
                exit_reason = "SL/Trail Hit (Daily Intraday)"
                hold_weeks = w_idx - w_entry_idx
                break
                
        if is_exited:
            break
            
        # End of week: compute weekly trailing stop
        w_h = float(w_row['high'])
        w_l = float(w_row['low'])
        w_c = float(w_row['close'])
        w_atr = float(w_row['atr10'])
        
        current_gain_pct = (peak_price - entry_price) / entry_price * 100.0
        
        # Supertrend Multiplier
        if ladder_mult:
            m_low, m_mid, m_high = ladder_mult
            if current_gain_pct >= 100.0:
                mult = m_high
            elif current_gain_pct >= 50.0:
                mult = m_mid
            else:
                mult = m_low
        else:
            mult = 3.0
            
        tsl_level = (w_h + w_l) / 2.0 - (mult * w_atr)
        candidate_stop = max(cur_stop, tsl_level)
        
        # Tiered HWM on weekly close basis (if not daily)
        if not daily_trail_hwm and tiered_giveback:
            for thresh, dd_pct in tiered_giveback:
                if current_gain_pct >= thresh:
                    hwm_floor = peak_price * (1.0 - dd_pct)
                    candidate_stop = max(candidate_stop, hwm_floor)
                    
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
            # If weekly stop is above active_stop, elevate active_stop for next week's daily protection
            active_stop = max(active_stop, cur_stop)
            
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
        "exit_reason": exit_reason,
        "dataset": pooled.loc[pooled['symbol'] == sym, 'dataset'].values[0] if len(pooled.loc[pooled['symbol'] == sym]) > 0 else 'Unknown'
    }

models_to_test = [
    ("1. Baseline (Weekly ST 3.0, 15% Cap)", {}),
    ("2. Ladder ST (3.0 -> 2.0 -> 1.5)", {"ladder_mult": (3.0, 2.0, 1.5)}),
    ("3. BE at +25% + Ladder ST", {"be_trigger": 25.0, "ladder_mult": (3.0, 2.0, 1.5)}),
    ("4. BE at +30% + Ladder ST", {"be_trigger": 30.0, "ladder_mult": (3.0, 2.0, 1.5)}),
    ("5. BE at +25% + Giveback Cap 20% after +50% (Wkly)", {"be_trigger": 25.0, "tiered_giveback": [(50, 0.20)]}),
    ("6. BE at +30% + Giveback Cap 20% after +50% (Wkly)", {"be_trigger": 30.0, "tiered_giveback": [(50, 0.20)]}),
    ("7. BE at +25% + Tiered DD (25% at 50g, 20% at 100g) (Wkly)", {"be_trigger": 25.0, "tiered_giveback": [(50, 0.25), (100, 0.20)]}),
    ("8. BE at +25% + Tiered DD (20% at 50g, 15% at 100g) (Wkly)", {"be_trigger": 25.0, "tiered_giveback": [(50, 0.20), (100, 0.15)]}),
    ("9. Ladder ST + Tiered DD (20% at 50g, 15% at 100g) (Wkly)", {"ladder_mult": (3.0, 2.0, 1.5), "tiered_giveback": [(50, 0.20), (100, 0.15)]}),
    ("10. Daily Trail: BE at +25% + 20% Giveback after +50%", {"be_trigger": 25.0, "tiered_giveback": [(50, 0.20)], "daily_trail_hwm": True}),
    ("11. Daily Trail: BE at +30% + 25% Giveback after +50%", {"be_trigger": 30.0, "tiered_giveback": [(50, 0.25)], "daily_trail_hwm": True}),
]

print("=" * 125)
print(f"{'Exit Strategy Configuration':<52} | {'Win Rate':<9} | {'Avg Win':<8} | {'Avg Loss':<8} | {'PF':<5} | {'Net PnL':<9} | {'Dev PnL':<8} | {'OOS PnL':<8}")
print("=" * 125)

for name, params in models_to_test:
    trades = []
    for _, r in pooled.iterrows():
        res = simulate_advanced_capture(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), **params)
        if res:
            trades.append(res)
    tdf = pd.DataFrame(trades)
    st = get_stats(trades)
    dev_pnl = tdf[tdf['dataset'] == 'Dev']['pnl_pct'].sum()
    oos_pnl = tdf[tdf['dataset'] == 'OOS']['pnl_pct'].sum()
    print(f"{name:<52} | {st['wr']:5.1f}%   | +{st['avg_w']:5.1f}% | -{st['avg_l']:5.1f}% | {st['pf']:4.2f}| {st['net_sum']:+8.1f}% | {dev_pnl:+7.1f}% | {oos_pnl:+7.1f}%")
print("=" * 125)
