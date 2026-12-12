import os
import pandas as pd
import numpy as np

# Load daily data and breakout points
from test_trailing_stop_suite import daily_data, bos, simulate_with_trail
from sim_5slot_close_vs_high import run_portfolio_5slot

# Load master ledger for cohort mapping
mb_master = pd.read_csv("new_strategy/master_mainboard_ipo_trades.csv")
cohort_map = dict(zip(mb_master['symbol'], mb_master['dataset']))

models = [
    ("Daily Supertrend (10, 3.0)", "st_3.0"),
    ("Trailing 10-Day Lowest Low (2 Weeks)", "low10"),
    ("Trailing 20-Day Lowest Low (1 Month)", "low20")
]

results = {}
trades_dict = {}

for label, key in models:
    t_list = []
    for sym, b in bos.items():
        res = simulate_with_trail(daily_data[sym], b, trail_model=key)
        res['dataset'] = cohort_map.get(sym, 'OOS 2 (New)')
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
    w_days = w['hold_days'].mean()
    l_days = l['hold_days'].mean()
    
    # Cumulative DD
    tdf['cum_pnl'] = tdf['pnl_pct'].cumsum()
    tdf['hwm'] = tdf['cum_pnl'].cummax()
    tdf['dd'] = tdf['cum_pnl'] - tdf['hwm']
    max_dd = tdf['dd'].min()
    
    # Cohort breakdown
    cohort_stats = {}
    for c in ['IS (Dev)', 'OOS 1', 'OOS 2 (New)']:
        sub = tdf[tdf['dataset'] == c]
        if len(sub) > 0:
            sw = sub[sub['pnl_pct'] > 0]
            sl = sub[sub['pnl_pct'] <= 0]
            c_wr = len(sw) / len(sub) * 100.0
            c_pf = sw['pnl_pct'].sum() / abs(sl['pnl_pct'].sum()) if len(sl) > 0 else np.nan
            c_net = sub['pnl_pct'].sum()
            cohort_stats[c] = (len(sub), c_wr, c_pf, c_net)
            
    # 5-Slot Portfolio Simulation
    port_res = run_portfolio_5slot(tdf)
    
    results[label] = {
        'n': n,
        'wr': wr,
        'aw': aw,
        'al': al,
        'pf': pf,
        'payoff': payoff,
        'net': net,
        'max_dd': max_dd,
        'days': days,
        'w_days': w_days,
        'l_days': l_days,
        'cohort_stats': cohort_stats,
        'port_equity': port_res['final_cap'],
        'port_mult': port_res['multiple'],
        'port_dd': port_res['max_dd_pct']
    }
    trades_dict[label] = tdf

print("=" * 115)
print("HEAD-TO-HEAD COMPARISON: SUPERTREND (10, 3.0) vs 10-DAY LOW vs 20-DAY LOW")
print("=" * 115)
print(f"{'Metric':<32} | {'Daily ST (10, 3.0)':<22} | {'Trailing 10-Day Low':<22} | {'Trailing 20-Day Low'}")
print("-" * 115)

m_keys = [
    ("Total Trades", lambda r: f"{r['n']}"),
    ("Win Rate %", lambda r: f"{r['wr']:.1f}%"),
    ("Average Winner %", lambda r: f"+{r['aw']:.1f}%"),
    ("Average Loser %", lambda r: f"-{r['al']:.1f}%"),
    ("Win/Loss Payoff Ratio", lambda r: f"{r['payoff']:.2f}x"),
    ("Profit Factor (PF)", lambda r: f"{r['pf']:.2f}"),
    ("Total Net PnL (Unconstrained)", lambda r: f"{r['net']:+.1f}%"),
    ("Max Cumulative Paper Drawdown", lambda r: f"{r['max_dd']:.1f}%"),
    ("Average Holding Days", lambda r: f"{r['days']:.1f} days"),
    ("Winners Average Holding", lambda r: f"{r['w_days']:.1f} days"),
    ("Losers Average Holding", lambda r: f"{r['l_days']:.1f} days"),
    ("5-Slot Portfolio Multiple", lambda r: f"{r['port_mult']:.2f}x (Rs {r['port_equity']:,.0f})"),
    ("5-Slot Portfolio Max Drawdown", lambda r: f"{r['port_dd']:.2f}%"),
]

for name, fmt in m_keys:
    val_st = fmt(results["Daily Supertrend (10, 3.0)"])
    val_10 = fmt(results["Trailing 10-Day Lowest Low (2 Weeks)"])
    val_20 = fmt(results["Trailing 20-Day Lowest Low (1 Month)"])
    print(f"{name:<32} | {val_st:<22} | {val_10:<22} | {val_20}")

print("-" * 115)
print("COHORT BREAKDOWN (IS vs OOS 1 vs OOS 2):")
for c in ['IS (Dev)', 'OOS 1', 'OOS 2 (New)']:
    st_c = results["Daily Supertrend (10, 3.0)"]['cohort_stats'][c]
    t10_c = results["Trailing 10-Day Lowest Low (2 Weeks)"]['cohort_stats'][c]
    t20_c = results["Trailing 20-Day Lowest Low (1 Month)"]['cohort_stats'][c]
    print(f"Cohort {c:<12}:")
    print(f"  ST (10, 3.0) : Net={st_c[3]:+7.1f}%, PF={st_c[2]:.2f}, WR={st_c[1]:.1f}%")
    print(f"  10-Day Low   : Net={t10_c[3]:+7.1f}%, PF={t10_c[2]:.2f}, WR={t10_c[1]:.1f}%")
    print(f"  20-Day Low   : Net={t20_c[3]:+7.1f}%, PF={t20_c[2]:.2f}, WR={t20_c[1]:.1f}%")
print("=" * 115)

# Detailed Trade-by-trade differences between 10-Day Low and 20-Day Low
df10 = trades_dict["Trailing 10-Day Lowest Low (2 Weeks)"].set_index('symbol')
df20 = trades_dict["Trailing 20-Day Lowest Low (1 Month)"].set_index('symbol')

diff_pnl = []
for sym in df10.index:
    p10 = df10.loc[sym, 'pnl_pct']
    p20 = df20.loc[sym, 'pnl_pct']
    d10 = df10.loc[sym, 'hold_days']
    d20 = df20.loc[sym, 'hold_days']
    if abs(p10 - p20) > 0.5:
        diff_pnl.append({
            'symbol': sym,
            'pnl_10d': p10,
            'pnl_20d': p20,
            'diff': p20 - p10,
            'hold_10d': d10,
            'hold_20d': d20,
            'peak_gain': df10.loc[sym, 'peak_gain_pct']
        })

df_diff = pd.DataFrame(diff_pnl).sort_values('diff', ascending=False)
print("\nTOP TRADES WHERE 20-DAY LOW OUTPERFORMED 10-DAY LOW (Wider Stop Let Winner Ride):")
print(df_diff.head(6).to_string(index=False))

print("\nTOP TRADES WHERE 10-DAY LOW OUTPERFORMED 20-DAY LOW (Tighter Stop Protected Profits):")
print(df_diff.tail(6).to_string(index=False))

