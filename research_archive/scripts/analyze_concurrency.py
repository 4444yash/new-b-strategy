import pandas as pd
import numpy as np

master = pd.read_csv('new_strategy/master_all_325_ipo_trades.csv')
master['entry_date'] = pd.to_datetime(master['entry_date'])
master['exit_date'] = pd.to_datetime(master['exit_date'])

# Generate daily timeline from earliest entry to latest exit
start_date = master['entry_date'].min()
end_date = master['exit_date'].max()

dates = pd.date_range(start_date, end_date, freq='B') # Business days

concurrency = []
for d in dates:
    # A trade is active on day d if entry_date <= d <= exit_date
    active = master[(master['entry_date'] <= d) & (master['exit_date'] >= d)]
    concurrency.append({
        'date': d,
        'count': len(active),
        'symbols': active['symbol'].tolist(),
        'cohorts': active['cohort'].tolist()
    })

cdf = pd.DataFrame(concurrency)

print("=== CONCURRENT TRADES ANALYSIS (ALL 325 TRADES, 2018-2026) ===")
print(f"Total Calendar Business Days: {len(cdf)}")
print(f"Max Concurrent Positions: {cdf['count'].max()}")
print(f"Average Concurrent Positions (on active days with >= 1 trade): {cdf[cdf['count'] > 0]['count'].mean():.2f}")
print(f"Median Concurrent Positions (on active days): {cdf[cdf['count'] > 0]['count'].median():.1f}")
print(f"Days with 0 open positions (100% Cash): {(cdf['count'] == 0).sum()} days ({(cdf['count'] == 0).mean()*100:.1f}%)")

# Distribution of concurrency
print("\n--- Concurrency Distribution (Number of open trades at once) ---")
bins = [0, 1, 3, 5, 8, 10, 15, 20, 30]
labels = ['0 (Cash)', '1-2', '3-5', '6-8', '9-10', '11-15', '16-20', '21+']
cdf['tier'] = pd.cut(cdf['count'], bins=[-1, 0, 2, 5, 8, 10, 15, 20, 100], labels=labels)
print(cdf['tier'].value_counts(sort=False).to_string())

# Highest concurrency periods
print("\n--- Peak Concurrency Dates & What Was Running ---")
top_peak = cdf.sort_values(by='count', ascending=False).head(5)
for idx, r in top_peak.iterrows():
    print(f"Date: {r['date'].strftime('%Y-%m-%d')} | Active Positions: {r['count']} | Symbols: {', '.join(r['symbols'][:8])}...")

# Check by Historical Era
eras = {
    '1. 2018 Bear Stress-Test': ('2018-02-01', '2019-02-01'),
    '2. 2019-2020 Pre-COVID & Recovery': ('2019-02-01', '2021-02-01'),
    '3. 2021 Mega IPO Frenzy': ('2021-02-01', '2022-03-01'),
    '4. 2022 Inflation Shock': ('2022-03-01', '2023-11-01'),
    '5. Modern Walk-Forward (2023-2026)': ('2023-11-01', '2026-11-05')
}

print("\n--- Concurrency by Historical Era ---")
era_stats = []
for name, (s, e) in eras.items():
    sub = cdf[(cdf['date'] >= s) & (cdf['date'] <= e)]
    active_days = sub[sub['count'] > 0]
    era_stats.append({
        'Era': name,
        'Max Concurrent': sub['count'].max(),
        'Avg Concurrent (Active Days)': f"{active_days['count'].mean():.1f}" if len(active_days) > 0 else '0',
        'Days <= 5 Positions': f"{(sub['count'] <= 5).mean()*100:.1f}%",
        'Days <= 8 Positions': f"{(sub['count'] <= 8).mean()*100:.1f}%",
        'Days <= 10 Positions': f"{(sub['count'] <= 10).mean()*100:.1f}%"
    })
print(pd.DataFrame(era_stats).to_string(index=False))

