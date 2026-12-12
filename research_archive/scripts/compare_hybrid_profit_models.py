import os
import pandas as pd
from test_profit_capture_models import DATA_MEMORY, pooled
from test_profit_models_5slot import run_5slot_portfolio

def simulate_hybrid_model(sym, entry_dt, entry_price, raw_initial_stop, ladder=True, hwm_cap=25.0):
    if sym not in DATA_MEMORY:
        return None
    df_w, df_d = DATA_MEMORY[sym]
    
    match_entry_w = df_w[df_w['date_str'] == entry_dt]
    if len(match_entry_w) == 0:
        return None
    w_entry_idx = match_entry_w.index[0]
    
    active_stop = max(raw_initial_stop, entry_price * 0.85)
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
                
            if d_dt > entry_dt and d_o <= active_stop:
                is_exited = True
                exit_price = d_o
                exit_date = d_dt
                exit_reason = "SL Hit (Daily Open Gap)"
                hold_weeks = w_idx - w_entry_idx
                break
                
            if d_l <= active_stop:
                is_exited = True
                exit_price = active_stop
                exit_date = d_dt
                exit_reason = "SL Hit (Daily at Cap)"
                hold_weeks = w_idx - w_entry_idx
                break
                
        if is_exited:
            break
            
        w_h = float(w_row['high'])
        w_l = float(w_row['low'])
        w_c = float(w_row['close'])
        w_atr = float(w_row['atr10'])
        
        gain_pct = (peak_price - entry_price) / entry_price * 100.0
        
        # 1. Multiplier selection
        if ladder:
            if gain_pct >= 100.0:
                mult = 1.5
            elif gain_pct >= 50.0:
                mult = 2.0
            else:
                mult = 3.0
        else:
            mult = 3.0
            
        tsl_level = (w_h + w_l) / 2.0 - (mult * w_atr)
        candidate_stop = max(cur_stop, tsl_level)
        
        # 2. HWM Giveback Cap (once gain >= 50%)
        if hwm_cap is not None and gain_pct >= 50.0:
            hwm_floor = peak_price * (1.0 - hwm_cap / 100.0)
            candidate_stop = max(candidate_stop, hwm_floor)
            
        new_stop = candidate_stop
        
        if w_c <= new_stop:
            is_exited = True
            exit_price = w_c
            exit_date = w_dt
            exit_reason = "TSL/HWM Hit (Weekly Close)"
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

# Compare on individual top runners
from test_profit_capture_models import get_stats

combos = [
    ("Baseline (ST 3.0, No HWM)", False, None),
    ("Ladder ST Only (3.0 -> 2.0 -> 1.5)", True, None),
    ("HWM Cap 20% Only (ST 3.0)", False, 20.0),
    ("HWM Cap 25% Only (ST 3.0)", False, 25.0),
    ("Hybrid: Ladder ST + 25% HWM Cap", True, 25.0),
    ("Hybrid: Ladder ST + 20% HWM Cap", True, 20.0),
]

print("=" * 115)
print("HYBRID & LADDER EXIT COMPARISON (ALL 118 TRADES)")
print("=" * 115)
print(f"{'Exit Strategy':<38} | {'Win Rate':<9} | {'Avg Win':<8} | {'Avg Loss':<8} | {'PF':<5} | {'Net PnL':<9} | {'5-Slot Return':<13} | {'Avg Giveback':<12}")
print("-" * 115)

all_results = {}
for name, lad, hwm in combos:
    t_list = []
    for _, r in pooled.iterrows():
        res = simulate_hybrid_model(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['initial_stop']), ladder=lad, hwm_cap=hwm)
        if res:
            t_list.append(res)
    st = get_stats(t_list)
    tr_df = pd.DataFrame(t_list)
    res_5s = run_5slot_portfolio(tr_df)
    all_results[name] = t_list
    print(f"{name:<38} | {st['wr']:5.1f}%   | +{st['avg_w']:5.1f}% | -{st['avg_l']:5.1f}% | {st['pf']:4.2f}| {st['net_sum']:+8.1f}% | +{res_5s['return_pct']:6.1f}%     | -{st['avg_giveback']:5.1f}% pts")

# Let's inspect specific stocks that had severe whiplash in baseline:
whiplash_stocks = ['PLATIND.NS', 'AWFIS.NS', 'DIFFNKG.BO', 'KALYANI.BO', 'EXICOM.NS', 'EFFWA.NS', 'ATMASTCO.NS', 'AMIC.BO', 'TAC.NS', 'MVKAGRO.NS']
print("\n" + "=" * 115)
print("INSPECTING SPECIFIC WHIPLASH TRADES UNDER BASELINE vs LADDER ST vs HYBRID")
print("=" * 115)
print(f"{'Symbol':<15} | {'Peak Gain':<10} | {'Baseline Exit':<14} | {'Ladder ST Exit':<14} | {'Hybrid (Ladder+20% HWM)':<22}")
print("-" * 115)

base_t = {t['symbol']: t for t in all_results["Baseline (ST 3.0, No HWM)"]}
lad_t = {t['symbol']: t for t in all_results["Ladder ST Only (3.0 -> 2.0 -> 1.5)"]}
hyb_t = {t['symbol']: t for t in all_results["Hybrid: Ladder ST + 20% HWM Cap"]}

for s in whiplash_stocks:
    if s in base_t:
        b = base_t[s]
        l = lad_t[s]
        h = hyb_t[s]
        print(f"{s:<15} | +{b['peak_gain_pct']:6.1f}%    | +{b['pnl_pct']:6.1f}%        | +{l['pnl_pct']:6.1f}%        | +{h['pnl_pct']:6.1f}%")
