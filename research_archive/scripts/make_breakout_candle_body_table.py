import pandas as pd

df = pd.read_csv("new_strategy/all_118_breakout_candles_body.csv")

md_lines = []
md_lines.append("# Breakout Candle Body Analysis Across All 118 Trades\n")

md_lines.append("> [!NOTE]")
md_lines.append("> **Two Key Definitions of Candle Body %**:")
md_lines.append("> 1. **Body Gain % (Weekly Price Expansion)**: $\\frac{\\text{Close} - \\text{Open}}{\\text{Open}} \\times 100\\%$ — Measures the net momentum/return generated within the breakout week.")
md_lines.append("> 2. **Body % of Range (Candle Fullness / Conviction)**: $\\frac{|\\text{Close} - \\text{Open}|}{\\text{High} - \\text{Low}} \\times 100\\%$ — Measures how much of the candle's total span was solid real body vs. upper/lower shadow wicks (a 100% reading is a pure Marubozu; low readings mean large rejected wicks or dojis).\n")

md_lines.append("--- \n")
md_lines.append("### Key Statistical Discoveries\n")
md_lines.append("| Metric | All 118 Trades | Winning Trades (N=40) | Losing Trades (N=78) | Edge Takeaway |")
md_lines.append("| :--- | :---: | :---: | :---: | :--- |")
md_lines.append(f"| **Average Body % of Range** | **{df['body_of_range_pct'].mean():.2f}%** | **{df[df['outcome']=='WIN']['body_of_range_pct'].mean():.2f}%** | **{df[df['outcome']=='LOSS']['body_of_range_pct'].mean():.2f}%** | Winners show **+16.7% fuller bodies** (strong close near high) |")
md_lines.append(f"| **Median Body % of Range** | **{df['body_of_range_pct'].median():.2f}%** | **{df[df['outcome']=='WIN']['body_of_range_pct'].median():.2f}%** | **{df[df['outcome']=='LOSS']['body_of_range_pct'].median():.2f}%** | 80% median fullness for winners vs 67% for losers |")
md_lines.append(f"| **Average Upper Wick %** | **{df['upper_wick_pct'].mean():.2f}%** | **{df[df['outcome']=='WIN']['upper_wick_pct'].mean():.2f}%** | **{df[df['outcome']=='LOSS']['upper_wick_pct'].mean():.2f}%** | Losers suffer nearly **2x the upper wick rejection** |")
md_lines.append(f"| **Average Body Gain %** | **{df['body_gain_pct'].mean():.2f}%** | **{df[df['outcome']=='WIN']['body_gain_pct'].mean():.2f}%** | **{df[df['outcome']=='LOSS']['body_gain_pct'].mean():.2f}%** | Winners open-to-close advance is +3.6% stronger |")
md_lines.append(f"| **Median Body Gain %** | **{df['body_gain_pct'].median():.2f}%** | **{df[df['outcome']=='WIN']['body_gain_pct'].median():.2f}%** | **{df[df['outcome']=='LOSS']['body_gain_pct'].median():.2f}%** | Median winner gains +19.1% in breakout week |")

md_lines.append("\n#### Performance by Candle Fullness (Body % of Range)\n")
md_lines.append("| Body Fullness Tier | Trades | Win Rate | Wins / Losses | Net Realized PnL | Avg PnL / Trade |")
md_lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |")

bins_ratio = [0, 40, 60, 80, 100.1]
labels_ratio = ["Low Body (< 40% - Heavy Wicks / Indecision)", "Moderate Body (40% - 60%)", "Strong Body (60% - 80%)", "Dominant Marubozu (> 80% Fullness)"]
df['ratio_tier'] = pd.cut(df['body_of_range_pct'], bins=bins_ratio, labels=labels_ratio, right=False)

for name, group in df.groupby('ratio_tier', observed=False):
    n = len(group)
    if n == 0: continue
    w = len(group[group['outcome'] == 'WIN'])
    l = len(group[group['outcome'] == 'LOSS'])
    wr = (w / n) * 100.0
    net_pnl = group['pnl_pct'].sum()
    avg_pnl = group['pnl_pct'].mean()
    md_lines.append(f"| **{name}** | {n} | **{wr:.1f}%** | {w}W / {l}L | **{net_pnl:+.1f}%** | **{avg_pnl:+.2f}%** |")

md_lines.append("\n#### Performance by Body Gain % (Net Open-to-Close Advance)\n")
md_lines.append("| Body Gain Tier | Trades | Win Rate | Wins / Losses | Net Realized PnL | Avg PnL / Trade |")
md_lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |")

bins_gain = [-100, 5, 10, 20, 1000]
labels_gain = ["Sub-5% Body Gain (Weak Creep)", "5% to 10% Body Gain", "10% to 20% Body Gain", "20%+ Mega Body Gain"]
df['gain_tier'] = pd.cut(df['body_gain_pct'], bins=bins_gain, labels=labels_gain, right=False)

for name, group in df.groupby('gain_tier', observed=False):
    n = len(group)
    if n == 0: continue
    w = len(group[group['outcome'] == 'WIN'])
    l = len(group[group['outcome'] == 'LOSS'])
    wr = (w / n) * 100.0
    net_pnl = group['pnl_pct'].sum()
    avg_pnl = group['pnl_pct'].mean()
    md_lines.append(f"| **{name}** | {n} | **{wr:.1f}%** | {w}W / {l}L | **{net_pnl:+.1f}%** | **{avg_pnl:+.2f}%** |")

md_lines.append("\n--- \n")
md_lines.append("### Full Table of All 118 Breakout Candle Body Metrics\n")
md_lines.append("| # | Symbol | Company Name | Breakout Week | Open (₹) | Close (₹) | Body Gain % | Body / Range % | Upper Wick % | Outcome | Realized PnL |")
md_lines.append("| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")

for idx, r in df.iterrows():
    num = r['num']
    sym = r['symbol']
    name = r['name']
    sig_dt = r['signal_date']
    s_open = f"₹{r['open']:,.2f}"
    s_close = f"₹{r['close']:,.2f}"
    b_gain = f"{r['body_gain_pct']:+.2f}%"
    b_ratio = f"{r['body_of_range_pct']:.1f}%"
    u_wick = f"{r['upper_wick_pct']:.1f}%"
    outcome = f"**WIN**" if r['outcome'] == 'WIN' else "LOSS"
    pnl = f"{r['pnl_pct']:+.1f}%"
    
    link = f"[`{sym}`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/{sym}.csv)"
    md_lines.append(f"| {num} | {link} | {name} | {sig_dt} | {s_open} | {s_close} | **{b_gain}** | **{b_ratio}** | {u_wick} | {outcome} | {pnl} |")

with open("new_strategy/all_118_breakout_candles_body_table.md", "w", encoding="utf-8") as f:
    f.write("\n".join(md_lines))

print("Created new_strategy/all_118_breakout_candles_body_table.md successfully!")
