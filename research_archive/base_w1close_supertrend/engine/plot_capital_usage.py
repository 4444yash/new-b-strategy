import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
master = pd.read_csv(os.path.join(BASE_DIR, 'results', 'master_all_325_ipo_trades.csv'))
master['entry_date'] = pd.to_datetime(master['entry_date'])
master['exit_date'] = pd.to_datetime(master['exit_date'])

start_date = master['entry_date'].min()
end_date = master['exit_date'].max()

# Daily business day range
all_dates = pd.date_range(start_date, end_date, freq='B')

data = []
for d in all_dates:
    active = master[(master['entry_date'] <= d) & (master['exit_date'] >= d)]
    num_pos = len(active)
    invested_capital = num_pos * 10000.0 # Rs 10k per position
    data.append({
        'date': d,
        'positions': num_pos,
        'invested_rs': invested_capital,
        'idle_cash_rs': 160000.0 - invested_capital
    })

df = pd.DataFrame(data)

# Let's save a clean monthly / weekly dataset for plotting
df.to_csv(os.path.join(BASE_DIR, 'results', 'capital_usage_daily.csv'), index=False)
print(f"Max invested: Rs {df['invested_rs'].max():,.0f} ({df['positions'].max()} positions)")
print(f"Avg invested: Rs {df['invested_rs'].mean():,.0f} ({df['positions'].mean():.1f} positions)")

# Let's create an elegant plot using matplotlib and save it
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 9), sharex=True, gridspec_kw={'height_ratios': [2, 1]})

# Top plot: Capital Utilized (Rs) vs Total Rs 1,60,000 Capacity
ax1.fill_between(df['date'], 0, df['invested_rs'], color='#1f77b4', alpha=0.55, label='Capital Invested in Open Trades (Rs 10k / slot)')
ax1.plot(df['date'], df['invested_rs'], color='#0d47a1', linewidth=1.2)
ax1.axhline(160000, color='#d32f2f', linestyle='--', linewidth=1.5, label='Total Account Capital (Rs 1,60,000 / 16 Slots)')
ax1.set_ylabel('Capital Deployed (INR)', fontsize=12, fontweight='bold')
ax1.set_title('Indian Mainboard IPO Breakout Strategy: Capital Utilization Over Time (2018–2026)', fontsize=14, fontweight='bold', pad=12)
ax1.set_ylim(0, 180000)
ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f"Rs {int(x/1000)}k" if x > 0 else "Rs 0"))
ax1.legend(loc='upper left', frameon=True, fontsize=10)
ax1.grid(True, linestyle=':', alpha=0.6)

# Annotate Eras
eras = [
    ('2018-02-01', '2019-01-31', '2018 Bear'),
    ('2019-02-01', '2021-01-31', '2019-20 COVID & Recovery'),
    ('2021-02-01', '2022-02-28', '2021 Mega Frenzy'),
    ('2022-03-01', '2023-10-31', '2022 Shock'),
    ('2023-11-01', '2026-11-05', 'Modern Active Era')
]

colors = ['#ffecb3', '#c8e6c9', '#bbdefb', '#ffe0b2', '#e1bee7']
for i, (s, e, lbl) in enumerate(eras):
    s_dt = pd.to_datetime(s)
    e_dt = pd.to_datetime(e)
    ax1.axvspan(s_dt, e_dt, color=colors[i], alpha=0.2, zorder=0)
    mid_dt = s_dt + (e_dt - s_dt) / 2
    ax1.text(mid_dt, 168000, lbl, horizontalalignment='center', fontsize=9, fontweight='bold', color='#333333')

# Bottom plot: Number of Open Positions (Concurrency)
ax2.plot(df['date'], df['positions'], color='#2e7d32', linewidth=1.1, label='Active Concurrent Trades')
ax2.fill_between(df['date'], 0, df['positions'], color='#4caf50', alpha=0.3)
ax2.axhline(16, color='#d32f2f', linestyle=':', label='Max Concurrency Ceiling (16)')
ax2.axhline(df['positions'].mean(), color='#e65100', linestyle='--', linewidth=1.2, label=f"Average Deployed Slots: {df['positions'].mean():.1f}")
ax2.set_ylabel('Open Positions', fontsize=12, fontweight='bold')
ax2.set_xlabel('Year', fontsize=12, fontweight='bold')
ax2.set_ylim(0, 18)
ax2.legend(loc='upper left', frameon=True, fontsize=10)
ax2.grid(True, linestyle=':', alpha=0.6)

ax2.xaxis.set_major_locator(mdates.YearLocator())
ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))

plt.tight_layout()
out_chart = os.path.join(BASE_DIR, 'results', 'capital_usage_chart.png')
plt.savefig(out_chart, dpi=300)
print(f"Saved capital usage chart to {out_chart}")

