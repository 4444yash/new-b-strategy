import pandas as pd
import numpy as np
from audit_all_discrepancies import daily_data, stock_levels, find_bo, simulate_engine

# Load master ledger to know cohort split
mb_master = pd.read_csv("new_strategy/master_mainboard_ipo_trades.csv")
cohort_map = dict(zip(mb_master['symbol'], mb_master['dataset']))

def analyze_strategy(ref_type, init_mode, trail_mode):
    trades = []
    for sym, df in daily_data.items():
        b = find_bo(df, sym, ref_type=ref_type)
        if b:
            res = simulate_engine(df, b, initial_stop_mode=init_mode, trail_mode=trail_mode, st_mult=3.0)
            res['source'] = cohort_map.get(sym, 'OOS2')
            trades.append(res)
            
    tdf = pd.DataFrame(trades)
    tdf['entry_date'] = pd.to_datetime(tdf['entry_date'])
    tdf = tdf.sort_values('entry_date').reset_index(drop=True)
    
    # Portfolio equity curve (uncompounded & simple 5-slot tracking)
    # Check max drawdown of cumulative pnl
    tdf['cum_pnl'] = tdf['pnl_pct'].cumsum()
    tdf['hwm'] = tdf['cum_pnl'].cummax()
    tdf['dd'] = tdf['cum_pnl'] - tdf['hwm']
    max_dd = tdf['dd'].min()
    
    # Streak analysis
    tdf['is_win'] = tdf['pnl_pct'] > 0
    streaks = []
    cur_s = 0
    cur_win = None
    for w in tdf['is_win']:
        if cur_win is None:
            cur_win = w
            cur_s = 1
        elif cur_win == w:
            cur_s += 1
        else:
            streaks.append((cur_win, cur_s))
            cur_win = w
            cur_s = 1
    streaks.append((cur_win, cur_s))
    max_loss_streak = max([s for is_w, s in streaks if not is_w], default=0)
    
    # Cohort breakdown
    cohort_stats = {}
    for c in ['IS (Dev)', 'OOS 1', 'OOS 2 (New)']:
        sub = tdf[tdf['source'] == c]
        if len(sub) > 0:
            sw = sub[sub['pnl_pct'] > 0]
            sl = sub[sub['pnl_pct'] <= 0]
            c_wr = len(sw) / len(sub) * 100.0
            c_pf = sw['pnl_pct'].sum() / abs(sl['pnl_pct'].sum()) if len(sl) > 0 else np.nan
            c_net = sub['pnl_pct'].sum()
            cohort_stats[c] = f"N={len(sub)}, WR={c_wr:.1f}%, PF={c_pf:.2f}, Net={c_net:+.1f}%"
        else:
            cohort_stats[c] = "N/A"
            
    n = len(tdf)
    w = tdf[tdf['pnl_pct'] > 0]
    l = tdf[tdf['pnl_pct'] <= 0]
    wr = len(w) / n * 100.0
    aw = w['pnl_pct'].mean()
    al = abs(l['pnl_pct'].mean())
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum())
    net = tdf['pnl_pct'].sum()
    
    return {
        'n': n,
        'wr': wr,
        'aw': aw,
        'al': al,
        'pf': pf,
        'net': net,
        'max_dd': max_dd,
        'max_loss_streak': max_loss_streak,
        'cohort_stats': cohort_stats,
        'trades_df': tdf
    }

print("=" * 110)
print("DEEP DIVE: OPENING WEEK HIGH vs OPENING WEEK FRIDAY CLOSE")
print("=" * 110)

res_high = analyze_strategy("op_week_high", "hard_15", "close_only")
res_close = analyze_strategy("op_week_close", "hard_15", "close_only")

print(f"METRIC                        | WEEK 1 HIGH BREAKOUT         | WEEK 1 FRIDAY CLOSE BREAKOUT")
print("-" * 110)
print(f"Total Trades                  | {res_high['n']:<28} | {res_close['n']:<28}")
print(f"Win Rate                      | {res_high['wr']:<5.1f}%                       | {res_close['wr']:<5.1f}%")
print(f"Average Winner                | +{res_high['aw']:<5.1f}%                      | +{res_close['aw']:<5.1f}%")
print(f"Average Loser                 | -{res_high['al']:<5.1f}%                      | -{res_close['al']:<5.1f}%")
print(f"Win/Loss Payoff Ratio         | {res_high['aw']/res_high['al']:<5.2f}x                       | {res_close['aw']/res_close['al']:<5.2f}x")
print(f"Profit Factor                 | {res_high['pf']:<5.2f}                        | {res_close['pf']:<5.2f}")
print(f"Total Net PnL (Unconstrained) | {res_high['net']:<+8.1f}%                     | {res_close['net']:<+8.1f}%")
print(f"Max Drawdown (Cum PnL)        | {res_high['max_dd']:<8.1f}%                     | {res_close['max_dd']:<8.1f}%")
print(f"Max Consecutive Losers        | {res_high['max_loss_streak']:<28} | {res_close['max_loss_streak']:<28}")
print("-" * 110)
print(f"Cohort: IS (Dev) (2021-2023) | {res_high['cohort_stats'].get('IS (Dev)', '')} | {res_close['cohort_stats'].get('IS (Dev)', '')}")
print(f"Cohort: OOS 1 (2024 H1)        | {res_high['cohort_stats'].get('OOS 1', '')} | {res_close['cohort_stats'].get('OOS 1', '')}")
print(f"Cohort: OOS 2 (2024 H2-2025)   | {res_high['cohort_stats'].get('OOS 2 (New)', '')} | {res_close['cohort_stats'].get('OOS 2 (New)', '')}")
print("=" * 110)
