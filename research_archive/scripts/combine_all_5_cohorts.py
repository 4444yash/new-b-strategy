import os
import pandas as pd
import numpy as np

# Load the verified 89 trades
df_89 = pd.read_csv("new_strategy/final_production_trade_breakdown.csv")
cohort_raw_map = dict(zip(df_89['symbol'], df_89['dataset']))
name_map = dict(zip(df_89['symbol'], df_89['name']))

def clean_cohort(sym, raw):
    if raw == 'IS (Dev)':
        return '1. IS Dev (2021-2023)'
    elif raw == 'OOS 1':
        return '2. OOS 1 (2024 H1)'
    elif raw in ['OOS 2', 'OOS 2 (New)']:
        return '3. OOS 2 (2024 H2-2025 H1)'
    return raw

cohort_map = {sym: clean_cohort(sym, raw) for sym, raw in cohort_raw_map.items()}

# Load OOS 3 trades
df_oos3 = pd.read_csv("new_strategy/oos3_trade_breakdown.csv")
for sym in df_oos3['symbol']:
    cohort_map[sym] = '4. OOS 3 (2025 H2-2026)'

status3_df = pd.read_csv("new_strategy/oos3_stocks_status.csv")
for _, r in status3_df.iterrows():
    if r['symbol'] != 'N/A':
        name_map[r['symbol']] = r['name']

# Load OOS 4 trades
df_oos4 = pd.read_csv("new_strategy/oos4_trade_breakdown.csv")
for sym in df_oos4['symbol']:
    cohort_map[sym] = '5. OOS 4 (Late 2025-2026)'

status4_df = pd.read_csv("new_strategy/oos4_stocks_status.csv")
for _, r in status4_df.iterrows():
    if r['symbol'] != 'N/A':
        name_map[r['symbol']] = r['name']

# Load daily data and simulation
from test_hybrid_st_and_low import daily_data as prev_daily_data, bos as prev_bos, simulate_hybrid
from production_strategy_engine import prepare_stock_daily_data, find_friday_close_breakout

valid_oos3 = status3_df[(status3_df['status'] == 'LISTED') & (status3_df['symbol'] != 'KPIL.NS')].copy().reset_index(drop=True)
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

valid_oos4 = status4_df[status4_df['status'] == 'LISTED'].copy().reset_index(drop=True)
oos4_daily_data = {}
oos4_bos = {}
for _, r in valid_oos4.iterrows():
    sym = r['symbol']
    csv_file = f"new_strategy/oos4_cache/{sym}.csv"
    if os.path.exists(csv_file):
        df = pd.read_csv(csv_file)
        if len(df) >= 6:
            df = prepare_stock_daily_data(df)
            if 'low20' not in df.columns:
                df['low20'] = df['low'].shift(1).rolling(20, min_periods=1).min()
            bo = find_friday_close_breakout(df)
            if bo:
                bo['symbol'] = sym
                oos4_daily_data[sym] = df
                oos4_bos[sym] = bo

all_daily_data = {**prev_daily_data, **oos3_daily_data, **oos4_daily_data}
all_bos = {**prev_bos, **oos3_bos, **oos4_bos}

exit_models = [
    ("1. Pure Supertrend (10, 3.0)", "pure_st"),
    ("2. Pure 10-Day Lowest Low", "pure_low10"),
    ("3. LOCKED: max(ST 3.0, 10-Day Low) [Tightest of Both]", "max_st_low10"),
    ("4. Alternative: min(ST 3.0, 10-Day Low) [Widest of Both]", "min_st_low10")
]

results_by_model = {}

for label, mode in exit_models:
    model_trades = []
    for sym, bo in all_bos.items():
        df = all_daily_data[sym]
        res = simulate_hybrid(df, bo, hybrid_mode=mode, st_mult=3.0)
        res['symbol'] = sym
        res['name'] = name_map.get(sym, sym)
        res['cohort'] = cohort_map.get(sym, 'Unknown')
        model_trades.append(res)
        
    df_m = pd.DataFrame(model_trades)
    df_m['is_winner'] = df_m['pnl_pct'] > 0
    results_by_model[label] = df_m

cohort_order = [
    '1. IS Dev (2021-2023)',
    '2. OOS 1 (2024 H1)',
    '3. OOS 2 (2024 H2-2025 H1)',
    '4. OOS 3 (2025 H2-2026)',
    '5. OOS 4 (Late 2025-2026)'
]

print("=" * 135)
print(f"VERIFIED CLEAN COHORT-BY-COHORT BREAKDOWN (ALL {len(all_bos)} TRADES ACROSS 5 COHORTS)")
print("=" * 135)

for c_name in cohort_order:
    print(f"\n--- COHORT: {c_name} ---")
    print(f"{'Exit Model':<56} | {'N':<3} | {'WR':<5} | {'AvgWin':<7} | {'AvgLoss':<7} | {'Payoff':<6} | {'PF':<5} | {'Net PnL':<8} | {'AvgHold'}")
    print("-" * 115)
    for label, _ in exit_models:
        df_m = results_by_model[label]
        c_df = df_m[df_m['cohort'] == c_name]
        n = len(c_df)
        w = c_df[c_df['is_winner']]
        l = c_df[~c_df['is_winner']]
        wr = len(w) / n * 100 if n > 0 else 0
        aw = w['pnl_pct'].mean() if len(w) > 0 else 0
        al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
        payoff = aw / al if al > 0 else np.nan
        pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 and abs(l['pnl_pct'].sum()) > 0 else np.nan
        net = c_df['pnl_pct'].sum()
        hold = c_df['hold_days'].mean() if n > 0 else 0
        print(f"{label:<56} | {n:<3} | {wr:4.1f}% | {aw:+6.1f}% | -{al:5.1f}% | {payoff:5.2f}x | {pf:5.2f} | {net:+7.1f}% | {hold:4.1f}d")

print("\n" + "=" * 135)
print(f"--- COMBINED TOTAL (ALL {len(all_bos)} TRADES) ---")
print(f"{'Exit Model':<56} | {'N':<3} | {'WR':<5} | {'AvgWin':<7} | {'AvgLoss':<7} | {'Payoff':<6} | {'PF':<5} | {'Net PnL':<9} | {'AvgHold'}")
print("=" * 135)

for label, _ in exit_models:
    df_m = results_by_model[label]
    n = len(df_m)
    w = df_m[df_m['is_winner']]
    l = df_m[~df_m['is_winner']]
    wr = len(w) / n * 100 if n > 0 else 0
    aw = w['pnl_pct'].mean() if len(w) > 0 else 0
    al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
    payoff = aw / al if al > 0 else np.nan
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 and abs(l['pnl_pct'].sum()) > 0 else np.nan
    net = df_m['pnl_pct'].sum()
    hold = df_m['hold_days'].mean()
    print(f"{label:<56} | {n:<3} | {wr:4.1f}% | {aw:+6.1f}% | -{al:5.1f}% | {payoff:5.2f}x | {pf:5.2f} | {net:+8.1f}% | {hold:4.1f}d")

# Save master 160 trade ledger
df_locked = results_by_model["3. LOCKED: max(ST 3.0, 10-Day Low) [Tightest of Both]"].copy()
df_locked['entry_date_dt'] = pd.to_datetime(df_locked['entry_date'].astype(str).str.slice(0, 10))
df_locked = df_locked.sort_values('entry_date_dt').reset_index(drop=True)
df_locked.drop(columns=['entry_date_dt'], inplace=True)
df_locked.to_csv("new_strategy/master_all_160_ipo_trades.csv", index=False)

# Realistic 5-Slot Portfolio Simulation across all models
print("\n" + "=" * 135)
print("REALISTIC 5-SLOT PORTFOLIO SIMULATION ACROSS ALL 160 TRADES (Rs 10 Lakh Starting Capital):")
print("=" * 135)

def run_portfolio(df_trades):
    df_t = df_trades.copy()
    df_t['entry_date'] = pd.to_datetime(df_t['entry_date'].astype(str).str.slice(0, 10))
    df_t['exit_date'] = pd.to_datetime(df_t['exit_date'].astype(str).str.slice(0, 10))
    df_t = df_t.sort_values('entry_date').reset_index(drop=True)
    
    initial_cap = 1_000_000
    max_slots = 5
    all_dates = pd.date_range(df_t['entry_date'].min(), df_t['exit_date'].max(), freq='B')
    
    cash = initial_cap
    active_positions = []
    equity_curve = []
    
    for cur_date in all_dates:
        surviving = []
        for pos in active_positions:
            if pos['exit_date'] <= cur_date:
                pnl = pos['cost'] * (pos['pnl_pct'] / 100.0)
                cash += (pos['cost'] + pnl)
            else:
                surviving.append(pos)
        active_positions = surviving
        
        cur_entries = df_t[df_t['entry_date'] == cur_date]
        for _, tr in cur_entries.iterrows():
            if len(active_positions) < max_slots:
                total_equity = cash + sum([p['cost'] for p in active_positions])
                slot_size = min(cash, total_equity / max_slots)
                if slot_size > 1000:
                    cash -= slot_size
                    active_positions.append({
                        'symbol': tr['symbol'],
                        'cost': slot_size,
                        'exit_date': tr['exit_date'],
                        'pnl_pct': tr['pnl_pct']
                    })
        total_equity = cash + sum([p['cost'] for p in active_positions])
        equity_curve.append({'date': cur_date, 'equity': total_equity})
        
    eq_df = pd.DataFrame(equity_curve)
    final_eq = eq_df['equity'].iloc[-1]
    eq_df['hwm'] = eq_df['equity'].cummax()
    eq_df['dd_pct'] = (eq_df['equity'] - eq_df['hwm']) / eq_df['hwm'] * 100.0
    max_dd = eq_df['dd_pct'].min()
    return final_eq, max_dd

for label, _ in exit_models:
    df_m = results_by_model[label]
    f_eq, m_dd = run_portfolio(df_m)
    print(f"{label:<56} | Final Capital: Rs {f_eq:,.0f} ({f_eq/1_000_000:.2f}x) | Max DD: {m_dd:.2f}%")
