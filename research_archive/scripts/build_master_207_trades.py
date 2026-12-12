import pandas as pd
import numpy as np
import sys
sys.path.append('new_strategy')
from test_7pct_hardcap_exit_suite import enriched_stocks, valid_bos, simulate_7pct_exit
from combine_all_5_cohorts import cohort_map, name_map

# 1. 160 trades for ST (10, 2.0) + 7% SL
trades_160 = []
for sym, bo in valid_bos.items():
    res = simulate_7pct_exit(enriched_stocks[sym], bo, exit_type="st_2.0")
    res['symbol'] = sym
    res['name'] = name_map.get(sym, sym)
    res['cohort'] = cohort_map.get(sym, 'Unknown')
    res['entry_date'] = bo['entry_date']
    res['entry_price'] = bo['entry_price']
    res['ref_level'] = bo['ref_level']
    trades_160.append(res)

df160 = pd.DataFrame(trades_160)

# 2. OOS 5 (28 trades)
df_oos5 = pd.read_csv('new_strategy/oos5_trade_breakdown.csv')
df_oos5['cohort'] = '6. OOS 5 (2026 Mid-Late)'

# 3. 2018 Bear Market (19 trades)
df_2018 = pd.read_csv('new_strategy/bear2018_trade_breakdown.csv')
df_2018['cohort'] = '0. Bear Market (2018-2019)'

# Combine all 207
df_master = pd.concat([df_2018, df160, df_oos5], ignore_index=True)
df_master['entry_dt'] = pd.to_datetime(df_master['entry_date'])
df_master['exit_dt'] = pd.to_datetime(df_master['exit_date'])
df_master = df_master.sort_values('entry_dt').reset_index(drop=True)

df_master.to_csv('new_strategy/master_all_207_ipo_trades.csv', index=False)
print(f"Master 207 Trades Created Successfully! Total rows: {len(df_master)}")
print(f"Null entry dates: {df_master['entry_date'].isna().sum()}")
print(f"Null exit dates: {df_master['exit_date'].isna().sum()}")
print(df_master[['cohort', 'symbol', 'entry_date', 'exit_date', 'pnl_pct']].head(5))
print(df_master[['cohort', 'symbol', 'entry_date', 'exit_date', 'pnl_pct']].tail(5))

