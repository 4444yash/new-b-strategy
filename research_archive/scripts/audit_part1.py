import pandas as pd
import numpy as np

master = pd.read_csv('new_strategy/master_all_325_ipo_trades.csv')
print(f"Total rows in master: {len(master)}")

# 1. Check duplicate symbols across all cohorts
print("\n--- Duplicate Symbol Check Across Cohorts ---")
sym_counts = master['symbol'].value_counts()
dupes = sym_counts[sym_counts > 1]
print(f"Number of duplicate symbols across entire master: {len(dupes)}")
if len(dupes) > 0:
    print("Duplicates found:")
    for sym, count in dupes.items():
        sub = master[master['symbol'] == sym]
        print(f"  {sym} appears {count} times in cohorts: {sub['cohort'].tolist()}")
else:
    print("  Zero duplicate symbols! Every single trade is a distinct stock.")

# Check Cohort 0.2 listing dates and entry dates
print("\n--- Cohort 0.2 (30 Stocks) Details ---")
status_2019 = pd.read_csv('new_strategy/cohort2019_2020_status.csv')
trades_2019 = pd.read_csv('new_strategy/cohort2019_2020_trade_breakdown.csv')
merged_2019 = pd.merge(trades_2019, status_2019[['symbol', 'start_date']], on='symbol')
merged_2019['listing_date'] = merged_2019['start_date']
print(merged_2019[['symbol', 'listing_date', 'entry_date', 'exit_date', 'pnl_pct', 'name']].to_string(index=False))

# Check ELIN
print("\n--- Checking ELIN.NS ---")
print(master[master['symbol'] == 'ELIN.NS'][['cohort', 'symbol', 'entry_date', 'exit_date', 'pnl_pct']])

# Check cohorts 3 to 6 overlaps
print("\n--- Checking Symbols in Cohorts 3 to 6 ---")
c3_6 = master[master['cohort'].isin(['3. OOS 2 2024 H2', '4. OOS 3 2025 H2', '5. OOS 4 Late 2025', '6. OOS 5 Mid 2026'])]
c3_6_dupes = c3_6['symbol'].value_counts()
c3_6_dupes = c3_6_dupes[c3_6_dupes > 1]
print(f"Duplicates within Cohorts 3-6: {len(c3_6_dupes)}")

