import pandas as pd

df = pd.read_csv("new_strategy/all_118_breakout_candles_body.csv")

# Ensure calculations match user formula
df['body_pts'] = (df['close'] - df['open']).round(2)
df['body_pct_open'] = ((df['close'] - df['open']) / df['open'] * 100.0).round(2)
df['body_pct_close'] = ((df['close'] - df['open']) / df['close'] * 100.0).round(2)

lines = []
lines.append("# Breakout Candle Body % Across All 118 Trades\n")
lines.append("> [!NOTE]")
lines.append("> **Formula**:  ")
lines.append("> $$\\text{Body \\%} = \\frac{\\text{Close} - \\text{Open}}{\\text{Stock Price}} \\times 100\\%$$  ")
lines.append("> Below we display both **Base = Open Price** (standard percentage price gain across the breakout week) and **Base = Close Price**.\n")

lines.append("--- \n")
lines.append("### Summary Statistics\n")
lines.append("| Metric | All 118 Trades | Winning Trades (N=40) | Losing Trades (N=78) |")
lines.append("| :--- | :---: | :---: | :---: |")
lines.append(f"| **Average Body % (vs Open)** | **{df['body_pct_open'].mean():.2f}%** | **{df[df['outcome']=='WIN']['body_pct_open'].mean():.2f}%** | **{df[df['outcome']=='LOSS']['body_pct_open'].mean():.2f}%** |")
lines.append(f"| **Median Body % (vs Open)** | **{df['body_pct_open'].median():.2f}%** | **{df[df['outcome']=='WIN']['body_pct_open'].median():.2f}%** | **{df[df['outcome']=='LOSS']['body_pct_open'].median():.2f}%** |")
lines.append(f"| **Average Body % (vs Close)** | **{df['body_pct_close'].mean():.2f}%** | **{df[df['outcome']=='WIN']['body_pct_close'].mean():.2f}%** | **{df[df['outcome']=='LOSS']['body_pct_close'].mean():.2f}%** |")
lines.append(f"| **Median Body % (vs Close)** | **{df['body_pct_close'].median():.2f}%** | **{df[df['outcome']=='WIN']['body_pct_close'].median():.2f}%** | **{df[df['outcome']=='LOSS']['body_pct_close'].median():.2f}%** |")
lines.append(f"| **Minimum Body %** | **{df['body_pct_open'].min():.2f}%** (`NOVAAGRI.NS`) | **+1.41%** (`KAYCPEE.BO`) | **+0.08%** (`NOVAAGRI.NS`) |")
lines.append(f"| **Maximum Body %** | **{df['body_pct_open'].max():.2f}%** (`K2INFRA.NS`) | **+54.64%** (`OWAIS.NS`) | **+57.83%** (`K2INFRA.NS`) |")

lines.append("\n#### Performance by Body % Tier (vs Open Price)\n")
lines.append("| Body % Tier | Trades | Win Rate | Wins / Losses | Net Realized PnL | Avg PnL / Trade |")
lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |")

bins = [-100, 5, 10, 20, 1000]
labels = ["Sub-5% Body (Weak Creep)", "5% to 10% Body", "10% to 20% Body", "20%+ Strong Expansion"]
df['tier'] = pd.cut(df['body_pct_open'], bins=bins, labels=labels, right=False)

for name, group in df.groupby('tier', observed=False):
    n = len(group)
    if n == 0: continue
    w = len(group[group['outcome'] == 'WIN'])
    l = len(group[group['outcome'] == 'LOSS'])
    wr = (w / n) * 100.0
    net_pnl = group['pnl_pct'].sum()
    avg_pnl = group['pnl_pct'].mean()
    lines.append(f"| **{name}** | {n} | **{wr:.1f}%** | {w}W / {l}L | **{net_pnl:+.1f}%** | **{avg_pnl:+.2f}%** |")

lines.append("\n--- \n")
lines.append("### Complete Table for All 118 Trades\n")
lines.append("| # | Symbol | Company Name | Breakout Week | Open (₹) | Close (₹) | Body (₹) | Body % (vs Open) | Body % (vs Close) | Outcome | Realized PnL |")
lines.append("| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")

for idx, r in df.iterrows():
    num = r['num']
    sym = r['symbol']
    name = r['name']
    sig_dt = r['signal_date']
    s_open = f"₹{r['open']:,.2f}"
    s_close = f"₹{r['close']:,.2f}"
    pts = f"₹{r['body_pts']:+,.2f}"
    pct_open = f"**{r['body_pct_open']:+.2f}%**"
    pct_close = f"{r['body_pct_close']:+.2f}%"
    outcome = "**WIN**" if r['outcome'] == 'WIN' else "LOSS"
    pnl = f"{r['pnl_pct']:+.1f}%"
    
    link = f"[`{sym}`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/{sym}.csv)"
    lines.append(f"| {num} | {link} | {name} | {sig_dt} | {s_open} | {s_close} | {pts} | {pct_open} | {pct_close} | {outcome} | {pnl} |")

with open("new_strategy/all_118_body_pct_table.md", "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print("Created new_strategy/all_118_body_pct_table.md successfully!")
