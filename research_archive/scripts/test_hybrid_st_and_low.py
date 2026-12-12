import os
import pandas as pd
import numpy as np

# Load daily data and breakout trades
from test_trailing_stop_suite import daily_data, bos
from sim_5slot_close_vs_high import run_portfolio_5slot

# Load master ledger for cohort mapping
mb_master = pd.read_csv("new_strategy/master_mainboard_ipo_trades.csv")
cohort_map = dict(zip(mb_master['symbol'], mb_master['dataset']))

def simulate_hybrid(df, bo, hybrid_mode="max_st_low10", st_mult=3.0):
    entry_idx = bo['entry_idx']
    entry_p = bo['entry_price']
    entry_dt = bo['entry_date']
    
    hard_sl = entry_p * 0.85
    peak_p = entry_p
    
    is_exited = False
    exit_p = 0.0
    exit_dt = ""
    exit_reason = ""
    hold_days = 0
    
    for k in range(entry_idx, len(df)):
        bar = df.iloc[k]
        d_dt = bar['date_str']
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        
        if d_h > peak_p:
            peak_p = d_h
            
        # 1. Intraday Hard SL check (15%)
        if d_dt > entry_dt and d_o <= hard_sl:
            is_exited = True
            exit_p = d_o
            exit_dt = d_dt
            exit_reason = "Hard SL (Gap)"
            hold_days = k - entry_idx
            break
        if d_l <= hard_sl:
            is_exited = True
            exit_p = hard_sl
            exit_dt = d_dt
            exit_reason = "Hard SL (Intraday)"
            hold_days = k - entry_idx
            break
            
        st_val = float(bar[f'st_{st_mult}'])
        low10 = float(bar['low10'])
        low20 = float(bar['low20'])
        
        if hybrid_mode == "pure_st":
            active_trail = st_val
        elif hybrid_mode == "pure_low10":
            active_trail = low10
        elif hybrid_mode == "pure_low20":
            active_trail = low20
        elif hybrid_mode == "max_st_low10": # User proposal: Tightest of both
            active_trail = max(st_val, low10)
        elif hybrid_mode == "min_st_low10": # Widest of both
            active_trail = min(st_val, low10)
        elif hybrid_mode == "max_st_low20":
            active_trail = max(st_val, low20)
        elif hybrid_mode == "min_st_low20":
            active_trail = min(st_val, low20)
            
        # Daily Close check against active_trail
        if d_c < active_trail:
            is_exited = True
            exit_p = d_c
            exit_dt = d_dt
            exit_reason = f"Trail Exit ({hybrid_mode})"
            hold_days = k - entry_idx
            break
            
    if not is_exited:
        last_b = df.iloc[-1]
        exit_p = float(last_b['close'])
        exit_dt = last_b['date_str']
        exit_reason = "Still Open"
        hold_days = len(df) - 1 - entry_idx
        
    pnl = (exit_p - entry_p) / entry_p * 100.0
    return {
        'symbol': bo['symbol'],
        'entry_date': entry_dt,
        'entry_price': entry_p,
        'peak_gain_pct': (peak_p - entry_p) / entry_p * 100.0,
        'exit_date': exit_dt,
        'exit_price': exit_p,
        'exit_reason': exit_reason,
        'hold_days': hold_days,
        'pnl_pct': pnl,
        'dataset': cohort_map.get(bo['symbol'], 'OOS 2 (New)')
    }

models = [
    ("1. Pure Supertrend (10, 3.0)", "pure_st"),
    ("2. Pure 10-Day Lowest Low", "pure_low10"),
    ("3. USER PROPOSAL: max(ST 3.0, 10-Day Low) [Tightest]", "max_st_low10"),
    ("4. Alternative: min(ST 3.0, 10-Day Low) [Widest/Room to breathe]", "min_st_low10"),
    ("5. Alternative: max(ST 3.0, 20-Day Low)", "max_st_low20"),
    ("6. Alternative: min(ST 3.0, 20-Day Low)", "min_st_low20"),
]

results = []
trades_dict = {}

for label, mode in models:
    t_list = []
    for sym, b in bos.items():
        res = simulate_hybrid(daily_data[sym], b, hybrid_mode=mode)
        t_list.append(res)
    tdf = pd.DataFrame(t_list)
    tdf['entry_date'] = pd.to_datetime(tdf['entry_date'])
    tdf['exit_date'] = pd.to_datetime(tdf['exit_date'])
    tdf = tdf.sort_values('entry_date').reset_index(drop=True)
    
    n = len(tdf)
    w = tdf[tdf['pnl_pct'] > 0]
    l = tdf[tdf['pnl_pct'] <= 0]
    wr = len(w) / n * 100.0
    aw = w['pnl_pct'].mean()
    al = abs(l['pnl_pct'].mean())
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 else np.nan
    payoff = aw / al if al > 0 else np.nan
    net = tdf['pnl_pct'].sum()
    days = tdf['hold_days'].mean()
    
    # Cumulative DD
    tdf['cum_pnl'] = tdf['pnl_pct'].cumsum()
    tdf['hwm'] = tdf['cum_pnl'].cummax()
    tdf['dd'] = tdf['cum_pnl'] - tdf['hwm']
    max_dd = tdf['dd'].min()
    
    # 5-Slot Portfolio Simulation
    p_res = run_portfolio_5slot(tdf)
    
    # Cohorts
    cohort_stats = []
    for c in ['IS (Dev)', 'OOS 1', 'OOS 2 (New)']:
        sub = tdf[tdf['dataset'] == c]
        if len(sub) > 0:
            sw = sub[sub['pnl_pct'] > 0]
            sl = sub[sub['pnl_pct'] <= 0]
            c_pf = sw['pnl_pct'].sum() / abs(sl['pnl_pct'].sum()) if len(sl) > 0 else np.nan
            c_net = sub['pnl_pct'].sum()
            cohort_stats.append((c, c_pf, c_net))
            
    results.append({
        'label': label,
        'mode': mode,
        'n': n,
        'wr': wr,
        'aw': aw,
        'al': al,
        'payoff': payoff,
        'pf': pf,
        'net': net,
        'max_dd': max_dd,
        'days': days,
        'p_mult': p_res['multiple'],
        'p_dd': p_res['max_dd_pct'],
        'cohorts': cohort_stats
    })
    trades_dict[mode] = tdf

print("=" * 140)
print(f"{'Trailing Model':<55} | {'WR':<5} | {'AvgWin':<7} | {'AvgLoss':<7} | {'Payoff':<6} | {'PF':<5} | {'Net PnL':<9} | {'Hold':<5} | {'5-Slot Mult':<11} | {'5-Slot DD'}")
print("=" * 140)

for r in results:
    print(f"{r['label']:<55} | {r['wr']:4.1f}% | +{r['aw']:5.1f}% | -{r['al']:5.1f}% | {r['payoff']:4.2f}x | {r['pf']:4.2f} | {r['net']:+8.1f}% | {r['days']:4.1f}d | {r['p_mult']:>5.2f}x       | {r['p_dd']:>6.2f}%")
print("=" * 140)

# Check cohort breakdowns
print("\nCOHORT BREAKDOWN (IS / OOS 1 / OOS 2):")
for r in results:
    ch_str = " | ".join([f"{c[0]}: Net={c[2]:+6.1f}% (PF {c[1]:.2f})" for c in r['cohorts']])
    print(f"{r['label']:<55} -> {ch_str}")

