import os
import pandas as pd
import numpy as np

# Load the verified 89 trades
df_89 = pd.read_csv("new_strategy/final_production_trade_breakdown.csv")
cohort_map = dict(zip(df_89['symbol'], df_89['dataset']))
name_map = dict(zip(df_89['symbol'], df_89['name']))

# Load OOS 3 trades
df_oos3 = pd.read_csv("new_strategy/oos3_trade_breakdown.csv")
for sym in df_oos3['symbol']:
    cohort_map[sym] = 'OOS 3 (Late 2025)'

status_df = pd.read_csv("new_strategy/oos3_stocks_status.csv")
for _, r in status_df.iterrows():
    if r['symbol'] != 'N/A':
        name_map[r['symbol']] = r['name']

# Load daily data and simulation
from test_hybrid_st_and_low import daily_data as prev_daily_data, bos as prev_bos, simulate_hybrid
from production_strategy_engine import prepare_stock_daily_data, find_friday_close_breakout

valid_oos3 = status_df[(status_df['status'] == 'LISTED') & (status_df['symbol'] != 'KPIL.NS')].copy().reset_index(drop=True)

oos3_daily_data = {}
oos3_bos = {}

for _, r in valid_oos3.iterrows():
    sym = r['symbol']
    csv_file = f"new_strategy/oos3_cache/{sym}.csv"
    if os.path.exists(csv_file):
        df = pd.read_csv(csv_file)
        if len(df) >= 6:
            df = prepare_stock_daily_data(df)
            if 'low20' not in df.columns:
                df['low20'] = df['low'].shift(1).rolling(20, min_periods=1).min()
            bo = find_friday_close_breakout(df)
            if bo:
                bo['symbol'] = sym
                oos3_daily_data[sym] = df
                oos3_bos[sym] = bo

all_daily_data = {**prev_daily_data, **oos3_daily_data}
all_bos = {**prev_bos, **oos3_bos}

exit_models = [
    ("1. Pure Supertrend (10, 3.0)", "pure_st"),
    ("2. Pure 10-Day Lowest Low", "pure_low10"),
    ("3. LOCKED: max(ST 3.0, 10-Day Low) [Tightest of Both]", "max_st_low10"),
    ("4. Alternative: min(ST 3.0, 10-Day Low) [Widest of Both]", "min_st_low10")
]

cohort_names = [
    ("IS Dev (2021-2023)", 'IS (Dev)'),
    ("OOS 1 (2024 H1)", 'OOS 1'),
    ("OOS 2 (2024 H2-2025 H1)", 'OOS 2 (New)'),
    ("OOS 3 (2025 H2-2026)", 'OOS 3 (Late 2025)')
]

def run_sim(m_key):
    trades = []
    for sym, bo in all_bos.items():
        df = all_daily_data[sym]
        res = simulate_hybrid(df, bo, hybrid_mode=m_key)
        res['symbol'] = sym
        res['name'] = name_map.get(sym, sym)
        res['dataset'] = cohort_map.get(sym, 'OOS 3 (Late 2025)')
        trades.append(res)
    tdf = pd.DataFrame(trades)
    tdf['entry_date'] = pd.to_datetime(tdf['entry_date'])
    tdf['exit_date'] = pd.to_datetime(tdf['exit_date'])
    return tdf.sort_values('entry_date').reset_index(drop=True)

def stats(sub):
    n = len(sub)
    if n == 0: return {}
    w = sub[sub['pnl_pct'] > 0]
    l = sub[sub['pnl_pct'] <= 0]
    wr = len(w) / n * 100.0
    aw = w['pnl_pct'].mean() if len(w) > 0 else 0
    al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
    payoff = aw / al if al > 0 else np.nan
    sum_w = w['pnl_pct'].sum()
    sum_l = abs(l['pnl_pct'].sum())
    pf = sum_w / sum_l if sum_l > 0 else np.nan
    net = sub['pnl_pct'].sum()
    days = sub['hold_days'].mean()
    return {'n': n, 'wr': wr, 'aw': aw, 'al': al, 'payoff': payoff, 'pf': pf, 'net': net, 'days': days}

model_dfs = {m_key: run_sim(m_key) for _, m_key in exit_models}

print("=" * 135)
print("VERIFIED CLEAN COHORT-BY-COHORT BREAKDOWN (ALL 127 TRADES)")
print("=" * 135)

for c_title, c_code in cohort_names:
    print(f"\n--- COHORT: {c_title} ---")
    print(f"{'Exit Model':<55} | {'N':<3} | {'WR':<5} | {'AvgWin':<7} | {'AvgLoss':<7} | {'Payoff':<6} | {'PF':<5} | {'Net PnL':<8} | {'AvgHold'}")
    print("-" * 115)
    for m_label, m_key in exit_models:
        tdf = model_dfs[m_key]
        sub = tdf[tdf['dataset'] == c_code]
        s = stats(sub)
        print(f"{m_label:<55} | {s['n']:<3} | {s['wr']:4.1f}% | +{s['aw']:5.1f}% | -{s['al']:5.1f}% | {s['payoff']:4.2f}x | {s['pf']:4.2f} | {s['net']:+7.1f}% | {s['days']:4.1f}d")

print("\n" + "=" * 135)
print("--- COMBINED TOTAL (ALL 127 TRADES) ---")
print(f"{'Exit Model':<55} | {'N':<3} | {'WR':<5} | {'AvgWin':<7} | {'AvgLoss':<7} | {'Payoff':<6} | {'PF':<5} | {'Net PnL':<9} | {'AvgHold'}")
print("=" * 135)
for m_label, m_key in exit_models:
    tdf = model_dfs[m_key]
    s = stats(tdf)
    print(f"{m_label:<55} | {s['n']:<3} | {s['wr']:4.1f}% | +{s['aw']:5.1f}% | -{s['al']:5.1f}% | {s['payoff']:4.2f}x | {s['pf']:4.2f} | {s['net']:+8.1f}% | {s['days']:4.1f}d")
print("=" * 135)
